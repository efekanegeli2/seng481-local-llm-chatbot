"""PDF/TXT okuma ve parçalama (chunking). Sorumlu: #12

Dokümanı sayfa sayfa okur, her sayfayı örtüşmeli parçalara böler. Her parça
dosya adı, sayfa no ve parça no bilgisini taşır; #13 bunları ChromaDB'ye,
#16 kaynak gösterimine aktarır.

Örnek:
    chunks = load_document("eval/docs/ornek_kutuphane_yonergesi.pdf")
    for c in chunks:
        print(c.source, c.page, c.chunk_index, c.text[:60])

    # #13 (ChromaDB):
    collection.add(ids=[c.id for c in chunks],
                   documents=[c.text for c in chunks],
                   metadatas=[c.metadata for c in chunks])

    # Streamlit (#17): st.file_uploader'ın döndürdüğü dosya doğrudan verilebilir
    chunks = load_document(uploaded_file)        # adı uploaded_file.name'den alınır

Kurallar:
    * Parçalar sayfa sınırını aşmaz: her parçanın tek bir sayfa numarası olur.
    * Parça boyu ~500–800 karakter; kesme önce paragraf, sonra cümle, sonra
      satır, en son kelime sınırında yapılır. Ardışık parçalar ~100 karakter örtüşür.
    * Boş sayfalar atlanır; hiç metin çıkmazsa DocumentLoadError (taranmış PDF).
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Iterable

from pypdf import PdfReader
from pypdf.errors import PdfReadError

CHUNK_SIZE = 800  # parça üst sınırı (karakter)
MIN_CHUNK_SIZE = 500  # kesme noktası bundan önce aranmaz (son parça hariç)
CHUNK_OVERLAP = 100  # ardışık parçaların örtüşmesi (karakter)

PDF_EXTENSIONS = (".pdf",)
TEXT_EXTENSIONS = (".txt", ".md")
SUPPORTED_EXTENSIONS = PDF_EXTENSIONS + TEXT_EXTENSIONS

# Windows'ta kaydedilmiş Türkçe TXT dosyaları çoğunlukla cp1254 olur.
TEXT_ENCODINGS = ("utf-8-sig", "cp1254")

# Kesme noktası tercih sırası: paragraf > cümle > satır > kelime.
# PDF'te satır sonu sayfa genişliğinden gelir, anlam sınırı değildir; cümle sonu önce gelir.
_BREAKS = (
    re.compile(r"\n\s*\n"),
    re.compile(r"[.!?…:;][\"')\]»”’]*\s"),
    re.compile(r"\n"),
    re.compile(r"\s"),
)


# --------------------------------------------------------------------------- hatalar
class DocumentError(Exception):
    """Bu modülden çıkan hataların atası. Arayüz sadece bunu yakalayabilir."""


class UnsupportedFileTypeError(DocumentError):
    def __init__(self, name: str):
        super().__init__(
            f"'{name}' desteklenmiyor. Desteklenen türler: {', '.join(SUPPORTED_EXTENSIONS)}"
        )
        self.name = name


class DocumentLoadError(DocumentError):
    """Dosya okunamadı ya da içinden metin çıkmadı."""


# --------------------------------------------------------------------------- veri tipleri
@dataclass(frozen=True)
class Page:
    number: int | None  # 1'den başlar; TXT dosyalarında None
    text: str


@dataclass(frozen=True)
class Chunk:
    text: str
    source: str  # dosya adı (klasörsüz), ör. "rapor.pdf"
    page: int | None  # 1'den başlar; TXT dosyalarında None
    chunk_index: int  # doküman içinde 0'dan başlayan sıra
    start_char: int = 0  # parçanın sayfa metnindeki başlangıcı

    @property
    def id(self) -> str:
        """ChromaDB için kararlı kimlik: aynı dosya tekrar yüklenirse aynı id çıkar."""
        return f"{self.source}#p{self.page or 0}#c{self.chunk_index}"

    @property
    def metadata(self) -> dict[str, str | int]:
        """ChromaDB metadata'sı. ChromaDB None kabul etmediği için TXT'de page yazılmaz."""
        meta: dict[str, str | int] = {"source": self.source, "chunk_index": self.chunk_index}
        if self.page is not None:
            meta["page"] = self.page
        return meta

    def preview(self, length: int = 150) -> str:
        """Kaynak gösterimi (#16) için tek satırlık kısa önizleme."""
        flat = " ".join(self.text.split())
        return flat if len(flat) <= length else flat[: length - 1].rstrip() + "…"


# --------------------------------------------------------------------------- okuma
FileInput = str | Path | BinaryIO


def _name_of(file: FileInput, name: str | None) -> str:
    if name:
        return Path(name).name
    if isinstance(file, (str, Path)):
        return Path(file).name
    return Path(getattr(file, "name", "") or "dokuman").name


def _read_bytes(file: FileInput) -> bytes:
    if isinstance(file, (str, Path)):
        try:
            return Path(file).read_bytes()
        except OSError as e:
            raise DocumentLoadError(f"'{file}' okunamadı: {e.strerror or e}") from e
    if hasattr(file, "getvalue"):  # BytesIO, Streamlit UploadedFile
        return file.getvalue()
    if hasattr(file, "seek"):
        file.seek(0)
    return file.read()


def read_pages(file: FileInput, name: str | None = None) -> list[Page]:
    """Dosyayı sayfa listesi olarak okur (metin temizlenmiş, boş sayfalar dahil)."""
    source = _name_of(file, name)
    ext = Path(source).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileTypeError(source)
    data = _read_bytes(file)
    if ext in PDF_EXTENSIONS:
        return _read_pdf(data, source)
    return [Page(None, clean_text(_decode_text(data, source)))]


def _read_pdf(data: bytes, source: str) -> list[Page]:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                ok = reader.decrypt("")  # sadece izin şifreli PDF'ler boş parola ile açılır
            except Exception:  # pypdf şifreleme için ek paket isteyebilir
                ok = 0
            if not ok:
                raise DocumentLoadError(f"'{source}' parola korumalı, açılamadı.")
        return [
            Page(i, clean_text(page.extract_text() or ""))
            for i, page in enumerate(reader.pages, start=1)
        ]
    except DocumentLoadError:
        raise
    except (PdfReadError, ValueError, KeyError, OSError) as e:
        raise DocumentLoadError(f"'{source}' bozuk ya da geçerli bir PDF değil: {e}") from e


def _decode_text(data: bytes, source: str) -> str:
    for enc in TEXT_ENCODINGS:
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise DocumentLoadError(f"'{source}' metin kodlaması çözülemedi (UTF-8 olarak kaydedin).")


# --------------------------------------------------------------------------- temizleme
_HYPHEN_BREAK = re.compile(r"(\w)-\n(\w)")  # satır sonunda bölünmüş kelime: "bilgisa-\nyar"
_SPACES = re.compile(r"[ \t\f\v ]+")
_MANY_NEWLINES = re.compile(r"\n{3,}")


def clean_text(text: str) -> str:
    """PDF'ten çıkan metni düzenler: satır sonlarını, boşlukları ve tirelemeyi toparlar."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x00", "")
    text = _HYPHEN_BREAK.sub(r"\1\2", text)
    text = _SPACES.sub(" ", text)
    text = "\n".join(line.strip() for line in text.split("\n"))
    text = _MANY_NEWLINES.sub("\n\n", text)
    return text.strip()


# --------------------------------------------------------------------------- parçalama
def split_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
    min_chunk_size: int = MIN_CHUNK_SIZE,
) -> list[tuple[int, str]]:
    """Metni (başlangıç_konumu, parça) listesine böler.

    Her parça en fazla chunk_size karakterdir. Kesme noktası
    [min_chunk_size, chunk_size] aralığında, en iyi sınırda (paragraf > cümle >
    satır > kelime) seçilir; hiçbiri yoksa chunk_size'ta kesilir. Bir sonraki
    parça, öncekinin son ~chunk_overlap karakteriyle, kelime başından başlar.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size pozitif olmalı")
    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError("chunk_overlap 0 ile chunk_size arasında olmalı")
    min_chunk_size = max(1, min(min_chunk_size, chunk_size))

    chunks: list[tuple[int, str]] = []
    start, n = 0, len(text)
    while start < n:
        # baştaki boşlukları atla
        while start < n and text[start].isspace():
            start += 1
        if start >= n:
            break
        end = min(start + chunk_size, n)
        if end < n:
            end = _find_break(text, start + min_chunk_size, end)
        piece = text[start:end].strip()
        if piece:
            chunks.append((start, piece))
        if end >= n:
            break
        next_start = _word_start(text, max(end - chunk_overlap, start + 1), end)
        start = next_start if next_start > start else end
    return chunks


def _find_break(text: str, lo: int, hi: int) -> int:
    """[lo, hi] aralığındaki en iyi kesme noktası (sınırdan hemen sonrası)."""
    window = text[lo:hi]
    for pattern in _BREAKS:
        last = None
        for last in pattern.finditer(window):
            pass
        if last is not None:
            return lo + last.end()
    return hi


def _word_start(text: str, pos: int, limit: int) -> int:
    """pos bir kelimenin ortasındaysa, limit'i geçmeden bir sonraki kelimenin başına kaydır."""
    if pos <= 0 or text[pos - 1].isspace():
        return pos
    i = pos
    while i < limit and not text[i].isspace():
        i += 1
    while i < limit and text[i].isspace():
        i += 1
    return i if i < limit else pos


def chunk_pages(
    pages: Iterable[Page],
    source: str,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
    min_chunk_size: int = MIN_CHUNK_SIZE,
) -> list[Chunk]:
    """Sayfaları parçalara böler; parça no doküman boyunca artar."""
    chunks: list[Chunk] = []
    for page in pages:
        for start, piece in split_text(page.text, chunk_size, chunk_overlap, min_chunk_size):
            chunks.append(Chunk(piece, source, page.number, len(chunks), start))
    return chunks


def load_document(
    file: FileInput,
    name: str | None = None,
    *,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
    min_chunk_size: int = MIN_CHUNK_SIZE,
) -> list[Chunk]:
    """Dosyayı oku ve metadata'lı parça listesi döndür.

    file: dosya yolu ya da ikili dosya nesnesi (BytesIO, Streamlit UploadedFile).
    name: dosya nesnesinin adı yoksa ya da farklı göstermek istenirse.
    """
    source = _name_of(file, name)
    pages = read_pages(file, source)
    chunks = chunk_pages(pages, source, chunk_size, chunk_overlap, min_chunk_size)
    if not chunks:
        raise DocumentLoadError(
            f"'{source}' içinden metin çıkarılamadı. Taranmış (resim) bir PDF olabilir; "
            "metin seçilebilen bir PDF ya da TXT deneyin."
        )
    return chunks
