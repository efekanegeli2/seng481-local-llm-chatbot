"""Değerlendirme soru setinin biçim kontrolü (#20)."""

import json
from collections import Counter
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "eval" / "questions.jsonl"
# eval/run_eval.py (#22) ile aynı kategori adları.
CATEGORIES = {"genel", "turkce", "mantik", "kod", "rag"}


def load():
    return [json.loads(line) for line in PATH.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_at_least_30_questions_with_unique_ids_and_texts():
    rows = load()
    assert len(rows) >= 30
    assert len({r["id"] for r in rows}) == len(rows)
    assert len({r["soru"] for r in rows}) == len(rows)


def test_all_categories_are_covered():
    counts = Counter(r["kategori"] for r in load())
    assert set(counts) == CATEGORIES
    assert min(counts.values()) >= 5


def test_every_question_has_expected_answer_and_note():
    for r in load():
        for key in ("soru", "beklenen", "not"):
            assert r[key].strip(), f"{r['id']}: {key} boş"


def test_rag_questions_name_their_source():
    rag = [r for r in load() if r["kategori"] == "rag"]
    for r in rag:
        assert r["dokuman"]
        assert all(isinstance(p, int) and p >= 1 for p in r["sayfalar"])
    # Halüsinasyon ölçümü için cevabı dokümanda olmayan sorular da bulunmalı.
    assert any(not r["sayfalar"] for r in rag)
