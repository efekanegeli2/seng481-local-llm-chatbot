"""Belge aramasından önce kısa takip sorularını ve gündelik terimleri işler."""

import re
from textwrap import shorten
from typing import Mapping, Sequence


_FOLLOW_UP = re.compile(
    r"(?:peki[,\s]+)?(?P<question>"
    r"kaç (?:dakika|saat|gün|hafta|ay|yıl|kişi|adet|tane|kitap|tl)(?: (?:sürer|tutar|öderim))?"
    r"|kaçta (?:açılır|kapanır)|ne kadar(?: (?:sürer|tutar|öderim))?"
    r"|hangi sayfada|nerede geçiyor|neden|nasıl)",
    re.IGNORECASE,
)

_LATE_BOOK_RETURN_FEE = re.compile(
    r"(?:bir |normal )?kitab[ıi](?:m[ıi])? (?:geç|süresinden sonra) "
    r"(?:getirirsem|verirsem|iade edersem|teslim edersem),? "
    r"(?:ne kadar (?:ceza|gecikme ücreti) öderim|(?:ceza|gecikme ücreti) ne kadar(?: olur)?)",
    re.IGNORECASE,
)


def include_question_context(question: str, history: Sequence[Mapping[str, str]]) -> str:
    """Öznesi olmayan takip sorusuna son açık kullanıcı sorusunun konusunu ekler."""
    follow_up = _FOLLOW_UP.fullmatch(" ".join(question.split()).rstrip(" ?!."))
    if follow_up is None:
        return question

    for message in reversed(history):
        if message.get("role") != "user":
            continue
        previous = " ".join(message.get("content", "").split()).rstrip(" ?!.")
        if previous and _FOLLOW_UP.fullmatch(previous) is None:
            topic = shorten(previous, width=400, placeholder="").strip() or previous[:400]
            return f"{topic}? Peki {follow_up.group('question').lower()}?"

    return question


def normalize_document_question(question: str) -> str:
    """Basit geç iade sorusunu belge dilindeki günlük ücret ifadesiyle sorar."""
    text = " ".join(question.split()).rstrip(" ?!.")
    if _LATE_BOOK_RETURN_FEE.fullmatch(text):
        # Miktar, süre, rezerv türü veya ödeme yeri içeren sorular kendi haliyle gider.
        return "Süresi içinde iade edilmeyen bir kitap için günlük gecikme ücreti ne kadar?"
    return question
