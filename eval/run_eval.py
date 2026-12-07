"""Model karşılaştırma deneyi: aynı soru setini her modele sorar, cevapları ve hızı kaydeder (#22).

Akış:
    1. python eval/run_eval.py                      # cevaplar + ölçümler -> eval/results/results.csv
    2. python eval/analiz.py sablon --puanlayan ali # kör puanlama dosyası -> eval/puanlama/ali.csv
       (en az 2 kişi doldurur; model adları gizlidir)
    3. python eval/analiz.py rapor                  # tablolar + grafikler -> eval/results, docs/figures

Kullanım:
    python eval/run_eval.py --models qwen2.5:3b llama3.2:3b gemma2:2b
    python eval/run_eval.py --kategoriler genel turkce --tekrar 3
    python eval/run_eval.py --yeniden               # var olan sonuçları silip baştan başla

RAG açık/kapalı (#23):
    python eval/run_eval.py --rag                   # -> eval/results/rag_results.csv
    python eval/analiz.py --rag sablon --puanlayan ali   # -> eval/puanlama_rag/ali.csv
    python eval/analiz.py --rag rapor                    # -> eval/results/rag_*.csv, docs/figures/rag.png
    "rag" sorularını her modele iki kez sorar: RAG kapalı (#22 ile aynı istek) ve RAG açık
    (arayüzdeki Retriever, #16; doküman eval/docs/'tan geçici bir indekse eklenir). Model
    sütunu "qwen2.5:3b · RAG açık" gibi yazılır; böylece kör puanlama koşulu da gizler.
    #22'nin dosyalarına (results.csv, donanim.json, eval/puanlama/) dokunmaz.

Yarıda kesilirse (Ctrl+C, elektrik vb.) aynı komut tekrar çalıştırılınca kaldığı yerden devam
eder: her cevap geldiği anda CSV'ye yazılır, yapılmış (model, soru, tekrar) atlanır.

Hız ölçümü app.metrics ile yapılır (#14), arayüzdeki sayılarla aynı tanımlar. Ollama, model
bellekte kaldıkça gördüğü istemleri önbellekte tutar; aynı soru yeniden sorulunca ilk token
süresi olduğundan kısa çıkar. Bu yüzden sorular tur tur sorulur (--tekrar = tur sayısı), her
turdan önce model bellekten boşaltılıp soru setinde olmayan bir soruyla ısıtılır. Isıtma
kaydedilmez. "rag" kategorisi varsayılan olarak atlanır: dokümanlı sorular RAG açık/kapalı
karşılaştırmasında (#23) kullanılır.
"""

from __future__ import annotations

import csv
import json
import os
import platform
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.llm_client import LLMClient, LLMError, LLMTimeoutError  # noqa: E402
from app.metrics import Metrics, format_metrics, measure, warmup  # noqa: E402

EVAL_DIR = ROOT / "eval"
QUESTIONS_FILE = EVAL_DIR / "questions.jsonl"
RESULTS_DIR = EVAL_DIR / "results"
RESULTS_FILE = RESULTS_DIR / "results.csv"

DEFAULT_MODELS = ["qwen2.5:3b", "llama3.2:3b", "gemma2:2b"]
CATEGORIES = ("genel", "turkce", "mantik", "kod", "rag")
DEFAULT_CATEGORIES = ("genel", "turkce", "mantik", "kod")
DEFAULT_SYSTEM = "Sen yardımsever bir asistansın. Türkçe, doğru ve net cevap ver."
WARMUP_QUESTION = "Merhaba, kendini kısaca tanıtır mısın?"  # soru setinde olmamalı (istem önbelleği)
DEFAULT_OPTIONS = {"temperature": 0, "seed": 42, "max_tokens": 512}

FIELDS = [
    "model", "soru_id", "kategori", "tekrar", "soru", "beklenen", "cevap", "hata",
    "ttft_s", "total_s", "tokens_per_s", "prompt_tokens", "completion_tokens",
    "load_s", "prompt_eval_s", "eval_s", "done_reason", "cold_start", "truncated",
    "model_bellek_gb", "model_vram_gb", "zaman",
]

