"""RAG açık/kapalı değerlendirmesi (#23): run_eval.py --rag ve analiz.py --rag. Ollama gerekmez."""

import csv
import json
from types import SimpleNamespace

import pandas as pd
import pytest

from app.llm_client import LLMClient
from app.prompts import RAG_NOT_FOUND, RAG_SYSTEM_PROMPT
from app.rag.indexer import SearchHit
from app.rag.retriever import Retriever
from eval import analiz, run_eval
from eval.run_eval import RAG_FIELDS, ResultWriter, done_keys, load_questions, rag_label, run_rag_eval

NS = 1_000_000_000
DOC = "yonerge.pdf"
PAGES = {
    1: "Kütüphane hafta sonu 10.00 ile 20.00 arasında açıktır.",
    2: "Lisans öğrencileri 6 kitabı 21 gün süreyle ödünç alabilir.",
    3: "Gecikme ücreti kitap başına günlük 2,5 TL'dir.",
}


def part(content, done=False, **stats):
    return SimpleNamespace(message=SimpleNamespace(content=content), done=done, **stats)


class FakeOllama:
    """Sorunun anahtar kelimesine göre cevap verir; bağlam varsa (RAG açık) dokümana dayanır."""

    def __init__(self, models=("qwen2.5:3b", "gemma2:2b")):
        self.models, self.calls = models, []

    def generate(self, model, keep_alive=None):
        pass

    def list(self):
        return SimpleNamespace(models=[SimpleNamespace(model=m) for m in self.models])

    def chat(self, model, messages, options=None, stream=False):
        text = messages[-1]["content"]
        self.calls.append(dict(model=model, messages=messages, options=options))
        if "<baglam>" in text:
            question = text.split("Soru:")[-1]
            if "müdür" in question:
                answer = RAG_NOT_FOUND
            elif "kitap" in question:
                answer = "6 kitabı 21 gün süreyle alabilir."
            else:
                answer = "10.00 ile 20.00 arasında açıktır."
        else:
            answer = "Kütüphane müdürü Ahmet Yılmaz'dır." if "müdür" in text else "Genelde 5 kitap, 15 gün."
        final = dict(prompt_eval_count=12, eval_count=10, total_duration=NS, load_duration=int(0.01 * NS),
                     prompt_eval_duration=int(0.1 * NS), eval_duration=NS, done_reason="stop")
        return iter([part(answer), part("", done=True, **final)])


class FakeIndex:
    """Sorudaki kelimeye göre sayfa sırası döndürür (en benzer önce)."""

    def search(self, query, k=4, source=None):
        order = [2, 1, 3] if "kitap" in query else [1, 3, 2]
        return [SearchHit(PAGES[p], DOC, p, p, 0.9 - 0.1 * i) for i, p in enumerate(order)][:k]


def question_rows():
    return [
        {"id": "rag-01", "kategori": "rag", "soru": "Hafta sonu saatleri nedir?", "beklenen": "10.00–20.00",
         "dokuman": DOC, "sayfalar": [1]},
        {"id": "rag-02", "kategori": "rag", "soru": "Kaç kitap alınabilir?", "beklenen": "6 kitap, 21 gün",
         "dokuman": DOC, "sayfalar": [2]},
        {"id": "rag-03", "kategori": "rag", "soru": "Kütüphanenin müdürü kimdir?", "beklenen": RAG_NOT_FOUND,
         "dokuman": DOC, "sayfalar": []},
    ]


@pytest.fixture
def setup(tmp_path):
    path = tmp_path / "q.jsonl"
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in question_rows()), encoding="utf-8")
    fake = FakeOllama()
    client = LLMClient(host="http://test:11434", _client=fake)
    return SimpleNamespace(questions=load_questions(path), fake=fake, client=client,
                           retriever=Retriever(FakeIndex(), client), out=tmp_path / "rag_results.csv")


