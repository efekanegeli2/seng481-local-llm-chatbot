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
