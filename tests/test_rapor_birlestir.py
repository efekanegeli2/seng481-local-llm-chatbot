"""Rapor birleştirme script'i (#32). python-docx kurulu değilse atlanır; requirements.txt ile kurulur, CI'da çalışır."""

import re
import sys
from pathlib import Path

import pytest

docx = pytest.importorskip("docx")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import rapor_birlestir as rb  # noqa: E402


def test_renumber_tables_figures_and_references():
    section = rb.Section("x.md", ref_map={1: 9, 2: 19}, table_map={1: 4, 2: 5}, figure_map={1: 4, 3: 6})
    text = "Ollama [1] and [2] in Table 1, choices in Table 2; Figure 1 and Figure 3. See Table 2 and Table 10."
    assert rb.renumber(text, section) == (
        "Ollama [9] and [19] in Table 4, choices in Table 5; Figure 4 and Figure 6. See Table 5 and Table 10."
    )


def test_section_without_mappings_is_unchanged():
    text = "Table 2 and Figure 3 [9]."
    assert rb.renumber(text, rb.Section("x.md")) == text


def test_built_draft_has_all_sections_and_continuous_references(tmp_path):
    out = tmp_path / "taslak.docx"
    warnings = rb.build(out)
    # Bölüm dosyası ya da resmi henüz main'e gelmemiş bölümler yer tutucuyla basılır; başka uyarı olmamalı.
    allowed = ("Bölüm dosyası henüz yok", "Resim bulunamadı", "Kapakta boş alan")
    assert [w for w in warnings if not w.startswith(allowed)] == []
    d = docx.Document(str(out))
    headings = [p.text for p in d.paragraphs if p.style.name == "Heading 1"]
    assert headings[:2] == ["Abstract", "1. Introduction"]
    assert [h for h in headings if h[0].isdigit()] == [
        "1. Introduction", "2. Background and Related Work", "3. System Architecture and Implementation",
        "4. Experiments and Results", "5. Discussion and Limitations", "6. Conclusion and Future Work",
    ]
    assert headings[-4:] == ["References", "Appendix A. Installation and Running",
                             "Appendix B. Evaluation Question Set", "Appendix C. Task Distribution"]
    text = "\n".join(p.text for p in d.paragraphs)
    body, _, bibliography = text.partition("\nReferences\n")
    cells = " ".join(c.text for t in d.tables for r in t.rows for c in r.cells)
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", body + cells)}
    listed = [int(n) for n in re.findall(r"^\[(\d+)\]", bibliography, re.M)]
    assert listed == list(range(1, len(listed) + 1))
    assert cited <= set(listed)
    assert "Yazım Kuralları" not in text  # şablonun kural sayfası atıldı
    assert len(d.inline_shapes) == 8  # kapak logosu + 7 şekil


def test_table_and_figure_numbers_run_in_one_sequence(tmp_path):
    out = tmp_path / "taslak.docx"
    rb.build(out)
    d = docx.Document(str(out))
    for label in ("Table", "Figure"):
        numbers = [int(m.group(1)) for p in d.paragraphs if p.style.name == "Caption"
                   for m in [re.match(rf"{label} (\d+):", p.text)] if m]
        assert numbers == list(range(1, len(numbers) + 1)), (label, numbers)


@pytest.mark.parametrize(
    "text, top",
    [("4. Experiments and Results", True), ("4.1 Experimental setup", False),
     ("Appendix A. Installation and Running", True), ("A.1 Requirements", False)],
)
def test_heading_levels(text, top):
    assert rb.is_top_heading(text) is top


def test_appendix_a_is_read_with_code_blocks(tmp_path):
    out = tmp_path / "taslak.docx"
    rb.build(out)
    d = docx.Document(str(out))
    paragraphs = d.paragraphs
    start = next(i for i, p in enumerate(paragraphs) if p.text == "Appendix A. Installation and Running")
    assert paragraphs[start].style.name == "Heading 1"
    assert paragraphs[start + 1].style.name != "Sorumlu"  # yer tutucu değil, dosyadan okundu
    following = paragraphs[start:]
    assert any(p.text == "A.3 Running the application" and p.style.name == "Heading 2" for p in following)
    code = next(p for p in following if "streamlit run app/main.py" in p.text)
    assert code.runs[0].font.name == rb.CODE_FONT
    assert "```" not in "\n".join(p.text for p in paragraphs)


def _cover(path):
    d = docx.Document(str(path))
    return [p.text for p in d.paragraphs[:16]], [[c.text for c in r.cells] for r in d.tables[0].rows[1:]]


def test_cover_is_english_with_logo(tmp_path, monkeypatch):
    monkeypatch.setattr(rb, "TEAM", {login: (name, "123") for login, (name, _) in rb.TEAM.items()})
    warnings = rb.build(tmp_path / "t.docx")
    texts, team = _cover(tmp_path / "t.docx")
    assert not [w for w in warnings if w.startswith("Kapakta")]
    assert {"Faculty of Engineering and Architecture", "Project P02 · Final Report", "Team",
            "Instructor: Dr. Yüksel Arslan", "18 December 2026"} <= set(texts)
    assert not [t for t in texts if "[" in t]  # üniversite adı satırının yerinde logo var
    d = docx.Document(str(tmp_path / "t.docx"))
    assert "graphicData" in d.paragraphs[3]._p.xml
    assert [c.text for c in d.tables[0].rows[0].cells] == rb.TEAM_HEADER
    assert len(team) == 6 and not any("[" in cell for row in team for cell in row)


def test_empty_student_numbers_are_reported(tmp_path):
    warnings = [w for w in rb.build(tmp_path / "t.docx") if w.startswith("Kapakta")]
    assert len(warnings) == 1 and "@efekanegeli2 [Numara]" in warnings[0]
    assert "[Üniversite adı]" not in warnings[0]


def test_report_has_no_turkish_template_text(tmp_path):
    rb.build(tmp_path / "t.docx")
    d = docx.Document(str(tmp_path / "t.docx"))
    text = "\n".join(p.text for p in d.paragraphs)
    for turkish in ("Özet", "Kaynakça", "İçindekiler", "Tablo ", "Şekil ", "Ek A.", "Çevrimiçi", "Erişim"):
        assert turkish not in text, turkish
    headers = " ".join(p.text for s in d.sections for p in s.header.paragraphs)
    assert "Final Report" in headers and "Raporu" not in headers