def run(s, **kw):
    writer = ResultWriter(s.out, fields=RAG_FIELDS)
    options = {"temperature": 0, "seed": 42, "max_tokens": 512, "context_length": 4096}
    return run_rag_eval(s.client, s.retriever, ["qwen2.5:3b", "gemma2:2b"], s.questions, writer,
                        options=options, log=lambda _: None, **kw)


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# --------------------------------------------------------------------------- run_eval --rag
def test_every_question_is_asked_with_rag_off_and_on(setup):
    assert run(setup) == 12  # 2 model × 2 koşul × 3 soru
    rows = read_rows(setup.out)
    assert {r["model"] for r in rows} == {
        "qwen2.5:3b · RAG kapalı", "qwen2.5:3b · RAG açık", "gemma2:2b · RAG kapalı", "gemma2:2b · RAG açık"}
    assert all(r["hata"] == "" and r["tokens_per_s"] for r in rows)
    assert {(r["temel_model"], r["rag"]) for r in rows} == {
        (m, c) for m in ("qwen2.5:3b", "gemma2:2b") for c in ("acik", "kapali")}


def test_rag_off_is_the_plain_question_and_rag_on_uses_the_document(setup):
    run(setup)
    measured = [c for c in setup.fake.calls if c["options"].get("num_predict") == 512
                and run_eval.WARMUP_QUESTION not in c["messages"][-1]["content"]]
    plain = [c for c in measured if "<baglam>" not in c["messages"][-1]["content"]]
    grounded = [c for c in measured if "<baglam>" in c["messages"][-1]["content"]]
    assert len(plain) == len(grounded) == 6
    assert plain[0]["messages"][0]["content"] == run_eval.DEFAULT_SYSTEM
    assert plain[0]["messages"][-1]["content"] == "Hafta sonu saatleri nedir?"
    assert grounded[0]["messages"][0]["content"] == RAG_SYSTEM_PROMPT
    assert PAGES[1] in grounded[0]["messages"][-1]["content"]
    # iki koşulda aynı ayarlar (bağlam penceresi dahil)
    assert {json.dumps(c["options"], sort_keys=True) for c in measured} == {
        json.dumps({"temperature": 0, "seed": 42, "num_predict": 512, "num_ctx": 4096}, sort_keys=True)}


def test_sources_and_not_found_are_recorded_for_rag_on(setup):
    run(setup)
    rows = {(r["model"], r["soru_id"]): r for r in read_rows(setup.out)}
    on = rag_label("qwen2.5:3b", True)
    books = rows[(on, "rag-02")]
    assert books["getirilen_sayfalar"] == "2 1 3"
    assert books["kaynak_sayfalar"] == "2"
    assert (books["dogru_getirme"], books["dogru_kaynak"], books["bulunamadi"]) == ("1", "1", "0")
    missing = rows[(on, "rag-03")]
    assert missing["cevap"] == RAG_NOT_FOUND
    assert (missing["bulunamadi"], missing["kaynak_sayfalar"], missing["dogru_kaynak"]) == ("1", "", "")
    off = rows[(rag_label("qwen2.5:3b", False), "rag-02")]
    assert off["kaynak_sayfalar"] == off["dogru_kaynak"] == off["bulunamadi"] == ""


def test_rag_run_resumes_where_it_stopped(setup):
    run(setup)
    first = read_rows(setup.out)
    done = done_keys(setup.out)
    assert len(done) == 12
    assert run(setup, skip=done) == 0
    assert read_rows(setup.out) == first


def test_rag_main_writes_its_own_files(tmp_path, monkeypatch, setup):
    """--rag #22'nin results.csv ve donanim.json dosyalarına dokunmaz."""
    (tmp_path / "results.csv").write_text("eski", encoding="utf-8")
    (tmp_path / "donanim.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(run_eval, "LLMClient", lambda: setup.client)
    monkeypatch.setattr(run_eval, "build_rag_index", lambda *a, **k: FakeIndex())
    monkeypatch.setattr(run_eval, "collect_hardware", lambda c: {"islemci": "x", "ram_gb": 8, "gpu": None})
    monkeypatch.setitem(__import__("sys").modules, "ollama",
                        SimpleNamespace(Client=lambda host: SimpleNamespace(ps=lambda: SimpleNamespace(models=[]))))
    qfile = tmp_path / "q.jsonl"
    qfile.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in question_rows()
                               + [{"id": "genel-01", "kategori": "genel", "soru": "Merhaba?"}]), encoding="utf-8")
    out = tmp_path / "rag_results.csv"
    assert run_eval.main(["--rag", "--sorular", str(qfile), "--cikti", str(out), "--models", "qwen2.5:3b"]) == 0
    assert {r["soru_id"] for r in read_rows(out)} == {"rag-01", "rag-02", "rag-03"}  # sadece rag soruları
    assert (tmp_path / "results.csv").read_text(encoding="utf-8") == "eski"
    assert (tmp_path / "donanim.json").read_text(encoding="utf-8") == "{}"
    assert (tmp_path / "rag_donanim.json").exists()


