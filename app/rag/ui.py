"""Belge yükleme ve kaynakların Streamlit arayüzünde gösterilmesi."""

import math

import streamlit as st
from chromadb.errors import ChromaError

from app.history import CHARS_PER_TOKEN, DEFAULT_CONTEXT_LENGTH, DEFAULT_REPLY_RESERVE, count_tokens
from app.llm_client import LLMClient, LLMError
from app.metrics import Metrics, format_metrics
from app.prompts import build_rag_messages
from app.rag.indexer import DocumentIndex, IndexerError
from app.rag.loader import CHUNK_SIZE, DocumentError
from app.rag.questions import include_question_context
from app.rag.retriever import Retriever, source_label
from app.stop import record_chunks


@st.cache_resource
def get_document_index(host):
    return DocumentIndex(client=LLMClient(host=host))


def index_uploads(index, files):
    progress = st.progress(0, text="Belgeler indeksleniyor…")
    for number, uploaded in enumerate(files, start=1):
        progress.progress((number - 1) / len(files), text=f"Belgeler indeksleniyor ({number}/{len(files)})")
        try:
            result = index.add_document(uploaded)
        except (DocumentError, IndexerError, LLMError, ChromaError, OSError) as exc:
            st.error(f"{uploaded.name} indekslenemedi. {exc}")
            continue

        if result.status == "duplicate":
            st.info(f"{result.source} zaten {result.duplicate_of} adıyla indekslenmiş.")
        elif result.status == "unchanged":
            st.info(f"{result.source} zaten indekslenmiş.")
        else:
            st.success(f"{result.source} indekslendi.")
    progress.empty()


def document_sidebar(client):
    with st.sidebar:
        files = st.file_uploader(
            "PDF veya TXT yükleyin",
            type=["pdf", "txt"],
            accept_multiple_files=True,
        )
        index_requested = st.button("Belgeleri indeksle", disabled=not files)
        try:
            index = get_document_index(client.host)
            if index_requested:
                index_uploads(index, files)
            documents = index.list_documents()
        except (IndexerError, ChromaError, OSError) as exc:
            st.error(f"Belge indeksi açılamadı. {exc}")
            return None

        if not documents:
            st.info("Soru sormak için bir belge yükleyip indeksleyin.")
            return None

        with st.expander(f"İndekslenen belgeler ({len(documents)})"):
            for document in documents:
                st.text(document.source)
        return index


def stream_document_answer(index, client, question, model, *, history=(), options=None):
    """`options`: kenar çubuğundan gelen max_tokens / temperature (#9); verilmezse varsayılanlar."""
    question = include_question_context(question, history)
    options = {"max_tokens": DEFAULT_REPLY_RESERVE, **(options or {})}
    # Bir belge parçası ve kaynak başlığı için yer ayır.
    document_tokens = math.ceil(2 * CHUNK_SIZE / CHARS_PER_TOKEN)
    prompt_tokens = count_tokens(build_rag_messages(question, ""))
    if prompt_tokens + document_tokens > DEFAULT_CONTEXT_LENGTH - options["max_tokens"]:
        st.error("Soru belge bağlam penceresine sığmıyor. Daha kısa bir soru yazın.")
        return None
    with st.spinner("Belgeler aranıyor ve yanıt hazırlanıyor…"):
        stream = Retriever(index, client).stream_answer(
            question,
            model=model,
            options=options,
        )
        content = st.write_stream(record_chunks(stream))

    if not content.strip():
        st.error("Model boş bir yanıt verdi. Soruyu yeniden gönderebilirsiniz.")
        return None

    result = stream.result
    sources = {}
    for hit in result.cited:
        sources.setdefault((hit.source, hit.page), (source_label(hit), hit.preview()))

    return {
        "role": "assistant",
        "content": content,
        "metrics": format_metrics(Metrics.from_stats(result.stats), detailed=True) if result.stats else None,
        "sources": list(sources.values()),
    }
