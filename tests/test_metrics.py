"""metrics birim testleri: gerçek model gerekmez, Ollama sahte istemciyle taklit edilir."""

from types import SimpleNamespace

import ollama
import pytest

from app.llm_client import GenerationStats, LLMClient, ModelNotFoundError, OllamaConnectionError
from app.metrics import (
    COLD_START_THRESHOLD_S,
    Metrics,
    format_metrics,
    measure,
    summarize,
    warmup,
)

NS = 1_000_000_000


def part(content, done=False, **stats):
    return SimpleNamespace(message=SimpleNamespace(content=content), done=done, **stats)


class FakeOllama:
    """Akışlı cevap veren sahte Ollama. eval_count/eval_duration ile token/s belirlenir."""

    def __init__(self, chunks=("Mer", "ha", "ba!"), eval_count=24, eval_duration=1.0, load=0.05,
                 done_reason="stop", error=None):
        self.chunks, self.error = chunks, error
        self.final = dict(
            prompt_eval_count=10, eval_count=eval_count, total_duration=int(1.5 * NS),
            load_duration=int(load * NS), prompt_eval_duration=int(0.2 * NS),
            eval_duration=int(eval_duration * NS), done_reason=done_reason,
        )
        self.calls = []

    def chat(self, model, messages, options=None, stream=False):
        self.calls.append(dict(model=model, messages=messages, options=options, stream=stream))
        if self.error:
            raise self.error
        return iter([part(c) for c in self.chunks] + [part("", done=True, **self.final)])


def client_with(**kw):
    fake = FakeOllama(**kw)
    return LLMClient(host="http://test:11434", _client=fake), fake


def metrics(**kw):
    base = dict(model="qwen2.5:3b", total_s=1.0, tokens_per_s=20.0, ttft_s=0.3, completion_tokens=20)
    base.update(kw)
    return Metrics(**base)


# ---- GenerationStats -> Metrics
def test_from_stats_maps_all_fields():
    stats = GenerationStats(
        model="qwen2.5:3b", prompt_tokens=10, completion_tokens=48, total_duration_s=2.5,
        load_duration_s=0.1, prompt_eval_duration_s=0.2, eval_duration_s=2.0,
        time_to_first_token_s=0.31, wall_time_s=2.6, done_reason="stop",
    )
    m = Metrics.from_stats(stats)
    assert m.model == "qwen2.5:3b"
    assert m.total_s == 2.6  # kullanıcının beklediği süre: istemci ölçümü
    assert m.tokens_per_s == pytest.approx(24.0)  # 48 token / 2.0 sn
    assert m.ttft_s == 0.31
    assert (m.prompt_tokens, m.completion_tokens) == (10, 48)
    assert (m.load_s, m.prompt_eval_s, m.eval_s) == (0.1, 0.2, 2.0)
    assert m.done_reason == "stop"


def test_cold_start_and_truncated_flags():
    assert not metrics(load_s=0.05).cold_start
    assert metrics(load_s=COLD_START_THRESHOLD_S + 0.1).cold_start
    assert metrics(done_reason="length").truncated
    assert not metrics(done_reason="stop").truncated


def test_as_row_rounds_and_adds_flags():
    row = metrics(total_s=1.23456, load_s=2.0, done_reason="length").as_row()
    assert row["total_s"] == 1.235
    assert row["cold_start"] is True and row["truncated"] is True
    assert row["model"] == "qwen2.5:3b"


# ---- format
def test_format_matches_issue_example():
    assert format_metrics(metrics(total_s=1.2, tokens_per_s=24.3)) == "qwen2.5:3b · 1.2 sn · 24 tok/s"


def test_format_detailed():
    text = format_metrics(metrics(total_s=1.2, tokens_per_s=24, ttft_s=0.314, completion_tokens=28,
                                  load_s=2.1), detailed=True)
    assert text == "qwen2.5:3b · 1.2 sn · 24 tok/s · ilk token 0.31 sn · 28 token · model yüklendi 2.1 sn"


