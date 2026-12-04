"""Performans metrikleri: ilk token süresi (TTFT), toplam süre, token/s. Sorumlu: #14

Arayüz ve değerlendirme script'i (#22) aynı ölçümü kullanır, böylece ekranda görülen
sayılarla rapordaki sayılar aynı tanımdan gelir.

Arayüz (#8), her cevabın altında:
    stream = client.stream_chat(messages, model=model)
    st.write_stream(stream)
    st.caption(format_metrics(Metrics.from_stats(stream.result.stats)))
    # -> "qwen2.5:3b · 1.2 sn · 24 tok/s"

Deney (#22):
    warmup(client, "qwen2.5:3b", messages, options)  # aynı istekle ısıt; sonucu atılır
    run = measure(client, messages, model="qwen2.5:3b", options=options)
    run.metrics.as_row()                          # CSV satırı (dict)
    summarize([r.metrics for r in runs])          # ortalama / medyan / min / maks

Tanımlar (hepsi saniye):
    ttft          İstek gönderildikten ilk metin parçası gelene kadar. İstemci ölçer; model
                  yükleme ve prompt işleme dahildir. Sadece akışlı (stream) cevapta vardır.
    total         İstek gönderildikten cevabın son parçası gelene kadar. İstemci ölçer;
                  kullanıcının gerçekten beklediği süredir.
    tokens_per_s  Üretilen token / Ollama'nın üretim süresi (eval_duration). Yükleme ve
                  prompt işleme hariçtir, yani modelin saf üretim hızıdır.
    load          Modelin belleğe yüklenme süresi. COLD_START_THRESHOLD_S'den büyükse cevap
                  "soğuk başlangıç"tır; deneylerde ayrı tutulmalı, yoksa ortalamayı şişirir.

Modelleri karşılaştırırken hız için tokens_per_s ve ttft kullanın. total, cevabın
uzunluğuna bağlıdır: daha uzun cevap veren model hızlı olsa da "yavaş" görünür.
"""

from __future__ import annotations

import statistics
from dataclasses import asdict, dataclass
from typing import TYPE_CHECKING, Any, Iterable, Mapping, Sequence

if TYPE_CHECKING:
    from app.llm_client import GenerationStats, LLMClient, Message

COLD_START_THRESHOLD_S = 0.5  # model yükleme bundan uzunsa soğuk başlangıç sayılır


@dataclass(frozen=True)
class Metrics:
    """Tek bir cevabın performans ölçümü."""

    model: str
    total_s: float
    tokens_per_s: float
    ttft_s: float | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    load_s: float = 0.0
    prompt_eval_s: float = 0.0
    eval_s: float = 0.0
    done_reason: str | None = None

    @classmethod
    def from_stats(cls, stats: "GenerationStats") -> "Metrics":
        """llm_client'in döndürdüğü GenerationStats'tan Metrics üretir."""
        return cls(
            model=stats.model,
            total_s=stats.wall_time_s,
            tokens_per_s=stats.tokens_per_second,
            ttft_s=stats.time_to_first_token_s,
            prompt_tokens=stats.prompt_tokens,
            completion_tokens=stats.completion_tokens,
            load_s=stats.load_duration_s,
            prompt_eval_s=stats.prompt_eval_duration_s,
            eval_s=stats.eval_duration_s,
            done_reason=stats.done_reason,
        )

    @property
    def cold_start(self) -> bool:
        """Model bu istekte belleğe yüklendi mi? (İlk mesaj veya model değişimi.)"""
        return self.load_s > COLD_START_THRESHOLD_S

    @property
    def truncated(self) -> bool:
        """Cevap max_tokens sınırına takılıp yarıda mı kesildi?"""
        return self.done_reason == "length"

    def as_row(self, digits: int = 3) -> dict[str, Any]:
        """CSV/DataFrame satırı: tüm alanlar + cold_start/truncated, süreler yuvarlanmış."""
        row = asdict(self)
        for key, value in row.items():
            if isinstance(value, float):
                row[key] = round(value, digits)
        row["cold_start"] = self.cold_start
        row["truncated"] = self.truncated
        return row


