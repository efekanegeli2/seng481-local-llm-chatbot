"""Persona promptlarını gerçek modelle yan yana deneme (#7).

Kullanım:
    python scripts/persona_dene.py                          # her personaya örnek sorular
    python scripts/persona_dene.py --model gemma2:2b
    python scripts/persona_dene.py --soru "Döngü nedir?"    # kendi sorun
    python scripts/persona_dene.py --rag                    # RAG şablonunu dene
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.llm_client import DEFAULT_MODEL, LLMClient, LLMError  # noqa: E402
from app.prompts import PERSONAS, build_messages, build_rag_messages  # noqa: E402

# İlk iki soru bütün personalara sorulur: cevaplar yan yana karşılaştırılabilsin.
QUESTIONS = [
    "Döngü nedir?",
    "Ben dün okula gidiyorum ama herkez evdeydi. Neden olabilir?",
]

RAG_CONTEXT = (
    "[ornek.pdf, s.2] Lisans öğrencileri aynı anda en fazla 6 kitabı 21 gün süreyle "
    "ödünç alabilir. Ödünç süresi en fazla 2 kez uzatılabilir."
)
RAG_QUESTIONS = [
    "Lisans öğrencisi kaç kitap alabilir?",  # cevap bağlamda var
    "Kütüphanenin telefon numarası nedir?",  # cevap bağlamda yok
]


def ask(client: LLMClient, messages: list[dict], model: str, temperature: float) -> None:
    result = client.chat(
        messages, model=model, options={"temperature": temperature, "max_tokens": 400}
    )
    print(result.content.strip())
    print(f"  [{result.stats.completion_tokens} token · {result.stats.wall_time_s:.1f} sn]\n")


def main() -> int:
    # Çıktı dosyaya yönlendirilince Windows'ta Türkçe karakterler/emoji bozulmasın.
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Persona promptlarını modelle dene")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--temperature", type=float, default=0.3)
    parser.add_argument("--soru", help="örnek sorular yerine bu soruyu sor")
    parser.add_argument("--rag", action="store_true", help="RAG şablonunu dene")
    args = parser.parse_args()

    client = LLMClient()
    print(f"Model: {args.model} · temperature: {args.temperature}\n")
    try:
        if args.rag:
            for question in [args.soru] if args.soru else RAG_QUESTIONS:
                print(f"=== RAG: {question}")
                ask(client, build_rag_messages(question, RAG_CONTEXT), args.model, 0.0)
            return 0

        for question in [args.soru] if args.soru else QUESTIONS:
            for key, persona in PERSONAS.items():
                print(f"=== {persona.name}: {question}")
                messages = build_messages([{"role": "user", "content": question}], persona=key)
                ask(client, messages, args.model, args.temperature)
        return 0
    except LLMError as e:
        print(f"\nHata: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
