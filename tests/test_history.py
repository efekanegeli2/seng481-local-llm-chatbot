"""history (bağlam penceresi) birim testleri."""

from types import SimpleNamespace

import pytest

from app.history import (
    SUMMARY_PREFIX,
    TOKENS_PER_MESSAGE,
    TOKENS_PER_REQUEST,
    count_tokens,
    estimate_tokens,
    fit_to_context,
    message_tokens,
    summarize,
)

SYSTEM = {"role": "system", "content": "Türkçe cevap ver."}


def convo(n_turns, text="x" * 100):
    """n tur: user, assistant, user, assistant, ... + son bir user sorusu."""
    msgs = []
    for i in range(n_turns):
        msgs.append({"role": "user", "content": f"soru {i} {text}"})
        msgs.append({"role": "assistant", "content": f"cevap {i} {text}"})
    msgs.append({"role": "user", "content": "son soru"})
    return msgs


# ---- token tahmini
def test_estimate_tokens_empty_and_rounding():
    assert estimate_tokens("") == 0
    assert estimate_tokens("ab") == 1  # 2 / 2.5 -> yukarı yuvarlanır
    assert estimate_tokens("a" * 25) == 10


def test_estimate_is_conservative_for_turkish():
    # qwen2.5:3b ile ölçülen: 174 karakterlik Türkçe metin = 56 token
    text = ("Türkiye'nin başkenti Ankara'dır. İstanbul ise ülkenin en kalabalık şehridir ve tarihi "
            "yarımadasıyla ünlüdür. Yapay zekâ modelleri bilgisayarımızda yerel olarak çalışabiliyor.")
    assert estimate_tokens(text) >= 56


def test_count_tokens_includes_overheads():
    msgs = [{"role": "user", "content": ""}, {"role": "assistant", "content": ""}]
    assert count_tokens(msgs) == TOKENS_PER_REQUEST + 2 * TOKENS_PER_MESSAGE


# ---- kırpma
def test_short_conversation_is_untouched():
    msgs = [SYSTEM] + convo(2)
    ctx = fit_to_context(msgs, context_length=4096, reserve_for_reply=1024)
    assert ctx.messages == msgs
    assert ctx.dropped == []
    assert not ctx.was_trimmed
    assert ctx.tokens <= ctx.budget


def test_long_conversation_fits_budget_and_keeps_newest():
    msgs = [SYSTEM] + convo(60)  # 121 mesaj
    ctx = fit_to_context(msgs, context_length=2048, reserve_for_reply=512)
    assert ctx.was_trimmed
    assert ctx.tokens <= ctx.budget
    assert count_tokens(ctx.messages) == ctx.tokens
    assert ctx.messages[0] == SYSTEM
    assert ctx.messages[-1] == {"role": "user", "content": "son soru"}
    # kalanlar orijinalin kesintisiz son kısmı
    tail = ctx.messages[1:]
    assert msgs[-len(tail):] == tail
    # düşen + kalan = hepsi, sıra korunur
    assert [SYSTEM] + ctx.dropped + tail == msgs


def test_trimmed_conversation_starts_with_user():
    for n in range(5, 40):
        ctx = fit_to_context([SYSTEM] + convo(n), context_length=1024, reserve_for_reply=256)
        assert ctx.messages[1]["role"] == "user"


def test_multiple_system_messages_are_all_kept():
    persona = {"role": "system", "content": "Kod yardımcısısın."}
    ctx = fit_to_context([SYSTEM, persona] + convo(80), context_length=1024, reserve_for_reply=256)
    assert ctx.messages[:2] == [SYSTEM, persona]


def test_last_message_kept_even_if_too_big():
    huge = {"role": "user", "content": "x" * 20_000}
    ctx = fit_to_context([SYSTEM] + convo(3) + [huge], context_length=1024, reserve_for_reply=256)
    assert ctx.messages == [SYSTEM, huge]
    assert ctx.tokens > ctx.budget  # arayüz bunu kontrol edip uyarabilir


