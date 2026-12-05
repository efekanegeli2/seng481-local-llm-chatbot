"""Streamlit giriş noktası. Çalıştırma: streamlit run app/main.py."""

import sys
from pathlib import Path

import streamlit as st

project_root = str(Path(__file__).resolve().parents[1])
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from app.history import DEFAULT_CONTEXT_LENGTH, DEFAULT_REPLY_RESERVE, fit_to_context  # noqa: E402
from app.llm_client import DEFAULT_MODEL, LLMClient, LLMError  # noqa: E402
from app.metrics import Metrics, format_metrics  # noqa: E402
from app.prompts import build_messages  # noqa: E402


def render_answer_details(message):
    if metrics := message.get("metrics"):
        st.caption(metrics)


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

    options = {"context_length": DEFAULT_CONTEXT_LENGTH, "max_tokens": DEFAULT_REPLY_RESERVE}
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


def clear_chat():
    st.session_state.messages = []


def main():
    st.set_page_config(page_title="Yerel LLM Chatbot", page_icon="💬")
    st.title("Yerel LLM Chatbot")
    st.sidebar.header("Sohbet")
    st.sidebar.button("Yeni sohbet", on_click=clear_chat)

    if "messages" not in st.session_state:
        st.session_state.messages = []
    messages = st.session_state.messages

    for message in messages:
        render_message(message)

    prompt = (st.chat_input("Mesajınızı yazın") or "").strip()
    if not prompt:
        return

    user_message = {"role": "user", "content": prompt}
    render_message(user_message)
    with st.chat_message("assistant"):
        try:
            answer = answer_chat(LLMClient(), [*messages, user_message], DEFAULT_MODEL)
        except LLMError as exc:
            st.error(str(exc))
            return
        if answer is not None:
            messages.extend((user_message, answer))
            render_answer_details(answer)


if __name__ == "__main__":
    main()
