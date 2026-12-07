"""rag/retriever (sorgu akışı + kaynak gösterimi) birim testleri.

Ollama gerekmez: model sahte bir istemciyle, indeks sahte bir aramayla taklit edilir.
Uçtan uca testte gerçek ChromaDB + #13'ün sahte embedder'ı kullanılır.
"""

from pathlib import Path

import pytest

from app.history import count_tokens
from app.llm_client import ChatResult, ChatStream, GenerationStats, OllamaConnectionError
from app.prompts import RAG_NOT_FOUND, RAG_SYSTEM_PROMPT
from app.rag.indexer import DocumentIndex, SearchHit
from app.rag.retriever import (
    DEFAULT_K,
    EmptyQuestionError,
    RetrieverError,
    Retriever,
    cited_hits,
    fit_hits,
    format_context,
    is_not_found,
    source_label,
)
from tests.test_rag_indexer import BagOfWordsEmbedder

SAMPLE_PDF = Path(__file__).resolve().parent.parent / "eval" / "docs" / "ornek_kutuphane_yonergesi.pdf"
SRC = "ornek_kutuphane_yonergesi.pdf"

P1 = SearchHit("Dönem içinde kütüphane hafta içi 08.30 ile 23.00, hafta sonu 10.00 ile 20.00 saatleri arasında açıktır.", SRC, 1, 1, 0.72)
P2 = SearchHit("Lisans öğrencileri aynı anda en fazla 6 kitabı 21 gün süreyle ödünç alabilir.", SRC, 2, 2, 0.80)
P3 = SearchHit("Süresi içinde iade edilmeyen her kitap için gün başına 2,5 TL gecikme ücreti uygulanır.", SRC, 3, 4, 0.73)
TXT = SearchHit("Proje teslimi 18 Aralık.", "notlar.txt", None, 0, 0.60)


class FakeIndex:
    def __init__(self, hits):
        self.hits = list(hits)
        self.calls = []

    def search(self, query, k=4, source=None):
        self.calls.append((query, k, source))
        hits = [h for h in self.hits if source is None or h.source == source]
        return sorted(hits, key=lambda h: -h.score)[:k]


class FakeClient:
    """LLMClient yerine: verilen cevabı döndürür, gelen istekleri kaydeder."""

    def __init__(self, reply="Cevap.", fail=False):
        self.reply = reply
        self.fail = fail
        self.calls = []

    def _stats(self, model):
        return GenerationStats(model=model, completion_tokens=5, eval_duration_s=0.5, wall_time_s=0.6)

    def chat(self, messages, model="m", options=None):
        self.calls.append({"messages": messages, "model": model, "options": options, "stream": False})
        if self.fail:
            raise OllamaConnectionError("http://test:11434")
        return ChatResult(self.reply, self._stats(model))

    def stream_chat(self, messages, model="m", options=None):
        self.calls.append({"messages": messages, "model": model, "options": options, "stream": True})
        stream = ChatStream(iter(()))

        def gen():
            if self.fail:
                raise OllamaConnectionError("http://test:11434")
            for word in self.reply.split(" "):
                yield word + " "
            stream.result = ChatResult(self.reply, self._stats(model))

        stream._chunks = gen()
        return stream


def make(reply="Cevap.", hits=(P2, P3, P1), **kw):
    index, client = FakeIndex(hits), FakeClient(reply)
    return Retriever(index, client, **kw), index, client


# ---- arama
def test_retrieve_uses_top_k_and_keeps_order():
    rag, index, _ = make()
    hits = rag.retrieve("kaç kitap alabilirim?")
    assert index.calls == [("kaç kitap alabilirim?", DEFAULT_K, None)]
    assert hits == [P2, P3, P1]  # benzerliğe göre azalan


def test_retrieve_custom_k_and_source_filter():
    rag, index, _ = make(hits=(P2, TXT))
    assert rag.retrieve("teslim", k=2, source="notlar.txt") == [TXT]
    assert index.calls[-1] == ("teslim", 2, "notlar.txt")


def test_min_score_filters_hits():
    rag, _, _ = make(min_score=0.75)
    assert rag.retrieve("soru") == [P2]


@pytest.mark.parametrize("q", ["", "   ", "\n"])
def test_empty_question_raises(q):
    rag, index, client = make()
    with pytest.raises(EmptyQuestionError, match="boş"):
        rag.answer(q)
    assert index.calls == [] and client.calls == []
    assert issubclass(EmptyQuestionError, RetrieverError)


# ---- bağlam ve prompt
def test_format_context_labels_source_and_page():
    ctx = format_context([P2, TXT])
    assert ctx.startswith(f"[{SRC}, s.2] Lisans öğrencileri")
    assert "\n\n[notlar.txt] Proje teslimi" in ctx  # TXT'de sayfa yok


def test_format_context_flattens_line_breaks():
    hit = SearchHit("satır bir\nsatır   iki", "a.pdf", 1, 0, 0.5)
    assert format_context([hit]) == "[a.pdf, s.1] satır bir satır iki"


