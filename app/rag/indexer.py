"""Embedding (nomic-embed-text) + ChromaDB indeksleme. Sorumlu: #13

loader.py'nin (#12) parçalarını yerel embedding modeliyle vektörleştirir ve diskteki
kalıcı bir ChromaDB koleksiyonuna yazar. retriever.py (#16) ve RAG arayüzü (#17)
bu modülü kullanır.

Örnek:
    index = DocumentIndex()                          # ./chroma_db, koleksiyon "documents"
    result = index.add_document("eval/docs/ornek_kutuphane_yonergesi.pdf")
    print(result.chunks, result.status)              # 12 "indexed" | "unchanged" | "updated" | "duplicate"

    for hit in index.search("Kitap gecikirse ne kadar ceza öderim?", k=3):
        print(hit.source, hit.page, round(hit.score, 2), hit.preview())

    index.list_documents()                           # [DocumentInfo(source, chunks, file_hash)]
    index.delete_document("ornek_kutuphane_yonergesi.pdf")

    # Streamlit (#17): st.file_uploader'ın döndürdüğü dosya doğrudan verilebilir
    index.add_document(uploaded_file)

Kurallar:
    * Aynı dosya (aynı içerik, SHA-256) tekrar eklenirse yeniden indekslenmez ("unchanged").
      Aynı içerik farklı adla gelirse de eklenmez ("duplicate", duplicate_of = ilk adı).
    * Aynı adla farklı içerik gelirse eski parçalar silinip yenisi indekslenir ("updated").
    * nomic-embed-text görev önekleri ister: parçalara "search_document: ", sorgulara
      "search_query: " eklenir. Önek ChromaDB'deki metne yazılmaz.
    * Önce tüm parçaların vektörü alınır, sonra yazılır: embedding yarıda hata verirse
      koleksiyonda yarım doküman kalmaz.
    * Koleksiyon, oluşturulduğu embedding modelinin adını saklar. Model değişirse vektör
      boyutları uyuşmayacağı için açık bir hata verilir (chroma_db klasörü silinmeli).
"""

from __future__ import annotations

import hashlib
import io
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Sequence

from app.config import settings
from app.llm_client import DEFAULT_EMBED_MODEL
from app.rag.loader import CHUNK_OVERLAP, CHUNK_SIZE, MIN_CHUNK_SIZE, Chunk, FileInput, load_document
from app.rag.loader import _name_of, _read_bytes  # loader ile aynı dosya adı/okuma kuralları

if TYPE_CHECKING:
    from app.llm_client import LLMClient

DEFAULT_DB_DIR = settings.chroma_dir  # varsayılan "chroma_db" (.gitignore'da)
DEFAULT_COLLECTION = "documents"
DOCUMENT_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "
EMBED_BATCH_SIZE = 32

Embedder = Callable[[Sequence[str]], list[list[float]]]


# --------------------------------------------------------------------------- hatalar
class IndexerError(Exception):
    """Bu modülden çıkan hataların atası (loader'ın DocumentError'ı ve LLMError ayrıca gelebilir)."""


class EmbeddingModelMismatchError(IndexerError):
    def __init__(self, stored: str, requested: str, path: str):
        super().__init__(
            f"İndeks '{stored}' modeliyle oluşturulmuş, şimdi '{requested}' isteniyor. "
            f"Vektörler uyuşmaz: '{path}' klasörünü silip dokümanları yeniden ekleyin."
        )


# --------------------------------------------------------------------------- sonuç tipleri
@dataclass(frozen=True)
class IndexResult:
    source: str
    file_hash: str
    chunks: int  # koleksiyondaki parça sayısı (atlandıysa mevcut sayı)
    status: str  # "indexed" | "updated" | "unchanged" | "duplicate"
    duplicate_of: str | None = None

    @property
    def skipped(self) -> bool:
        return self.status in ("unchanged", "duplicate")


@dataclass(frozen=True)
class DocumentInfo:
    source: str
    chunks: int
    file_hash: str


@dataclass(frozen=True)
class SearchHit:
    text: str
    source: str
    page: int | None
    chunk_index: int
    score: float  # cosine benzerlik: 1 = aynı yön, 0 = ilgisiz

    @property
    def id(self) -> str:
        return f"{self.source}#p{self.page or 0}#c{self.chunk_index}"

    def preview(self, length: int = 150) -> str:
        return Chunk(self.text, self.source, self.page, self.chunk_index).preview(length)


