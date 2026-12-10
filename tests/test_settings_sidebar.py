"""Kenar çubuğu ayarları (#9): model, persona, özel prompt, sıcaklık, cevap uzunluğu. Ollama gerekmez."""

from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

from streamlit.testing.v1 import AppTest

from app.config import settings
from app.prompts import PERSONAS
from app.sidebar import ChatSettings, available_models, chat_models

APP_PATH = Path(__file__).resolve().parents[1] / "app" / "main.py"
INSTALLED = ["gemma2:2b", "nomic-embed-text:latest", "qwen2.5:3b"]


def open_app() -> AppTest:
    return AppTest.from_file(str(APP_PATH), default_timeout=30).run()


def fake_ollama(monkeypatch, installed=INSTALLED):
    """Gönderilen (model, messages, options) çağrılarını kaydeder."""
    calls = []

    def chat(*, model, messages, options, stream):
        calls.append(SimpleNamespace(model=model, messages=messages, options=options))
        yield SimpleNamespace(message=SimpleNamespace(content="Tamam"), eval_count=2, eval_duration=500_000_000)

    def list_models():
        if isinstance(installed, Exception):
            raise installed
        return SimpleNamespace(models=[SimpleNamespace(model=name) for name in installed])

    client = SimpleNamespace(chat=chat, list=list_models)
    monkeypatch.setattr("app.llm_client.ollama.Client", lambda **_: client)
    return calls


def test_defaults_match_the_config(monkeypatch):
    calls = fake_ollama(monkeypatch)
    app = open_app()
    app.chat_input[0].set_value("Merhaba").run()

    assert not app.exception
    call = calls[-1]
    assert call.model == settings.model
    assert call.messages[0] == {"role": "system", "content": PERSONAS["genel"].system_prompt}
    assert call.options["num_predict"] == settings.max_tokens
    assert call.options["num_ctx"] == settings.context_length
    assert ("temperature" in call.options) == (settings.temperature is not None)


def test_model_list_hides_embedding_models_and_selected_model_is_used(monkeypatch):
    calls = fake_ollama(monkeypatch)
    app = open_app()
    assert list(app.selectbox(key="setting_model").options) == ["gemma2:2b", "qwen2.5:3b"]

    app.selectbox(key="setting_model").select("gemma2:2b").run()
    app.chat_input[0].set_value("Merhaba").run()
    assert calls[-1].model == "gemma2:2b"


def test_persona_applies_to_the_next_message_of_the_same_chat(monkeypatch):
    calls = fake_ollama(monkeypatch)
    app = open_app()
    app.chat_input[0].set_value("Birinci").run()
    app.selectbox(key="setting_persona").select("kod").run()
    app.chat_input[0].set_value("İkinci").run()

    assert calls[0].messages[0]["content"] == PERSONAS["genel"].system_prompt
    assert calls[1].messages[0]["content"] == PERSONAS["kod"].system_prompt
    assert [m["content"] for m in calls[1].messages[1:]] == ["Birinci", "Tamam", "İkinci"]  # geçmiş korunur
    assert [m for m in calls[1].messages if m["role"] == "system"] == calls[1].messages[:1]


def test_custom_prompt_replaces_the_persona_and_blank_restores_it(monkeypatch):
    calls = fake_ollama(monkeypatch)
    app = open_app()
    app.text_area(key="setting_custom_prompt").set_value("Sen bir korsansın.").run()
    app.chat_input[0].set_value("Selam").run()
    assert calls[-1].messages[0]["content"] == "Sen bir korsansın."

    app.text_area(key="setting_custom_prompt").set_value("   ").run()
    app.chat_input[0].set_value("Tekrar").run()
    assert calls[-1].messages[0]["content"] == PERSONAS["genel"].system_prompt


def test_temperature_and_reply_length_are_sent_to_the_model(monkeypatch):
    calls = fake_ollama(monkeypatch)
    app = open_app()
    app.checkbox(key="setting_default_temperature").uncheck().run()
    app.slider(key="setting_temperature").set_value(0.3).run()
    app.slider(key="setting_max_tokens").set_value(256).run()
    app.chat_input[0].set_value("Merhaba").run()

    assert not app.exception
    assert calls[-1].options["temperature"] == 0.3
    assert calls[-1].options["num_predict"] == 256


