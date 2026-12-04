"""rag/indexer (embedding + ChromaDB) birim testleri.

Ollama gerekmez: embedding, kelime sayımına dayalı deterministik sahte bir embedder ile
taklit edilir. Gerçek ChromaDB kullanılır (her test kendi geçici klasöründe).
"""

import hashlib
import io
import math
import re
from pathlib import Path
from types import SimpleNamespace

import ollama
import pytest

from app.llm_client import LLMClient, ModelNotFoundError, OllamaConnectionError
from app.rag.indexer import (
    DOCUMENT_PREFIX,
    EMBED_BATCH_SIZE,
    QUERY_PREFIX,
    DocumentIndex,
    EmbeddingModelMismatchError,
    file_hash,
    ollama_embedder,
)
from app.rag.loader import DocumentError, load_document

SAMPLE_PDF = Path(__file__).resolve().parent.parent / "eval" / "docs" / "ornek_kutuphane_yonergesi.pdf"
SOURCE = SAMPLE_PDF.name
DIM = 512


class BagOfWordsEmbedder:
    """Kelimeleri sabit boyutlu bir vektöre sayan sahte embedder (aynı kelimeler = benzer vektör)."""

    def __init__(self, fail=False):
        self.calls: list[list[str]] = []
        self.fail = fail

    def __call__(self, texts):
        self.calls.append(list(texts))
        if self.fail:
            raise OllamaConnectionError("http://test:11434")
        return [self._vector(t) for t in texts]

    @staticmethod
    def _vector(text):
        text = text.removeprefix(DOCUMENT_PREFIX).removeprefix(QUERY_PREFIX)
        vec = [0.0] * DIM
        for word in re.findall(r"\w+", text.replace("I", "ı").replace("İ", "i").lower()):
            if len(word) > 2:
                vec[int(hashlib.md5(word[:6].encode()).hexdigest(), 16) % DIM] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]

    @property
    def texts(self):
        return [t for call in self.calls for t in call]


@pytest.fixture
def embedder():
    return BagOfWordsEmbedder()


@pytest.fixture
def index(tmp_path, embedder):
    return DocumentIndex(tmp_path / "chroma_db", embedder=embedder)


@pytest.fixture
def indexed(index):
    index.add_document(SAMPLE_PDF)
    return index


def txt(name, text):
    buf = io.BytesIO(text.encode("utf-8"))
    buf.name = name
    return buf


# ---- ekleme
def test_add_document_indexes_all_chunks(index):
    chunks = load_document(SAMPLE_PDF)
    result = index.add_document(SAMPLE_PDF)
    assert result.status == "indexed" and not result.skipped
    assert result.source == SOURCE
    assert result.chunks == len(chunks) == index.count()
    assert result.file_hash == file_hash(SAMPLE_PDF.read_bytes())
    assert index.list_documents()[0].source == SOURCE
    assert index.has_document(SOURCE)


def test_stored_ids_text_and_metadata(indexed):
    chunks = load_document(SAMPLE_PDF)
    got = indexed._col.get(include=["documents", "metadatas"])
    by_id = dict(zip(got["ids"], zip(got["documents"], got["metadatas"])))
    for c in chunks:
        text, meta = by_id[c.id]
        assert text == c.text  # önek veritabanına yazılmaz
        assert meta == {**c.metadata, "file_hash": file_hash(SAMPLE_PDF.read_bytes())}


def test_nomic_prefixes_are_used(index, embedder):
    index.add_document(SAMPLE_PDF)
    assert all(t.startswith(DOCUMENT_PREFIX) for t in embedder.texts)
    index.search("gecikme ücreti")
    assert embedder.calls[-1] == [QUERY_PREFIX + "gecikme ücreti"]


def test_same_file_is_not_reindexed(index, embedder):
    first = index.add_document(SAMPLE_PDF)
    n_calls = len(embedder.calls)
    again = index.add_document(SAMPLE_PDF)
    assert again.status == "unchanged" and again.skipped
    assert again.chunks == first.chunks
    assert len(embedder.calls) == n_calls  # embedding tekrar hesaplanmadı
    assert index.count() == first.chunks


