"""Streamlit giriş noktası. Çalıştırma: `streamlit run app/main.py`

Sorumlu: #6 (temel arayüz), #8 (entegrasyon), #9 (kenar çubuğu), #17 (RAG arayüzü), #18 (hata durumları)
"""

import streamlit as st

st.set_page_config(page_title="Yerel LLM Chatbot", page_icon="💬")
st.title("💬 Yerel LLM Chatbot")
st.info("İskelet hazır. Sohbet arayüzü #6 ile gelecek.")
