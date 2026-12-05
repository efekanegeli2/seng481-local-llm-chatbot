"""Streamlit sohbet arayüzü."""

import streamlit as st


st.set_page_config(page_title="Yerel LLM Chatbot", page_icon="💬")
st.title("Yerel LLM Chatbot")
st.sidebar.header("Sohbet")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Mesajınızı yazın"):
    prompt = prompt.strip()
    if prompt:
        reply = f"Deneme yanıtı: {prompt}"
        for role, content in (("user", prompt), ("assistant", reply)):
            st.session_state.messages.append({"role": role, "content": content})
            with st.chat_message(role):
                st.markdown(content)