def test_answer_sends_rag_template_with_context():
    rag, _, client = make(reply="6 kitap, 21 gün.")
    rag.answer("Lisans öğrencisi kaç kitap alabilir?", model="qwen2.5:3b")
    call = client.calls[0]
    assert call["model"] == "qwen2.5:3b"
    system, user = call["messages"]
    assert system == {"role": "system", "content": RAG_SYSTEM_PROMPT}
    assert "<baglam>" in user["content"] and f"[{SRC}, s.2]" in user["content"]
    assert user["content"].index("</baglam>") < user["content"].index("Soru: Lisans öğrencisi")


def test_default_options_and_override():
    rag, _, client = make()
    rag.answer("soru")
    assert client.calls[0]["options"] == {"temperature": 0.0, "context_length": 4096}
    rag.answer("soru", options={"temperature": 0.7, "max_tokens": 200})
    assert client.calls[1]["options"] == {"temperature": 0.7, "context_length": 4096, "max_tokens": 200}


def test_fit_hits_drops_least_similar_when_context_is_small():
    long_hits = [SearchHit("kelime " * 300, SRC, i, i, 0.9 - i / 10) for i in range(1, 5)]  # ~840 token/parça
    kept = fit_hits("soru", long_hits, context_length=3000, reserve_for_reply=500)
    assert kept == long_hits[:2]
    assert len(fit_hits("soru", long_hits)) == 3  # varsayılan 4096 - 1024
    assert fit_hits("soru", long_hits, context_length=100, reserve_for_reply=50) == long_hits[:1]


def test_prompt_fits_context_window():
    long_hits = [SearchHit("kelime " * 300, SRC, i, i, 0.9) for i in range(1, 9)]
    rag, _, client = make(hits=long_hits)
    rag.answer("soru", k=8)
    assert count_tokens(client.calls[0]["messages"]) <= 4096 - 1024


# ---- cevap ve kaynaklar
def test_answer_returns_text_sources_and_stats():
    rag, _, _ = make(reply="Lisans öğrencileri 6 kitabı 21 gün süreyle alabilir.")
    ans = rag.answer("Lisans öğrencileri kaç kitap alabilir?")
    assert ans.found
    assert ans.answer.startswith("Lisans öğrencileri 6 kitabı")
    assert ans.sources == [P2, P3, P1]
    assert ans.hits == [P2, P3, P1]
    assert ans.cited == [P2]
    assert ans.pages == [(SRC, 2)]
    assert ans.stats.completion_tokens == 5
    assert ans.retrieval_s >= 0


def test_not_found_answer_hides_sources_but_keeps_hits():
    rag, _, _ = make(reply=RAG_NOT_FOUND)
    ans = rag.answer("Kütüphane müdürü kimdir?")
    assert not ans.found
    assert ans.sources == [] and ans.cited == [] and ans.pages == []
    assert ans.hits == [P2, P3, P1]  # değerlendirme (#23) için duruyor


def test_no_hits_skips_model():
    rag, _, client = make(hits=())
    ans = rag.answer("Herhangi bir soru?")
    assert ans.answer == RAG_NOT_FOUND and not ans.found
    assert ans.stats is None and client.calls == []


def test_llm_errors_propagate():
    index, client = FakeIndex([P2]), FakeClient(fail=True)
    with pytest.raises(OllamaConnectionError):
        Retriever(index, client).answer("soru")


# ---- akış
def test_stream_answer_yields_text_then_result():
    rag, _, client = make(reply="Gün başına 2,5 TL ödenir.")
    stream = rag.stream_answer("Gecikme ücreti ne kadar?")
    assert stream.context_hits == [P2, P3, P1]  # kaynaklar akıştan önce hazır
    assert stream.result is None
    text = "".join(stream)
    assert text.strip() == "Gün başına 2,5 TL ödenir."
    assert client.calls[0]["stream"] is True
    assert stream.result.found
    assert stream.result.cited == [P3]
    assert stream.result.pages == [(SRC, 3)]


def test_stream_without_hits_yields_not_found():
    rag, _, client = make(hits=())
    stream = rag.stream_answer("soru")
    assert "".join(stream) == RAG_NOT_FOUND
    assert stream.result.found is False and client.calls == []


def test_stream_errors_raise_on_first_chunk():
    rag = Retriever(FakeIndex([P2]), FakeClient(fail=True))
    stream = rag.stream_answer("soru")  # arama hemen yapılır, hata yok
    with pytest.raises(OllamaConnectionError):
        next(iter(stream))


def test_stream_empty_question_raises_immediately():
    rag, _, _ = make()
    with pytest.raises(EmptyQuestionError):
        rag.stream_answer(" ")


# ---- "bulunamadı" tespiti (gerçek model cevaplarından örnekler dahil)
@pytest.mark.parametrize(
    "answer",
    [
        RAG_NOT_FOUND,
        "Bu bilgi dokümanda bulunamadı",
        "  bu bilgi DOKÜMANDA BULUNAMADI.  ",
        "Dokümanda bu konuyla ilgili bilgi bulunamadı.",
        "Bağlamda bu bilgi yer almıyor.",
        "Metinde bu bilgi geçmiyor.",
        "",
    ],
)
def test_is_not_found_true(answer):
    assert is_not_found(answer)


