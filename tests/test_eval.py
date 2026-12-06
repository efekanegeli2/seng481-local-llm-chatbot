"""eval/run_eval.py ve eval/analiz.py testleri: Ollama gerekmez, sahte istemci kullanılır."""

import csv
import json
from types import SimpleNamespace

import pandas as pd
import pytest

from app.llm_client import LLMClient, LLMTimeoutError, OllamaConnectionError
from eval import analiz, run_eval
from eval.run_eval import (
    FIELDS,
    QuestionFileError,
    ResultWriter,
    collect_hardware,
    done_keys,
    load_questions,
    ollama_memory_probe,
)

NS = 1_000_000_000


def part(content, done=False, **stats):
    return SimpleNamespace(message=SimpleNamespace(content=content), done=done, **stats)


class FakeOllama:
    """Akışlı cevap veren sahte Ollama; cevap metni model ve sorudan üretilir.

    Gerçeği gibi, model bellekte kaldıkça gördüğü istemleri önbellekte tutar ("cached").
    """

    def __init__(self, models=("qwen2.5:3b", "gemma2:2b"), fail_on=None, error=None):
        self.models, self.fail_on, self.error = models, fail_on, error
        self.calls = []
        self.cache = set()

    def generate(self, model, keep_alive=None):
        if keep_alive == 0:  # modeli bellekten boşalt: önbellek de gider
            self.cache = {c for c in self.cache if c[0] != model}

    def list(self):
        return SimpleNamespace(models=[SimpleNamespace(model=m) for m in self.models])

    def chat(self, model, messages, options=None, stream=False):
        question = messages[-1]["content"]
        prompt = (model, json.dumps(messages))
        self.calls.append(dict(model=model, question=question, messages=messages, options=options,
                               cached=prompt in self.cache))
        self.cache.add(prompt)
        if self.error or (self.fail_on and self.fail_on in question):
            raise self.error or LLMTimeoutError("zaman aşımı")
        final = dict(prompt_eval_count=12, eval_count=40, total_duration=NS, load_duration=int(0.01 * NS),
                     prompt_eval_duration=int(0.1 * NS), eval_duration=NS, done_reason="stop")
        return iter([part(f"{model} cevabı: "), part(question[:10]), part("", done=True, **final)])


def client_with(**kw):
    fake = FakeOllama(**kw)
    return LLMClient(host="http://test:11434", _client=fake), fake


def write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    return path


def q(i, kategori="genel", **kw):
    return {"id": f"{kategori}-{i:02d}", "kategori": kategori, "soru": f"Soru {i}?", **kw}


@pytest.fixture
def questions(tmp_path):
    return load_questions(write_jsonl(tmp_path / "q.jsonl", [q(1), q(2, "kod"), q(3, "turkce")]))


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# ---- soru dosyası
def test_team_question_set_loads():
    qs = load_questions(run_eval.QUESTIONS_FILE)  # #20'nin soru seti bu script'le okunabilmeli
    assert len(qs) >= 30
    assert {x.kategori for x in qs} == set(run_eval.CATEGORIES)
    rag = [x for x in qs if x.kategori == "rag"]
    assert all(x.dokuman for x in rag) and any(x.sayfalar for x in rag)
    assert all(isinstance(p, int) for x in rag for p in x.sayfalar)


def test_load_questions_skips_blank_and_comment_lines(tmp_path):
    path = tmp_path / "q.jsonl"
    path.write_text("# yorum\n\n" + json.dumps(q(1, beklenen="Ankara", **{"not": "kısa"})) + "\n\n",
                    encoding="utf-8-sig")
    [only] = load_questions(path)
    assert (only.id, only.beklenen, only.not_, only.dokuman) == ("genel-01", "Ankara", "kısa", None)