def test_summary_is_inserted_after_system():
    ctx = fit_to_context([SYSTEM] + convo(1), summary="Kullanıcının adı Ayşe.")
    assert ctx.messages[0] == SYSTEM
    assert ctx.messages[1]["role"] == "system"
    assert ctx.messages[1]["content"].startswith(SUMMARY_PREFIX)
    assert "Ayşe" in ctx.messages[1]["content"]


def test_does_not_mutate_input():
    msgs = [SYSTEM] + convo(50)
    before = [dict(m) for m in msgs]
    fit_to_context(msgs, context_length=1024, reserve_for_reply=256)
    assert msgs == before


def test_empty_and_system_only():
    assert fit_to_context([]).messages == []
    assert fit_to_context([SYSTEM]).messages == [SYSTEM]


def test_invalid_budget_raises():
    with pytest.raises(ValueError):
        fit_to_context(convo(1), context_length=512, reserve_for_reply=512)


def test_message_tokens_matches_count():
    m = {"role": "user", "content": "merhaba dünya"}
    assert count_tokens([m]) == TOKENS_PER_REQUEST + message_tokens(m)


# ---- özetleme
class FakeClient:
    def __init__(self):
        self.calls = []

    def chat(self, messages, model, options=None):
        self.calls.append(dict(messages=messages, model=model, options=options))
        return SimpleNamespace(content=f"  - özet {len(self.calls)}  ")


def test_summarize_short_conversation_single_call():
    client = FakeClient()
    out = summarize(client, convo(1), model="qwen2.5:3b", previous_summary="- Kullanıcının adı Ayşe.")
    assert out == "- özet 1"
    assert len(client.calls) == 1
    call = client.calls[0]
    assert call["model"] == "qwen2.5:3b"
    text = call["messages"][1]["content"]
    assert text.startswith("<onceki_bilgiler>\n- Kullanıcının adı Ayşe.")
    assert "Kullanıcı: soru 0" in text and "Asistan: cevap 0" in text
    assert call["options"]["max_tokens"] == 300
    assert call["options"]["context_length"] == 4096  # Ollama sessizce kesmesin


def test_summarize_long_conversation_is_chunked_and_chained():
    client = FakeClient()
    msgs = [{"role": "user", "content": "benim adım Ayşe"}] + convo(150)
    out = summarize(client, msgs, model="m", context_length=2048, max_tokens=200)
    assert len(client.calls) > 1
    # her parça bağlama sığıyor
    for call in client.calls:
        assert count_tokens(call["messages"]) + 200 <= 2048
    # ilk mesaj ilk parçada, sonraki parçalar önceki özeti taşıyor
    assert "benim adım Ayşe" in client.calls[0]["messages"][1]["content"]
    for i, call in enumerate(client.calls[1:], start=1):
        assert call["messages"][1]["content"].startswith(f"<onceki_bilgiler>\n- özet {i}")
    assert out == f"- özet {len(client.calls)}"


def test_summarize_truncates_single_huge_message():
    client = FakeClient()
    summarize(client, [{"role": "user", "content": "x" * 50_000}], model="m", context_length=2048)
    assert count_tokens(client.calls[0]["messages"]) + 300 <= 2048


def test_summarize_ignores_system_and_handles_empty():
    client = FakeClient()
    assert summarize(client, [], model="m") == ""
    assert summarize(client, [], model="m", previous_summary=" eski ") == "eski"
    assert client.calls == []
    summarize(client, [SYSTEM, {"role": "user", "content": "merhaba"}], model="m")
    assert "Türkçe cevap ver" not in client.calls[0]["messages"][1]["content"]


def test_summary_prompt_puts_instruction_last_and_uses_temperature_zero():
    client = FakeClient()
    summarize(client, convo(1), model="m")
    call = client.calls[0]
    text = call["messages"][1]["content"]
    assert text.startswith("<konusma>\n")
    assert text.index("</konusma>") < text.index("Sohbete DEVAM ETME")
    assert call["options"]["temperature"] == 0
