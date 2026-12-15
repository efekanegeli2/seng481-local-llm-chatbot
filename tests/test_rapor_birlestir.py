"""Rapor birleştirme script'i (#32). python-docx kurulu değilse atlanır; requirements.txt ile kurulur, CI'da çalışır."""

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


def test_renumber_tables_figures_and_references():
    section = rb.Section("x.md", ref_map={1: 9, 2: 19}, table_map={1: 4, 2: 5}, figure_map={1: 4, 3: 6})
    text = "Ollama [1] ve [2] Tablo 1'de, seçimler Tablo 2'de; Şekil 1'de ve Şekil 3'te. bkz. Tablo 2."
    assert rb.renumber(text, section) == (
        "Ollama [9] ve [19] Tablo 4'te, seçimler Tablo 5'te; Şekil 4'te ve Şekil 6'da. bkz. Tablo 5."
    )


def test_section_without_mappings_is_unchanged():
    text = "Tablo 2'de ve Şekil 3'te [9]."
    assert rb.renumber(text, rb.Section("x.md")) == text


def test_built_draft_has_all_sections_and_continuous_references(tmp_path):
    out = tmp_path / "taslak.docx"
    warnings = rb.build(out)
    # Bölüm dosyası ya da resmi henüz main'e gelmemiş bölümler yer tutucuyla basılır; başka uyarı olmamalı.
    allowed = ("Bölüm dosyası henüz yok", "Resim bulunamadı", "Kapakta boş alan")
    assert [w for w in warnings if not w.startswith(allowed)] == []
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
    assert len(d.inline_shapes) >= 3  # Bölüm 3'ün üç şekli; Bölüm 4 gelince artar


def test_table_and_figure_numbers_run_in_one_sequence(tmp_path):
    out = tmp_path / "taslak.docx"
    rb.build(out)
    d = docx.Document(str(out))
    for label in ("Tablo", "Şekil"):
        numbers = [int(m.group(1)) for p in d.paragraphs if p.style.name == "Caption"
                   for m in [re.match(rf"{label} (\d+):", p.text)] if m]
        assert numbers == list(range(1, len(numbers) + 1)), (label, numbers)


@pytest.mark.parametrize(
    "text, top",
    [("4. Deneyler ve Sonuçlar", True), ("4.1 Deney kurulumu", False), ("Ek A. Kurulum ve Çalıştırma", True),
     ("A.1 Gereksinimler", False)],
)
def test_heading_levels(text, top):
    assert rb.is_top_heading(text) is top


def test_appendix_a_is_read_with_code_blocks(tmp_path):
    out = tmp_path / "taslak.docx"
    rb.build(out)
    d = docx.Document(str(out))
    paragraphs = d.paragraphs
    start = next(i for i, p in enumerate(paragraphs) if p.text == "Ek A. Kurulum ve Çalıştırma")
    assert paragraphs[start].style.name == "Heading 1"
    assert paragraphs[start + 1].style.name != "Sorumlu"  # yer tutucu değil, dosyadan okundu
    following = paragraphs[start:]
    assert any(p.text == "A.3 Uygulamayı çalıştırma" and p.style.name == "Heading 2" for p in following)
    code = next(p for p in following if "streamlit run app/main.py" in p.text)
    assert code.runs[0].font.name == rb.CODE_FONT
    assert "```" not in "\n".join(p.text for p in paragraphs)


def _cover(path):
    d = docx.Document(str(path))
    return [p.text for p in d.paragraphs[:16]], [[c.text for c in r.cells] for r in d.tables[0].rows[1:]]


def test_cover_is_filled_from_script(tmp_path, monkeypatch):
    monkeypatch.setattr(rb, "COVER", {key: f"dolu {i}" for i, key in enumerate(rb.COVER)})
    monkeypatch.setattr(rb, "TEAM", {login: (name, "123") for login, (name, _) in rb.TEAM.items()})
    warnings = rb.build(tmp_path / "t.docx")
    texts, team = _cover(tmp_path / "t.docx")
    assert not [w for w in warnings if w.startswith("Kapakta")]
    assert {"dolu 0", "dolu 1", "dolu 2"} <= set(texts)
    assert len(team) == 6 and not any("[" in cell for row in team for cell in row)


def test_empty_cover_fields_are_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(rb, "COVER", {key: "" for key in rb.COVER})
    warnings = [w for w in rb.build(tmp_path / "t.docx") if w.startswith("Kapakta")]
    assert len(warnings) == 1 and "[Üniversite adı]" in warnings[0]
