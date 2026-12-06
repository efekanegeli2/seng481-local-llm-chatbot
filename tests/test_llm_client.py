"""llm_client birim testleri: Ollama sahte (fake) istemciyle taklit edilir, gerçek model gerekmez."""

from types import SimpleNamespace

import httpx
import ollama
import pytest

from app.llm_client import (
    LLMClient,
    LLMError,
    LLMTimeoutError,
    ModelNotFoundError,
    OllamaConnectionError,
)

MESSAGES = [{"role": "user", "content": "Merhaba"}]


def part(content, done=False, **stats):
    return SimpleNamespace(message=SimpleNamespace(content=content), done=done, **stats)


FINAL_STATS = dict(
    prompt_eval_count=12, eval_count=20, total_duration=2_000_000_000, load_duration=100_000_000,
    prompt_eval_duration=200_000_000, eval_duration=1_000_000_000, done_reason="stop",
)


class FakeOllama:
    def __init__(self, reply="Merhaba!", chunks=None, error=None, models=("qwen2.5:3b", "llama3:latest")):
        self.reply, self.chunks, self.error, self.models = reply, chunks or ["Mer", "ha", "ba!"], error, models
        self.calls = []

    def list(self):
        if self.error:
            raise self.error
        return SimpleNamespace(models=[SimpleNamespace(model=m) for m in self.models])

    def chat(self, model, messages, options=None, stream=False):
        self.calls.append(dict(model=model, messages=messages, options=options, stream=stream))
        if self.error:
            raise self.error
        if not stream:
            return part(self.reply, done=True, **FINAL_STATS)
        return iter([part(c) for c in self.chunks] + [part("", done=True, **FINAL_STATS)])

    def generate(self, model, keep_alive=None):
        self.calls.append(dict(model=model, keep_alive=keep_alive))
        if self.error:
            raise self.error

    def embed(self, model, input):
        self.calls.append(dict(model=model, input=input))
        if self.error:
            raise self.error
        # Ollama tuple ya da numpy benzeri dizi döndürebilir; istemci düz listeye çevirmeli.
        return SimpleNamespace(embeddings=[(float(len(text)), 1.0) for text in input])


def make(**kw):
    fake = FakeOllama(**kw)
    return LLMClient(host="http://test:11434", _client=fake), fake


# ---- durum
def test_list_models_sorted():
    client, _ = make()
    assert client.list_models() == ["llama3:latest", "qwen2.5:3b"]


def test_is_alive_true_and_false():
    assert make()[0].is_alive() is True
    assert make(error=ConnectionError("x"))[0].is_alive() is False


# ---- chat
def test_chat_returns_content_and_stats():
    client, _ = make()
    result = client.chat(MESSAGES, model="qwen2.5:3b")
    assert result.content == "Merhaba!"
    assert result.stats.completion_tokens == 20
    assert result.stats.prompt_tokens == 12
    assert result.stats.tokens_per_second == pytest.approx(20.0)
    assert result.stats.done_reason == "stop"


def test_options_aliases_are_translated():
    client, fake = make()
    client.chat(MESSAGES, options={"temperature": 0.2, "max_tokens": 100, "context_length": 4096, "seed": None})
    assert fake.calls[0]["options"] == {"temperature": 0.2, "num_predict": 100, "num_ctx": 4096}


def test_no_options_sends_none():
    client, fake = make()
    client.chat(MESSAGES)
    assert fake.calls[0]["options"] is None


# ---- stream
def test_stream_yields_chunks_then_fills_result():
    client, fake = make()
    stream = client.stream_chat(MESSAGES, model="qwen2.5:3b")
    assert stream.result is None
    assert list(stream) == ["Mer", "ha", "ba!"]
    assert fake.calls[0]["stream"] is True
    assert stream.result.content == "Merhaba!"
    assert stream.result.stats.completion_tokens == 20
    assert stream.result.stats.time_to_first_token_s is not None


def test_stream_is_lazy_until_iterated():
    client, fake = make()
    client.stream_chat(MESSAGES)
    assert fake.calls == []


# ---- hata çevirimi
@pytest.mark.parametrize(
    "error, expected",
    [
        (ConnectionError("down"), OllamaConnectionError),
        (httpx.ConnectError("down"), OllamaConnectionError),
        (httpx.ReadTimeout("slow"), LLMTimeoutError),
        (ollama.ResponseError("model 'x' not found", 404), ModelNotFoundError),
        (ollama.ResponseError("server error", 500), LLMError),
    ],
)
def test_errors_are_translated_in_chat_and_stream(error, expected):
    client, _ = make(error=error)
    with pytest.raises(expected):
        client.chat(MESSAGES, model="x")
    with pytest.raises(expected):
        list(client.stream_chat(MESSAGES, model="x"))


def test_model_not_found_message_suggests_pull():
    client, _ = make(error=ollama.ResponseError("not found", 404))
    with pytest.raises(ModelNotFoundError, match="ollama pull yok:1b"):
        client.chat(MESSAGES, model="yok:1b")


# ---- embed (RAG indeksleme bunu kullanır)
def test_embed_keeps_order_and_returns_plain_lists():
    client, fake = make()
    vectors = client.embed(("bir", "üç harf"))
    assert vectors == [[3.0, 1.0], [7.0, 1.0]]
    assert all(type(v) is list for v in vectors)
    assert fake.calls == [dict(model="nomic-embed-text", input=["bir", "üç harf"])]


def test_embed_empty_input_does_not_call_ollama():
    client, fake = make()
    assert client.embed([]) == []
    assert fake.calls == []


@pytest.mark.parametrize(
    "error, expected",
    [
        (ConnectionError("down"), OllamaConnectionError),
        (httpx.ReadTimeout("slow"), LLMTimeoutError),
        (ollama.ResponseError("model not found", 404), ModelNotFoundError),
    ],
)
def test_embed_errors_are_translated(error, expected):
    client, _ = make(error=error)
    with pytest.raises(expected):
        client.embed(["metin"], model="nomic-embed-text")


def test_unload_asks_ollama_to_drop_the_model():
    client, fake = make()
    client.unload("qwen2.5:3b")
    assert fake.calls == [dict(model="qwen2.5:3b", keep_alive=0)]


def test_unload_errors_are_translated():
    client, _ = make(error=ConnectionError("kapalı"))
    with pytest.raises(OllamaConnectionError):
        client.unload("qwen2.5:3b")


def test_all_errors_share_base_class():
    for cls in (OllamaConnectionError, ModelNotFoundError, LLMTimeoutError):
        assert issubclass(cls, LLMError)
