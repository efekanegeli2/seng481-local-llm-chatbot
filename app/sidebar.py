"""Kenar çubuğu ayarları: model, persona, özel sistem promptu, sıcaklık, cevap uzunluğu. Sorumlu: #9

Örnek:
    cfg = settings_sidebar(client, document_mode=False)     # st.sidebar içinde çizer
    build_messages(history, persona=cfg.persona, custom_prompt=cfg.custom_prompt)
    client.stream_chat(messages, model=cfg.model, options=cfg.options)
"""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from app.config import settings
from app.llm_client import DEFAULT_MODEL, OllamaConnectionError
from app.prompts import DEFAULT_PERSONA, PERSONAS

TEMPERATURE_RANGE = (0.0, 2.0)  # app/config.py doğrulamasıyla aynı
FALLBACK_TEMPERATURE = 0.8  # "Modelin varsayılanı" kapatıldığında kaydırıcının başlangıç değeri
MIN_REPLY_TOKENS = 64
MAX_REPLY_TOKENS = settings.context_length // 2  # bağlamın yarısı hep geçmişe kalsın


@dataclass(frozen=True)
class ChatSettings:
    """Arayüzde seçilen, bir sonraki mesajdan itibaren geçerli ayarlar."""

    model: str
    persona: str = DEFAULT_PERSONA
    custom_prompt: str = ""
    temperature: float | None = None  # None: modelin kendi varsayılanı
    max_tokens: int = settings.max_tokens

    @property
    def options(self) -> dict:
        """LLMClient'a verilecek seçenekler (None olanlar gönderilmez)."""
        return {"max_tokens": self.max_tokens, "temperature": self.temperature}


def chat_models(names) -> list[str]:
    """Sohbet için seçilebilecek modeller: gömme (embedding) modelleri listeden çıkarılır."""
    embed = settings.embed_model.removesuffix(":latest")
    return [n for n in names if "embed" not in n.lower() and n.removesuffix(":latest") != embed]


def available_models(client) -> tuple[list[str], str | None]:
    """(model adları, uyarı). Ollama kapalıysa ya da liste okunamazsa varsayılan modelle devam edilir."""
    try:
        names = chat_models(client.list_models())
    except OllamaConnectionError:
        return [DEFAULT_MODEL], "Model listesi alınamadı (Ollama kapalı); varsayılan model gösteriliyor."
    except Exception as exc:  # liste okunamaması sohbeti engellememeli
        return [DEFAULT_MODEL], f"Model listesi alınamadı, varsayılan model kullanılıyor. ({exc})"
    if not names:
        return [DEFAULT_MODEL], f"Yüklü sohbet modeli bulunamadı. Terminalde `ollama pull {DEFAULT_MODEL}` çalıştırın."
    return names, None


def settings_sidebar(client, document_mode: bool = False) -> ChatSettings:
    """Ayar alanlarını kenar çubuğuna çizer ve seçili değerleri döndürür.

    Doküman modunda persona ve özel prompt gösterilmez: RAG kendi sistem promptunu kullanır.
    """
    with st.sidebar.expander("Model ve davranış ayarları", expanded=True):
        models, warning = available_models(client)
        if warning:
            st.warning(warning)
        default_index = models.index(DEFAULT_MODEL) if DEFAULT_MODEL in models else 0
        model = st.selectbox("Model", models, index=default_index, key="setting_model")

        persona, custom_prompt = DEFAULT_PERSONA, ""
        if not document_mode:
            persona = st.selectbox(
                "Persona",
                list(PERSONAS),
                index=list(PERSONAS).index(DEFAULT_PERSONA),
                format_func=lambda key: PERSONAS[key].label,
                key="setting_persona",
            )
            # st.caption değil: testler ve metrik satırları "app.caption" ile cevap altyazılarını sayıyor.
            st.markdown(f"*{PERSONAS[persona].description}*")
            custom_prompt = st.text_area(
                "Özel sistem promptu",
                placeholder="Doluysa persona yerine bu kullanılır.",
                key="setting_custom_prompt",
                max_chars=2000,
            ).strip()

        use_default_temperature = st.checkbox(
            "Modelin varsayılan sıcaklığını kullan",
            value=settings.temperature is None,
            key="setting_default_temperature",
        )
        temperature_value = st.slider(
            "Sıcaklık",
            *TEMPERATURE_RANGE,
            value=settings.temperature if settings.temperature is not None else FALLBACK_TEMPERATURE,
            step=0.1,
            disabled=use_default_temperature,
            help="Düşük değer daha tutarlı, yüksek değer daha yaratıcı cevaplar verir.",
            key="setting_temperature",
        )
        max_tokens = st.slider(
            "En fazla cevap uzunluğu (token)",
            MIN_REPLY_TOKENS,
            MAX_REPLY_TOKENS,
            value=min(max(settings.max_tokens, MIN_REPLY_TOKENS), MAX_REPLY_TOKENS),
            step=64,
            key="setting_max_tokens",
        )

    return ChatSettings(
        model=model,
        persona=persona,
        custom_prompt=custom_prompt,
        temperature=None if use_default_temperature else float(temperature_value),
        max_tokens=int(max_tokens),
    )
