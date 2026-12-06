"""SQLite sohbet geçmişi. Sorumlu: #11 (dışa aktarma: #15)

Uygulama kapanınca sohbetler kaybolmasın diye her soru-cevap çifti diske yazılır.
Veritabanı yolu config'ten gelir (settings.history_db, varsayılan data/chat_history.db).

Örnek:
    store = ChatStore()                                   # tabloları gerekirse oluşturur
    conv_id = store.create_conversation("Merhaba, nasılsın?")
    store.add_messages(conv_id, [{"role": "user", "content": "Merhaba, nasılsın?"},
                                 {"role": "assistant", "content": "İyiyim!", "metrics": "..."}])
    store.list_conversations()     # en son güncellenen önce
    store.load_messages(conv_id)   # arayüzün kullandığı sözlük biçiminde
    store.rename_conversation(conv_id, "Selamlaşma")
    store.delete_conversation(conv_id)

Notlar:
  * Her işlem kendi bağlantısını açar: Streamlit her yeniden çalıştırmada farklı bir
    iş parçacığı kullanabildiği için tek bir paylaşılan sqlite3 bağlantısı güvenli değildir.
  * Mesajın "metrics" (metin) ve "sources" (liste, JSON olarak) alanları da saklanır;
    böylece yüklenen sohbet ekranda ilk haliyle görünür.
"""

from __future__ import annotations

import json
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Mapping, Sequence

from app.config import settings

DEFAULT_DB_PATH = settings.history_db
TITLE_MAX_CHARS = 40
DEFAULT_TITLE = "Yeni sohbet"
MODES = ("chat", "document")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    mode        TEXT    NOT NULL DEFAULT 'chat',
    created_at  TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id  INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role             TEXT    NOT NULL CHECK (role IN ('system', 'user', 'assistant')),
    content          TEXT    NOT NULL,
    metrics          TEXT,
    sources          TEXT,
    created_at       TEXT    NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, id);