def format_metrics(m: Metrics, detailed: bool = False) -> str:
    """Cevabın altına yazılacak kısa metin.

    Kısa:     "qwen2.5:3b · 1.2 sn · 24 tok/s"
    Ayrıntılı: "qwen2.5:3b · 1.2 sn · 24 tok/s · ilk token 0.31 sn · 28 token · model yüklendi 2.1 sn"
    """
    parts = [m.model, f"{m.total_s:.1f} sn"]
    if m.tokens_per_s > 0:
        parts.append(f"{m.tokens_per_s:.0f} tok/s")
    if detailed:
        if m.ttft_s is not None:
            parts.append(f"ilk token {m.ttft_s:.2f} sn")
        parts.append(f"{m.completion_tokens} token")
        if m.cold_start:
            parts.append(f"model yüklendi {m.load_s:.1f} sn")
    if m.truncated:
        parts.append("⚠ cevap kesildi (max token)")
    return " · ".join(parts)


# --------------------------------------------------------------------------- ölçüm
@dataclass
class Measurement:
    content: str
    metrics: Metrics


def measure(
    client: "LLMClient",
    messages: Sequence["Message"],
    model: str,
    options: Mapping[str, Any] | None = None,
) -> Measurement:
    """Bir isteği akışlı gönderip cevabı ve metriklerini döndürür.

    Arayüzle aynı yoldan (stream_chat) ölçer, böylece TTFT de dahil olur.
    LLMError fırlatabilir; çağıran yakalamalı.
    """
    stream = client.stream_chat(messages, model=model, options=options)
    for _ in stream:
        pass
    return Measurement(stream.result.content, Metrics.from_stats(stream.result.stats))


def warmup(
    client: "LLMClient",
    model: str,
    messages: Sequence["Message"] | None = None,
    options: Mapping[str, Any] | None = None,
) -> Metrics:
    """Modeli ölçümden önce hazırlar; sonucu ölçüme katılmaz.

    messages/options verilirse isteğin aynısı gönderilir. Deneyde ölçülecek isteklerle
    aynı sistem promptu ve ayarları vermek gerekir: denemelerde (#14, Windows) Ollama
    "yükleme süresi"ni ~0 bildirdiği hâlde, ısıtmadan sonraki ilk gerçek istekte ilk
    token 13 sn'ye kadar gecikebildi. Verilmezse tek token'lık kısa bir istek gönderilir.
    """
    if messages is None:
        messages = [{"role": "user", "content": "Merhaba"}]
        options = {**(options or {}), "max_tokens": 1}
    return measure(client, messages, model, options).metrics


# --------------------------------------------------------------------------- özet
SUMMARY_FIELDS = ("ttft_s", "total_s", "tokens_per_s")


def summarize(metrics: Iterable[Metrics], exclude_cold: bool = True) -> dict[str, Any]:
    """Birden çok ölçümün özeti: her alan için ortalama, medyan, min, maks.

    Düz bir dict döner (ör. "total_s_mean"), doğrudan CSV/DataFrame satırı olabilir.
    exclude_cold=True ise soğuk başlangıçlı ölçümler özetten çıkarılır ve sayıları
    "cold_starts" alanında verilir. Ölçüm yoksa değerler None olur.
    """
    all_metrics = list(metrics)
    used = [m for m in all_metrics if not (exclude_cold and m.cold_start)]
    out: dict[str, Any] = {
        "model": _single_model(all_metrics),
        "n": len(used),
        "cold_starts": sum(m.cold_start for m in all_metrics),
        "truncated": sum(m.truncated for m in used),
    }
    for name in SUMMARY_FIELDS:
        values = [getattr(m, name) for m in used if getattr(m, name) is not None]
        out[f"{name}_mean"] = statistics.fmean(values) if values else None
        out[f"{name}_median"] = statistics.median(values) if values else None
        out[f"{name}_min"] = min(values) if values else None
        out[f"{name}_max"] = max(values) if values else None
    return out


def _single_model(metrics: Sequence[Metrics]) -> str | None:
    models = {m.model for m in metrics}
    if len(models) == 1:
        return models.pop()
    return None if not models else "karışık"
