"""rag/loader (doküman okuma + parçalama) birim testleri. Ollama gerekmez."""

import io
from pathlib import Path

import pytest
from pypdf import PdfWriter

from app.rag.loader import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    MIN_CHUNK_SIZE,
    Chunk,
    DocumentError,
    DocumentLoadError,
    Page,
    UnsupportedFileTypeError,
    chunk_pages,
    clean_text,
    load_document,
    read_pages,
    split_text,
)

SAMPLE_PDF = Path(__file__).resolve().parent.parent / "eval" / "docs" / "ornek_kutuphane_yonergesi.pdf"

SENTENCE = "Kütüphane hafta içi 08.30 ile 23.00 saatleri arasında açıktır. "  # 64 karakter


def long_text(n_sentences=40):
    return (SENTENCE * n_sentences).strip()


# ---- örnek PDF (kabul kriteri: metadata'lı parça listesi)
@pytest.fixture(scope="module")
def sample_chunks():
    return load_document(SAMPLE_PDF)


def test_sample_pdf_gives_chunks_with_metadata(sample_chunks):
    assert len(sample_chunks) >= 4
    for c in sample_chunks:
        assert c.source == "ornek_kutuphane_yonergesi.pdf"
        assert c.page in (1, 2, 3, 4)
        assert c.metadata == {"source": c.source, "page": c.page, "chunk_index": c.chunk_index}
    assert [c.chunk_index for c in sample_chunks] == list(range(len(sample_chunks)))
    assert {c.page for c in sample_chunks} == {1, 2, 3, 4}
    pages = [c.page for c in sample_chunks]
    assert pages == sorted(pages)  # parçalar sayfa sırasında


def test_sample_pdf_sizes_are_in_range(sample_chunks):
    by_page = {}
    for c in sample_chunks:
        by_page.setdefault(c.page, []).append(c)
    for chunks in by_page.values():
        for c in chunks[:-1]:  # sayfanın son parçası kısa olabilir
            assert MIN_CHUNK_SIZE - 10 <= len(c.text) <= CHUNK_SIZE


@pytest.mark.parametrize(
    "fact, page",
    [
        ("7 gün 24 saat", 1),
        ("en fazla 6 kitabı 21 gün", 2),
        ("gün başına 2,5 TL", 3),
        ("Selvi-Misafir", 4),
    ],
)
def test_sample_pdf_facts_are_on_right_page(sample_chunks, fact, page):
    hits = [c for c in sample_chunks if fact in " ".join(c.text.split())]
    assert hits, f"'{fact}' hiçbir parçada yok"
    assert {c.page for c in hits} == {page}


def test_sample_pdf_keeps_turkish_characters(sample_chunks):
    text = " ".join(c.text for c in sample_chunks)
    for ch in "çğıöşüÖÜİ":
        assert ch in text


def test_sample_pdf_chunk_ids_unique_and_stable(sample_chunks):
    ids = [c.id for c in sample_chunks]
    assert len(set(ids)) == len(ids)
    assert ids == [c.id for c in load_document(SAMPLE_PDF)]
    assert ids[0] == "ornek_kutuphane_yonergesi.pdf#p1#c0"


# ---- split_text
def test_split_short_text_is_single_chunk():
    assert split_text("Kısa bir metin.") == [(0, "Kısa bir metin.")]


def test_split_empty_and_whitespace():
    assert split_text("") == []
    assert split_text("   \n\n  ") == []


def test_split_respects_size_limits():
    chunks = split_text(long_text())
    assert len(chunks) > 1
    for _, piece in chunks:
        assert len(piece) <= CHUNK_SIZE
    for _, piece in chunks[:-1]:
        assert len(piece) >= MIN_CHUNK_SIZE - 1  # strip edilen son boşluk


def test_split_breaks_at_sentence_end():
    for _, piece in split_text(long_text())[:-1]:
        assert piece.endswith("açıktır.")


