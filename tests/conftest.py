import pytest

from app import storage


@pytest.fixture(autouse=True)
def temporary_history_db(tmp_path, monkeypatch):
    """Testler gerçek data/chat_history.db dosyasına dokunmasın; her test boş bir veritabanıyla başlar."""
    path = tmp_path / "chat_history.db"
    monkeypatch.setattr(storage, "DEFAULT_DB_PATH", str(path))
    return path