@pytest.mark.parametrize(
    "rows, message",
    [
        ([q(1), {"id": "x", "kategori": "genel"}], ":2: eksik alan: soru"),
        ([q(1), q(1)], "tekrar ediyor"),
        ([q(1, "tarih")], "bilinmeyen kategori 'tarih'"),
        ([], "hiç soru yok"),
    ],
)
def test_load_questions_reports_bad_rows(tmp_path, rows, message):
    with pytest.raises(QuestionFileError, match=message):
        load_questions(write_jsonl(tmp_path / "q.jsonl", rows))


def test_load_questions_reports_invalid_json_line(tmp_path):
    path = tmp_path / "q.jsonl"
    path.write_text(json.dumps(q(1)) + "\n{bozuk", encoding="utf-8")
    with pytest.raises(QuestionFileError, match=r"q.jsonl:2: geçersiz JSON"):
        load_questions(path)


# ---- deney
def test_run_eval_records_every_answer_and_skips_warmups(tmp_path, questions):
    client, fake = client_with()
    writer = ResultWriter(tmp_path / "r.csv")
    n = run_eval.run_eval(client, ["qwen2.5:3b", "gemma2:2b"], questions, writer, repeat=2, log=lambda _: None)
    rows = read_rows(tmp_path / "r.csv")
    assert n == len(rows) == 2 * 3 * 2
    assert list(rows[0]) == FIELDS
    # her model ve turda 2 ısıtma (yükleme + ısıtma sorusu) + 3 ölçüm
    assert len(fake.calls) == 2 * 2 * (2 + 3)
    first = rows[0]
    assert first["model"] == "qwen2.5:3b" and first["soru_id"] == "genel-01" and first["tekrar"] == "0"
    assert first["cevap"] == "qwen2.5:3b cevabı: Soru 1?"
    assert float(first["tokens_per_s"]) == pytest.approx(40.0)
    assert first["hata"] == "" and first["cold_start"] == "False"


def test_run_eval_uses_system_prompt_and_options(tmp_path, questions):
    client, fake = client_with()
    run_eval.run_eval(client, ["qwen2.5:3b"], questions[:1], ResultWriter(tmp_path / "r.csv"),
                      system="Kısa cevap ver.", options={"temperature": 0, "max_tokens": 64}, log=lambda _: None)
    measured = fake.calls[-1]
    assert measured["messages"][0] == {"role": "system", "content": "Kısa cevap ver."}
    assert measured["options"]["temperature"] == 0 and measured["options"]["num_predict"] == 64
    warm = fake.calls[1]  # ısıtma: aynı sistem promptu ve ayarlar, ama ölçülmeyen bir soru
    assert warm["messages"][0] == measured["messages"][0] and warm["options"] == measured["options"]


def test_measured_prompts_never_come_from_the_prompt_cache(tmp_path, questions):
    client, fake = client_with()
    asked = {x.soru for x in questions}
    for name in ("a.csv", "b.csv"):  # ikincisi: model hâlâ bellekteyken deneyi baştan başlatmak
        run_eval.run_eval(client, ["qwen2.5:3b"], questions, ResultWriter(tmp_path / name), repeat=3,
                          log=lambda _: None)
    measured = [c for c in fake.calls if c["question"] in asked]
    assert len(measured) == 2 * 3 * 3
    assert not [c["question"] for c in measured if c["cached"]]


def test_run_eval_skips_missing_models(tmp_path, questions):
    client, _ = client_with(models=("qwen2.5:3b",))
    logs = []
    n = run_eval.run_eval(client, ["llama3.2:3b", "qwen2.5:3b"], questions, ResultWriter(tmp_path / "r.csv"),
                          log=logs.append)
    assert n == 3
    assert any("llama3.2:3b yüklü değil" in line for line in logs)


def test_timeout_is_recorded_and_run_continues(tmp_path, questions):
    client, _ = client_with(fail_on="Soru 2")
    path = tmp_path / "r.csv"
    run_eval.run_eval(client, ["qwen2.5:3b"], questions, ResultWriter(path), log=lambda _: None)
    rows = read_rows(path)
    assert [r["hata"] != "" for r in rows] == [False, True, False]
    assert done_keys(path) == {("qwen2.5:3b", "genel-01", 0), ("qwen2.5:3b", "turkce-03", 0)}


