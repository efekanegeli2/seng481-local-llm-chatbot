"""Sohbet arayüzü regresyonları. Ollama sunucusu gerektirmez."""

from pathlib import Path
from types import SimpleNamespace

from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[1] / "app" / "main.py"

# AppTest her .run() için varsayılan 3 sn bekler. İlk çalıştırmada streamlit/chromadb
# importları soğuk diskte bunu aşabildiği için test ara sıra zaman aşımından kalıyordu.
APP_TIMEOUT_S = 30


def open_app() -> AppTest:
    return AppTest.from_file(str(APP_PATH), default_timeout=APP_TIMEOUT_S).run()


def test_streaming_keeps_context_and_clears_it(monkeypatch):
    requests = []

    def chat(*, model, messages, options, stream):
        requests.append(messages)
        assert stream and options["num_ctx"] == 4096
        for token in ("Örnek ", "yanıt"):
            yield SimpleNamespace(
                message=SimpleNamespace(content=token),
                eval_count=2,
                eval_duration=500_000_000,
            )

    monkeypatch.setattr("app.llm_client.ollama.Client", lambda **_: SimpleNamespace(chat=chat))
    app = open_app()
    app.chat_input[0].set_value("İlk soru").run()
    app.chat_input[0].set_value("Takip sorusu").run()

    assert not app.exception
    assert [m.name for m in app.chat_message] == ["user", "assistant", "user", "assistant"]
    assert [m["content"] for m in requests[1][1:]] == ["İlk soru", "Örnek yanıt", "Takip sorusu"]
    assert all("tok/s" in caption.value for caption in app.caption)
    app.button[0].click().run()
    assert not app.chat_message
    assert not app.session_state.messages


def test_connection_error_does_not_store_a_failed_turn(monkeypatch):
    def chat(**_):
        raise ConnectionError("Sunucu kapalı")

    monkeypatch.setattr("app.llm_client.ollama.Client", lambda **_: SimpleNamespace(chat=chat))
    app = open_app()
    app.chat_input[0].set_value("Bir soru").run()

    assert not app.exception
    assert "ollama serve" in app.error[0].value
    assert not app.session_state.messages


def test_document_mode_rejects_an_overlong_question_before_retrieval(monkeypatch):
    monkeypatch.setattr("app.rag.ui.document_sidebar", lambda _: object())

    def unexpected_retrieval(*_, **__):
        raise AssertionError("Bağlama sığmayan soru için arama yapılmamalı")

    monkeypatch.setattr("app.rag.ui.Retriever", unexpected_retrieval)
    app = open_app()
    app.radio[0].set_value("Dokümanla sohbet").run()
    app.chat_input[0].set_value("Yönergeyi açıklar mısınız? " * 350).run()

    assert not app.exception
    assert "bağlam penceresine sığmıyor" in app.error[0].value
    assert not app.session_state.document_messages