# --------------------------------------------------------------------------- analiz --rag
@pytest.fixture
def rag_csv(setup):
    run(setup)
    return setup.out


def fill(path, results_path, score_of, halu_of):
    sheet = analiz.read_sheet(path)
    results = analiz.load_results(results_path).set_index("kod")
    for i, kod in enumerate(sheet["kod"]):
        model, soru = results.loc[kod, "model"], results.loc[kod, "soru_id"]
        sheet.loc[i, ["dogruluk", "akicilik", "turkce"]] = [str(score_of(model, soru))] * 3
        sheet.loc[i, "halusinasyon"] = str(halu_of(model, soru))
    sheet.to_csv(path, sep=";", index=False, encoding="utf-8-sig")


def test_rag_sheet_hides_condition_and_has_hallucination_column(rag_csv):
    scores = rag_csv.parent / "puanlama_rag"
    args = ["--rag", "--sonuclar", str(rag_csv), "sablon", "--puanlayan", "ali", "--puanlar", str(scores)]
    assert analiz.main(args) == 0
    sheet = analiz.read_sheet(scores / "ali.csv")
    assert list(sheet.columns)[-2:] == ["halusinasyon", "yorum"]
    assert len(sheet) == 12
    text = sheet.to_csv()
    assert "RAG" not in text and "qwen" not in text and "gemma" not in text


def test_rag_report_rates_and_figure(rag_csv, tmp_path, capsys):
    scores = tmp_path / "puanlama_rag"
    for rater in ("ali", "ayse"):
        analiz.main(["--rag", "--sonuclar", str(rag_csv), "sablon", "--puanlayan", rater, "--puanlar", str(scores)])
        # RAG açık: hepsi doğru (5), uydurma yok. RAG kapalı: hepsi yanlış (1), müdür sorusunda uyduruyor.
        fill(scores / f"{rater}.csv", rag_csv, lambda m, s: 5 if "açık" in m else 1,
             lambda m, s: int("kapalı" in m and s == "rag-03"))
    figures = tmp_path / "fig"
    assert analiz.main(["--rag", "--sonuclar", str(rag_csv), "rapor", "--puanlar", str(scores),
                        "--sekiller", str(figures)]) == 0
    summary = pd.read_csv(rag_csv.parent / "rag_ozet.csv", index_col="model")
    on, off = summary.loc["qwen2.5:3b · RAG açık"], summary.loc["qwen2.5:3b · RAG kapalı"]
    assert (on["dogru_cevap"], off["dogru_cevap"]) == (1.0, 0.0)
    assert on["halusinasyon"] == 0 and off["halusinasyon"] == pytest.approx(1 / 3, abs=1e-3)
    assert (on["dogru_kaynak"], on["dogru_getirme"], on["bulunamadi_dogru"], on["bulunamadi_yanlis"]) == (1, 1, 1, 0)
    assert pd.isna(off["dogru_kaynak"])
    assert on["puanlayan"] == 2
    halu = pd.read_csv(rag_csv.parent / "rag_halusinasyon.csv")
    assert set(halu["soru_id"]) == {"rag-03"} and all("kapalı" in m for m in halu["model"])
    assert (figures / "rag.png").exists()
    assert not (figures / "hiz.png").exists() and not (rag_csv.parent / "ozet.csv").exists()  # #22'ye dokunmaz


def test_rag_report_without_scores_writes_automatic_rates(rag_csv, tmp_path, capsys):
    assert analiz.main(["--rag", "--sonuclar", str(rag_csv), "rapor", "--puanlar", str(tmp_path / "yok"),
                        "--sekiller", str(tmp_path / "fig")]) == 0
    summary = pd.read_csv(rag_csv.parent / "rag_ozet.csv", index_col="model")
    assert summary.loc["gemma2:2b · RAG açık", "dogru_kaynak"] == 1
    assert "dogru_cevap" not in summary.columns
    assert not (tmp_path / "fig" / "rag.png").exists()
    assert "Henüz puan yok" in capsys.readouterr().out


