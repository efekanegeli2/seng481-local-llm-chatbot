"""Yüklü modellerin hızını ölçer: ilk token süresi, toplam süre, token/s (#14).

Her model önce belleğe yüklenir. Sonra her prompt bir kez ısıtma için (aynı mesaj ve
ayarlarla) sorulur ve bu tur ölçüme katılmaz; ardından --repeat kez ölçülür. Isıtma
gerekli: ilk gerçek istekte ilk token süresi, Ollama yükleme süresini ~0 bildirse bile
saniyelerce uzayabiliyor (Windows denemesi: gemma2:2b'de 13 sn).
Ölçüm app.metrics.measure ile yapılır; arayüzdeki sayılarla aynı tanımları kullanır.
Bu script hız içindir; kalite karşılaştırması #22'nin işidir. Modelleri hızla
karşılaştırırken tok/s ve ilk token süresine bakın; toplam süre cevap uzunluğuna bağlıdır.

Kullanım:
    python scripts/benchmark.py                                   # 3 sohbet modeli
    python scripts/benchmark.py --models qwen2.5:3b gemma2:2b --repeat 5
    python scripts/benchmark.py --csv eval/results/hiz.csv        # ham ölçümleri kaydet
"""

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.llm_client import LLMClient, LLMError  # noqa: E402
from app.metrics import format_metrics, measure, summarize, warmup  # noqa: E402

DEFAULT_MODELS = ["qwen2.5:3b", "llama3.2:3b", "gemma2:2b"]
PROMPTS = [
    "Türkiye'nin başkenti neresidir? Tek cümleyle cevap ver.",
    "Yapay zekâ nedir? Üç cümleyle açıkla.",
    "Python'da bir listeyi ters çevirmenin iki yolunu kısaca yaz.",
]
SYSTEM = {"role": "system", "content": "Türkçe, kısa ve net cevap ver."}


def main() -> int:
    parser = argparse.ArgumentParser(description="Yerel modellerin hız ölçümü")
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    parser.add_argument("--repeat", type=int, default=3, help="her prompt kaç kez sorulsun (varsayılan 3)")
    parser.add_argument("--max-tokens", type=int, default=256)
    parser.add_argument("--csv", type=Path, help="ham ölçümleri bu CSV dosyasına yaz")
    args = parser.parse_args()

    client = LLMClient()
    options = {"temperature": 0, "max_tokens": args.max_tokens, "seed": 42}
    rows, summaries = [], []

    try:
        installed = set(client.list_models())
        for model in args.models:
            if model not in installed:
                print(f"! {model} yüklü değil, atlanıyor (ollama pull {model})\n")
                continue
            w = warmup(client, model)
            print(f"== {model}  (model yükleme: {w.total_s:.1f} sn)")
            runs = []
            for p_idx, prompt in enumerate(PROMPTS):
                messages = [SYSTEM, {"role": "user", "content": prompt}]
                w = warmup(client, model, messages, options)
                print(f"   p{p_idx} ısıtma (sayılmaz): {format_metrics(w, detailed=True)}")
                for r in range(args.repeat):
                    run = measure(client, messages, model, options)
                    runs.append(run.metrics)
                    rows.append({"prompt": p_idx, "repeat": r, **run.metrics.as_row()})
                    print(f"   p{p_idx} #{r + 1}: {format_metrics(run.metrics, detailed=True)}")
            summaries.append(summarize(runs))
            print()
    except LLMError as e:
        print(f"Hata: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nDurduruldu.")

    if summaries:
        print_table(summaries)
    if args.csv and rows:
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\n{len(rows)} ölçüm kaydedildi: {args.csv}")
    return 0


def print_table(summaries: list[dict]) -> None:
    def f(v, d=2):
        return "-" if v is None else f"{v:.{d}f}"

    header = (f"{'model':<16}{'n':>4}{'ilk token med':>15}{'ilk token ort':>15}{'ilk token maks':>16}"
              f"{'toplam med':>12}{'tok/s med':>11}{'kesilen':>9}")
    print(header)
    print("-" * len(header))
    for s in summaries:
        print(f"{s['model']:<16}{s['n']:>4}{f(s['ttft_s_median']):>15}{f(s['ttft_s_mean']):>15}"
              f"{f(s['ttft_s_max']):>16}{f(s['total_s_median']):>12}{f(s['tokens_per_s_median'], 1):>11}"
              f"{s['truncated']:>9}")
    print("(süreler saniye; ısıtma turları ve soğuk başlangıçlar hariç. Ortalama medyandan çok")
    print(" büyükse ölçümlerde sıçrama var: ham değerlere bakın.)")


if __name__ == "__main__":
    raise SystemExit(main())
