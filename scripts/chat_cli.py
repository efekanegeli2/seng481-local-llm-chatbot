"""Terminalden hızlı sohbet testi (#5).

Kullanım:
    python scripts/chat_cli.py                       # varsayılan model
    python scripts/chat_cli.py --model llama3:latest
    python scripts/chat_cli.py --list                # yüklü modeller
Çıkmak için: boş satır veya Ctrl+C
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.llm_client import DEFAULT_MODEL, LLMClient, LLMError  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Yerel LLM ile terminal sohbeti")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--list", action="store_true", help="yüklü modelleri listele")
    args = parser.parse_args()

    client = LLMClient()
    try:
        if args.list:
            print("\n".join(client.list_models()))
            return 0

        messages = [{"role": "system", "content": "Türkçe, kısa ve net cevap ver."}]
        print(f"Model: {args.model}  (çıkmak için boş satır)\n")
        while True:
            question = input("Sen: ").strip()
            if not question:
                return 0
            messages.append({"role": "user", "content": question})
            print("Bot: ", end="", flush=True)
            stream = client.stream_chat(messages, model=args.model, options={"temperature": args.temperature})
            for piece in stream:
                print(piece, end="", flush=True)
            s = stream.result.stats
            print(f"\n     [{s.completion_tokens} token · {s.tokens_per_second:.1f} tok/s · "
                  f"ilk token {s.time_to_first_token_s or 0:.2f} sn · toplam {s.wall_time_s:.2f} sn]\n")
            messages.append({"role": "assistant", "content": stream.result.content})
    except LLMError as e:
        print(f"\nHata: {e}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