def test_hallucination_flags_must_be_zero_or_one(tmp_path):
    (tmp_path / "ali.csv").write_text("kod;halusinasyon\na;1\nb;0\nc;evet\nd;\n", encoding="utf-8-sig")
    flags, warnings = analiz.load_flags(tmp_path)
    assert dict(zip(flags["kod"], flags["halusinasyon"])) == {"a": 1, "b": 0}
    assert warnings == ["ali.csv: 1 satırda 'halusinasyon' 0 ya da 1 değil, atlandı"]


def test_rag_report_refuses_model_comparison_results(tmp_path, capsys):
    path = tmp_path / "results.csv"
    with path.open("w", encoding="utf-8", newline="") as f:
        csv.DictWriter(f, fieldnames=run_eval.FIELDS).writeheader()
    assert analiz.main(["--rag", "--sonuclar", str(path), "rapor", "--puanlar", str(tmp_path)]) == 1
    assert "RAG sonucu değil" in capsys.readouterr().err


# --------------------------------------------------------------------------- Google Forms
def form_responses(pages, raters, score_of, halu_of):
    """Google Forms'un "Yanıtları indir (.csv)" biçiminde sahte yanıtlar."""
    rows = []
    for rater in raters:
        row = {"Zaman damgası": "2026/12/08 10:00:00", "Adınız": rater}
        for page in pages:
            for j, c in enumerate(page["cevaplar"], 1):
                title = f"Cevap {j} · {c['kod']}"
                for label in ("Doğruluk", "Akıcılık", "Türkçe"):
                    row[f"{title} [{label}]"] = str(score_of(c["kod"]))
                row[f"{title} — Uydurulmuş bilgi var mı?"] = "Evet" if halu_of(c["kod"]) else "Hayır"
        row["Yorum (isteğe bağlı)"] = ""
        rows.append(row)
    return pd.DataFrame(rows)


def test_form_script_is_blind_and_lists_every_answer(rag_csv, tmp_path):
    out = tmp_path / "form.gs"
    assert analiz.main(["--rag", "--sonuclar", str(rag_csv), "form", "--cikti", str(out)]) == 0
    script = out.read_text(encoding="utf-8")
    results = analiz.load_results(rag_csv)
    assert all(kod in script for kod in results["kod"])
    assert "RAG" not in script.split("const SAYFALAR")[1].split("function")[0]  # veride koşul yok
    assert "qwen" not in script and "gemma" not in script
    assert "function ragPuanlamaFormuOlustur()" in script


def test_form_responses_become_rater_sheets_and_feed_the_report(rag_csv, tmp_path):
    results = analiz.load_results(rag_csv)
    pages = analiz.form_pages(results)
    label = results.set_index("kod")["model"]
    responses = form_responses(pages, ["Ali Yılmaz", "Ayşe"],
                               lambda k: 5 if "açık" in label[k] else 2, lambda k: "kapalı" in label[k])
    csv_path = tmp_path / "yanitlar.csv"
    responses.to_csv(csv_path, index=False, encoding="utf-8")
    scores = tmp_path / "puanlama_rag"
    assert analiz.main(["--rag", "--sonuclar", str(rag_csv), "formdan", str(csv_path), "--puanlar", str(scores)]) == 0
    assert sorted(p.name for p in scores.glob("*.csv")) == ["ali_yilmaz.csv", "ayse.csv"]
    sheet = analiz.read_sheet(scores / "ali_yilmaz.csv")
    assert len(sheet) == 12 and (sheet[["dogruluk", "akicilik", "turkce", "halusinasyon"]] != "").all().all()
    assert analiz.main(["--rag", "--sonuclar", str(rag_csv), "rapor", "--puanlar", str(scores),
                        "--sekiller", str(tmp_path / "fig")]) == 0
    summary = pd.read_csv(rag_csv.parent / "rag_ozet.csv", index_col="model")
    assert summary.loc["qwen2.5:3b · RAG açık", "dogru_cevap"] == 1
    assert summary.loc["qwen2.5:3b · RAG kapalı", "halusinasyon"] == 1
    assert summary.loc["qwen2.5:3b · RAG açık", "puanlayan"] == 2


def test_formdan_rejects_other_csv(rag_csv, tmp_path, capsys):
    other = tmp_path / "x.csv"
    other.write_text("a,b\n1,2\n", encoding="utf-8")
    assert analiz.main(["--rag", "--sonuclar", str(rag_csv), "formdan", str(other), "--puanlar", str(tmp_path)]) == 1
    assert "Adınız" in capsys.readouterr().out