def test_same_content_under_another_name_is_duplicate(index, embedder):
    index.add_document(SAMPLE_PDF)
    n_calls = len(embedder.calls)
    buf = io.BytesIO(SAMPLE_PDF.read_bytes())
    buf.name = "kopya.pdf"
    result = index.add_document(buf)
    assert result.status == "duplicate" and result.duplicate_of == SOURCE
    assert len(embedder.calls) == n_calls
    assert [d.source for d in index.list_documents()] == [SOURCE]


def test_changed_file_with_same_name_replaces_old_chunks(index):
    index.add_document(txt("notlar.txt", "Eski içerik. " * 200))
    old = index.list_documents()[0]
    result = index.add_document(txt("notlar.txt", "Yeni kısa içerik."))
    assert result.status == "updated"
    assert result.chunks == 1 < old.chunks
    assert index.count() == 1
    assert index.list_documents()[0].file_hash != old.file_hash
    assert index.search("içerik")[0].text == "Yeni kısa içerik."


def test_index_persists_on_disk(tmp_path, embedder):
    path = tmp_path / "chroma_db"
    n = DocumentIndex(path, embedder=embedder).add_document(SAMPLE_PDF).chunks
    reopened = DocumentIndex(path, embedder=embedder)
    assert reopened.count() == n
    assert reopened.add_document(SAMPLE_PDF).status == "unchanged"


def test_streamlit_like_upload_and_txt(index):
    result = index.add_document(txt("ders_notu.md", "# Başlık\n\nPolimorfizm nesne yönelimli programlamada..."))
    assert result.status == "indexed"
    hit = index.search("polimorfizm")[0]
    assert (hit.source, hit.page, hit.chunk_index) == ("ders_notu.md", None, 0)


# ---- hata durumlarında indeks bozulmaz
def test_embedding_failure_leaves_index_unchanged(tmp_path):
    path = tmp_path / "chroma_db"
    DocumentIndex(path, embedder=BagOfWordsEmbedder()).add_document(txt("a.txt", "Eski içerik."))
    broken = DocumentIndex(path, embedder=BagOfWordsEmbedder(fail=True))
    with pytest.raises(OllamaConnectionError):
        broken.add_document(SAMPLE_PDF)  # yeni doküman
    with pytest.raises(OllamaConnectionError):
        broken.add_document(txt("a.txt", "Yeni içerik."))  # güncelleme
    docs = broken.list_documents()
    assert [d.source for d in docs] == ["a.txt"] and docs[0].chunks == 1
    assert broken._col.get(include=["documents"])["documents"] == ["Eski içerik."]


def test_unreadable_file_raises_and_writes_nothing(index, tmp_path):
    bad = tmp_path / "bozuk.pdf"
    bad.write_bytes(b"pdf degil")
    with pytest.raises(DocumentError):
        index.add_document(bad)
    with pytest.raises(DocumentError):
        index.add_document(txt("tablo.docx", "x"))
    assert index.count() == 0


def test_embedding_model_mismatch_is_reported(tmp_path, embedder):
    path = tmp_path / "chroma_db"
    DocumentIndex(path, embedder=embedder)
    with pytest.raises(EmbeddingModelMismatchError, match="chroma_db"):
        DocumentIndex(path, embed_model="baska-model", embedder=embedder)


# ---- silme
def test_delete_document(indexed):
    n = indexed.count()
    assert indexed.delete_document(SOURCE) == n
    assert indexed.count() == 0 and not indexed.has_document(SOURCE)
    assert indexed.search("kütüphane") == []
    assert indexed.delete_document("yok.pdf") == 0
    assert indexed.add_document(SAMPLE_PDF).status == "indexed"  # silindikten sonra tekrar eklenebilir


def test_delete_keeps_other_documents_and_clear(indexed):
    indexed.add_document(txt("b.txt", "Başka bir doküman."))
    indexed.delete_document(SOURCE)
    assert [d.source for d in indexed.list_documents()] == ["b.txt"]
    indexed.clear()
    assert indexed.count() == 0 and indexed.list_documents() == []


# ---- arama (kabul kriteri: benzerlik sorgusu anlamlı parçaları döndürüyor)
@pytest.mark.parametrize(
    "question, page, fact",
    [
        ("Kitabı geç getirirsem gecikme ücreti ne kadar?", 3, "gün başına 2,5 TL"),
        ("Lisans öğrencileri kaç kitabı kaç gün ödünç alabilir?", 2, "en fazla 6 kitabı 21 gün"),
        ("Misafir kablosuz ağ oturum süresi nedir?", 4, "Selvi-Misafir"),
        ("Final haftalarında sessiz çalışma salonu açık mı?", 1, "7 gün 24 saat"),
    ],
)
def test_search_finds_the_right_page(indexed, question, page, fact):
    hits = indexed.search(question, k=3)
    assert hits[0].page == page
    assert fact in " ".join(hits[0].text.split())
    assert all(h.source == SOURCE for h in hits)