def test_connection_error_stops_but_keeps_written_rows(tmp_path, questions):
    client, fake = client_with()
    path = tmp_path / "r.csv"
    run_eval.run_eval(client, ["qwen2.5:3b"], questions, ResultWriter(path), log=lambda _: None)
    fake.error = OllamaConnectionError("http://test:11434")
    with pytest.raises(OllamaConnectionError):
        run_eval.run_eval(client, ["gemma2:2b"], questions, ResultWriter(path), log=lambda _: None)
    assert len(read_rows(path)) == 3


def test_resume_skips_done_answers(tmp_path, questions):
    client, fake = client_with()
    path = tmp_path / "r.csv"
    run_eval.run_eval(client, ["qwen2.5:3b"], questions[:2], ResultWriter(path), log=lambda _: None)
    fake.calls.clear()
    n = run_eval.run_eval(client, ["qwen2.5:3b"], questions, ResultWriter(path), skip=done_keys(path),
                          log=lambda _: None)
    assert n == 1
    assert [c["question"] for c in fake.calls][-1] == "Soru 3?"
    assert len(read_rows(path)) == 3

    fake.calls.clear()
    assert run_eval.run_eval(client, ["qwen2.5:3b"], questions, ResultWriter(path), skip=done_keys(path),
                             log=lambda _: None) == 0
    assert fake.calls == []  # hepsi yapılmışsa model ısıtılmaz bile


def test_writer_refuses_file_with_other_columns(tmp_path):
    path = tmp_path / "r.csv"
    path.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="--yeniden"):
        ResultWriter(path)
    ResultWriter(path, fresh=True)
    assert read_rows(path) == []


def test_main_filters_categories_and_writes_hardware(tmp_path, monkeypatch, capsys):
    client, fake = client_with()
    monkeypatch.setattr(run_eval, "LLMClient", lambda: client)
    monkeypatch.setattr(run_eval, "QUESTIONS_FILE",
                        write_jsonl(tmp_path / "q.jsonl", [q(1), q(2, "mantik"), q(3, "rag", dokuman="a.pdf")]))
    monkeypatch.setattr("ollama.Client", lambda host: SimpleNamespace(ps=lambda: SimpleNamespace(models=[])))
    out = tmp_path / "res" / "results.csv"
    code = run_eval.main(["--models", "qwen2.5:3b", "--kategoriler", "mantik", "--cikti", str(out)])
    assert code == 0
    assert "Soru: 1" in capsys.readouterr().out
    assert {r["kategori"] for r in read_rows(out)} == {"mantik"}
    hardware = json.loads((out.parent / "donanim.json").read_text(encoding="utf-8"))
    assert hardware["modeller"] == ["gemma2:2b", "qwen2.5:3b"]


def test_main_reports_missing_question_file(tmp_path, capsys):
    assert run_eval.main(["--sorular", str(tmp_path / "yok.jsonl")]) == 2
    assert "Soru dosyası okunamadı" in capsys.readouterr().err


def test_memory_probe_reads_ollama_ps():
    gb = 1024 ** 3
    ps = lambda: SimpleNamespace(models=[SimpleNamespace(model="qwen2.5:3b", size=3 * gb, size_vram=2 * gb)])  # noqa: E731
    probe = ollama_memory_probe(ps)
    assert probe("qwen2.5:3b") == (3.0, 2.0)
    assert probe("gemma2:2b") == (None, None)
    assert ollama_memory_probe(lambda: 1 / 0)("qwen2.5:3b") == (None, None)


def test_collect_hardware_never_raises():
    info = collect_hardware()
    assert {"isletim_sistemi", "python", "islemci", "ram_gb", "gpu", "ollama"} <= set(info)


