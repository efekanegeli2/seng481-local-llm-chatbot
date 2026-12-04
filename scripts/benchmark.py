"""Yüklü modellerin hızını ölçer: ilk token süresi, toplam süre, token/s (#14).

Her model önce ısıtılır (belleğe yüklenir), sonra her prompt --repeat kez sorulur.
Ölçüm app.metrics.measure ile yapılır; arayüzdeki sayılarla aynı tanımları kullanır.
Bu script hız içindir; kalite karşılaştırması #22'nin işidir.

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
            print(f"== {model}  (ısıtma: {w.total_s:.1f} sn)")
            runs = []
            for p_idx, prompt in enumerate(PROMPTS):
                for r in range(args.repeat):
                    run = measure(client, [SYSTEM, {"role": "user", "content": prompt}], model, options)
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

    header = f"{'model':<16}{'n':>4}{'ilk token (sn)':>16}{'toplam (sn)':>13}{'tok/s':>8}{'kesilen':>9}"
    print(header)
    print("-" * len(header))
    for s in summaries:
        print(f"{s['model']:<16}{s['n']:>4}{f(s['ttft_s_median']):>16}{f(s['total_s_median']):>13}"
              f"{f(s['tokens_per_s_median'], 1):>8}{s['truncated']:>9}")
    print("(medyan değerler; soğuk başlangıçlar hariç)")


if __name__ == "__main__":
    raise SystemExit(main())