def test_split_prefers_paragraph_over_sentence():
    para1 = (SENTENCE * 9).strip()  # ~575 karakter
    para2 = (SENTENCE * 9).strip()
    chunks = split_text(para1 + "\n\n" + para2)
    assert chunks[0][1] == para1


def test_split_prefers_sentence_over_pdf_line_break():
    # PDF satırları cümle ortasında bölünür; kesme satır sonunda değil cümle sonunda olmalı
    lines = ["kelime " * 9 + "kelime"] * 20  # 69 karakterlik satırlar, ~1400 karakter
    lines[8] = lines[8][:30] + ". " + lines[8][31:]  # 9. satırın ortasında cümle sonu (~580)
    first = split_text("\n".join(lines))[0][1]
    assert first.endswith(".")
    assert len(first) < 600


def test_split_overlap_between_consecutive_chunks():
    text = long_text()
    chunks = split_text(text)
    for (s1, p1), (s2, _) in zip(chunks, chunks[1:]):
        end1 = s1 + len(p1)
        overlap = end1 - s2
        assert 0 < overlap <= CHUNK_OVERLAP + 20
        assert text[s2 - 1].isspace()  # örtüşme kelime başından başlar


def test_split_offsets_point_into_text():
    text = long_text()
    for start, piece in split_text(text):
        assert text[start : start + len(piece)] == piece


def test_split_covers_whole_text():
    text = long_text(25)
    covered = set()
    for start, piece in split_text(text):
        covered.update(range(start, start + len(piece)))
    assert all(i in covered for i, ch in enumerate(text) if not ch.isspace())


def test_split_without_any_break_cuts_at_chunk_size():
    chunks = split_text("a" * 2000)
    assert [len(p) for _, p in chunks][:2] == [CHUNK_SIZE, CHUNK_SIZE]
    assert "".join(p for _, p in chunks).replace("a", "") == ""


def test_split_without_overlap():
    chunks = split_text(long_text(), chunk_overlap=0)
    for (s1, p1), (s2, _) in zip(chunks, chunks[1:]):
        assert s2 >= s1 + len(p1)


def test_split_custom_sizes():
    chunks = split_text(long_text(), chunk_size=300, chunk_overlap=50, min_chunk_size=200)
    assert all(len(p) <= 300 for _, p in chunks)


@pytest.mark.parametrize("size, overlap", [(0, 0), (100, 100), (100, -1)])
def test_split_invalid_params(size, overlap):
    with pytest.raises(ValueError):
        split_text("metin", chunk_size=size, chunk_overlap=overlap)


# ---- clean_text
def test_clean_text_joins_hyphenated_words():
    assert clean_text("bilgisa-\nyar") == "bilgisayar"


def test_clean_text_normalizes_spaces_and_newlines():
    raw = "  Satır   bir \r\n\r\n\r\n\r\nSatır iki\t\x00 "
    assert clean_text(raw) == "Satır bir\n\nSatır iki"


def test_clean_text_keeps_dash_between_spaces():
    assert clean_text("A - B") == "A - B"


# ---- chunk_pages
def test_chunk_pages_never_crosses_page_boundary():
    pages = [Page(1, long_text(15)), Page(2, ""), Page(3, "Son sayfa.")]
    chunks = chunk_pages(pages, "x.pdf")
    assert {c.page for c in chunks} == {1, 3}  # boş sayfa atlandı
    assert chunks[-1].text == "Son sayfa."
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))


# ---- TXT
def test_txt_file(tmp_path):
    f = tmp_path / "notlar.txt"
    f.write_text("Birinci paragraf.\n\nİkinci paragraf.", encoding="utf-8")
    chunks = load_document(f)
    assert len(chunks) == 1
    c = chunks[0]
    assert (c.source, c.page, c.chunk_index) == ("notlar.txt", None, 0)
    assert c.metadata == {"source": "notlar.txt", "chunk_index": 0}  # ChromaDB None almaz
    assert c.id == "notlar.txt#p0#c0"