def test_search_results_are_sorted_and_scored(indexed):
    hits = indexed.search("gecikme ücreti borç ödeme", k=4)
    assert len(hits) == 4
    scores = [h.score for h in hits]
    assert scores == sorted(scores, reverse=True)
    assert all(-1.0 <= s <= 1.0 for s in scores)
    assert hits[0].id == f"{hits[0].source}#p{hits[0].page}#c{hits[0].chunk_index}"
    assert "\n" not in hits[0].preview(80) and len(hits[0].preview(80)) <= 80


def test_search_k_larger_than_index_and_source_filter(indexed):
    indexed.add_document(txt("b.txt", "Gecikme ücreti hakkında başka bir not."))
    assert len(indexed.search("gecikme", k=100)) == indexed.count()
    only_b = indexed.search("gecikme ücreti", k=5, source="b.txt")
    assert [h.source for h in only_b] == ["b.txt"]


def test_search_empty_query_or_index(index, embedder):
    assert index.search("herhangi bir şey") == []
    index.add_document(txt("a.txt", "metin"))
    assert index.search("   ") == []
    assert not any(t.startswith(QUERY_PREFIX) for t in embedder.texts)  # boş sorgu için embedding yok


# ---- Ollama embedder ve LLMClient.embed
class FakeOllama:
    def __init__(self, error=None):
        self.error, self.calls = error, []

    def embed(self, model, input):
        self.calls.append((model, list(input)))
        if self.error:
            raise self.error
        return SimpleNamespace(embeddings=[[float(len(t)), 1.0] for t in input])


def test_llm_client_embed_returns_vectors_in_order():
    fake = FakeOllama()
    client = LLMClient(host="http://test:11434", _client=fake)
    assert client.embed(["a", "bbb"]) == [[1.0, 1.0], [3.0, 1.0]]
    assert fake.calls == [("nomic-embed-text", ["a", "bbb"])]
    assert client.embed([]) == [] and len(fake.calls) == 1


@pytest.mark.parametrize(
    "error, expected",
    [(ollama.ResponseError("not found", 404), ModelNotFoundError), (ConnectionError("x"), OllamaConnectionError)],
)
def test_llm_client_embed_translates_errors(error, expected):
    client = LLMClient(host="http://test:11434", _client=FakeOllama(error=error))
    with pytest.raises(expected):
        client.embed(["a"], model="nomic-embed-text")


def test_ollama_embedder_batches_requests():
    fake = FakeOllama()
    embed = ollama_embedder(LLMClient(host="http://test:11434", _client=fake), model="m")
    texts = [f"t{i}" for i in range(2 * EMBED_BATCH_SIZE + 6)]
    vectors = embed(texts)
    assert len(vectors) == len(texts)
    assert [len(batch) for _, batch in fake.calls] == [EMBED_BATCH_SIZE, EMBED_BATCH_SIZE, 6]
    assert {model for model, _ in fake.calls} == {"m"}


# ---- inceleme düzeltmeleri (#43, @nisattm)
def test_renamed_content_duplicate_removes_stale_old_version(index):
    """a.txt, b.txt ile aynı içerikle yeniden yüklenirse a.txt'nin ESKİ parçaları kalmamalı."""
    index.add_document(txt("a.txt", "Eski bilgi: kütüphane saat dokuzda kapanır."))
    index.add_document(txt("b.txt", "Yeni bilgi: kütüphane gece yarısı kapanır."))
    result = index.add_document(txt("a.txt", "Yeni bilgi: kütüphane gece yarısı kapanır."))
    assert result.status == "duplicate" and result.duplicate_of == "b.txt"
    assert not index.has_document("a.txt")
    assert [d.source for d in index.list_documents()] == ["b.txt"]
    assert all("Eski bilgi" not in h.text for h in index.search("kütüphane kapanır", k=10))


@pytest.mark.parametrize("k", [0, -1])
def test_search_with_non_positive_k_returns_empty(indexed, k):
    assert indexed.search("gecikme ücreti", k=k) == []