CREATE INDEX IF NOT EXISTS idx_conversations_updated ON conversations(mode, updated_at);
"""


class StorageError(Exception):
    """Sohbet geçmişi okunamadı ya da yazılamadı."""


class ConversationNotFoundError(StorageError):
    def __init__(self, conversation_id: int):
        super().__init__(f"{conversation_id} numaralı sohbet bulunamadı (silinmiş olabilir).")
        self.conversation_id = conversation_id


@dataclass(frozen=True)
class Conversation:
    id: int
    title: str
    mode: str
    created_at: str
    updated_at: str
    message_count: int = 0


def make_title(text: str, max_chars: int = TITLE_MAX_CHARS) -> str:
    """İlk kullanıcı mesajından kısa bir başlık üretir (kelime ortasından kesmez)."""
    clean = re.sub(r"\s+", " ", text or "").strip()
    if not clean:
        return DEFAULT_TITLE
    if len(clean) <= max_chars:
        return clean
    cut = clean[: max_chars - 1]
    if " " in cut and not clean[max_chars - 1].isspace():
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" .,;:!?-") + "…"


class ChatStore:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path if path is not None else DEFAULT_DB_PATH)
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self._connect() as db:
                db.executescript(_SCHEMA)
        except (OSError, sqlite3.Error) as exc:
            raise StorageError(f"Sohbet geçmişi açılamadı ({self.path}): {exc}") from exc

    # ---- sohbetler
    def create_conversation(self, first_message: str = "", mode: str = "chat") -> int:
        if mode not in MODES:
            raise ValueError(f"Geçersiz sohbet modu: {mode!r}")
        now = _now()
        with self._write() as db:
            cursor = db.execute(
                "INSERT INTO conversations (title, mode, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (make_title(first_message), mode, now, now),
            )
            return int(cursor.lastrowid)

    def list_conversations(self, mode: str | None = None) -> list[Conversation]:
        """En son güncellenen sohbet önce."""
        query = """
            SELECT c.id, c.title, c.mode, c.created_at, c.updated_at, COUNT(m.id)
            FROM conversations c LEFT JOIN messages m ON m.conversation_id = c.id
            {where}
            GROUP BY c.id
            ORDER BY c.updated_at DESC, c.id DESC
        """
        where, params = ("WHERE c.mode = ?", (mode,)) if mode else ("", ())
        with self._read() as db:
            rows = db.execute(query.format(where=where), params).fetchall()
        return [Conversation(*row) for row in rows]

    def get_conversation(self, conversation_id: int) -> Conversation:
        with self._read() as db:
            row = db.execute(
                """SELECT c.id, c.title, c.mode, c.created_at, c.updated_at, COUNT(m.id)
                   FROM conversations c LEFT JOIN messages m ON m.conversation_id = c.id
                   WHERE c.id = ? GROUP BY c.id""",
                (conversation_id,),
            ).fetchone()
        if row is None:
            raise ConversationNotFoundError(conversation_id)
        return Conversation(*row)

    def rename_conversation(self, conversation_id: int, title: str) -> None:
        title = re.sub(r"\s+", " ", title or "").strip()
        if not title:
            raise ValueError("Sohbet başlığı boş olamaz.")
        with self._write() as db:
            cursor = db.execute("UPDATE conversations SET title = ? WHERE id = ?", (title, conversation_id))
        if cursor.rowcount == 0:
            raise ConversationNotFoundError(conversation_id)

    def delete_conversation(self, conversation_id: int) -> None:
        """Sohbeti ve tüm mesajlarını siler. Olmayan sohbet için sessiz geçer."""
        with self._write() as db:
            db.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))

    # ---- mesajlar
    def add_messages(self, conversation_id: int, messages: Sequence[Mapping[str, Any]]) -> None:
        """Mesajları sırayla ekler; hepsi yazılır ya da hiçbiri (tek işlem)."""
        if not messages:
            return
        now = _now()
        rows = [
            (
                conversation_id,
                m["role"],
                m["content"],
                m.get("metrics"),
                json.dumps(m["sources"], ensure_ascii=False) if m.get("sources") else None,
                now,
            )
            for m in messages
        ]
        with self._write() as db:
            if db.execute("SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)).fetchone() is None:
                raise ConversationNotFoundError(conversation_id)
            db.executemany(
                """INSERT INTO messages (conversation_id, role, content, metrics, sources, created_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                rows,
            )
            db.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conversation_id))

    def load_messages(self, conversation_id: int) -> list[dict[str, Any]]:
        """Arayüzün kullandığı biçim: {"role", "content"} + varsa "metrics", "sources"."""
        with self._read() as db:
            if db.execute("SELECT 1 FROM conversations WHERE id = ?", (conversation_id,)).fetchone() is None:
                raise ConversationNotFoundError(conversation_id)
            rows = db.execute(
                "SELECT role, content, metrics, sources FROM messages WHERE conversation_id = ? ORDER BY id",
                (conversation_id,),
            ).fetchall()
        messages = []
        for role, content, metrics, sources in rows:
            message: dict[str, Any] = {"role": role, "content": content}
            if metrics:
                message["metrics"] = metrics
            if sources:
                message["sources"] = [tuple(s) if isinstance(s, list) else s for s in json.loads(sources)]
            messages.append(message)
        return messages

    # ---- bağlantı
    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path, timeout=5)
        db.execute("PRAGMA foreign_keys = ON")
        return db

    @contextmanager
    def _read(self) -> Iterator[sqlite3.Connection]:
        try:
            db = self._connect()
        except sqlite3.Error as exc:
            raise StorageError(f"Sohbet geçmişi okunamadı: {exc}") from exc
        try:
            yield db
        except sqlite3.Error as exc:
            raise StorageError(f"Sohbet geçmişi okunamadı: {exc}") from exc
        finally:
            db.close()

    @contextmanager
    def _write(self) -> Iterator[sqlite3.Connection]:
        try:
            db = self._connect()
        except sqlite3.Error as exc:
            raise StorageError(f"Sohbet kaydedilemedi: {exc}") from exc
        try:
            with db:  # başarılıysa commit, hata olursa rollback
                yield db
        except sqlite3.Error as exc:
            raise StorageError(f"Sohbet kaydedilemedi: {exc}") from exc
        finally:
            db.close()


def _now() -> str:
    # Mikro saniyeli ISO zaman: aynı saniyedeki güncellemeler de doğru sıralanır.
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")