# ---- analiz: puanlama şablonu
@pytest.fixture
def results_csv(tmp_path, questions):
    client, _ = client_with()
    path = tmp_path / "results" / "results.csv"
    run_eval.run_eval(client, ["qwen2.5:3b", "gemma2:2b"], questions, ResultWriter(path), repeat=2,
                      log=lambda _: None)
    return path


def test_sheet_is_blind_one_row_per_answer_and_shuffled_per_rater(results_csv):
    results = analiz.load_results(results_csv)
    a = analiz.make_sheet(results, "ali", {"genel-01": "Ankara olmalı"})
    b = analiz.make_sheet(results, "ayse")
    assert list(a.columns) == analiz.SHEET_COLUMNS
    assert len(a) == 2 * 3  # model × soru, tekrarlar tek satır
    assert not a.isin(["qwen2.5:3b", "gemma2:2b"]).any().any()
    assert list(a["soru_id"].drop_duplicates()) == ["genel-01", "kod-02", "turkce-03"]
    assert a.loc[a["soru_id"] == "genel-01", "degerlendirme_notu"].eq("Ankara olmalı").all()
    assert sorted(a["kod"]) == sorted(b["kod"])
    orders = {tuple(analiz.make_sheet(results, name)["kod"]) for name in ("ali", "ayse", "can", "deniz", "ece")}
    assert len(orders) > 1  # puanlayıcıya göre sıra değişiyor
    assert tuple(analiz.make_sheet(results, "ali")["kod"]) == tuple(a["kod"])  # aynı kişiye hep aynı sıra


def test_sablon_command_writes_excel_friendly_file_and_protects_scores(results_csv, tmp_path, monkeypatch):
    monkeypatch.setattr(analiz, "SCORES_DIR", tmp_path / "puanlama")
    assert analiz.main(["--sonuclar", str(results_csv), "sablon", "--puanlayan", "ali"]) == 0
    path = tmp_path / "puanlama" / "ali.csv"
    raw = path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf") and raw.splitlines()[0].count(b";") == len(analiz.SHEET_COLUMNS) - 1
    assert analiz.main(["--sonuclar", str(results_csv), "sablon", "--puanlayan", "ali"]) == 1


# ---- analiz: puanlar ve rapor
def fill(sheet, scorer):
    sheet = sheet.copy()
    for i, row in sheet.iterrows():
        sheet.loc[i, list(analiz.CRITERIA)] = [str(v) for v in scorer(row)]
    return sheet


def model_of(results, kod):
    return results.loc[results["kod"] == kod, "model"].iloc[0]


def test_scores_quality_and_agreement(results_csv, tmp_path):
    results = analiz.load_results(results_csv)
    scores_dir = tmp_path / "puanlama"
    scores_dir.mkdir()
    good = lambda r: (5, 4, 5) if model_of(results, r["kod"]) == "qwen2.5:3b" else (2, 3, 1)  # noqa: E731
    fill(analiz.make_sheet(results, "ali"), good).to_csv(scores_dir / "ali.csv", sep=";", index=False,
                                                         encoding="utf-8-sig")
    ayse = fill(analiz.make_sheet(results, "ayse"), lambda r: tuple(min(5, v + 1) for v in good(r)))
    ayse.loc[ayse.index[0], "dogruluk"] = "7"  # geçersiz satır atlanmalı
    ayse.loc[ayse.index[1], list(analiz.CRITERIA)] = ""  # boş satır: uyarı yok
    ayse.to_csv(scores_dir / "ayse.csv", sep=",", index=False, encoding="utf-8-sig")

    scores, warnings = analiz.load_scores(scores_dir)
    assert len(scores) == 6 + 4
    assert len(warnings) == 1 and "ayse.csv: 1 satırda" in warnings[0]

    by_model, by_category = analiz.quality_summary(results, scores)
    assert by_model.loc["qwen2.5:3b", "dogruluk"] > by_model.loc["gemma2:2b", "dogruluk"]
    assert by_model.loc["qwen2.5:3b", "puanlanan_cevap"] == 3 and by_model.loc["qwen2.5:3b", "puanlayan"] == 2
    assert set(by_category.columns) == {"genel", "kod", "turkce"}

    agreement = analiz.rater_agreement(scores)
    assert agreement["ortak_cevap"] == 4 and agreement["bir_puan_icinde"] == 1.0
    assert 0 < agreement["ort_mutlak_fark"] <= 1