def test_txt_windows_turkish_encoding(tmp_path):
    f = tmp_path / "eski.txt"
    f.write_bytes("Ağaç, şişe, ılık, İğne".encode("cp1254"))
    assert load_document(f)[0].text == "Ağaç, şişe, ılık, İğne"


def test_txt_utf8_bom(tmp_path):
    f = tmp_path / "bom.txt"
    f.write_bytes("﻿Özet".encode("utf-8"))
    assert load_document(f)[0].text == "Özet"


def test_txt_undecodable_bytes_give_a_clear_error(tmp_path):
    # 0x81 ve 0x8D ne geçerli UTF-8 ne de cp1254'te tanımlı bir karakter.
    f = tmp_path / "bozuk_kodlama.txt"
    f.write_bytes(b"Metin \x81\x8d metin")
    with pytest.raises(DocumentLoadError, match="kodlaması çözülemedi"):
        load_document(f)


def test_markdown_and_uppercase_extension(tmp_path):
    f = tmp_path / "BENIOKU.MD"
    f.write_text("# Başlık\n\nİçerik", encoding="utf-8")
    assert load_document(f)[0].source == "BENIOKU.MD"


# ---- dosya nesnesi (Streamlit UploadedFile benzeri)
def test_file_object_with_name():
    buf = io.BytesIO(SAMPLE_PDF.read_bytes())
    buf.name = "yuklenen.pdf"
    chunks = load_document(buf)
    assert chunks[0].source == "yuklenen.pdf"
    assert len(chunks) == len(load_document(SAMPLE_PDF))


def test_file_object_without_name_needs_name_argument():
    buf = io.BytesIO("merhaba dünya".encode())
    with pytest.raises(UnsupportedFileTypeError):
        load_document(buf)
    assert load_document(buf, name="a/b/c.txt")[0].source == "c.txt"


def test_read_pages_pdf_numbers_from_one():
    pages = read_pages(SAMPLE_PDF)
    assert [p.number for p in pages] == [1, 2, 3, 4]
    assert pages[1].text.startswith("Bölüm 2.")


# ---- hatalar
def test_unsupported_extension(tmp_path):
    f = tmp_path / "tablo.docx"
    f.write_bytes(b"x")
    with pytest.raises(UnsupportedFileTypeError, match="desteklenmiyor"):
        load_document(f)


def test_missing_file(tmp_path):
    with pytest.raises(DocumentLoadError, match="okunamadı"):
        load_document(tmp_path / "yok.pdf")


def test_corrupt_pdf(tmp_path):
    f = tmp_path / "bozuk.pdf"
    f.write_bytes(b"bu bir pdf degil")
    with pytest.raises(DocumentLoadError, match="bozuk"):
        load_document(f)


def test_pdf_without_text_is_reported(tmp_path):
    # taranmış PDF'e benzer: sayfası var, metni yok
    writer = PdfWriter()
    writer.add_blank_page(width=595, height=842)
    f = tmp_path / "taranmis.pdf"
    with open(f, "wb") as out:
        writer.write(out)
    with pytest.raises(DocumentLoadError, match="Taranmış"):
        load_document(f)


def test_empty_txt_is_reported(tmp_path):
    f = tmp_path / "bos.txt"
    f.write_text("  \n ", encoding="utf-8")
    with pytest.raises(DocumentLoadError):
        load_document(f)


def test_all_errors_share_base_class():
    assert issubclass(UnsupportedFileTypeError, DocumentError)
    assert issubclass(DocumentLoadError, DocumentError)


# ---- Chunk yardımcıları
def test_preview_is_single_line_and_short():
    c = Chunk("satır bir\nsatır   iki " + "x" * 300, "a.pdf", 1, 0)
    p = c.preview(50)
    assert "\n" not in p and len(p) == 50 and p.endswith("…")
    assert Chunk("kısa", "a.pdf", 1, 0).preview() == "kısa"
