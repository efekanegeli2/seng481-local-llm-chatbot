"""Hata durumları ve kullanıcı deneyimi (#18). Ollama gerekmez."""

from pathlib import Path
from types import SimpleNamespace

import ollama
import pytest
from streamlit.testing.v1 import AppTest

from app import stop, storage
from app.config import settings

APP_PATH = Path(__file__).resolve().parents[1] / "app" / "main.py"


def open_app() -> AppTest:
    return AppTest.from_file(str(APP_PATH), default_timeout=30).run()


def install(monkeypatch, chat=None, list_models=None):
    def unavailable(**_):
        raise ConnectionError("kapalı")

    client = SimpleNamespace(chat=chat or unavailable, list=list_models or unavailable)
    monkeypatch.setattr("app.llm_client.ollama.Client", lambda **_: client)


def test_ollama_down_shows_instructions_instead_of_a_traceback(monkeypatch):
    install(monkeypatch)  # hem list hem chat ConnectionError verir
    app = open_app()

    assert not app.exception
    assert any("ollama serve" in w.value for w in app.warning)
    assert app.title[0].value.endswith("Yerel LLM Chatbot")
    assert app.chat_input  # sayfa açık, yazılabilir

    app.chat_input[0].set_value("Merhaba").run()
    assert not app.exception
    assert "ollama serve" in app.error[0].value
    assert not app.session_state.messages


def test_running_ollama_shows_no_warning_and_a_welcome_message(monkeypatch):
    def chat(**_):
        yield SimpleNamespace(message=SimpleNamespace(content="Selam"), eval_count=1, eval_duration=1)

    install(monkeypatch, chat=chat, list_models=lambda: SimpleNamespace(models=[SimpleNamespace(model=settings.model)]))
    app = open_app()

    assert not app.warning
    assert "Merhaba" in app.info[0].value
    app.chat_input[0].set_value("Selam").run()
    assert not app.exception
    assert not [i for i in app.info if "Merhaba" in i.value]  # ilk mesajdan sonra karşılama kalkar


def test_missing_model_error_suggests_ollama_pull(monkeypatch):
    def chat(**_):
        raise ollama.ResponseError("model not found", 404)

    install(monkeypatch, chat=chat, list_models=lambda: SimpleNamespace(models=[SimpleNamespace(model=settings.model)]))
    app = open_app()
    app.chat_input[0].set_value("Merhaba").run()

    assert not app.exception
    assert f"ollama pull {settings.model}" in app.error[0].value
    assert not app.session_state.messages


def test_no_installed_model_suggests_ollama_pull(monkeypatch):
    install(monkeypatch, list_models=lambda: SimpleNamespace(models=[]))
    app = open_app()

    assert not app.exception
    assert any(f"ollama pull {settings.model}" in w.value for w in app.sidebar.warning)


def test_blank_message_is_ignored(monkeypatch):
    calls = []

    def chat(**kwargs):
        calls.append(kwargs)
        yield SimpleNamespace(message=SimpleNamespace(content="x"), eval_count=1, eval_duration=1)

    install(monkeypatch, chat=chat, list_models=lambda: SimpleNamespace(models=[SimpleNamespace(model=settings.model)]))
    app = open_app()
    app.chat_input[0].set_value("   \n ").run()

    assert not app.exception
    assert not calls and not app.session_state.messages


def test_overlong_message_is_rejected_with_a_message(monkeypatch):
    calls = []

    def chat(**kwargs):
        calls.append(kwargs)
        yield SimpleNamespace(message=SimpleNamespace(content="x"), eval_count=1, eval_duration=1)

    install(monkeypatch, chat=chat, list_models=lambda: SimpleNamespace(models=[SimpleNamespace(model=settings.model)]))
    app = open_app()
    app.chat_input[0].set_value("Çok uzun bir mesaj. " * 2000).run()

    assert not app.exception
    assert "bağlam penceresine sığmıyor" in app.error[0].value
    assert not calls and not app.session_state.messages


def test_stop_button_is_gone_after_the_answer_finishes(monkeypatch):
    def chat(**_):
        yield SimpleNamespace(message=SimpleNamespace(content="Bitti"), eval_count=1, eval_duration=1)

    install(monkeypatch, chat=chat, list_models=lambda: SimpleNamespace(models=[SimpleNamespace(model=settings.model)]))
    app = open_app()
    app.chat_input[0].set_value("Merhaba").run()

    assert not app.exception
    assert not [b for b in app.button if b.key == "stop-generation"]


@pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")  # sahte kesinti betik iş parçacığında yükselir
def test_stopping_keeps_the_partial_answer_and_the_question(monkeypatch):
    """Üretim sırasında betik kesilirse (Streamlit'te BaseException) gelen kısmi cevap bir sonraki çalıştırmada eklenir."""

    class Interrupted(BaseException):
        pass

    def chat(**_):
        yield SimpleNamespace(message=SimpleNamespace(content="Yarım "), eval_count=1, eval_duration=1)
        yield SimpleNamespace(message=SimpleNamespace(content="cevap"), eval_count=1, eval_duration=1)
        raise Interrupted()

    install(monkeypatch, chat=chat, list_models=lambda: SimpleNamespace(models=[SimpleNamespace(model=settings.model)]))
    app = open_app()
    app.chat_input[0].set_value("Uzun bir şey anlat").run()
    app.run()  # Durdur düğmesi de böyle yeni bir çalıştırma başlatır

    saved = app.session_state.messages
    assert [m["content"] for m in saved] == ["Uzun bir şey anlat", "Yarım cevap"]
    assert saved[1]["metrics"] == stop.STOPPED_NOTE
    assert [m.name for m in app.chat_message] == ["user", "assistant"]
    app.run()
    assert len(app.session_state.messages) == 2  # tek seferlik: tekrar eklenmez