def test_disagreements_list_two_point_gaps_without_model_names(results_csv):
    results = analiz.load_results(results_csv)
    kod = results["kod"].iloc[0]
    scores = pd.DataFrame([
        {"kod": kod, "puanlayan": "ali", "dogruluk": 5, "akicilik": 4, "turkce": 4},
        {"kod": kod, "puanlayan": "ayse", "dogruluk": 3, "akicilik": 3, "turkce": 4},
    ])
    conflicts = analiz.disagreements(scores, results)
    assert conflicts.to_dict("records") == [
        {"kod": kod, "soru_id": "genel-01", "olcut": "dogruluk", "ali": 5, "ayse": 3, "fark": 2}]
    assert analiz.disagreements(scores.assign(dogruluk=4), results).empty


def test_speed_summary_excludes_errors_and_cold_starts(results_csv):
    results = analiz.load_results(results_csv)
    results.loc[0, "cold_start"] = True
    results.loc[1, "hata"] = "zaman aşımı"
    speed = analiz.speed_summary(results)
    assert speed.loc["qwen2.5:3b", "olcum"] == 4 and speed.loc["qwen2.5:3b", "hata"] == 1
    assert speed.loc["gemma2:2b", "olcum"] == 6
    assert speed.loc["gemma2:2b", "tok_s_med"] == pytest.approx(40.0)


def test_rapor_without_scores_draws_only_speed(results_csv, tmp_path, capsys):
    figs = tmp_path / "figures"
    code = analiz.main(["--sonuclar", str(results_csv), "rapor", "--puanlar", str(tmp_path / "bos"),
                        "--sekiller", str(figs)])
    assert code == 0
    assert [p.name for p in figs.iterdir()] == ["hiz.png"]
    assert "Henüz puan yok" in capsys.readouterr().out
    assert (results_csv.parent / "ozet.csv").exists()


def test_rapor_with_scores_writes_tables_and_figures(results_csv, tmp_path, capsys):
    results = analiz.load_results(results_csv)
    scores_dir = tmp_path / "puanlama"
    scores_dir.mkdir()
    for name in ("ali", "ayse"):
        fill(analiz.make_sheet(results, name), lambda r: (4, 4, 3)).to_csv(
            scores_dir / f"{name}.csv", sep=";", index=False, encoding="utf-8-sig")
    figs = tmp_path / "figures"
    assert analiz.main(["--sonuclar", str(results_csv), "rapor", "--puanlar", str(scores_dir),
                        "--sekiller", str(figs)]) == 0
    assert sorted(p.name for p in figs.iterdir()) == ["hiz.png", "hiz_kalite.png", "kalite_kategori.png"]
    assert all(p.stat().st_size > 10_000 for p in figs.iterdir())
    summary = pd.read_csv(results_csv.parent / "ozet.csv", index_col=0)
    assert summary.loc["qwen2.5:3b", "puan"] == pytest.approx(11 / 3, abs=0.01)
    assert (results_csv.parent / "kategori.csv").exists()
    assert (results_csv.parent / "uzlasma.csv").exists()  # aynı puanlar: uzlaşılacak satır yok
    out = capsys.readouterr().out
    assert "Puanlayıcı uyumu: 6 ortak cevap" in out and "uzlaşın" not in out


def test_model_colors_follow_name_not_order():
    a = analiz.model_colors(["qwen2.5:3b", "gemma2:2b", "llama3.2:3b"])
    b = analiz.model_colors(["llama3.2:3b", "qwen2.5:3b", "gemma2:2b"])
    assert a == b and len(set(a.values())) == 3
