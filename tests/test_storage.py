import sqlite3

import pytest

from app.storage import (
    DEFAULT_TITLE,
    ChatStore,
    ConversationNotFoundError,
    StorageError,
    make_title,
)

TURN = [
    {"role": "user", "content": "Kütüphane kaçta kapanıyor?"},
    {"role": "assistant", "content": "22.00'de.", "metrics": "qwen2.5:3b · 1.2 sn · 24 tok/s"},
]


@pytest.fixture
def store(tmp_path):
    return ChatStore(tmp_path / "gecmis.db")


def test_save_and_load_roundtrip(store):
    conv = store.create_conversation(TURN[0]["content"])
    store.add_messages(conv, TURN)
    assert store.load_messages(conv) == TURN


def test_sources_survive_roundtrip_as_tuples(store):
    answer = {"role": "assistant", "content": "Bkz. sayfa 3", "sources": [("yonerge.pdf · s.3", "Gecikme…")]}
    conv = store.create_conversation("soru", mode="document")
    store.add_messages(conv, [{"role": "user", "content": "soru"}, answer])
    loaded = store.load_messages(conv)[1]
    assert loaded["sources"] == [("yonerge.pdf · s.3", "Gecikme…")]
    assert "metrics" not in loaded


def test_data_persists_after_reopening(tmp_path):
    path = tmp_path / "gecmis.db"
    first = ChatStore(path)
    conv = first.create_conversation("Merhaba")
    first.add_messages(conv, TURN)

    reopened = ChatStore(path)  # uygulama yeniden başlatıldı
    assert [c.title for c in reopened.list_conversations()] == ["Merhaba"]
    assert reopened.load_messages(conv) == TURN
    reopened.add_messages(conv, [{"role": "user", "content": "Devam"}])
    assert len(reopened.load_messages(conv)) == 3


def test_list_is_newest_first_and_filtered_by_mode(store):
    a = store.create_conversation("A")
    b = store.create_conversation("B")
    d = store.create_conversation("D", mode="document")
    store.add_messages(a, TURN)  # A en son güncellendi

    assert [c.id for c in store.list_conversations("chat")] == [a, b]
    assert [c.id for c in store.list_conversations("document")] == [d]
    assert {c.id for c in store.list_conversations()} == {a, b, d}
    assert store.get_conversation(a).message_count == 2


def test_rename(store):
    conv = store.create_conversation("eski")
    store.rename_conversation(conv, "  Yeni   başlık ")
    assert store.get_conversation(conv).title == "Yeni başlık"
    with pytest.raises(ValueError):
        store.rename_conversation(conv, "   ")
    with pytest.raises(ConversationNotFoundError):
        store.rename_conversation(999, "x")


def test_delete_removes_messages_too(store):
    conv = store.create_conversation("silinecek")
    store.add_messages(conv, TURN)
    keep = store.create_conversation("kalacak")
    store.delete_conversation(conv)
    store.delete_conversation(conv)  # ikinci kez silmek hata vermez

    assert [c.id for c in store.list_conversations()] == [keep]
    with pytest.raises(ConversationNotFoundError):
        store.load_messages(conv)
    with sqlite3.connect(store.path) as db:
        assert db.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 0


def test_adding_to_missing_conversation_fails_and_writes_nothing(store):
    with pytest.raises(ConversationNotFoundError):
        store.add_messages(42, TURN)
    with sqlite3.connect(store.path) as db:
        assert db.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 0


def test_invalid_role_rolls_back_whole_turn(store):
    conv = store.create_conversation("x")
    with pytest.raises(StorageError):
        store.add_messages(conv, [{"role": "user", "content": "ok"}, {"role": "robot", "content": "?"}])
    assert store.load_messages(conv) == []


def test_invalid_mode(store):
    with pytest.raises(ValueError):
        store.create_conversation("x", mode="baska")


def test_unwritable_location_gives_storage_error(tmp_path):
    blocker = tmp_path / "dosya"
    blocker.write_text("klasör değil")
    with pytest.raises(StorageError):
        ChatStore(blocker / "gecmis.db")


@pytest.mark.parametrize(
    "text, title",
    [
        ("Merhaba", "Merhaba"),
        ("  çok   boşluklu\n mesaj ", "çok boşluklu mesaj"),
        ("", DEFAULT_TITLE),
        ("   ", DEFAULT_TITLE),
        ("Lisans öğrencileri kütüphaneden en fazla kaç kitap ödünç alabilir?", "Lisans öğrencileri kütüphaneden en…"),
        ("a" * 60, "a" * 39 + "…"),
    ],
)
def test_make_title(text, title):
    assert make_title(text) == title
    assert len(make_title(text)) <= 40
