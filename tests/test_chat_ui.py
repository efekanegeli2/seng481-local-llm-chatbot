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


def fake_ollama(monkeypatch, reply="Örnek yanıt"):
    requests = []

    def chat(*, model, messages, options, stream):
        requests.append(messages)
        yield SimpleNamespace(message=SimpleNamespace(content=reply), eval_count=2, eval_duration=500_000_000)

    monkeypatch.setattr("app.llm_client.ollama.Client", lambda **_: SimpleNamespace(chat=chat))
    return requests


def sidebar_button(app, label):
    return next(b for b in app.sidebar.button if b.label == label)


def test_conversation_survives_restart_and_can_be_continued(monkeypatch):
    requests = fake_ollama(monkeypatch)
    app = open_app()
    app.chat_input[0].set_value("Kütüphane kaçta kapanıyor?").run()
    assert not app.exception
    assert sidebar_button(app, "Kütüphane kaçta kapanıyor?")

    restarted = open_app()  # yeni oturum = uygulama yeniden başlatıldı
    assert not restarted.chat_message
    sidebar_button(restarted, "Kütüphane kaçta kapanıyor?").click().run()
    assert [m.name for m in restarted.chat_message] == ["user", "assistant"]
    assert all("tok/s" in caption.value for caption in restarted.caption)

    restarted.chat_input[0].set_value("Hafta sonu da mı?").run()
    assert not restarted.exception
    assert [m["content"] for m in requests[-1][1:]] == [
        "Kütüphane kaçta kapanıyor?",
        "Örnek yanıt",
        "Hafta sonu da mı?",
    ]
    assert len(restarted.session_state.messages) == 4
    titles = [b.label for b in restarted.sidebar.button if b.key and b.key.startswith("conversation-")]
    assert titles == ["Kütüphane kaçta kapanıyor?"]  # aynı sohbete eklendi, yenisi açılmadı


def test_rename_and_delete_conversation(monkeypatch):
    fake_ollama(monkeypatch)
    app = open_app()
    app.chat_input[0].set_value("İlk soru").run()

    app.sidebar.text_input[0].set_value("Kendi başlığım").run()
    sidebar_button(app, "Yeniden adlandır").click().run()
    assert sidebar_button(app, "Kendi başlığım")

    sidebar_button(app, "Sohbeti sil").click().run()
    assert not app.exception
    assert not app.chat_message
    assert not [b for b in app.sidebar.button if b.key and b.key.startswith("conversation-")]


def test_export_buttons_include_the_latest_answer(monkeypatch):
    import app.export

    fake_ollama(monkeypatch)
    exported = []
    original = app.export.to_markdown

    def recording_to_markdown(messages, info):
        exported.append(([m["content"] for m in messages], info))
        return original(messages, info)

    monkeypatch.setattr(app.export, "to_markdown", recording_to_markdown)
    app_test = open_app()
    assert not app_test.get("download_button")  # boş sohbette dışa aktarma yok

    app_test.chat_input[0].set_value("İlk soru").run()
    app_test.chat_input[0].set_value("İkinci soru").run()
    assert not app_test.exception

    labels = [b.proto.label for b in app_test.get("download_button")]
    assert labels == ["Markdown (.md)", "JSON (.json)"]
    contents, info = exported[-1]
    assert contents == ["İlk soru", "Örnek yanıt", "İkinci soru", "Örnek yanıt"]
    assert (info.title, info.mode) == ("İlk soru", "chat")
    assert info.created_at is not None  # kayıtlı sohbetin başlangıç zamanı


def test_connection_error_does_not_store_a_failed_turn(monkeypatch):
    def chat(**_):
        raise ConnectionError("Sunucu kapalı")

    monkeypatch.setattr("app.llm_client.ollama.Client", lambda **_: SimpleNamespace(chat=chat))
    app = open_app()
    app.chat_input[0].set_value("Bir soru").run()

    assert not app.exception
    assert "ollama serve" in app.error[0].value
    assert not app.session_state.messages
    assert "Henüz kayıtlı sohbet yok." in [i.value for i in app.sidebar.info]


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


def test_document_follow_up_uses_its_own_conversation(monkeypatch):
    from app.prompts import RAG_NOT_FOUND
    from app.rag.indexer import SearchHit

    class DocumentIndexStub:
        def __init__(self):
            self.queries = []

        def search(self, query, k, source):
            self.queries.append(query)
            return [SearchHit(
                "Lisans öğrencileri en fazla 6 kitabı 21 gün süreyle ödünç alabilir.",
                "ornek.pdf", 2, 0, 0.9,
            )]

    index = DocumentIndexStub()

    def chat(*, model, messages, options, stream):
        question = messages[-1]["content"].split("</baglam>", 1)[1]
        reply = "En fazla 6 kitap."
        if "Kaç gün?" in question or "kaç gün?" in question:
            reply = "Ödünç süresi 21 gün." if "Lisans öğrencileri" in question else RAG_NOT_FOUND
        elif "müdür" in question:
            reply = RAG_NOT_FOUND
        yield SimpleNamespace(message=SimpleNamespace(content=reply))

    monkeypatch.setattr("app.rag.ui.document_sidebar", lambda _: index)
    monkeypatch.setattr("app.llm_client.ollama.Client", lambda **_: SimpleNamespace(chat=chat))
    app = open_app()
    app.radio[0].set_value("Dokümanla sohbet").run()

    topic = "Lisans öğrencileri kaç kitap ödünç alabilir?"
    app.chat_input[0].set_value(topic).run()
    app.chat_input[0].set_value("Kaç gün?").run()
    assert index.queries[-1] == f"{topic} Peki kaç gün?"
    assert app.session_state.document_messages[-2]["content"] == "Kaç gün?"
    assert "21 gün" in app.session_state.document_messages[-1]["content"]
    assert app.session_state.document_messages[-1]["sources"][0][0] == "ornek.pdf · s.2"

    app.chat_input[0].set_value("Peki kaç gün?").run()
    assert index.queries[-1] == f"{topic} Peki kaç gün?"

    independent = "Kütüphane müdürünün adı nedir?"
    app.chat_input[0].set_value(independent).run()
    assert index.queries[-1] == independent
    assert app.session_state.document_messages[-1]["sources"] == []

    sidebar_button(app, "Yeni sohbet").click().run()
    app.chat_input[0].set_value("Kaç gün?").run()
    assert not app.exception
    assert index.queries[-1] == "Kaç gün?"
    assert app.session_state.document_messages[-1]["content"] == RAG_NOT_FOUND