# RAG açık/kapalı (#23)
RAG_RESULTS_FILE = RESULTS_DIR / "rag_results.csv"
DOCS_DIR = EVAL_DIR / "docs"
RAG_CONDITIONS = (False, True)  # önce kapalı, sonra açık
RAG_FIELDS = FIELDS + [
    "temel_model", "rag", "beklenen_sayfalar", "getirilen_sayfalar", "kaynak_sayfalar",
    "dogru_getirme", "dogru_kaynak", "bulunamadi", "arama_s",
]


# --------------------------------------------------------------------------- soru seti
class QuestionFileError(ValueError):
    """Soru dosyası okunamadı veya biçimi hatalı."""


@dataclass(frozen=True)
class Question:
    id: str
    kategori: str
    soru: str
    beklenen: str = ""
    not_: str = ""
    dokuman: str | None = None
    sayfalar: tuple[int, ...] = ()


def load_questions(path: Path) -> list[Question]:
    """JSONL soru dosyasını okur. Boş satırlar ve # ile başlayan satırlar atlanır.

    Her satır: {"id", "kategori", "soru", "beklenen"?, "not"?, "dokuman"?, "sayfalar"?}
    (biçim ve alanlar: eval/puanlama.md, #20)
    Hatalı satırda satır numarasıyla QuestionFileError fırlatır.
    """
    questions: list[Question] = []
    seen: set[str] = set()
    for no, line in enumerate(Path(path).read_text(encoding="utf-8-sig").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            raw = json.loads(line)
        except json.JSONDecodeError as e:
            raise QuestionFileError(f"{path.name}:{no}: geçersiz JSON ({e.msg})") from None
        missing = [k for k in ("id", "kategori", "soru") if not str(raw.get(k, "")).strip()]
        if missing:
            raise QuestionFileError(f"{path.name}:{no}: eksik alan: {', '.join(missing)}")
        qid, kategori = str(raw["id"]).strip(), str(raw["kategori"]).strip()
        if kategori not in CATEGORIES:
            raise QuestionFileError(
                f"{path.name}:{no}: bilinmeyen kategori '{kategori}' (geçerli: {', '.join(CATEGORIES)})"
            )
        if qid in seen:
            raise QuestionFileError(f"{path.name}:{no}: '{qid}' id'si tekrar ediyor")
        seen.add(qid)
        questions.append(Question(
            id=qid, kategori=kategori, soru=str(raw["soru"]).strip(),
            beklenen=str(raw.get("beklenen", "")).strip(), not_=str(raw.get("not", "")).strip(),
            dokuman=raw.get("dokuman") or None, sayfalar=tuple(raw.get("sayfalar") or ()),
        ))
    if not questions:
        raise QuestionFileError(f"{path.name}: hiç soru yok")
    return questions


# --------------------------------------------------------------------------- sonuç dosyası
def done_keys(path: Path) -> set[tuple[str, str, int]]:
    """Önceki çalıştırmada hatasız tamamlanmış (model, soru_id, tekrar) üçlüleri."""
    if not path.exists():
        return set()
    with path.open(encoding="utf-8", newline="") as f:
        return {(r["model"], r["soru_id"], int(r["tekrar"])) for r in csv.DictReader(f) if not r.get("hata")}


class ResultWriter:
    """Her satırı hemen diske yazar; yarıda kesilen deney kaybolmaz."""

    def __init__(self, path: Path, fresh: bool = False, fields: Sequence[str] = FIELDS):
        self.path = path
        self.fields = list(fields)
        path.parent.mkdir(parents=True, exist_ok=True)
        if fresh or not path.exists() or path.stat().st_size == 0:
            with path.open("w", encoding="utf-8", newline="") as f:
                csv.DictWriter(f, fieldnames=self.fields).writeheader()
        else:
            with path.open(encoding="utf-8", newline="") as f:
                header = next(csv.reader(f), [])
            if header != self.fields:
                raise ValueError(f"{path} başka bir sürümün sütunlarına sahip; --yeniden ile baştan başlatın")

    def write(self, row: Mapping[str, Any]) -> None:
        with self.path.open("a", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, fieldnames=self.fields, extrasaction="ignore").writerow(row)


# --------------------------------------------------------------------------- deney
def build_messages(text: str, system: str | None) -> list[dict[str, str]]:
    messages = [{"role": "system", "content": system}] if system else []
    return messages + [{"role": "user", "content": text}]


MemoryProbe = Callable[[str], "tuple[float | None, float | None]"]


def run_eval(
    client: LLMClient,
    models: Sequence[str],
    questions: Sequence[Question],
    writer: ResultWriter,
    *,
    repeat: int = 1,
    system: str | None = DEFAULT_SYSTEM,
    options: Mapping[str, Any] | None = None,
    skip: Iterable[tuple[str, str, int]] = (),
    memory: MemoryProbe | None = None,
    log: Callable[[str], None] = print,
) -> int:
    """Soruları modellere sorar ve her cevabı writer'a yazar. Yazılan satır sayısını döndürür.

    Zaman aşımı olan soru "hata" sütunuyla kaydedilir ve deney sürer; Ollama'ya ulaşılamazsa
    LLMError yukarı fırlatılır (o ana kadar yazılanlar dosyada kalır).
    """
    options = dict(DEFAULT_OPTIONS if options is None else options)
    skip = set(skip)
    installed = set(client.list_models())
    written = 0
    for model in models:
        if model not in installed:
            log(f"! {model} yüklü değil, atlanıyor (ollama pull {model})")
            continue
        todo = [(q, r) for r in range(repeat) for q in questions if (model, q.id, r) not in skip]
        if not todo:
            log(f"== {model}: hepsi zaten yapılmış, atlanıyor")
            continue
        current_round = None
        for i, (q, r) in enumerate(todo, 1):
            if r != current_round:
                current_round = r
                client.unload(model)  # önceki turun istem önbelleği ilk token süresini kısaltmasın
                load = warmup(client, model)
                warmup(client, model, build_messages(WARMUP_QUESTION, system), options)
                mem_gb, vram_gb = memory(model) if memory else (None, None)
                mem_note = f", bellekte {mem_gb:.1f} GB" if mem_gb else ""
                log(f"== {model}, tur {r + 1}/{repeat}: yükleme {load.total_s:.1f} sn{mem_note}")
            row: dict[str, Any] = {
                "model": model, "soru_id": q.id, "kategori": q.kategori, "tekrar": r,
                "soru": q.soru, "beklenen": q.beklenen, "model_bellek_gb": _round(mem_gb),
                "model_vram_gb": _round(vram_gb), "zaman": datetime.now().isoformat(timespec="seconds"),
            }
            try:
                result = measure(client, build_messages(q.soru, system), model, options)
            except LLMTimeoutError as e:
                row.update(cevap="", hata=str(e) or "zaman aşımı")
                log(f"   [{i}/{len(todo)}] {q.id}: ✗ {row['hata']}")
            else:
                metrics = result.metrics.as_row()
                metrics.pop("model")
                row.update(cevap=result.content, hata="", **metrics)
                log(f"   [{i}/{len(todo)}] {q.id}: {format_metrics(result.metrics, detailed=True)}")
            writer.write(row)
            written += 1
    return written


def _round(v: float | None) -> float | None:
    return None if v is None else round(v, 2)


# --------------------------------------------------------------------------- RAG açık/kapalı (#23)
def rag_label(model: str, rag: bool) -> str:
    """Sonuç dosyasındaki "model" değeri: koşul da model adı gibi kör puanlamada gizlenir."""
    return f"{model} · RAG {'açık' if rag else 'kapalı'}"


def _pages(hits) -> list[int]:
    """Parçaların sayfa numaraları, tekrarsız ve sıra korunarak."""
    return list(dict.fromkeys(h.page for h in hits if h.page is not None))


def _covers(expected: Sequence[int], pages: Sequence[int]) -> int | None:
    """Beklenen sayfaların hepsi listede mi (puanlama.md "doğru kaynak")? Beklenen yoksa None."""
    return int(set(expected) <= set(pages)) if expected else None


def run_rag_eval(
    client: LLMClient,
    retriever: Any,
    models: Sequence[str],
    questions: Sequence[Question],
    writer: ResultWriter,
    *,
    system: str | None = DEFAULT_SYSTEM,
    options: Mapping[str, Any] | None = None,
    skip: Iterable[tuple[str, str, int]] = (),
    memory: MemoryProbe | None = None,
    log: Callable[[str], None] = print,
) -> int:
    """Her soruyu her modele RAG kapalı ve açık sorar; cevabı, hızı ve kaynakları yazar.

    RAG kapalı: run_eval ile aynı istek (sistem promptu + soru). RAG açık: arayüzdeki gibi
    retriever.stream_answer (bağlam + RAG şablonu, app/prompts.py). İki koşulda da aynı
    options gider. Isıtma ve model boşaltma run_eval ile aynıdır; ısıtma kaydedilmez.
    """
    from app.prompts import build_rag_messages

    options = dict(DEFAULT_OPTIONS if options is None else options)
    skip = set(skip)
    installed = set(client.list_models())
    written = 0
    for model in models:
        if model not in installed:
            log(f"! {model} yüklü değil, atlanıyor (ollama pull {model})")
            continue
        for rag in RAG_CONDITIONS:
            label = rag_label(model, rag)
            todo = [q for q in questions if (label, q.id, 0) not in skip]
            if not todo:
                log(f"== {label}: hepsi zaten yapılmış, atlanıyor")
                continue
            client.unload(model)
            load = warmup(client, model)
            warm = build_rag_messages(WARMUP_QUESTION, "") if rag else build_messages(WARMUP_QUESTION, system)
            warmup(client, model, warm, options)
            mem_gb, vram_gb = memory(model) if memory else (None, None)
            log(f"== {label}: yükleme {load.total_s:.1f} sn")
            for i, q in enumerate(todo, 1):
                row: dict[str, Any] = {
                    "model": label, "soru_id": q.id, "kategori": q.kategori, "tekrar": 0,
                    "soru": q.soru, "beklenen": q.beklenen, "model_bellek_gb": _round(mem_gb),
                    "model_vram_gb": _round(vram_gb), "zaman": datetime.now().isoformat(timespec="seconds"),
                    "temel_model": model, "rag": "acik" if rag else "kapali",
                    "beklenen_sayfalar": " ".join(map(str, q.sayfalar)),
                }
                try:
                    if rag:
                        stream = retriever.stream_answer(q.soru, model=model, options=options, source=q.dokuman)
                        for _ in stream:
                            pass
                        res = stream.result
                        content, metrics = res.answer, (Metrics.from_stats(res.stats) if res.stats else None)
                        fetched, shown = _pages(res.hits), _pages(res.cited)
                        row.update(
                            getirilen_sayfalar=" ".join(map(str, fetched)),
                            kaynak_sayfalar=" ".join(map(str, shown)),
                            dogru_getirme=_covers(q.sayfalar, fetched),
                            dogru_kaynak=_covers(q.sayfalar, shown),
                            bulunamadi=int(not res.found), arama_s=round(res.retrieval_s, 3),
                        )
                    else:
                        result = measure(client, build_messages(q.soru, system), model, options)
                        content, metrics = result.content, result.metrics
                except LLMTimeoutError as e:
                    row.update(cevap="", hata=str(e) or "zaman aşımı")
                    log(f"   [{i}/{len(todo)}] {q.id}: ✗ {row['hata']}")
                else:
                    row.update(cevap=content, hata="")
                    if metrics:
                        stats = metrics.as_row()
                        stats.pop("model")
                        row.update(stats)
                    note = f" · kaynak s.{row['kaynak_sayfalar'] or '-'}" if rag else ""
                    log(f"   [{i}/{len(todo)}] {q.id}: {content[:60]!r}{note}")
                writer.write(row)
                written += 1
    return written


def build_rag_index(questions: Sequence[Question], client: LLMClient, path: Path, docs_dir: Path = DOCS_DIR):
    """Soruların dokümanlarını geçici bir ChromaDB indeksine ekler (kullanıcının indeksine dokunmaz)."""
    from app.rag.indexer import DocumentIndex

    index = DocumentIndex(path=path, client=client)
    for name in sorted({q.dokuman for q in questions if q.dokuman}):
        result = index.add_document(docs_dir / name)
        print(f"İndeks: {name} · {result.chunks} parça")
    return index


# --------------------------------------------------------------------------- bellek ve donanım
def ollama_memory_probe(ps: Callable[[], Any]) -> MemoryProbe:
    """Ollama'nın `ps` cevabından modelin bellekteki boyutunu (GB) ve VRAM payını okur."""

    def probe(model: str) -> tuple[float | None, float | None]:
        try:
            for m in ps().models:
                if (getattr(m, "model", None) or getattr(m, "name", None)) == model:
                    gb = 1024 ** 3
                    return m.size / gb, (getattr(m, "size_vram", 0) or 0) / gb
        except Exception:  # bellek bilgisi deneyin ana sonucu değil; alınamazsa boş kalır
            pass
        return None, None

    return probe


def collect_hardware(client: LLMClient | None = None) -> dict[str, Any]:
    """Deneyin yapıldığı bilgisayarın özeti (rapordaki "deney kurulumu" için).

    Her alan ayrı denenir; okunamayan alan None olur, hiçbir durumda hata fırlatmaz.
    """
    info: dict[str, Any] = {
        "tarih": datetime.now().isoformat(timespec="seconds"),
        "isletim_sistemi": f"{platform.system()} {platform.release()} ({platform.version()})",
        "python": platform.python_version(),
        "islemci": _safe(_cpu_name) or platform.processor() or None,
        "cekirdek": os.cpu_count(),
        "ram_gb": _safe(_ram_gb),
        "gpu": _safe(_gpu_names),
        "ollama": _safe(lambda: _cmd(["ollama", "--version"])),
    }
    if client is not None:
        info["ollama_adresi"] = client.host
        info["modeller"] = _safe(client.list_models)
    return info


def _safe(fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except Exception:
        return None


def _cmd(args: list[str]) -> str | None:
    out = subprocess.run(args, capture_output=True, text=True, timeout=10, check=True).stdout.strip()
    return out or None


def _cpu_name() -> str | None:
    system = platform.system()
    if system == "Windows":
        import winreg

        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        return winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    if system == "Darwin":
        return _cmd(["sysctl", "-n", "machdep.cpu.brand_string"])
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("model name"):
            return line.split(":", 1)[1].strip()
    return None


def _ram_gb() -> float | None:
    system = platform.system()
    if system == "Windows":
        import ctypes

        class MemoryStatus(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

        status = MemoryStatus()
        status.dwLength = ctypes.sizeof(MemoryStatus)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        total = status.ullTotalPhys
    elif system == "Darwin":
        total = int(_cmd(["sysctl", "-n", "hw.memsize"]) or 0)
    else:
        kb = next(int(line.split()[1]) for line in Path("/proc/meminfo").read_text().splitlines()
                  if line.startswith("MemTotal"))
        total = kb * 1024
    return round(total / 1024 ** 3, 1) if total else None


def _gpu_names() -> str | None:
    try:
        return _cmd(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"])
    except Exception:
        pass
    if platform.system() == "Windows":
        return _cmd(["powershell", "-NoProfile", "-Command",
                     "(Get-CimInstance Win32_VideoController).Name -join '; '"])
    if platform.system() == "Darwin":
        brand = _cmd(["sysctl", "-n", "machdep.cpu.brand_string"]) or ""
        return f"{brand} (bütünleşik GPU)" if brand.startswith("Apple") else None
    return None


# --------------------------------------------------------------------------- komut satırı
def main(argv: Sequence[str] | None = None) -> int:
    import argparse

    import ollama

    parser = argparse.ArgumentParser(description="Model karşılaştırma deneyi (#22)")
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    parser.add_argument("--sorular", type=Path, help=f"soru dosyası (varsayılan {QUESTIONS_FILE.name})")
    parser.add_argument("--kategoriler", nargs="+", choices=CATEGORIES, default=list(DEFAULT_CATEGORIES))
    parser.add_argument("--tekrar", type=int, default=1, help="her soru kaç kez sorulsun (hız için; varsayılan 1)")
    parser.add_argument("--max-tokens", type=int, default=DEFAULT_OPTIONS["max_tokens"])
    parser.add_argument("--sistem", default=DEFAULT_SYSTEM, help="sistem promptu ('' = yok)")
    parser.add_argument("--cikti", type=Path, help=f"sonuç dosyası (varsayılan {RESULTS_FILE.name}, "
                                                    f"--rag ile {RAG_RESULTS_FILE.name})")
    parser.add_argument("--yeniden", action="store_true", help="var olan sonuçları silip baştan başla")
    parser.add_argument("--rag", action="store_true",
                        help="RAG açık/kapalı karşılaştırması (#23): sadece 'rag' soruları, her model iki koşulda")
    args = parser.parse_args(argv)
    if args.rag:
        args.kategoriler, args.tekrar = ["rag"], 1
    output = args.cikti or (RAG_RESULTS_FILE if args.rag else RESULTS_FILE)

    path = args.sorular or QUESTIONS_FILE
    try:
        questions = [q for q in load_questions(path) if q.kategori in args.kategoriler]
    except (OSError, QuestionFileError) as e:
        print(f"Soru dosyası okunamadı: {e}", file=sys.stderr)
        return 2
    if not questions:
        print(f"Seçilen kategorilerde soru yok: {', '.join(args.kategoriler)}", file=sys.stderr)
        return 2

    client = LLMClient()
    writer = ResultWriter(output, fresh=args.yeniden, fields=RAG_FIELDS if args.rag else FIELDS)
    skip = set() if args.yeniden else done_keys(output)
    if skip:
        print(f"{len(skip)} cevap önceki çalıştırmadan var, kaldığı yerden devam ediliyor.\n")

    hardware = collect_hardware(client)
    hw_file = output.parent / ("rag_donanim.json" if args.rag else "donanim.json")
    hw_file.write_text(json.dumps(hardware, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Donanım: {hardware['islemci']} · {hardware['ram_gb']} GB RAM · GPU: {hardware['gpu']}")
    print(f"Soru: {len(questions)} ({path.name}) · model: {len(args.models)} · tekrar: {args.tekrar}\n")

    options = {**DEFAULT_OPTIONS, "max_tokens": args.max_tokens}
    probe = ollama_memory_probe(ollama.Client(host=client.host).ps)
    start = time.perf_counter()
    try:
        if args.rag:
            import tempfile

            from app.history import DEFAULT_CONTEXT_LENGTH
            from app.rag.retriever import Retriever

            # Arayüzdeki bağlam penceresi; iki koşulda aynı olsun diye RAG kapalıya da verilir.
            options["context_length"] = DEFAULT_CONTEXT_LENGTH
            with tempfile.TemporaryDirectory(prefix="rag_eval_") as tmp:
                retriever = Retriever(build_rag_index(questions, client, Path(tmp)), client)
                n = run_rag_eval(client, retriever, args.models, questions, writer, system=args.sistem or None,
                                 options=options, skip=skip, memory=probe)
        else:
            n = run_eval(client, args.models, questions, writer, repeat=args.tekrar, system=args.sistem or None,
                         options=options, skip=skip, memory=probe)
    except LLMError as e:
        print(f"\nHata: {e}\nO ana kadarki cevaplar kaydedildi; aynı komutla devam edebilirsiniz.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nDurduruldu. Aynı komutla kaldığı yerden devam edebilirsiniz.")
        return 130
    print(f"\n{n} cevap kaydedildi ({time.perf_counter() - start:.0f} sn): {output}")
    print(f"Donanım bilgisi: {hw_file}")
    print(f"Sonraki adım: python eval/analiz.py {'--rag ' if args.rag else ''}sablon --puanlayan <adınız>")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
