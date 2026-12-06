"""Streamlit giriş noktası. Çalıştırma: streamlit run app/main.py."""

import sys
from pathlib import Path

import streamlit as st

project_root = str(Path(__file__).resolve().parents[1])
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from app import storage  # noqa: E402
from app.config import settings  # noqa: E402
from app.history import DEFAULT_CONTEXT_LENGTH, DEFAULT_REPLY_RESERVE, fit_to_context  # noqa: E402
from app.llm_client import DEFAULT_MODEL, LLMClient, LLMError  # noqa: E402
from app.metrics import Metrics, format_metrics  # noqa: E402
from app.prompts import build_messages  # noqa: E402


def render_answer_details(message):
    if metrics := message.get("metrics"):
        st.caption(metrics)
    if sources := message.get("sources"):
        with st.expander("Kaynaklar"):
            for label, preview in sources:
                st.text(label)
                st.text(preview)


def render_message(message):
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        render_answer_details(message)


def answer_chat(client, messages, model):
    history = [{"role": m["role"], "content": m["content"]} for m in messages]
    context = fit_to_context(build_messages(history))
    if context.tokens > context.budget:
        st.error("Mesaj bağlam penceresine sığmıyor. Daha kısa bir mesaj yazın.")
        return None
    if context.was_trimmed:
        st.caption("Önceki bazı mesajlar modelin bağlam penceresine sığmadı.")

    options = {
        "context_length": DEFAULT_CONTEXT_LENGTH,
        "max_tokens": DEFAULT_REPLY_RESERVE,
        "temperature": settings.temperature,  # None ise gönderilmez (modelin varsayılanı)
    }
    with st.spinner("Düşünüyor…"):
        stream = client.stream_chat(context.messages, model=model, options=options)
        content = st.write_stream(stream)

    if not content.strip():
        st.error("Model boş bir yanıt verdi. Soruyu yeniden gönderebilirsiniz.")
        return None

    return {
        "role": "assistant",
        "content": content,
        "metrics": format_metrics(Metrics.from_stats(stream.result.stats), detailed=True),
    }


# --------------------------------------------------------------------------- sohbet geçmişi (#11)
def conversation_key(history_key):
    """Ekrandaki sohbetin veritabanındaki numarası bu anahtarda tutulur (None: henüz kaydedilmedi)."""
    return f"{history_key}_conversation_id"


def open_store():
    try:
        return storage.ChatStore()
    except storage.StorageError as exc:
        st.sidebar.warning(f"{exc} Sohbetler bu oturumda kaydedilmeyecek.")
        return None


def clear_chat(history_key):
    st.session_state[history_key] = []
    st.session_state[conversation_key(history_key)] = None


def open_conversation(store, history_key, conversation_id):
    try:
        st.session_state[history_key] = store.load_messages(conversation_id)
        st.session_state[conversation_key(history_key)] = conversation_id
    except storage.StorageError as exc:
        st.error(str(exc))


def rename_conversation(store, conversation_id, widget_key):
    try:
        store.rename_conversation(conversation_id, st.session_state.get(widget_key, ""))
    except (ValueError, storage.StorageError) as exc:
        st.error(str(exc))


def delete_conversation(store, history_key, conversation_id):
    try:
        store.delete_conversation(conversation_id)
    except storage.StorageError as exc:
        st.error(str(exc))
        return
    clear_chat(history_key)


def save_turn(store, history_key, mode, messages, turn):
    """Başarılı bir soru-cevap çiftini kaydeder. Yeni sohbet oluşturulduysa True döner."""
    if store is None:
        return False
    key = conversation_key(history_key)
    conversation_id = st.session_state.get(key)
    try:
        if conversation_id is not None:
            try:
                store.add_messages(conversation_id, turn)
                return False
            except storage.ConversationNotFoundError:
                turn = messages  # başka sekmede silinmiş: sohbetin tamamını yeni kayıt olarak yaz
        first_user = next((m["content"] for m in messages if m["role"] == "user"), "")
        conversation_id = store.create_conversation(first_user, mode=mode)
        store.add_messages(conversation_id, turn)
        st.session_state[key] = conversation_id
        return True
    except storage.StorageError as exc:
        st.warning(f"{exc} Cevap ekranda duruyor ama geçmişe eklenmedi.")
        return False