class _Interrupted(BaseException):
    pass


def _interruptible_app(monkeypatch):
    """"DUR" ile başlayan sorularda cevap yarıda kesilir."""

    def chat(*, messages, **_):
        stops = messages[-1]["content"].startswith("DUR")
        yield SimpleNamespace(message=SimpleNamespace(content="Yarım" if stops else "Tamam"), eval_count=1, eval_duration=1)
        if stops:
            raise _Interrupted()

    install(monkeypatch, chat=chat, list_models=lambda: SimpleNamespace(models=[SimpleNamespace(model=settings.model)]))
    return open_app()


def _click(app, label):
    next(b for b in app.sidebar.button if b.label == label).click().run()


def _contents(messages):
    return [m["content"] for m in messages]


def _stored():
    """Veritabanındaki sohbetler: başlık -> mesajlar."""
    store = storage.ChatStore()
    return {c.title: _contents(store.load_messages(c.id)) for c in store.list_conversations()}


interrupts = pytest.mark.filterwarnings("ignore::pytest.PytestUnhandledThreadExceptionWarning")


@interrupts
def test_new_chat_during_the_first_answer_keeps_it_out_of_the_new_chat(monkeypatch):
    app = _interruptible_app(monkeypatch)
    app.chat_input[0].set_value("DUR ilk").run()
    _click(app, "Yeni sohbet")

    assert not app.exception
    assert app.session_state.messages == []
    assert _stored() == {"DUR ilk": ["DUR ilk", "Yarım"]}

    app.chat_input[0].set_value("Başka").run()
    assert _stored() == {"DUR ilk": ["DUR ilk", "Yarım"], "Başka": ["Başka", "Tamam"]}


@interrupts
def test_opening_another_chat_during_an_answer_saves_it_to_the_original_chat(monkeypatch):
    app = _interruptible_app(monkeypatch)
    app.chat_input[0].set_value("A sohbeti").run()
    _click(app, "Yeni sohbet")
    app.chat_input[0].set_value("B sohbeti").run()
    app.chat_input[0].set_value("DUR B için").run()
    _click(app, "A sohbeti")

    assert not app.exception
    assert _contents(app.session_state.messages) == ["A sohbeti", "Tamam"]
    assert _stored() == {
        "A sohbeti": ["A sohbeti", "Tamam"],
        "B sohbeti": ["B sohbeti", "Tamam", "DUR B için", "Yarım"],
    }


@interrupts
def test_reopening_the_same_chat_during_an_answer_shows_the_partial_answer(monkeypatch):
    app = _interruptible_app(monkeypatch)
    app.chat_input[0].set_value("A sohbeti").run()
    app.chat_input[0].set_value("DUR devam").run()
    _click(app, "A sohbeti")

    expected = ["A sohbeti", "Tamam", "DUR devam", "Yarım"]
    assert _contents(app.session_state.messages) == expected
    assert _stored() == {"A sohbeti": expected}


@interrupts
def test_deleting_the_chat_during_an_answer_does_not_bring_it_back(monkeypatch):
    app = _interruptible_app(monkeypatch)
    app.chat_input[0].set_value("A sohbeti").run()
    app.chat_input[0].set_value("DUR devam").run()
    _click(app, "Sohbeti sil")

    assert not app.exception
    assert app.session_state.messages == []
    assert _stored() == {}


def test_a_failed_answer_is_not_recovered_as_stopped(monkeypatch):
    def chat(**_):
        yield SimpleNamespace(message=SimpleNamespace(content="Başladı"), eval_count=1, eval_duration=1)
        raise ConnectionError("koptu")

    install(monkeypatch, chat=chat, list_models=lambda: SimpleNamespace(models=[SimpleNamespace(model=settings.model)]))
    app = open_app()
    app.chat_input[0].set_value("Merhaba").run()
    assert "ollama serve" in app.error[0].value
    app.run()

    assert not app.exception
    assert not app.session_state.messages  # yarım kalan "Başladı" metni sohbete eklenmedi


def test_stop_helpers():
    assert stop.stopped_answer("Yarım") == {"role": "assistant", "content": "Yarım", "metrics": stop.STOPPED_NOTE}
    assert stop.stopped_answer("  ") == {"role": "assistant", "content": stop.NO_ANSWER_TEXT, "metrics": stop.STOPPED_NOTE}


@interrupts
def test_stopping_before_the_first_chunk_keeps_the_question(monkeypatch):
    def chat(**_):
        raise _Interrupted()
        yield  # noqa: B901 (üreteç olsun)

    install(monkeypatch, chat=chat, list_models=lambda: SimpleNamespace(models=[SimpleNamespace(model=settings.model)]))
    app = open_app()
    app.chat_input[0].set_value("Hemen durdur").run()
    app.run()

    assert not app.exception
    assert _contents(app.session_state.messages) == ["Hemen durdur", stop.NO_ANSWER_TEXT]
    assert _stored() == {"Hemen durdur": ["Hemen durdur", stop.NO_ANSWER_TEXT]}


def test_an_unexpected_error_is_not_recovered_as_a_stopped_turn(monkeypatch):
    def chat(**_):
        yield SimpleNamespace(message=SimpleNamespace(content="Başladı"), eval_count=1, eval_duration=1)
        raise ValueError("beklenmedik")

    install(monkeypatch, chat=chat, list_models=lambda: SimpleNamespace(models=[SimpleNamespace(model=settings.model)]))
    app = open_app()
    app.chat_input[0].set_value("Merhaba").run()
    assert app.exception  # hata ekranda görünür
    app.run()

    assert not app.session_state.messages
