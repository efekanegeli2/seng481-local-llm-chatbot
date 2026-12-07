"""Benzer parçaları getirme + kaynaklı cevap. Sorumlu: #16

Soruya en yakın parçaları indeksten (#13) bulur, #7'deki RAG şablonuyla modele
gönderir ve cevabı kaynaklarıyla (dosya adı + sayfa + önizleme) birlikte döndürür.

Örnek:
    index = DocumentIndex()
    rag = Retriever(index, LLMClient())

    ans = rag.answer("Kitabı geç getirirsem günde ne kadar öderim?")
    print(ans.answer)                    # "Gün başına 2,5 TL gecikme ücreti ödenir."
    for hit in ans.cited:                # asıl kaynak(lar); cevap "bulunamadı" ise boş
        print(source_label(hit), hit.preview())   # "ornek_kutuphane_yonergesi.pdf · s.3", "Bölüm 3. …"
    ans.sources                          # modele giden tüm parçalar (ikincil kaynaklar dahil)

    # Streamlit (#17): kaynaklar akıştan önce hazır, cevap parça parça gelir
    stream = rag.stream_answer(soru, model=secili_model)
    st.write_stream(stream)
    for hit in stream.result.cited:
        st.caption(f"📄 {source_label(hit)}: {hit.preview()}")

Kurallar:
    * k=4 parça getirilir; bağlam modelin penceresine sığmazsa en az benzer parçalar atılır.
    * Hiç parça bulunamazsa (boş indeks, başka dokümana filtre) modele gidilmez,
      doğrudan "Bu bilgi dokümanda bulunamadı." döner.
    * Model "bulunamadı" derse kaynak listesi boş döner: alakasız sayfaları kaynak
      diye göstermemek için. Getirilen parçalar yine de `hits`'te durur (#23).
    * `sources` modele giden tüm parçalardır (genelde 2–3 farklı sayfa). `cited` bunlardan
      cevabın asıl dayandığını seçer: cevapta geçip soruda geçmeyen kelime/sayıları en çok
      içeren parça. Arayüz `cited`'ı öne çıkarıp diğerlerini açılır listede gösterebilir.
    * Benzerlik eşiği varsayılan olarak kapalı: nomic-embed-text ile alakasız sorular da
      0,65–0,68 benzerlik alıyor, ilgili sorular 0,68–0,82. Aralıklar iç içe olduğu için
      "bulunamadı" kararını eşik değil, şablondaki talimat veriyor (ölçüm: #16 PR açıklaması).
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Iterator, Mapping, Protocol, Sequence

from app.history import DEFAULT_CONTEXT_LENGTH, DEFAULT_REPLY_RESERVE, count_tokens
from app.llm_client import DEFAULT_MODEL, ChatResult, GenerationStats
from app.prompts import RAG_NOT_FOUND, build_rag_messages
from app.rag.indexer import SearchHit
from app.rag.questions import normalize_document_question

if TYPE_CHECKING:
    from app.llm_client import ChatStream

DEFAULT_K = 4
# Doküman sorularında yaratıcılık istemiyoruz; arayüz (#9) isterse options ile ezer.
DEFAULT_OPTIONS: dict[str, Any] = {"temperature": 0.0}

# Cevap kısa ve "dokümanda/bağlamda ... bulunamadı/yok" içeriyorsa "bulunamadı" sayılır.
# Uzun cevaplarda bu kalıp geçse bile (ör. "X bulunamadı ama Y şöyle") cevap kabul edilir.
# Arada en fazla 5 kelime olabilir: "Dokümanda bu konuyla ilgili bilgi bulunamadı."
_NOT_FOUND = re.compile(
    r"(doküman|dokuman|belge|bağlam|baglam|metin)\w*(\s+\S+){0,5}?\s+"
    r"(bulunam|yer\s+alm|geçm|gecm|yok\b)",
    re.IGNORECASE,
)
NOT_FOUND_MAX_CHARS = 200


class _Index(Protocol):
    def search(self, query: str, k: int = 4, source: str | None = None) -> list[SearchHit]: ...


class _Client(Protocol):
    def chat(self, messages, model: str = ..., options=None) -> ChatResult: ...
    def stream_chat(self, messages, model: str = ..., options=None) -> "ChatStream": ...


# --------------------------------------------------------------------------- hatalar
class RetrieverError(Exception):
    """Bu modülden çıkan hataların atası. (Ollama hataları LLMError olarak ayrıca gelebilir.)"""


class EmptyQuestionError(RetrieverError):
    def __init__(self):
        super().__init__("Soru boş. Dokümanla ilgili bir soru yazın.")


# --------------------------------------------------------------------------- sonuç tipleri
@dataclass
class RagAnswer:
    question: str
    answer: str
    hits: list[SearchHit]  # getirilen tüm parçalar (benzerliğe göre), değerlendirme için
    context_hits: list[SearchHit]  # bağlama sığıp modele gönderilenler
    found: bool  # model cevabı dokümanda buldu mu
    stats: GenerationStats | None = None  # modele gidilmediyse None
    retrieval_s: float = 0.0  # arama süresi (embedding + ChromaDB)

    @property
    def sources(self) -> list[SearchHit]:
        """Gösterilecek kaynaklar (modele gönderilen parçalar): cevap bulunamadıysa boş."""
        return list(self.context_hits) if self.found else []

    @property
    def cited(self) -> list[SearchHit]:
        """Cevabın asıl dayandığı parçalar (arayüzde öne çıkarılacak kaynaklar).

        Cevapta geçip soruda geçmeyen kelime ve sayıları en çok içeren parça(lar) seçilir;
        eşleşme yoksa en benzer parça. Cevap bulunamadıysa boş.
        """
        return cited_hits(self.question, self.answer, self.sources)

    @property
    def pages(self) -> list[tuple[str, int | None]]:
        """Asıl kaynakların (dosya, sayfa) çiftleri, tekrarsız ve sıra korunarak."""
        seen: dict[tuple[str, int | None], None] = {}
        for h in self.cited:
            seen.setdefault((h.source, h.page), None)
        return list(seen)


@dataclass
class RagStream:
    """Cevabı parça parça veren nesne. Kaynaklar baştan hazır; döngü bitince `result` dolar."""

    question: str
    hits: list[SearchHit]
    context_hits: list[SearchHit]
    retrieval_s: float
    _chunks: Iterator[str] = field(default_factory=lambda: iter(()))
    result: RagAnswer | None = field(default=None, init=False)

    def __iter__(self) -> Iterator[str]:
        return self._chunks


# --------------------------------------------------------------------------- yardımcılar
def source_label(hit: SearchHit) -> str:
    """Kısa kaynak etiketi: 'rapor.pdf · s.3' (TXT'de sadece dosya adı)."""
    return f"{hit.source} · s.{hit.page}" if hit.page else hit.source


def format_context(hits: Sequence[SearchHit]) -> str:
    """Parçaları modele gidecek bağlam metnine çevirir: '[dosya, s.N] metin' blokları.

    Biçim #7'nin şablon denemesiyle (scripts/persona_dene.py) aynı.
    """
    blocks = []
    for h in hits:
        where = f"{h.source}, s.{h.page}" if h.page else h.source
        blocks.append(f"[{where}] {' '.join(h.text.split())}")
    return "\n\n".join(blocks)


_WORD = re.compile(r"\d+(?:[.,]\d+)?|\w{3,}")
STEM = 5  # Türkçe ekler için kelimelerin ilk 5 harfi karşılaştırılır ("kitabı" ~ "kitaplar")


def _terms(text: str) -> set[str]:
    text = text.replace("I", "ı").replace("İ", "i").lower()
    return {w if w[0].isdigit() else w[:STEM] for w in _WORD.findall(text)}


def cited_hits(question: str, answer: str, hits: Sequence[SearchHit]) -> list[SearchHit]:
    """Cevaba en çok katkı veren parçalar.

    Puan: cevapta olup soruda olmayan terimlerden (sayılar dahil) parçada geçenlerin sayısı.
    En yüksek puanı alan parçalar döner; hiçbir parça eşleşmezse en benzer parça.
    """
    if not hits:
        return []
    terms = _terms(answer) - _terms(question)
    scores = [len(terms & _terms(h.text)) for h in hits]
    best = max(scores)
    if best == 0:
        return [hits[0]]
    return [h for h, s in zip(hits, scores) if s == best]


def is_not_found(answer: str) -> bool:
    """Model 'dokümanda bulunamadı' anlamında bir cevap verdi mi?"""
    text = answer.strip()
    if not text:
        return True
    if RAG_NOT_FOUND.rstrip(".").casefold() in text.casefold():
        return len(text) <= NOT_FOUND_MAX_CHARS
    return len(text) <= NOT_FOUND_MAX_CHARS and bool(_NOT_FOUND.search(text))


def fit_hits(
    question: str,
    hits: Sequence[SearchHit],
    context_length: int = DEFAULT_CONTEXT_LENGTH,
    reserve_for_reply: int = DEFAULT_REPLY_RESERVE,
) -> list[SearchHit]:
    """Prompt bağlam penceresine sığana kadar en az benzer parçaları atar (en az 1 kalır)."""
    budget = context_length - reserve_for_reply
    kept = list(hits)
    while len(kept) > 1 and count_tokens(build_rag_messages(question, format_context(kept))) > budget:
        kept.pop()  # hits benzerliğe göre azalan sırada: sondaki en az benzer
    return kept


# --------------------------------------------------------------------------- ana sınıf
class Retriever:
    def __init__(
        self,
        index: _Index,
        client: _Client,
        k: int = DEFAULT_K,
        min_score: float | None = None,
        context_length: int = DEFAULT_CONTEXT_LENGTH,
        reserve_for_reply: int = DEFAULT_REPLY_RESERVE,
    ):
        """index: DocumentIndex (#13). client: LLMClient (#5).

        min_score: bu benzerliğin altındaki parçalar atılır (varsayılan kapalı, bkz. modül notu).
        context_length: modele gönderilen num_ctx; bağlam buna göre kırpılır.
        """
        self.index = index
        self.client = client
        self.k = k
        self.min_score = min_score
        self.context_length = context_length
        self.reserve_for_reply = reserve_for_reply

    # ---- arama
    def retrieve(self, question: str, k: int | None = None, source: str | None = None) -> list[SearchHit]:
        """Soruya en benzer parçalar (benzerliğe göre azalan). source: sadece o doküman."""
        if not question.strip():
            raise EmptyQuestionError()
        hits = self.index.search(question, k=k or self.k, source=source)
        if self.min_score is not None:
            hits = [h for h in hits if h.score >= self.min_score]
        return hits

    def build_messages(self, question: str, hits: Sequence[SearchHit]) -> list[dict]:
        """Modele gidecek mesajlar (bağlam sığacak şekilde kırpılmış)."""
        query = normalize_document_question(question)
        return build_rag_messages(query, format_context(self._fit(query, hits)))

    # ---- cevap
    def answer(
        self,
        question: str,
        model: str = DEFAULT_MODEL,
        options: Mapping[str, Any] | None = None,
        k: int | None = None,
        source: str | None = None,
    ) -> RagAnswer:
        """Soruyu dokümanlara dayanarak cevaplar (tek seferde)."""
        query = normalize_document_question(question)
        hits, used, elapsed = self._prepare(query, k, source)
        if not used:
            return RagAnswer(question, RAG_NOT_FOUND, hits, [], False, None, elapsed)
        result = self.client.chat(
            build_rag_messages(query, format_context(used)), model=model, options=self._options(options)
        )
        return self._result(question, result, hits, used, elapsed)

    def stream_answer(
        self,
        question: str,
        model: str = DEFAULT_MODEL,
        options: Mapping[str, Any] | None = None,
        k: int | None = None,
        source: str | None = None,
    ) -> RagStream:
        """Cevabı akış olarak döndürür. Arama hemen yapılır (hatalar burada fırlar);
        model hataları ilk parça istenince fırlar (LLMClient.stream_chat gibi)."""
        query = normalize_document_question(question)
        hits, used, elapsed = self._prepare(query, k, source)
        stream = RagStream(question, hits, used, elapsed)

        def generate() -> Iterator[str]:
            if not used:
                stream.result = RagAnswer(question, RAG_NOT_FOUND, hits, [], False, None, elapsed)
                yield RAG_NOT_FOUND
                return
            chat = self.client.stream_chat(
                build_rag_messages(query, format_context(used)), model=model, options=self._options(options)
            )
            yield from chat
            stream.result = self._result(question, chat.result, hits, used, elapsed)

        stream._chunks = generate()
        return stream

    # ---- iç işler
    def _prepare(self, question: str, k: int | None, source: str | None):
        start = time.perf_counter()
        hits = self.retrieve(question, k=k, source=source)
        elapsed = time.perf_counter() - start
        return hits, self._fit(question, hits), elapsed

    def _fit(self, question: str, hits: Sequence[SearchHit]) -> list[SearchHit]:
        return fit_hits(question, hits, self.context_length, self.reserve_for_reply)

    def _options(self, options: Mapping[str, Any] | None) -> dict[str, Any]:
        return {**DEFAULT_OPTIONS, "context_length": self.context_length, **(options or {})}

    @staticmethod
    def _result(question, result: ChatResult, hits, used, elapsed) -> RagAnswer:
        text = result.content.strip()
        return RagAnswer(question, text, list(hits), list(used), not is_not_found(text), result.stats, elapsed)
