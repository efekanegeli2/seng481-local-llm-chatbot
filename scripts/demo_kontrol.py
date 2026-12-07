"""Demo öncesi kontrol ve ısıtma (#35).

Sunumdan ~15 dakika önce, uygulamayı açmadan çalıştırın:

    python scripts/demo_kontrol.py              # kontrol + modelleri ısıt
    python scripts/demo_kontrol.py --cevrimdisi # Wi-Fi kapalı provada: internet açıksa uyarır
    python scripts/demo_kontrol.py --isitma-yok # sadece kontrol

Kontrol edilenler: şarj, Ollama, demo modelleri, demo PDF'i, Streamlit, modellerin tamamen
ekran kartında (GPU) çalışıp çalışmadığı ve üretim hızı. Isıtma, modelleri belleğe yükler; böylece
demodaki ilk soru ve ilk belge indekslemesi (embedding modeli) beklemeden cevaplanır. Isıtmada
demo sorusu değil başka bir soru kullanılır: aksi hâlde Ollama'nın istem önbelleği, demodaki
model karşılaştırmasında ilk token süresini olduğundan kısa gösterir.

Çıkış kodu: 0 = demo için hazır (uyarı olabilir), 1 = en az bir engel var.
"""

from __future__ import annotations

import argparse
import importlib.util
import platform
import socket
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CHAT_MODELS = ("qwen2.5:3b", "gemma2:2b")  # demo-senaryosu.md: serbest sohbet + karşılaştırma
EMBED_MODEL = "nomic-embed-text"
DEMO_PDF = ROOT / "eval" / "docs" / "ornek_kutuphane_yonergesi.pdf"
WARMUP_PROMPT = "Merhaba, kendini bir cümleyle tanıtır mısın?"  # demo sorularından farklı olmalı
MIN_TOKENS_PER_S = 70.0  # RTX 3060'ta şarjda ~104–110 tok/s ölçüldü (#22); altı = şarj/arka plan sorunu

OK, WARN, FAIL = "ok", "uyari", "engel"
ICONS = {OK: "✓", WARN: "⚠", FAIL: "✗"}


@dataclass
class Check:
    name: str
    status: str
    detail: str
    fix: str = ""


# --------------------------------------------------------------------------- tek tek kontroller
def check_power(power: Callable[[], bool | None]) -> Check:
    plugged = power()
    if plugged is None:
        return Check("Şarj", WARN, "durum okunamadı", "Bilgisayarın şarja takılı olduğundan emin olun.")
    if plugged:
        return Check("Şarj", OK, "şarja takılı")
    return Check("Şarj", WARN, "pille çalışıyor",
                 "Şarja takın: pilde ekran kartı yavaşlar, ölçülen hız %18–48 düştü (#22).")


def check_ollama(client: Any) -> Check:
    if client.is_alive():
        return Check("Ollama", OK, f"çalışıyor ({client.host})")
    return Check("Ollama", FAIL, f"{client.host} adresine bağlanılamadı",
                 "Ollama uygulamasını açın ya da terminalde `ollama serve` çalıştırın.")


def check_models(client: Any, required: Sequence[str]) -> Check:
    installed = set(client.list_models())
    names = installed | {m.split(":")[0] for m in installed if m.endswith(":latest")}
    missing = [m for m in required if m not in names]
    if missing:
        return Check("Modeller", FAIL, "eksik: " + ", ".join(missing),
                     "İnternet açıkken: " + " ; ".join(f"ollama pull {m}" for m in missing))
    return Check("Modeller", OK, ", ".join(required))


def check_file(path: Path) -> Check:
    if path.is_file():
        return Check("Demo PDF'i", OK, path.name)
    return Check("Demo PDF'i", FAIL, f"{path} yok", "git pull ile repoyu güncelleyin.")


def check_streamlit() -> Check:
    if importlib.util.find_spec("streamlit"):
        return Check("Streamlit", OK, "yüklü")
    return Check("Streamlit", FAIL, "yüklü değil",
                 "Sanal ortamı açın (.\\.venv\\Scripts\\Activate.ps1) ya da pip install -r requirements.txt")


def check_internet(online: Callable[[], bool], expect_offline: bool) -> Check:
    is_online = online()
    if expect_offline and is_online:
        return Check("İnternet", WARN, "bağlı", "Çevrimdışı prova için Wi-Fi'yi kapatın.")
    if expect_offline:
        return Check("İnternet", OK, "kapalı (çevrimdışı prova)")
    return Check("İnternet", OK, "bağlı" if is_online else "kapalı")


def warm_chat(client: Any, model: str) -> Check:
    """Modeli belleğe yükler ve üretim hızını ölçer."""
    start = time.perf_counter()
    result = client.chat([{"role": "user", "content": WARMUP_PROMPT}], model=model,
                         options={"temperature": 0, "max_tokens": 64})
    elapsed = time.perf_counter() - start
    tps = result.stats.tokens_per_second
    load = result.stats.load_duration_s
    detail = f"yükleme {load:.1f} sn, toplam {elapsed:.1f} sn, {tps:.0f} tok/s"
    if tps and tps < MIN_TOKENS_PER_S:
        return Check(f"Isıtma: {model}", WARN, detail + " (yavaş)",
                     "Şarjı kontrol edin; arka planda açık Streamlit/oyun/tarayıcı sekmelerini kapatın.")
    return Check(f"Isıtma: {model}", OK, detail)