def test_default_temperature_checkbox_sends_no_temperature(monkeypatch):
    calls = fake_ollama(monkeypatch)
    app = open_app()
    app.checkbox(key="setting_default_temperature").check().run()
    app.chat_input[0].set_value("Merhaba").run()
    assert "temperature" not in calls[-1].options


def test_unreadable_model_list_falls_back_to_the_default_model(monkeypatch):
    calls = fake_ollama(monkeypatch, installed=ConnectionError("kapalı"))
    app = open_app()

    assert not app.exception
    assert list(app.selectbox(key="setting_model").options) == [settings.model]
    assert any("Model listesi alınamadı" in w.value for w in app.sidebar.warning)
    app.chat_input[0].set_value("Merhaba").run()
    assert calls[-1].model == settings.model


def test_export_names_the_selected_model_and_persona(monkeypatch):
    import app.export

    fake_ollama(monkeypatch)
    exported = []
    original = app.export.to_markdown

    def recording(messages, info):
        exported.append(info)
        return original(messages, info)

    monkeypatch.setattr(app.export, "to_markdown", recording)
    page = open_app()
    page.selectbox(key="setting_model").select("gemma2:2b").run()
    page.selectbox(key="setting_persona").select("ders").run()
    page.chat_input[0].set_value("Merhaba").run()
    assert (exported[-1].model, exported[-1].persona) == ("gemma2:2b", PERSONAS["ders"].label)

    page.text_area(key="setting_custom_prompt").set_value("Sen bir korsansın.").run()
    assert exported[-1].persona == "Özel sistem promptu"


def test_document_mode_hides_persona_but_keeps_model_and_generation_settings(monkeypatch):
    fake_ollama(monkeypatch)
    monkeypatch.setattr("app.rag.ui.document_sidebar", lambda _: None)
    app = open_app()
    app.radio[0].set_value("Dokümanla sohbet").run()

    assert not app.exception
    keys = {w.key for w in app.sidebar.selectbox}
    assert keys == {"setting_model"}
    assert not app.text_area
    assert app.slider(key="setting_max_tokens")


def test_chat_models_and_available_models_helpers():
    assert chat_models(["a:1b", "nomic-embed-text", "nomic-embed-text:latest", "bge-m3-embed:1"]) == ["a:1b"]

    class Broken:
        def list_models(self):
            raise RuntimeError("boom")

    class Empty:
        def list_models(self):
            return ["nomic-embed-text:latest"]

    names, warning = available_models(Broken())
    assert names == [settings.model] and "boom" in warning
    names, warning = available_models(Empty())
    assert names == [settings.model] and "ollama pull" in warning


def test_chat_settings_options_omit_nothing_but_the_client_drops_none_values():
    cfg = ChatSettings(model="m", temperature=None, max_tokens=200)
    assert cfg.options == {"max_tokens": 200, "temperature": None}


def test_document_mode_keeps_rag_temperature_zero_unless_the_user_sets_one(monkeypatch):
    from app.rag.indexer import SearchHit

    calls = fake_ollama(monkeypatch)
    hit = SearchHit("Lisans öğrencileri 6 kitap alabilir.", "ornek.pdf", 2, 0, 0.9)
    index = SimpleNamespace(search=lambda query, k, source: [hit])
    monkeypatch.setattr("app.rag.ui.document_sidebar", lambda _: index)
    monkeypatch.setattr("app.sidebar.settings", replace(settings, temperature=None))
    app = open_app()
    app.radio[0].set_value("Dokümanla sohbet").run()
    app.chat_input[0].set_value("Kaç kitap alabilirim?").run()
    assert not app.exception
    assert calls[-1].options["temperature"] == 0.0

    app.checkbox(key="setting_default_temperature").uncheck().run()
    app.slider(key="setting_temperature").set_value(0.5).run()
    app.chat_input[0].set_value("Kaç kitap alabilirim?").run()
    assert calls[-1].options["temperature"] == 0.5
