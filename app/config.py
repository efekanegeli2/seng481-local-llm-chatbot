"""Ayarlar: varsayılanlar + config.yaml + .env. Sorumlu: #4

Model adı, Ollama adresi, temperature, max token gibi ayarlar tek yerden yönetilir.
Öncelik sırası (sondaki kazanır):

  1. Bu dosyadaki varsayılanlar (Settings sınıfı)
  2. config.yaml (proje kökünde; şablon: config.example.yaml)
  3. .env dosyası (proje kökünde; şablon: .env.example)
  4. Gerçek ortam değişkenleri (terminalde `set` / `export` edilenler)

Kullanım:
    from app.config import settings
    client = LLMClient()                       # adres settings.ollama_host'tan gelir
    client.chat(messages, model=settings.model)

Testlerde ya da farklı bir dosyayla:
    s = load_settings("baska.yaml", env={"CHATBOT_MODEL": "gemma2:2b"})
"""

from __future__ import annotations

import os
from dataclasses import dataclass, fields, replace
from pathlib import Path
from typing import Any, Mapping

import yaml
from dotenv import dotenv_values

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = PROJECT_ROOT / "config.yaml"
ENV_PATH = PROJECT_ROOT / ".env"
CONFIG_PATH_VAR = "CHATBOT_CONFIG"  # config.yaml yerine başka bir dosya kullanmak için


class ConfigError(Exception):
    """config.yaml ya da ortam değişkenlerinde geçersiz bir ayar var."""


@dataclass(frozen=True)
class Settings:
    # "localhost" değil: Windows önce IPv6'yı (::1) dener, Ollama orada dinlemediği için her yeni
    # bağlantı ~2 sn gecikir ve uygulamada ilk token 2+ sn sürer (#25).
    ollama_host: str = "http://127.0.0.1:11434"
    model: str = "qwen2.5:3b"  # sohbet modeli (seçim: docs/model-secimi.md)
    embed_model: str = "nomic-embed-text"  # RAG embedding modeli
    temperature: float | None = None  # None: modelin kendi varsayılanı
    max_tokens: int = 1024  # cevap için ayrılan en fazla token (num_predict)
    context_length: int = 4096  # bağlam penceresi (num_ctx)
    timeout: float = 120.0  # Ollama isteği zaman aşımı (sn)
    chroma_dir: str = "chroma_db"  # RAG indeks klasörü (.gitignore'da)
    history_db: str = "data/chat_history.db"  # sohbet geçmişi (SQLite, #11; data/ .gitignore'da)


# Ortam değişkeni -> ayar adı. OLLAMA_HOST, Ollama'nın kendi standart adıdır.
ENV_VARS = {
    "OLLAMA_HOST": "ollama_host",
    "CHATBOT_MODEL": "model",
    "CHATBOT_EMBED_MODEL": "embed_model",
    "CHATBOT_TEMPERATURE": "temperature",
    "CHATBOT_MAX_TOKENS": "max_tokens",
    "CHATBOT_CONTEXT_LENGTH": "context_length",
    "CHATBOT_TIMEOUT": "timeout",
    "CHATBOT_CHROMA_DIR": "chroma_dir",
    "CHATBOT_HISTORY_DB": "history_db",
}

_TYPES = {
    "ollama_host": str,
    "model": str,
    "embed_model": str,
    "temperature": float,
    "max_tokens": int,
    "context_length": int,
    "timeout": float,
    "chroma_dir": str,
    "history_db": str,
}
_OPTIONAL = {"temperature"}  # boş bırakılabilen ayarlar


def load_settings(
    config_path: str | Path | None = None,
    env: Mapping[str, str] | None = None,
    env_file: str | Path | None = ENV_PATH,
) -> Settings:
    """Ayarları okur. env verilmezse .env + os.environ kullanılır."""
    if env is None:
        env = {**_read_env_file(env_file), **os.environ}
    if config_path is None:
        config_path = env.get(CONFIG_PATH_VAR) or CONFIG_PATH

    values: dict[str, Any] = {}
    values.update(_read_yaml(Path(config_path)))
    for var, name in ENV_VARS.items():
        raw = env.get(var)
        if raw is not None and raw.strip() != "":
            values[name] = _convert(name, raw.strip(), source=var)

    settings = replace(Settings(), **values)
    _validate(settings)
    return settings


def _read_env_file(path: str | Path | None) -> dict[str, str]:
    if path is None or not Path(path).is_file():
        return {}
    return {k: v for k, v in dotenv_values(path).items() if v is not None}


def _read_yaml(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path.name} okunamadı (YAML hatası): {exc}") from exc
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ConfigError(f"{path.name} bir anahtar: değer listesi olmalı.")

    known = {f.name for f in fields(Settings)}
    unknown = sorted(str(k) for k in data if k not in known)
    if unknown:
        raise ConfigError(
            f"{path.name} içinde bilinmeyen ayar: {', '.join(unknown)}. "
            f"Geçerli ayarlar: {', '.join(sorted(known))}."
        )
    return {name: _convert(name, value, source=f"{path.name}:{name}") for name, value in data.items()}


def _convert(name: str, value: Any, source: str) -> Any:
    if value is None or (isinstance(value, str) and value.lower() in ("", "null", "none")):
        if name in _OPTIONAL:
            return None
        raise ConfigError(f"{source}: '{name}' boş bırakılamaz.")

    kind = _TYPES[name]
    if kind is str:
        return str(value)
    if isinstance(value, bool):  # YAML'da true/false sayı sayılmasın
        raise ConfigError(f"{source}: '{name}' bir sayı olmalı, {value!r} verildi.")
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ConfigError(f"{source}: '{name}' bir sayı olmalı, {value!r} verildi.") from None
    if kind is int:
        if not number.is_integer():
            raise ConfigError(f"{source}: '{name}' tam sayı olmalı, {value!r} verildi.")
        return int(number)
    return number


def _validate(s: Settings) -> None:
    if not s.ollama_host.startswith(("http://", "https://")):
        raise ConfigError(f"ollama_host 'http://' ile başlamalı, {s.ollama_host!r} verildi.")
    if not s.model.strip() or not s.embed_model.strip():
        raise ConfigError("model ve embed_model boş olamaz.")
    if s.temperature is not None and not 0 <= s.temperature <= 2:
        raise ConfigError(f"temperature 0 ile 2 arasında olmalı, {s.temperature} verildi.")
    if s.max_tokens <= 0 or s.context_length <= 0 or s.timeout <= 0:
        raise ConfigError("max_tokens, context_length ve timeout pozitif olmalı.")
    if s.max_tokens >= s.context_length:
        raise ConfigError(
            f"max_tokens ({s.max_tokens}) context_length'ten ({s.context_length}) küçük olmalı; "
            "yoksa geçmiş mesajlara yer kalmaz."
        )


settings = load_settings()
