"""Rapor bölümlerini (docs/rapor/*.md) şablona yerleştirip tek bir Word taslağı üretir. Sorumlu: #32

Kullanım (proje kökünden):
    pip install -r requirements.txt    # python-docx yalnızca bu script için; uygulama kullanmaz
    python scripts/rapor_birlestir.py  # -> docs/rapor/SENG481_P02_Rapor_Taslak.docx

Bölüm dosyaları değiştikçe script yeniden çalıştırılır; bölüm sahiplerinin dosyalarına dokunmaz.
Birleştirirken yapılanlar:
  * Kapak ve stiller şablondan (SENG481_P02_Rapor_Sablonu.docx) alınır, Yazım Kuralları sayfası atılır.
    Rapor İngilizcedir (#32): kapak yazıları COVER ile İngilizceye çevrilir, logo kapağa eklenir.
  * Başlık seviyeleri birleştirilir ("1. Giriş" -> Başlık 1, "1.1 ..." -> Başlık 2).
  * Her bölümün kendi kaynak, tablo ve şekil numaraları tek sıraya çevrilir (SECTIONS içindeki eşlemeler).
  * Bölüm sonlarındaki kaynakça listeleri atılır; ortak Kaynakça sona tek liste olarak yazılır.
  * Henüz yazılmamış ya da dosyası repoya gelmemiş bölümler, yönerge metniyle yer tutucu olarak kalır.

Desteklenen Markdown: başlık, paragraf, **kalın**, *italik*, `kod`, madde ve numaralı liste,
tablo, resim (![..](yol)), "**Figure N:** ..." / "**Table N:** ..." yazıları, "> " notları.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor  # noqa: F401
    from docx.text.paragraph import Paragraph
except ImportError:  # pragma: no cover
    sys.exit("python-docx gerekli: pip install python-docx")

ROOT = Path(__file__).resolve().parents[1]
RAPOR = ROOT / "docs" / "rapor"
TEMPLATE = RAPOR / "SENG481_P02_Rapor_Sablonu.docx"
OUTPUT = RAPOR / "SENG481_P02_Rapor_Taslak.docx"
LOGO = ROOT / "docs" / "figures" / "abu-logo-en.png"  # ankarabilim.edu.tr kurumsal kimlik, İngilizce renkli logo
CODE_FONT = "Consolas"
LANGUAGE = "en-US"  # Word'ün yazım denetimi dili


@dataclass
class Section:
    path: str | None  # None ya da dosya yoksa yer tutucu basılır
    ref_map: dict[int, int] = field(default_factory=dict)  # bölümdeki [n] -> ortak numara
    table_map: dict[int, int] = field(default_factory=dict)  # bölümdeki Table n -> ortak numara
    figure_map: dict[int, int] = field(default_factory=dict)  # bölümdeki Figure n -> ortak numara
    placeholder: list[tuple[str, str]] = field(default_factory=list)  # (başlık, yönerge)
    owner: str = ""


# Bölüm sırası. Yeni bir bölüm dosyası gelince burada path verilir ve eşlemeler doldurulur.
# Ortak sıra: Tablo 1 (Bölüm 2), Tablo 2–3 ve Şekil 1–3 (Bölüm 3), Tablo 4–8 ve Şekil 4–7 (Bölüm 4).
SECTIONS = [
    Section("bolum-1-2-giris-arkaplan.md"),  # [1]–[18] ve Tablo 1 zaten ortak sırada
    Section(
        "03-sistem-mimarisi.md",
        # Tablo ve şekil numaraları dosyada zaten ortak sırada (#69). Kaynaklar bölüme özel:
        # [1] Ollama=[9], [4] Chroma=[18] (Bölüm 1–2'de var), diğerleri yeni.
        ref_map={1: 9, 2: 19, 3: 20, 4: 18, 5: 21, 6: 22, 7: 23},
    ),
    Section(
        "04-05-deneyler-tartisma.md",  # #29
        ref_map={1: 9},  # bölümün tek kaynağı Ollama
        table_map={1: 4, 2: 5, 3: 6, 4: 7, 5: 8},
        figure_map={1: 4, 2: 5, 3: 6, 4: 7},
        owner="Owner: @VarnaToent0 · Issue #29",
        placeholder=[
            ("4. Experiments and Results", ""),
            ("5. Discussion and Limitations", ""),
        ],
    ),
    Section("06-sonuc.md"),  # #32; kaynak numaraları doğrudan ortak sırada
]

# Bölüm 1–2'nin listesinden sonra eklenen, Bölüm 3'te ilk kez geçen kaynaklar (yeni numaralarıyla).
EXTRA_REFERENCES = {
    19: 'Nomic AI, "nomic-embed-text-v1.5," Hugging Face. [Online]. Available: '
        "https://huggingface.co/nomic-ai/nomic-embed-text-v1.5 [Accessed: Dec. 6, 2026].",
    20: 'Streamlit, "Streamlit documentation." [Online]. Available: https://docs.streamlit.io '
        "[Accessed: Dec. 6, 2026].",
    21: 'SQLite, "About SQLite." [Online]. Available: https://www.sqlite.org/about.html '
        "[Accessed: Dec. 6, 2026].",
    22: 'pypdf, "pypdf documentation." [Online]. Available: https://pypdf.readthedocs.io '
        "[Accessed: Dec. 6, 2026].",
    23: 'pytest, "pytest documentation." [Online]. Available: https://docs.pytest.org '
        "[Accessed: Dec. 6, 2026].",
}

# Kapak: şablondaki satır -> İngilizce rapordaki hâli. "[Üniversite adı]" satırının yerine logo gelir
# (logoda üniversitenin adı yazıyor). Boş bırakılan alan şablondaki [ … ] hâliyle kalır ve script uyarır.
COVER = {
    "[Üniversite adı]": "",  # LOGO ile doldurulur
    "[Fakülte] · [Bölüm]": "Faculty of Engineering and Architecture",
    "SENG 481 – Introduction to Generative AI": "SENG 481 – Introduction to Generative AI",
    "Açık Kaynak LLM ile Yerel Türkçe Chatbot": "A Local Turkish Chatbot with an Open-Source LLM",
    "Proje P02 · Final Raporu": "Project P02 · Final Report",
    "Ekip": "Team",
    "Öğretim üyesi: [Ad Soyad]": "Instructor: Dr. Yüksel Arslan",
    "18 Aralık 2026": "18 December 2026",
}
TEAM_HEADER = ["Name", "Student ID", "GitHub"]
TEAM = {  # GitHub adı -> (ad soyad, öğrenci no)
    "@efekanegeli2": ("Efekan Egeli", ""),
    "@cakarburkayy": ("Burkay Çakar", ""),
    "@eymenaslan-gh": ("Eymen Aslan", ""),
    "@nisattm": ("Nisa Atım", ""),
    "@cerenyuksels": ("Ceren Yüksel", ""),
    "@VarnaToent0": ("Efekan Coşkun", ""),
}

ABSTRACT = (
    "Although cloud-based large language models (LLMs) are easy to use, they raise concerns about the privacy "
    "of the data sent, per-use cost and dependence on the internet. In this project, a chat application with "
    "Turkish support was developed that runs entirely on the user's computer with an open-weight language model. "
    "The models were run locally with Ollama and the interface was written with Streamlit. The application offers "
    "streaming, multi-turn chat, model and persona selection, a persistent chat history and export. It also "
    "includes a retrieval-augmented generation (RAG) pipeline that grounds the answer in PDF and TXT documents "
    "uploaded by the user and shows the source page. On a laptop with a graphics card, the three models compared "
    "with 27 questions (qwen2.5:3b, gemma2:2b, llama3.2:3b) generated more than 100 tokens per second, with very "
    "similar speeds. In blind scoring by a single rater, gemma2:2b received the highest mean score (3.60/5), and "
    "Turkish grammar was the weakest area for all three models. qwen2.5:3b was kept as the default model because "
    "it was ahead on Turkish and document-based questions. On nine document-specific questions, RAG raised the "
    "correct-answer rate from 0–11% to 67–89% and lowered the hallucination rate from 44–100% to 0–11%. In a "
    "four-person user test, all participants completed the chat tasks, and response quality received the lowest "
    "score. The results show that a local chat application runs at a usable speed on ordinary hardware and that "
    "its accuracy increases clearly with document support."
)
KEYWORDS = "large language model, local LLM, Ollama, retrieval-augmented generation (RAG), chatbot, Turkish"

# (başlık, sorumlu, yönerge, dosya): dosyası olan ek bölüm gibi okunur, olmayan yer tutucu kalır.
APPENDICES = [
    ("Appendix A. Installation and Running", "Owner: @eymenaslan-gh", "Short summary of README and docs/KURULUM.md.",
     "ek-a-kurulum.md"),
    ("Appendix B. Evaluation Question Set", "Owner: @VarnaToent0", "Question set and rubric from eval/.",
     "ek-b-soru-seti.md"),
    ("Appendix C. Task Distribution", "Owner: @efekanegeli2", "Who did which tasks (from the project board).",
     "ek-c-gorev-dagilimi.md"),
]

SECTION_HEADING = re.compile(r"^(\d+)\.\s+\S")  # "3. System ..."
SUB_HEADING = re.compile(r"^\d+\.\d+\s+\S")  # "3.2 Technology ..."
APPENDIX_HEADING = re.compile(r"^Appendix [A-Z]\.\s+\S")  # "Appendix A. Installation ..."
REF_HEADING = re.compile(r"^#+\s*(References|Kaynakça|Bu bölümün kaynakları)", re.I)
CAPTION = re.compile(r"^\*\*(Figure|Table)\s+(\d+):\*\*\s*(.+)$")
IMAGE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")
INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|(?<![\w*])\*[^*\s][^*]*?\*(?![\w*]))")


# --------------------------------------------------------------------------- Markdown okuma
def is_top_heading(text: str) -> bool:
    """'4. Experiments …' ve 'Appendix A. …' Başlık 1 olur; '4.1 …' ve 'A.1 …' Başlık 2."""
    return bool(APPENDIX_HEADING.match(text) or (SECTION_HEADING.match(text) and not SUB_HEADING.match(text)))


def section_lines(path: Path) -> list[str]:
    """Bölüm dosyasının rapora girecek satırları: baştaki not/başlık ve sondaki kaynakça atılır."""
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("#") and is_top_heading(l.lstrip("# ")))
    end = next((i for i, l in enumerate(lines) if REF_HEADING.match(l)), len(lines))
    return lines[start:end]


def renumber(text: str, section: Section) -> str:
    if section.ref_map:
        text = re.sub(r"\[(\d+)\]", lambda m: f"[{section.ref_map.get(int(m.group(1)), int(m.group(1)))}]", text)
    for label, mapping in (("Table", section.table_map), ("Figure", section.figure_map)):
        if mapping:
            text = re.sub(rf"\b{label} (\d+)\b",
                          lambda m, label=label, mapping=mapping: f"{label} {mapping.get(int(m.group(1)), int(m.group(1)))}",
                          text)
    return text


def read_references(path: Path) -> dict[int, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    start = next((i for i, l in enumerate(lines) if REF_HEADING.match(l)), len(lines))
    refs = {}
    for line in lines[start:]:
        if m := re.match(r"^\[(\d+)\]\s+(.+)$", line.strip()):
            refs[int(m.group(1))] = m.group(2)
    return refs


# --------------------------------------------------------------------------- Word yazma
def add_field(paragraph, instruction, shown=""):
    run = paragraph.add_run()
    for kind in ("begin", "separate"):
        if kind == "separate":
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = f" {instruction} "
            run._r.append(instr)
        char = OxmlElement("w:fldChar")
        char.set(qn("w:fldCharType"), kind)
        if kind == "begin":
            char.set(qn("w:dirty"), "true")
        run._r.append(char)
    paragraph.add_run(shown)
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    paragraph.add_run()._r.append(end)


def add_inline(paragraph, text):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            paragraph.add_run(part[2:-2]).bold = True
        elif part.startswith("`") and part.endswith("`"):
            run = paragraph.add_run(part[1:-1])
            run.font.name = CODE_FONT
            run.font.size = Pt(10.5)
            run._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), CODE_FONT)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            paragraph.add_run(part[1:-1]).italic = True
        else:
            paragraph.add_run(part)


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def breaks_to_headings(doc):
    """Kapaktan sonraki 'yalnızca sayfa sonu' paragraflarını siler, yerine sonraki paragrafa
    'öncesinde sayfa sonu' verir. Böylece dolu bir sayfanın sonuna düşen sayfa sonu boş sayfa üretmez."""
    breaks = [p for p in doc.paragraphs if not p.text and 'w:type="page"' in p._p.xml]
    for p in breaks[1:]:  # ilki şablondaki kapak sayfa sonu
        following = p._p.getnext()
        if following is None or following.tag != qn("w:p"):
            continue
        Paragraph(following, p._parent).paragraph_format.page_break_before = True
        p._p.getparent().remove(p._p)


def shade(cell, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    cell._tc.get_or_add_tcPr().append(shd)


TABLE_WIDTH_CM = 16.0  # A4, 2,5 cm kenar boşlukları


def column_widths(rows: list[list[str]], font_size: int) -> list[float]:
    """Sütun genişlikleri (cm): önce en uzun sözcük sığar, kalan alan metin uzunluğuna göre paylaşılır."""
    columns = [[re.sub(r"\*\*", "", text) for text in column] for column in zip(*rows)]

    def longest_word(text: str) -> float:
        # Satır yalnızca boşlukta bölünür; eş aralıklı yazı (`kod`) daha geniştir.
        return max((len(w.strip("`")) * (1.2 if "`" in w else 1) for w in text.split()), default=1)

    least = [max(map(longest_word, column)) * font_size * 0.0205 + 0.45 for column in columns]
    if sum(least) >= TABLE_WIDTH_CM:
        return [w * TABLE_WIDTH_CM / sum(least) for w in least]
    weights = [max(map(len, column)) ** 0.7 for column in columns]
    spare = TABLE_WIDTH_CM - sum(least)
    return [w + spare * weight / sum(weights) for w, weight in zip(least, weights)]


def add_table(doc, rows):
    cells = [[c.strip() for c in row.strip().strip("|").split("|")] for row in rows]
    header, body = cells[0], [r for r in cells[2:]]
    table = doc.add_table(rows=1, cols=len(header))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    header_row = table.rows[0]._tr.get_or_add_trPr()  # tablo sayfaya bölünürse başlık satırı tekrarlanır
    header_row.append(OxmlElement("w:tblHeader"))
    small = 9 if len(header) > 5 else 10
    for cell, text in zip(table.rows[0].cells, header):
        shade(cell, "D9E2F3")
        p = cell.paragraphs[0]
        add_inline(p, f"**{text}**" if "**" not in text else text)
    for row in body:
        new = table.add_row().cells
        for cell, text in zip(new, row):
            add_inline(cell.paragraphs[0], text)
    widths = column_widths([header, *body], small)
    table.autofit = False
    for column, width in zip(table.columns, widths):
        column.width = Cm(width)
    for row in table.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))  # satır iki sayfaya bölünmez
        for cell, width in zip(row.cells, widths):
            cell.width = Cm(width)
            p = cell.paragraphs[0]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(2)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for run in p.runs:
                run.font.size = Pt(small)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def add_code(doc, code_lines):
    """Kod bloğu: gri zeminli, tek aralıklı Consolas; satırlar satır sonuyla ayrılır."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    fmt = p.paragraph_format
    fmt.line_spacing = 1.0
    fmt.left_indent = Cm(0.5)
    fmt.space_after = Pt(8)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), "F2F2F2")
    p._p.get_or_add_pPr().append(shd)
    for n, line in enumerate(code_lines):
        run = p.add_run(line)
        run.font.name = CODE_FONT
        run.font.size = Pt(9)
        run._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), CODE_FONT)
        if n < len(code_lines) - 1:
            run.add_break()