def warm_embed(client: Any, model: str) -> Check:
    start = time.perf_counter()
    client.embed(["ısınma"], model=model)
    return Check(f"Isıtma: {model}", OK, f"{time.perf_counter() - start:.1f} sn")


def check_gpu(ps: Callable[[], Any], models: Sequence[str]) -> Check:
    """Yüklü modellerin ne kadarının ekran kartı belleğinde olduğunu `ollama ps` ile okur."""
    try:
        loaded = {(getattr(m, "model", None) or getattr(m, "name", "")): m for m in ps().models}
    except Exception as exc:  # bilgi amaçlı; okunamazsa demo engellenmez
        return Check("Ekran kartı", WARN, f"okunamadı ({exc})", "`ollama ps` ile elle bakın.")
    parts, partial = [], []
    for name, m in loaded.items():
        base = name.removesuffix(":latest")
        if base not in models and name not in models:
            continue
        share = (getattr(m, "size_vram", 0) or 0) / m.size if m.size else 0
        parts.append(f"{base} %{share * 100:.0f}")
        if share < 0.99:
            partial.append(base)
    if not parts:
        return Check("Ekran kartı", WARN, "yüklü model yok", "Önce ısıtmayı çalıştırın.")
    if partial:
        return Check("Ekran kartı", WARN, "GPU payı: " + ", ".join(parts),
                     "Bazı modeller kısmen işlemcide (yavaş). Başka uygulamaları kapatıp tekrar çalıştırın.")
    return Check("Ekran kartı", OK, "tamamı GPU'da: " + ", ".join(parts))


# --------------------------------------------------------------------------- sistem bilgisi
def power_plugged() -> bool | None:
    """Şarja takılı mı? Okunamazsa None."""
    try:
        if platform.system() == "Windows":
            import ctypes

            class SystemPowerStatus(ctypes.Structure):
                _fields_ = [("ACLineStatus", ctypes.c_byte), ("BatteryFlag", ctypes.c_byte),
                            ("BatteryLifePercent", ctypes.c_byte), ("SystemStatusFlag", ctypes.c_byte),
                            ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]

            status = SystemPowerStatus()
            if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
                return None
            return {0: False, 1: True}.get(status.ACLineStatus)
        supplies = list(Path("/sys/class/power_supply").glob("*/online"))
        if supplies:
            return any(p.read_text().strip() == "1" for p in supplies)
    except Exception:
        pass
    return None


def internet_online(host: str = "1.1.1.1", port: int = 53, timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


# --------------------------------------------------------------------------- akış
def run_checks(
    client: Any,
    *,
    ps: Callable[[], Any],
    power: Callable[[], bool | None] = power_plugged,
    online: Callable[[], bool] = internet_online,
    expect_offline: bool = False,
    warm: bool = True,
    pdf: Path = DEMO_PDF,
    log: Callable[[Check], None] = lambda c: None,
) -> list[Check]:
    checks: list[Check] = []

    def add(check: Check) -> None:
        checks.append(check)
        log(check)

    add(check_power(power))
    add(check_internet(online, expect_offline))
    add(check_streamlit())
    add(check_file(pdf))
    ollama = check_ollama(client)
    add(ollama)
    if ollama.status == FAIL:
        return checks
    models = check_models(client, (*CHAT_MODELS, EMBED_MODEL))
    add(models)
    if models.status == FAIL or not warm:
        return checks
    for model in CHAT_MODELS:
        try:
            add(warm_chat(client, model))
        except Exception as exc:
            add(Check(f"Isıtma: {model}", FAIL, str(exc)))
    try:
        add(warm_embed(client, EMBED_MODEL))
    except Exception as exc:
        add(Check(f"Isıtma: {EMBED_MODEL}", FAIL, str(exc)))
    add(check_gpu(ps, (*CHAT_MODELS, EMBED_MODEL)))
    return checks


def print_check(c: Check) -> None:
    print(f"{ICONS[c.status]} {c.name:<28} {c.detail}")
    if c.fix and c.status != OK:
        print(f"  → {c.fix}")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Demo öncesi kontrol ve ısıtma (#35)")
    parser.add_argument("--cevrimdisi", action="store_true", help="çevrimdışı prova: internet açıksa uyar")
    parser.add_argument("--isitma-yok", action="store_true", help="modelleri ısıtma, sadece kontrol et")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    import ollama

    from app.llm_client import LLMClient

    client = LLMClient()
    print("Demo öncesi kontrol\n")
    checks = run_checks(client, ps=ollama.Client(host=client.host).ps, expect_offline=args.cevrimdisi,
                        warm=not args.isitma_yok, log=print_check)
    fails = [c for c in checks if c.status == FAIL]
    warns = [c for c in checks if c.status == WARN]
    print()
    if fails:
        print(f"✗ Demo için hazır değil: {len(fails)} engel, {len(warns)} uyarı.")
        return 1
    print(f"✓ Demo için hazır{f' ({len(warns)} uyarı)' if warns else ''}. "
          "Şimdi: streamlit run app/main.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