# --------------------------------------------------------------------------- embedding
def ollama_embedder(client: "LLMClient", model: str = DEFAULT_EMBED_MODEL) -> Embedder:
    """LLMClient.embed'i batch'ler halinde çağıran embedder."""

    def embed(texts: Sequence[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for i in range(0, len(texts), EMBED_BATCH_SIZE):
            vectors.extend(client.embed(texts[i : i + EMBED_BATCH_SIZE], model=model))
        return vectors

    return embed


def file_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------- indeks
class DocumentIndex:
    def __init__(
        self,
        path: str | Path = DEFAULT_DB_DIR,
        collection: str = DEFAULT_COLLECTION,
        embed_model: str = DEFAULT_EMBED_MODEL,
        embedder: Embedder | None = None,
        client: "LLMClient | None" = None,
    ):
        """path: ChromaDB klasörü. embedder verilmezse Ollama (LLMClient.embed) kullanılır."""
        import chromadb  # ağır import: sadece indeks açılınca
        from chromadb.config import Settings

        self.path = str(path)
        self.embed_model = embed_model
        if embedder is None:
            from app.llm_client import LLMClient

            embedder = ollama_embedder(client or LLMClient(), embed_model)
        self._embed = embedder
        self._chroma = chromadb.PersistentClient(path=self.path, settings=Settings(anonymized_telemetry=False))
        self._col = self._chroma.get_or_create_collection(
            collection,
            metadata={"hnsw:space": "cosine", "embed_model": embed_model},
            embedding_function=None,  # vektörleri biz veriyoruz
        )
        stored = (self._col.metadata or {}).get("embed_model")
        if stored and stored != embed_model:
            raise EmbeddingModelMismatchError(stored, embed_model, self.path)

    # ---- ekleme
    def add_document(
        self,
        file: FileInput,
        name: str | None = None,
        *,
        chunk_size: int = CHUNK_SIZE,
        chunk_overlap: int = CHUNK_OVERLAP,
        min_chunk_size: int = MIN_CHUNK_SIZE,
    ) -> IndexResult:
        """Dosyayı parçalar, vektörleştirir ve indekse yazar (gerekmiyorsa atlar).

        DocumentError (loader) ve LLMError (Ollama) fırlatabilir; o durumda indeks değişmez.
        """
        source = _name_of(file, name)
        data = _read_bytes(file)
        digest = file_hash(data)

        existing = self._document(source)
        if existing and existing.file_hash == digest:
            return IndexResult(source, digest, existing.chunks, "unchanged")
        twin = self._source_with_hash(digest)
        if twin and twin != source:
            # Aynı addaki eski sürüm kalırsa aramada güncel olmayan bilgi çıkar (#43 inceleme).
            if existing:
                self.delete_document(source)
            return IndexResult(source, digest, self._count(twin), "duplicate", duplicate_of=twin)

        chunks = load_document(
            io.BytesIO(data), source,
            chunk_size=chunk_size, chunk_overlap=chunk_overlap, min_chunk_size=min_chunk_size,
        )
        vectors = self._embed([DOCUMENT_PREFIX + c.text for c in chunks])
        if len(vectors) != len(chunks):
            raise IndexerError(f"Embedding sayısı ({len(vectors)}) parça sayısıyla ({len(chunks)}) uyuşmuyor.")

        if existing:
            self.delete_document(source)
        self._add(chunks, vectors, digest)
        return IndexResult(source, digest, len(chunks), "updated" if existing else "indexed")

    def _add(self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]], digest: str) -> None:
        batch = self._chroma.get_max_batch_size()
        for i in range(0, len(chunks), batch):
            part = chunks[i : i + batch]
            self._col.add(
                ids=[c.id for c in part],
                embeddings=[list(v) for v in vectors[i : i + batch]],
                documents=[c.text for c in part],
                metadatas=[{**c.metadata, "file_hash": digest} for c in part],
            )

    # ---- silme ve listeleme
    def delete_document(self, source: str) -> int:
        """Dokümanın tüm parçalarını siler; silinen parça sayısını döndürür (yoksa 0)."""
        n = self._count(source)
        if n:
            self._col.delete(where={"source": source})
        return n

    def list_documents(self) -> list[DocumentInfo]:
        """İndeksteki dokümanlar (ada göre sıralı)."""
        counts: dict[str, int] = {}
        hashes: dict[str, str] = {}
        for meta in self._col.get(include=["metadatas"])["metadatas"] or []:
            src = meta["source"]
            counts[src] = counts.get(src, 0) + 1
            hashes[src] = meta.get("file_hash", "")
        return [DocumentInfo(s, counts[s], hashes[s]) for s in sorted(counts)]

    def has_document(self, source: str) -> bool:
        return self._count(source) > 0

    def count(self) -> int:
        """Toplam parça sayısı."""
        return self._col.count()

    def clear(self) -> None:
        """Tüm dokümanları siler."""
        ids = self._col.get(include=[])["ids"]
        if ids:
            self._col.delete(ids=ids)

    # ---- arama
    def search(self, query: str, k: int = 4, source: str | None = None) -> list[SearchHit]:
        """Sorguya en benzer k parça, benzerliğe göre azalan. source verilirse sadece o doküman."""
        if k <= 0 or not query.strip() or self.count() == 0:
            return []
        vector = self._embed([QUERY_PREFIX + query])[0]
        result = self._col.query(
            query_embeddings=[vector],
            n_results=k,
            where={"source": source} if source else None,
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for text, meta, dist in zip(result["documents"][0], result["metadatas"][0], result["distances"][0]):
            hits.append(SearchHit(text, meta["source"], meta.get("page"), meta["chunk_index"], 1.0 - dist))
        return hits

    # ---- yardımcılar
    def _meta(self, where: dict[str, Any], limit: int | None = None) -> list[dict]:
        return self._col.get(where=where, limit=limit, include=["metadatas"])["metadatas"] or []

    def _count(self, source: str) -> int:
        return len(self._col.get(where={"source": source}, include=[])["ids"])

    def _document(self, source: str) -> DocumentInfo | None:
        metas = self._meta({"source": source})
        if not metas:
            return None
        return DocumentInfo(source, len(metas), metas[0].get("file_hash", ""))

    def _source_with_hash(self, digest: str) -> str | None:
        metas = self._meta({"file_hash": digest}, limit=1)
        return metas[0]["source"] if metas else None