def history_sidebar(store, history_key, mode):
    if store is None:
        return
    try:
        conversations = store.list_conversations(mode)
    except storage.StorageError as exc:
        st.sidebar.warning(str(exc))
        return
    active_id = st.session_state.get(conversation_key(history_key))

    with st.sidebar:
        st.subheader("Geçmiş sohbetler")
        if not conversations:
            st.info("Henüz kayıtlı sohbet yok.")
            return
        for conversation in conversations:
            st.button(
                conversation.title,
                key=f"conversation-{conversation.id}",
                help=f"{conversation.message_count} mesaj",
                type="primary" if conversation.id == active_id else "secondary",
                on_click=open_conversation,
                args=(store, history_key, conversation.id),
            )

        active = next((c for c in conversations if c.id == active_id), None)
        if active is None:
            return
        with st.expander("Bu sohbeti düzenle"):
            widget_key = f"rename-{active.id}"
            st.text_input("Başlık", value=active.title, key=widget_key, max_chars=100)
            st.button("Yeniden adlandır", on_click=rename_conversation, args=(store, active.id, widget_key))
            st.button(
                "Sohbeti sil",
                key=f"delete-{active.id}",
                on_click=delete_conversation,
                args=(store, history_key, active.id),
            )


# --------------------------------------------------------------------------- sayfa
def main():
    st.set_page_config(page_title="Yerel LLM Chatbot", page_icon="💬")
    st.title("Yerel LLM Chatbot")
    st.sidebar.header("Sohbet")
    mode = st.sidebar.radio("Sohbet modu", ("Serbest sohbet", "Dokümanla sohbet"))
    document_mode = mode == "Dokümanla sohbet"
    history_key = "document_messages" if document_mode else "messages"
    store_mode = "document" if document_mode else "chat"
    st.sidebar.button("Yeni sohbet", on_click=clear_chat, args=(history_key,))

    if history_key not in st.session_state:
        st.session_state[history_key] = []
    store = open_store()
    history_sidebar(store, history_key, store_mode)
    messages = st.session_state[history_key]
    client = LLMClient()

    index = None
    if document_mode:
        from chromadb.errors import ChromaError

        from app.rag.indexer import IndexerError
        from app.rag.retriever import RetrieverError
        from app.rag.ui import document_sidebar, stream_document_answer

        index = document_sidebar(client)
        generation_errors = (LLMError, IndexerError, RetrieverError, ChromaError, OSError)
    else:
        generation_errors = (LLMError,)

    for message in messages:
        render_message(message)

    placeholder = "Belgeye bir soru sorun" if document_mode else "Mesajınızı yazın"
    prompt = (
        st.chat_input(placeholder, disabled=document_mode and index is None) or ""
    ).strip()
    if not prompt:
        return

    user_message = {"role": "user", "content": prompt}
    render_message(user_message)
    with st.chat_message("assistant"):
        try:
            if document_mode:
                answer = stream_document_answer(index, client, prompt, DEFAULT_MODEL)
            else:
                answer = answer_chat(client, [*messages, user_message], DEFAULT_MODEL)
        except generation_errors as exc:
            st.error(str(exc))
            return
        if answer is not None:
            messages.extend((user_message, answer))
            render_answer_details(answer)
            if save_turn(store, history_key, store_mode, messages, [user_message, answer]):
                st.rerun()  # yeni sohbet kenar çubuğundaki listede hemen görünsün


if __name__ == "__main__":
    main()
