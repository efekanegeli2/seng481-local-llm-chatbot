"""Bağlam penceresi (context window) yönetimi. Sorumlu: #10

Model her istekte konuşmanın tamamını görür, ama sığabileceği token sayısı sınırlıdır
(context length). Konuşma uzayınca:
  1. Sistem promptu her zaman korunur.
  2. En yeni mesajlar korunur, en eskiler önce düşer.
  3. Son kullanıcı mesajı ne olursa olsun gönderilir.
  4. (İsteğe bağlı) Düşen mesajlar modele özetletilip tek bir notla geri eklenir.

Örnek:
    ctx = fit_to_context(messages, context_length=4096, reserve_for_reply=1024)
    stream = client.stream_chat(ctx.messages, options={"context_length": 4096})
    if ctx.dropped:  # arayüzde küçük bir uyarı gösterilebilir
        ...

Token tahmini (qwen2.5:3b ile Türkçe ölçüm, #10):
    Türkçe ≈ 3.1 karakter/token, İngilizce ≈ 5.2, kod ≈ 2.4, kısa Türkçe ≈ 2.0
    Mesaj başına ≈ 6 token sabit maliyet (rol etiketleri), istek başına ≈ 30 token.
    Güvenli tarafta kalmak için 2.5 karakter/token kullanılır: tahmin gerçeğin biraz
    üstünde olur, böylece bağlam taşmaz. ("karakter/4" kuralı Türkçeyi %25–60 eksik sayar.)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Mapping, Sequence

from app.config import settings

if TYPE_CHECKING:
    from app.llm_client import LLMClient

# config.yaml / .env'den gelir (#4): context_length ve max_tokens.
DEFAULT_CONTEXT_LENGTH = settings.context_length
DEFAULT_REPLY_RESERVE = settings.max_tokens

CHARS_PER_TOKEN = 2.5
TOKENS_PER_MESSAGE = 6
TOKENS_PER_REQUEST = 30

SUMMARY_PREFIX = "Konuşmanın önceki kısmından kullanıcı hakkında bilinenler (gerekirse kullan):"

Message = Mapping[str, str]


def estimate_tokens(text: str) -> int:
    """Bir metnin yaklaşık token sayısı (biraz fazla tahmin eder)."""
    return math.ceil(len(text) / CHARS_PER_TOKEN) if text else 0


def message_tokens(message: Message) -> int:
    return estimate_tokens(message.get("content", "")) + TOKENS_PER_MESSAGE


def count_tokens(messages: Sequence[Message]) -> int:
    """Bir istek olarak gönderilecek mesajların yaklaşık toplam token sayısı."""
    return TOKENS_PER_REQUEST + sum(message_tokens(m) for m in messages)


@dataclass
class ContextResult:
    messages: list[dict]  # modele gönderilecek mesajlar
    dropped: list[dict] = field(default_factory=list)  # sığmadığı için çıkarılanlar (eskiden yeniye)
    tokens: int = 0  # tahmini toplam token
    budget: int = 0  # mesajlara ayrılan token bütçesi

    @property
    def was_trimmed(self) -> bool:
        return bool(self.dropped)


def fit_to_context(
    messages: Sequence[Message],
    context_length: int = DEFAULT_CONTEXT_LENGTH,
    reserve_for_reply: int = DEFAULT_REPLY_RESERVE,
    summary: str | None = None,
) -> ContextResult:
    """Mesajları bağlam penceresine sığacak şekilde kırpar.

    - Baştaki sistem mesajları her zaman kalır.
    - Son mesaj (genelde yeni kullanıcı sorusu) her zaman kalır.
    - Aradakiler en yeniden eskiye doğru, bütçe dolana kadar eklenir.
    - Kırpılmış konuşma her zaman bir kullanıcı mesajıyla başlar (rol sırası bozulmaz).
    - `summary` verilirse sistem mesajlarının hemen ardına özet notu olarak eklenir.
    """
    if context_length <= reserve_for_reply:
        raise ValueError("context_length, reserve_for_reply'dan büyük olmalı")

    msgs = [dict(m) for m in messages]
    budget = context_length - reserve_for_reply

    n_system = 0
    while n_system < len(msgs) and msgs[n_system].get("role") == "system":
        n_system += 1
    head = msgs[:n_system]
    if summary:
        head.append({"role": "system", "content": f"{SUMMARY_PREFIX}\n{summary}"})
    conversation = msgs[n_system:]

    if not conversation:
        return ContextResult(head, [], count_tokens(head), budget)

    last = conversation[-1]
    used = count_tokens(head) + message_tokens(last)

    kept_reversed: list[dict] = []
    cut = len(conversation) - 1  # conversation[:cut] düşenler
    for i in range(len(conversation) - 2, -1, -1):
        cost = message_tokens(conversation[i])
        if used + cost > budget:
            break
        used += cost
        kept_reversed.append(conversation[i])
        cut = i

    kept = list(reversed(kept_reversed)) + [last]
    dropped = conversation[:cut]

    # Kırpma olduysa konuşma asistan cevabıyla başlamasın.
    while dropped and len(kept) > 1 and kept[0].get("role") == "assistant":
        dropped.append(kept.pop(0))
        used -= message_tokens(dropped[-1])

    return ContextResult(head + kept, dropped, used, budget)


# Küçük modeller (3B) konuşma dökümünü görünce talimatı unutup sohbeti sürdürmeye
# eğilimli. Denemelerde işe yarayan: dökümü etiketle çevrelemek, talimatı SONA koymak
# ve temperature=0 kullanmak (0.2'de bile döküm taklit edilebiliyor).
SUMMARY_SYSTEM = "Sen bir bilgi çıkarma aracısın. Sadece istenen maddeleri yazarsın."
SUMMARY_INSTRUCTION = (
    "Yukarıdaki <konusma> etiketleri arasındaki sohbeti oku. Sohbete DEVAM ETME. "
    "Kullanıcının kendisi hakkında verdiği bilgileri (adı, yaşadığı yer, tercihleri vb.) ve "
    "açık kalan soruları '- Kullanıcının ...' ile başlayan kısa maddeler halinde, Türkçe yaz. "
    "Tekrar eden günlük olayları yazma. En fazla 6 madde."
)
SUMMARY_KEEP_PREVIOUS = " <onceki_bilgiler> içindeki maddeleri de aynen koru."


def summarize(
    client: "LLMClient",
    messages: Sequence[Message],
    model: str,
    previous_summary: str | None = None,
    max_tokens: int = 300,
    context_length: int = DEFAULT_CONTEXT_LENGTH,
) -> str:
    """Düşen mesajları kısa bir bilgi listesine çevirir (isteğe bağlı, ek model çağrısı yapar).

    Uzun konuşmalar bağlama sığan parçalara bölünür ve sırayla özetlenir; her parçanın
    özeti bir sonrakine aktarılır. (Tek parça halinde gönderilirse Ollama fazlasını
    sessizce baştan keser ve hem talimat hem ilk mesajlar kaybolur.)

    Arayüz özeti st.session_state'te tutup her turda yeniden hesaplamamalı; sadece
    yeni düşen mesajları, önceki özetle birlikte bu fonksiyona vermeli.
    """
    lines = [
        f"{'Kullanıcı' if m.get('role') == 'user' else 'Asistan'}: {m.get('content', '')}"
        for m in messages
        if m.get("role") in ("user", "assistant")
    ]
    budget = (
        context_length
        - max_tokens
        - estimate_tokens(SUMMARY_SYSTEM + SUMMARY_INSTRUCTION + SUMMARY_KEEP_PREVIOUS)
        - 20  # etiketler
        - TOKENS_PER_REQUEST
        - 2 * TOKENS_PER_MESSAGE
        - max(estimate_tokens(previous_summary or ""), max_tokens)  # önceki özet için yer
    )
    if budget <= 0:
        raise ValueError("context_length özetleme için çok küçük")

    summary = previous_summary
    chunk: list[str] = []
    used = 0
    for line in lines + [None]:  # None: son parçayı gönder
        cost = estimate_tokens(line) + 1 if line is not None else 0
        if line is None or (chunk and used + cost > budget):
            if chunk:
                summary = _summarize_chunk(client, chunk, summary, model, max_tokens, context_length)
            chunk, used = [], 0
        if line is not None:
            # Tek satır bütçeden büyükse kırp (başı korunur).
            if cost > budget:
                line = line[: int(budget * CHARS_PER_TOKEN)]
                cost = estimate_tokens(line) + 1
            chunk.append(line)
            used += cost
    return (summary or "").strip()


def _summarize_chunk(client, lines, previous, model, max_tokens, context_length) -> str:
    text = "<konusma>\n" + "\n".join(lines) + "\n</konusma>\n\n" + SUMMARY_INSTRUCTION
    if previous:
        text = f"<onceki_bilgiler>\n{previous}\n</onceki_bilgiler>\n\n{text}{SUMMARY_KEEP_PREVIOUS}"
    prompt = [{"role": "system", "content": SUMMARY_SYSTEM}, {"role": "user", "content": text}]
    result = client.chat(
        prompt,
        model=model,
        options={"temperature": 0, "max_tokens": max_tokens, "context_length": context_length},
    )
    return result.content.strip()
