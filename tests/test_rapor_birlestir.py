"""Rapor birleştirme script'i (#32). python-docx kurulu değilse atlanır (uygulama bağımlılığı değil)."""

import re
import sys
from pathlib import Path

import pytest

docx = pytest.importorskip("docx")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rapor_birlestir as rb  # noqa: E402


@pytest.mark.parametrize(
    "number, suffix, expected",
    [(1, "de", "de"), (2, "de", "de"), (3, "de", "te"), (4, "den", "ten"), (5, "deki", "teki"),
     (6, "de", "da"), (9, "dan", "dan"), (10, "de", "da"), (2, "e", "ye"), (6, "e", "ya"),
     (3, "e", "e"), (9, "e", "a"), (13, "te", "te"), (16, "e", "ya")],
)
def test_turkish_suffix_follows_new_number(number, suffix, expected):
    assert rb.suffix_for(number, suffix) == expected


def test_renumber_tables_and_references():
    section = rb.Section("x.md", ref_map={1: 9, 2: 19}, table_map={1: 2, 2: 3})
    text = "Ollama [1] ve [2] Tablo 1'de, seçimler Tablo 2'de; bkz. Tablo 2."
    assert rb.renumber(text, section) == "Ollama [9] ve [19] Tablo 2'de, seçimler Tablo 3'te; bkz. Tablo 3."


def test_built_draft_has_all_sections_and_continuous_references(tmp_path):
    out = tmp_path / "taslak.docx"
    assert rb.build(out) == []  # uyarı yok (eksik resim, kaynak boşluğu)
    d = docx.Document(str(out))
    headings = [p.text for p in d.paragraphs if p.style.name == "Heading 1"]
    assert headings[:2] == ["Özet", "1. Giriş"]
    assert [h for h in headings if h[0].isdigit()] == [
        "1. Giriş", "2. Arka Plan ve İlgili Çalışmalar", "3. Sistem Mimarisi ve Uygulama",
        "4. Deneyler ve Sonuçlar", "5. Tartışma ve Sınırlılıklar", "6. Sonuç ve Gelecek Çalışmalar",
    ]
    text = "\n".join(p.text for p in d.paragraphs)
    body, _, bibliography = text.partition("\nKaynakça\n")
    cells = " ".join(c.text for t in d.tables for r in t.rows for c in r.cells)
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", body + cells)}
    listed = [int(n) for n in re.findall(r"^\[(\d+)\]", bibliography, re.M)]
    assert listed == list(range(1, len(listed) + 1))
    assert cited <= set(listed)
    assert "Yazım Kuralları" not in text  # şablonun kural sayfası atıldı
    assert len(d.inline_shapes) == 3