def test_format_hides_missing_values_and_warns_on_truncation():
    text = format_metrics(metrics(tokens_per_s=0.0, ttft_s=None, done_reason="length"), detailed=True)
    assert "tok/s" not in text and "ilk token" not in text
    assert text.endswith("⚠ cevap kesildi (max token)")


# ---- ölçüm
def test_measure_returns_content_and_consistent_metrics():
    client, fake = client_with(eval_count=24, eval_duration=1.0)
    run = measure(client, [{"role": "user", "content": "Merhaba"}], model="qwen2.5:3b",
                  options={"temperature": 0})
    assert run.content == "Merhaba!"
    m = run.metrics
    assert m.model == "qwen2.5:3b"
    assert m.tokens_per_s == pytest.approx(24.0)
    assert m.ttft_s is not None and 0 <= m.ttft_s <= m.total_s  # ilk token toplam süreyi aşamaz
    assert fake.calls[0]["stream"] is True
    assert fake.calls[0]["options"] == {"temperature": 0}


def test_measure_propagates_llm_errors():
    client, _ = client_with(error=ConnectionError("down"))
    with pytest.raises(OllamaConnectionError):
        measure(client, [{"role": "user", "content": "x"}], model="qwen2.5:3b")
    client, _ = client_with(error=ollama.ResponseError("not found", 404))
    with pytest.raises(ModelNotFoundError):
        measure(client, [{"role": "user", "content": "x"}], model="yok:1b")


def test_warmup_without_messages_sends_single_token_request():
    client, fake = client_with(load=2.0)
    m = warmup(client, "gemma2:2b")
    assert fake.calls[0]["model"] == "gemma2:2b"
    assert fake.calls[0]["options"] == {"num_predict": 1}
    assert m.cold_start


def test_warmup_with_messages_sends_the_same_request():
    client, fake = client_with()
    messages = [{"role": "system", "content": "Türkçe cevap ver."}, {"role": "user", "content": "Soru"}]
    options = {"temperature": 0, "max_tokens": 256, "seed": 42}
    warmup(client, "qwen2.5:3b", messages, options)
    call = fake.calls[0]
    assert call["messages"] == messages
    assert call["options"] == {"temperature": 0, "num_predict": 256, "seed": 42}  # kısaltılmaz


# ---- özet
def test_summarize_excludes_cold_starts_by_default():
    runs = [
        metrics(total_s=5.0, tokens_per_s=10, ttft_s=3.0, load_s=2.5),  # soğuk
        metrics(total_s=1.0, tokens_per_s=20, ttft_s=0.2),
        metrics(total_s=2.0, tokens_per_s=30, ttft_s=0.4),
        metrics(total_s=3.0, tokens_per_s=40, ttft_s=0.6, done_reason="length"),
    ]
    s = summarize(runs)
    assert s["model"] == "qwen2.5:3b"
    assert (s["n"], s["cold_starts"], s["truncated"]) == (3, 1, 1)
    assert s["total_s_mean"] == pytest.approx(2.0)
    assert s["total_s_median"] == 2.0
    assert (s["tokens_per_s_min"], s["tokens_per_s_max"]) == (20, 40)
    assert s["ttft_s_mean"] == pytest.approx(0.4)

    s_all = summarize(runs, exclude_cold=False)
    assert s_all["n"] == 4
    assert s_all["total_s_max"] == 5.0


def test_summarize_skips_missing_ttft_and_handles_empty():
    s = summarize([metrics(ttft_s=None), metrics(ttft_s=0.5)])
    assert s["ttft_s_mean"] == 0.5 and s["n"] == 2
    empty = summarize([])
    assert empty["n"] == 0 and empty["model"] is None
    assert empty["total_s_mean"] is None


def test_summarize_marks_mixed_models():
    assert summarize([metrics(model="a"), metrics(model="b")])["model"] == "karışık"