@pytest.mark.parametrize(
    "answer",
    [
        "Lisans öğrencileri aynı anda 6 kitabı 21 gün süreyle ödünç alabilir.",
        "Birinci katındadır.",
        "Bulunamadı diye bir kitap yok; ödünç süresi 21 gündür.",  # "doküman" geçmiyor
        # uzun ve asıl cevabı içeren metinde kalıp geçse de cevap kabul edilir
        "Ücret dokümanda bulunamadı ama gecikme için gün başına 2,5 TL ödenir. " + "Ayrıntı. " * 20,
    ],
)
def test_is_not_found_false(answer):
    assert not is_not_found(answer)


# ---- asıl kaynak seçimi
def test_cited_prefers_chunk_with_answer_specific_numbers():
    q = "Kütüphane hafta sonu hangi saatlerde açık?"
    assert cited_hits(q, "Hafta sonu 10.00 ile 20.00 arası açıktır.", [P2, P3, P1]) == [P1]


def test_cited_ignores_words_that_come_from_question():
    # "kitap" ve "ödünç" soruda da var; ayırt edici olan "2,5 TL"
    q = "Kitap ödünç alıp geç getirirsem ne olur?"
    assert cited_hits(q, "Kitap için gün başına 2,5 TL ödersiniz.", [P2, P1, P3]) == [P3]


def test_cited_handles_turkish_suffixes():
    # "kitabı/kitaplar" farklı ek alır; ilk 5 harf ("kitab"/"kitap") yerine sayılar belirleyici
    assert cited_hits("Kaç tane?", "Altı (6) kitap, 21 gün.", [P1, P2]) == [P2]


def test_cited_falls_back_to_most_similar_and_keeps_ties():
    assert cited_hits("soru", "Evet.", [P2, P3]) == [P2]
    assert cited_hits("soru", "x", []) == []
    twin = SearchHit(P2.text, SRC, 5, 9, 0.5)
    assert cited_hits("Kaç?", "6 kitap 21 gün", [P2, twin, P1]) == [P2, twin]


def test_source_label():
    assert source_label(P3) == f"{SRC} · s.3"
    assert source_label(TXT) == "notlar.txt"


# ---- uçtan uca: gerçek ChromaDB + örnek PDF (embedding sahte)
@pytest.fixture(scope="module")
def sample_index(tmp_path_factory):
    index = DocumentIndex(tmp_path_factory.mktemp("chroma"), embedder=BagOfWordsEmbedder())
    index.add_document(SAMPLE_PDF)
    return index


@pytest.mark.parametrize(
    "question, reply, page",
    [
        ("Gecikme ücreti gün başına kaç TL?", "Gün başına 2,5 TL gecikme ücreti uygulanır.", 3),
        ("Selvi-Misafir kablosuz ağında oturum süresi kaç saat?", "Oturum süresi 4 saattir.", 4),
        ("Lisans öğrencileri en fazla kaç kitap ödünç alabilir?", "En fazla 6 kitabı 21 gün süreyle alabilir.", 2),
    ],
)
def test_end_to_end_with_sample_pdf_shows_right_page(sample_index, question, reply, page):
    client = FakeClient(reply)
    ans = Retriever(sample_index, client).answer(question)
    assert ans.found
    assert (SRC, page) in [(h.source, h.page) for h in ans.hits]
    assert ans.pages == [(SRC, page)]
    assert f"s.{page}]" in client.calls[0]["messages"][1]["content"]


@pytest.mark.parametrize("streaming", [False, True])
def test_late_return_wording_uses_document_terms_and_keeps_the_question(streaming):
    question = "Kitabı geç getirirsem ne kadar ceza öderim?"
    expected_query = "Süresi içinde iade edilmeyen bir kitap için günlük gecikme ücreti ne kadar?"
    rag, index, client = make(reply="Gecikme ücreti gün başına 2,5 TL.", hits=(P3,))

    if streaming:
        stream = rag.stream_answer(question)
        assert "2,5 TL" in "".join(stream)
        answer = stream.result
    else:
        answer = rag.answer(question)

    assert index.calls[0][0] == expected_query
    assert f"Soru: {expected_query}" in client.calls[0]["messages"][1]["content"]
    assert answer.question == question
    assert answer.pages == [(SRC, 3)]


@pytest.mark.parametrize(
    "question",
    [
        "Rezerv kitabı geç iade edersem ne kadar ceza öderim?",
        "Kitabı geç getirirsem 8 gün için ne kadar ceza öderim?",
        "Kitabı geç getirirsem cezayı hangi banka hesabına yatırırım?",
    ],
)
def test_specific_questions_keep_their_original_wording(question):
    rag, index, client = make(reply=RAG_NOT_FOUND)
    answer = rag.answer(question)

    assert index.calls[0][0] == question
    assert f"Soru: {question}" in client.calls[0]["messages"][1]["content"]
    assert not answer.found
    assert answer.pages == []
