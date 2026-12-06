"""Ollama istemcisi: uygulamanın LLM ile konuştuğu tek kapı. Sorumlu: #5

Arayüz ve diğer modüller Ollama'yı doğrudan çağırmaz, bu modülü kullanır.

Örnek:
    client = LLMClient()
    result = client.chat([{"role": "user", "content": "Merhaba"}], model="qwen2.5:3b")
    print(result.content, result.stats.tokens_per_second)

    stream = client.stream_chat(messages, model="qwen2.5:3b")
    for parca in stream:          # Streamlit: st.write_stream(stream)
        print(parca, end="")
    print(stream.result.stats)    # akış bittikten sonra metrikler
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Iterator, Mapping, Sequence

import httpx
import ollama

from app.config import settings

# Değerler app/config.py'den gelir (config.yaml / .env ile değiştirilebilir, #4).
DEFAULT_HOST = settings.ollama_host
DEFAULT_MODEL = settings.model
DEFAULT_EMBED_MODEL = settings.embed_model
DEFAULT_TIMEOUT = settings.timeout

Message = Mapping[str, str]  # {"role": "system" | "user" | "assistant", "content": "..."}


# --------------------------------------------------------------------------- hatalar
class LLMError(Exception):
    """Bu modülden çıkan tüm hataların atası. Arayüz sadece bunu yakalayabilir."""


class OllamaConnectionError(LLMError):
    """Ollama çalışmıyor veya adrese ulaşılamıyor."""

    def __init__(self, host: str):
        super().__init__(
            f"Ollama'ya bağlanılamadı ({host}). Ollama uygulamasını açın "
            "veya terminalde `ollama serve` çalıştırın."
        )
        self.host = host


class ModelNotFoundError(LLMError):
    """İstenen model bilgisayarda yüklü değil."""

    def __init__(self, model: str):
        super().__init__(f"'{model}' modeli yüklü değil. Terminalde `ollama pull {model}` çalıştırın.")
        self.model = model


class LLMTimeoutError(LLMError):
    """Model belirlenen sürede cevap vermedi."""


# --------------------------------------------------------------------------- sonuç tipleri
@dataclass
class GenerationStats:
    """Bir cevabın performans bilgileri (#14 ve #22 bunları kullanır)."""

    model: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_duration_s: float = 0.0  # Ollama'nın ölçtüğü toplam süre (model yükleme dahil)
    load_duration_s: float = 0.0  # modelin belleğe yüklenme süresi
    prompt_eval_duration_s: float = 0.0
    eval_duration_s: float = 0.0  # cevap üretme süresi
    time_to_first_token_s: float | None = None  # sadece akışta, istemci tarafında ölçülür
    wall_time_s: float = 0.0  # istemci tarafında ölçülen toplam süre
    done_reason: str | None = None  # "stop" | "length" ...

    @property
    def tokens_per_second(self) -> float:
        if self.eval_duration_s <= 0:
            return 0.0
        return self.completion_tokens / self.eval_duration_s


@dataclass
class ChatResult:
    content: str
    stats: GenerationStats


@dataclass
class ChatStream:
    """Cevabı parça parça veren nesne. Döngü bitince `result` dolar."""

    _chunks: Iterator[str]
    result: ChatResult | None = field(default=None, init=False)

    def __iter__(self) -> Iterator[str]:
        return self._chunks


# --------------------------------------------------------------------------- istemci
class LLMClient:
    def __init__(self, host: str | None = None, timeout: float = DEFAULT_TIMEOUT, _client: Any = None):
        self.host = host or DEFAULT_HOST  # OLLAMA_HOST ortam değişkeni config üzerinden okunur
        self.timeout = timeout
        self._client = _client or ollama.Client(host=self.host, timeout=timeout)

    # ---- durum
    def is_alive(self) -> bool:
        """Ollama çalışıyor mu? Hata fırlatmaz."""
        try:
            self._client.list()
            return True
        except Exception:
            return False

    def list_models(self) -> list[str]:
        """Bilgisayarda yüklü modellerin adları (ör. ['qwen2.5:3b', 'llama3:latest'])."""
        with self._errors():
            response = self._client.list()
        return sorted(m.model for m in response.models)

    # ---- sohbet
    def chat(
        self,
        messages: Sequence[Message],
        model: str = DEFAULT_MODEL,
        options: Mapping[str, Any] | None = None,
    ) -> ChatResult:
        """Cevabın tamamını tek seferde döndürür."""
        start = time.perf_counter()
        with self._errors(model):
            response = self._client.chat(model=model, messages=list(messages), options=_options(options))
        stats = _stats(response, model, wall_time=time.perf_counter() - start)
        return ChatResult(content=response.message.content or "", stats=stats)

    def stream_chat(
        self,
        messages: Sequence[Message],
        model: str = DEFAULT_MODEL,
        options: Mapping[str, Any] | None = None,
    ) -> ChatStream:
        """Cevabı parça parça döndürür. Hatalar ilk parça istenince fırlar."""
        stream = ChatStream(iter(()))

        def generate() -> Iterator[str]:
            start = time.perf_counter()
            ttft = None
            text: list[str] = []
            last = None
            with self._errors(model):
                for part in self._client.chat(
                    model=model, messages=list(messages), options=_options(options), stream=True
                ):
                    piece = part.message.content or ""
                    if piece:
                        if ttft is None:
                            ttft = time.perf_counter() - start
                        text.append(piece)
                        yield piece
                    last = part
            stats = _stats(last, model, wall_time=time.perf_counter() - start)
            stats.time_to_first_token_s = ttft
            stream.result = ChatResult(content="".join(text), stats=stats)

        stream._chunks = generate()
        return stream

    # ---- embedding (RAG, #13)
    def embed(self, texts: Sequence[str], model: str = DEFAULT_EMBED_MODEL) -> list[list[float]]:
        """Metinleri vektörlere çevirir; sıra korunur. Boş liste için Ollama'ya gidilmez."""
        if not texts:
            return []
        with self._errors(model):
            response = self._client.embed(model=model, input=list(texts))
        return [list(vector) for vector in response.embeddings]

    # ---- bellek
    def unload(self, model: str) -> None:
        """Modeli bellekten boşaltır; Ollama'nın istem önbelleği de silinir (deneyler için, #22)."""
        with self._errors(model):
            self._client.generate(model=model, keep_alive=0)

    # ---- hata çevirimi
    def _errors(self, model: str | None = None):
        return _ErrorTranslator(self.host, model)


class _ErrorTranslator:
    """ollama/httpx hatalarını bu modülün anlaşılır hatalarına çevirir."""

    def __init__(self, host: str, model: str | None):
        self.host, self.model = host, model

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc is None or isinstance(exc, LLMError) or isinstance(exc, GeneratorExit):
            return False
        if isinstance(exc, ollama.ResponseError) and exc.status_code == 404 and self.model:
            raise ModelNotFoundError(self.model) from exc
        if isinstance(exc, httpx.TimeoutException):
            raise LLMTimeoutError("Model zamanında cevap vermedi; daha küçük bir model deneyin.") from exc
        if isinstance(exc, (ConnectionError, httpx.ConnectError)):
            raise OllamaConnectionError(self.host) from exc
        if isinstance(exc, (ollama.ResponseError, ollama.RequestError, httpx.HTTPError)):
            raise LLMError(str(exc)) from exc
        return False


def _options(options: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """Okunaklı adları Ollama adlarına çevirir: max_tokens -> num_predict, context_length -> num_ctx."""
    if not options:
        return None
    aliases = {"max_tokens": "num_predict", "context_length": "num_ctx"}
    return {aliases.get(k, k): v for k, v in options.items() if v is not None}


def _stats(response: Any, model: str, wall_time: float) -> GenerationStats:
    ns = 1e9
    g = lambda name: getattr(response, name, None) or 0  # noqa: E731
    return GenerationStats(
        model=model,
        prompt_tokens=g("prompt_eval_count"),
        completion_tokens=g("eval_count"),
        total_duration_s=g("total_duration") / ns,
        load_duration_s=g("load_duration") / ns,
        prompt_eval_duration_s=g("prompt_eval_duration") / ns,
        eval_duration_s=g("eval_duration") / ns,
        wall_time_s=wall_time,
        done_reason=getattr(response, "done_reason", None),
    )
