from pathlib import Path

import pytest

from app.config import PROJECT_ROOT, ConfigError, Settings, load_settings

NO_FILE = "olmayan-dosya.yaml"


def write(tmp_path: Path, text: str, name: str = "config.yaml") -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_defaults_without_files_or_env(tmp_path):
    assert load_settings(tmp_path / NO_FILE, env={}) == Settings()


def test_default_host_is_ipv4_loopback():
    # "localhost" Windows'ta önce IPv6'yı (::1) dener; Ollama orada dinlemediği için her
    # bağlantı ~2 sn gecikir (#25). Varsayılan adres bu yüzden 127.0.0.1 olmalı.
    assert Settings().ollama_host == "http://127.0.0.1:11434"


def test_yaml_overrides_defaults(tmp_path):
    path = write(tmp_path, "model: gemma2:2b\ntemperature: 0.3\nmax_tokens: 512\n")
    s = load_settings(path, env={})
    assert (s.model, s.temperature, s.max_tokens) == ("gemma2:2b", 0.3, 512)
    assert s.ollama_host == Settings().ollama_host  # yazılmayanlar varsayılan kalır


def test_env_overrides_yaml(tmp_path):
    path = write(tmp_path, "model: gemma2:2b\ncontext_length: 2048\n")
    env = {"CHATBOT_MODEL": "llama3.2:3b", "CHATBOT_CONTEXT_LENGTH": "8192", "OLLAMA_HOST": "http://pc:11434"}
    s = load_settings(path, env=env)
    assert (s.model, s.context_length, s.ollama_host) == ("llama3.2:3b", 8192, "http://pc:11434")
    assert isinstance(s.context_length, int)


def test_empty_env_values_are_ignored(tmp_path):
    path = write(tmp_path, "model: gemma2:2b\n")
    assert load_settings(path, env={"CHATBOT_MODEL": "  "}).model == "gemma2:2b"


def test_dotenv_file_is_read_and_real_env_wins(tmp_path, monkeypatch):
    env_file = write(tmp_path, "CHATBOT_MODEL=gemma2:2b\nCHATBOT_TIMEOUT=30\n", name=".env")
    monkeypatch.setenv("CHATBOT_MODEL", "llama3.2:3b")
    monkeypatch.delenv("CHATBOT_CONFIG", raising=False)
    s = load_settings(tmp_path / NO_FILE, env_file=env_file)
    assert s.model == "llama3.2:3b"
    assert s.timeout == 30.0


def test_config_path_can_come_from_env(tmp_path):
    path = write(tmp_path, "embed_model: baska-embed\n", name="ozel.yaml")
    assert load_settings(env={"CHATBOT_CONFIG": str(path)}).embed_model == "baska-embed"


def test_temperature_can_be_null(tmp_path):
    path = write(tmp_path, "temperature: null\n")
    assert load_settings(path, env={}).temperature is None
    assert load_settings(path, env={"CHATBOT_TEMPERATURE": "0"}).temperature == 0.0


def test_empty_yaml_is_allowed(tmp_path):
    assert load_settings(write(tmp_path, "# sadece yorum\n"), env={}) == Settings()


@pytest.mark.parametrize(
    "text, message",
    [
        ("modle: qwen\n", "bilinmeyen ayar: modle"),
        ("max_tokens: cok\n", "sayı olmalı"),
        ("max_tokens: 10.5\n", "tam sayı"),
        ("max_tokens: true\n", "sayı olmalı"),
        ("model: null\n", "boş bırakılamaz"),
        ("temperature: 5\n", "0 ile 2"),
        ("ollama_host: localhost:11434\n", "http://"),
        ("max_tokens: 4096\ncontext_length: 4096\n", "küçük olmalı"),
        ("- liste\n", "anahtar: değer"),
        ("model: [kapanmayan\n", "YAML hatası"),
    ],
)
def test_invalid_yaml_gives_clear_error(tmp_path, text, message):
    with pytest.raises(ConfigError, match=message):
        load_settings(write(tmp_path, text), env={})


def test_invalid_env_value_names_the_variable(tmp_path):
    with pytest.raises(ConfigError, match="CHATBOT_MAX_TOKENS"):
        load_settings(tmp_path / NO_FILE, env={"CHATBOT_MAX_TOKENS": "bin"})


def test_example_yaml_is_valid_and_matches_defaults():
    assert load_settings(PROJECT_ROOT / "config.example.yaml", env={}) == Settings()


def test_example_env_lists_every_variable():
    from app.config import CONFIG_PATH_VAR, ENV_VARS

    text = (PROJECT_ROOT / ".env.example").read_text(encoding="utf-8")
    for var in [*ENV_VARS, CONFIG_PATH_VAR]:
        assert f"{var}=" in text


def test_modules_use_settings():
    from app import history, llm_client
    from app.config import settings
    from app.rag import indexer

    assert llm_client.DEFAULT_MODEL == settings.model
    assert llm_client.DEFAULT_HOST == settings.ollama_host
    assert llm_client.DEFAULT_EMBED_MODEL == settings.embed_model
    assert history.DEFAULT_CONTEXT_LENGTH == settings.context_length
    assert history.DEFAULT_REPLY_RESERVE == settings.max_tokens
    assert indexer.DEFAULT_DB_DIR == settings.chroma_dir