def add_caption(doc, label, number, text):
    p = doc.add_paragraph(style="Caption")
    p.add_run(f"{label} ")
    add_field(p, f"SEQ {label} \\* ARABIC", str(number))
    p.add_run(": ")
    add_inline(p, text)


def add_markdown(doc, lines, base: Path, warnings: list[str]):
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        stripped = line.strip()
        if not stripped or stripped == "---":
            i += 1
            continue
        if stripped.startswith("#"):
            text = stripped.lstrip("#").strip()
            level = 1 if is_top_heading(text) else 2
            doc.add_paragraph(text, style=f"Heading {level}")
            i += 1
            continue
        if stripped.startswith("```"):
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i].rstrip())
                i += 1
            i += 1  # kapanış satırı
            add_code(doc, code)
            continue
        if stripped.startswith("|"):
            block = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                block.append(lines[i])
                i += 1
            add_table(doc, block)
            continue
        if m := IMAGE.match(stripped):
            image = (base / m.group(2)).resolve()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            if image.is_file():
                p.add_run().add_picture(str(image), width=Cm(15))
            else:
                p.add_run(f"[Resim bulunamadı: {m.group(2)}]").italic = True
                warnings.append(f"Resim bulunamadı: {m.group(2)}")
            i += 1
            continue
        if m := CAPTION.match(stripped):
            add_caption(doc, m.group(1), m.group(2), m.group(3))
            i += 1
            continue
        if stripped.startswith(">"):
            text = stripped.lstrip("> ").strip()
            note = doc.add_paragraph(style="Yonerge")
            add_inline(note, text)
            i += 1
            continue
        if re.match(r"^[-*]\s+", stripped):
            p = doc.add_paragraph(style="List Bullet")
            add_inline(p, re.sub(r"^[-*]\s+", "", stripped))
            i += 1
            continue
        if m := re.match(r"^(\d+)\.\s+(.+)$", stripped):
            # Numaralı listeler elle numaralanır: Word'ün List Number stili listeler arasında sayıyı sürdürür.
            p = doc.add_paragraph(style="Normal")
            p.paragraph_format.left_indent = Cm(1.0)
            p.paragraph_format.first_line_indent = Cm(-0.6)
            p.paragraph_format.space_after = Pt(3)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            add_inline(p, f"{m.group(1)}. {m.group(2)}")
            i += 1
            continue
        # Paragraf: boş satıra kadar devam eden satırlar birleşir.
        text = [stripped]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||!\[|>|```|[-*]\s|\d+\.\s)", lines[i].strip()):
            text.append(lines[i].strip())
            i += 1
        joined = " ".join(text)
        if joined.startswith("*") and joined.endswith("*") and not joined.startswith("**"):
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(joined[1:-1])
            run.italic = True
            run.font.size = Pt(10)
        else:
            add_inline(doc.add_paragraph(), joined)


def strip_after_cover(doc):
    """Şablondaki kapağı (ilk sayfa sonu dahil) bırakıp gerisini siler."""
    body = doc.element.body
    paragraphs = doc.paragraphs
    cover_end = next(p for p in paragraphs if 'w:type="page"' in p._p.xml)._p
    remove = False
    for child in list(body):
        if remove and child.tag != qn("w:sectPr"):
            body.remove(child)
        if child is cover_end:
            remove = True


def fill_cover(doc, warnings: list[str]):
    """Kapağı İngilizceye çevirir, logoyu koyar, [ … ] alanlarını COVER ve TEAM ile doldurur;
    boş kalanları tek uyarıda toplar."""
    missing = []
    for p in doc.paragraphs:
        if p.text == "[Üniversite adı]" and LOGO.is_file():
            p.runs[0].text = ""
            p.runs[0].add_picture(str(LOGO), width=Cm(11))
            p.paragraph_format.space_after = Pt(18)
        elif p.text in COVER:
            if COVER[p.text]:
                p.runs[0].text = COVER[p.text]
            else:
                missing.append(p.text)
    for cell, text in zip(doc.tables[0].rows[0].cells, TEAM_HEADER):
        cell.paragraphs[0].runs[0].text = text
    for row in doc.tables[0].rows[1:]:
        name, number, login = row.cells
        for cell, value in zip((name, number), TEAM.get(login.text, ("", ""))):
            if value:
                cell.paragraphs[0].runs[0].text = value
            else:
                missing.append(f"{login.text} {cell.text}")
    if missing:
        warnings.append("Kapakta boş alan: " + ", ".join(missing))


HEADER_TEXT = {"Final Raporu": "Final Report"}


def translate_headers(doc):
    """Şablonun sayfa üst/alt bilgisindeki Türkçe metni İngilizceye çevirir."""
    for section in doc.sections:
        for part in (section.header, section.footer, section.first_page_header, section.first_page_footer):
            for t in part._element.iter(qn("w:t")):
                for tr, en in HEADER_TEXT.items():
                    if t.text and tr in t.text:
                        t.text = t.text.replace(tr, en)


def set_language(doc, tag: str = LANGUAGE):
    """Belgenin ve stillerin yazım denetimi dilini ayarlar (şablon Türkçe)."""
    for element in [doc.styles.element.find(qn("w:docDefaults")), *(s.element for s in doc.styles)]:
        if element is None:
            continue
        for lang in element.iter(qn("w:lang")):
            lang.set(qn("w:val"), tag)
    defaults = doc.styles.element.find(qn("w:docDefaults"))
    rpr = defaults.find(qn("w:rPrDefault")) if defaults is not None else None
    if rpr is not None and rpr.find(qn("w:rPr")) is not None and rpr.find(qn("w:rPr")).find(qn("w:lang")) is None:
        lang = OxmlElement("w:lang")
        lang.set(qn("w:val"), tag)
        rpr.find(qn("w:rPr")).append(lang)
    for lang in doc.element.body.iter(qn("w:lang")):
        lang.set(qn("w:val"), tag)


# --------------------------------------------------------------------------- birleştirme
def build(output: Path = OUTPUT) -> list[str]:
    warnings: list[str] = []
    doc = Document(str(TEMPLATE))
    strip_after_cover(doc)
    fill_cover(doc, warnings)

    doc.add_paragraph("Abstract", style="Heading 1")
    doc.add_paragraph(ABSTRACT)
    p = doc.add_paragraph()
    p.add_run("Keywords: ").bold = True
    p.add_run(KEYWORDS)
    page_break(doc)

    for title, instruction, shown in (
        ("Contents", 'TOC \\o "1-2" \\h \\z \\u', "Right-click and choose \"Update Field\" in Word."),
        ("List of Figures", 'TOC \\h \\z \\c "Figure"', "Update the field."),
        ("List of Tables", 'TOC \\h \\z \\c "Table"', "Update the field."),
    ):
        doc.add_paragraph(title, style="On Sayfa Basligi")
        add_field(doc.add_paragraph(), instruction, shown)
    page_break(doc)

    references: dict[int, str] = {}
    for section in SECTIONS:
        path = RAPOR / section.path if section.path else None
        if path is None or not path.is_file():
            if path is not None:
                warnings.append(f"Bölüm dosyası henüz yok, yer tutucu basıldı: {section.path}")
            for heading, guide in section.placeholder:
                level = 2 if SUB_HEADING.match(heading) else 1
                doc.add_paragraph(heading, style=f"Heading {level}")
                if level == 1 and section.owner:
                    doc.add_paragraph(section.owner, style="Sorumlu")
                if guide:
                    doc.add_paragraph(f"[{guide}]", style="Yonerge")
            page_break(doc)
            continue
        if not section.ref_map:
            references.update(read_references(path))
        lines = [renumber(l, section) for l in section_lines(path)]
        add_markdown(doc, lines, path.parent, warnings)
        page_break(doc)

    references.update(EXTRA_REFERENCES)
    doc.add_paragraph("References", style="Heading 1")
    expected = list(range(1, max(references) + 1))
    if sorted(references) != expected:
        warnings.append(f"Kaynak numaralarında boşluk var: {sorted(set(expected) - set(references))}")
    for number in sorted(references):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.paragraph_format.line_spacing = 1.15
        add_inline(p, f"[{number}]\t{references[number]}")
    page_break(doc)

    for title, owner, guide, filename in APPENDICES:
        path = RAPOR / filename if filename else None
        if path is not None and path.is_file():
            add_markdown(doc, section_lines(path), path.parent, warnings)
            continue
        doc.add_paragraph(title, style="Heading 1")
        doc.add_paragraph(owner, style="Sorumlu")
        doc.add_paragraph(f"[{guide}]", style="Yonerge")

    breaks_to_headings(doc)
    translate_headers(doc)
    set_language(doc)
    doc.core_properties.title = "SENG 481 P02 Final Report"
    doc.core_properties.language = LANGUAGE
    doc.save(str(output))
    return warnings


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUTPUT
    for warning in build(out):
        print("UYARI:", warning)
    print(f"Yazıldı: {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
