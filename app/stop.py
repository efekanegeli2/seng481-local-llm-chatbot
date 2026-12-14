"""Cevap üretimini durdurma. Sorumlu: #18

Streamlit'te bir düğmeye basmak çalışan betiği keser (araç çubuğundaki "Stop" ile aynı yol).
Kesilen çalışmada o ana kadar gelen metin kaybolmasın diye akıştan geçen parçaları saklarız.

Dikkat: durdurma isteği beklerken `st.*` çağrıları ve `st.session_state` erişimi bile
StopException fırlatır. Bu yüzden kesinti anında hiçbir `st` çağrısına güvenilmez; parçalar düz
bir sözlükte biriktirilir ve kesilen tur bir SONRAKİ çalıştırmanın başında sohbete işlenir.

Akış (app/main.py):
    begin_turn(history_key, mode, user_message, messages, conversation_id)   # tur başında
    st.write_stream(record_chunks(stream))           # parçalar sözlüğe yazılır
    close_turn()                                     # cevap tamamlandı ya da hata verdi: kurtarma gerekmez
    ...
    # bir sonraki çalıştırmanın başında:
    if stopped := take_stopped_turn(): ...   # sorunun sorulduğu sohbete ekle (kullanıcı başka sohbete geçmiş olabilir)
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

import streamlit as st

PENDING_KEY = "pending_turn"
STOPPED_NOTE = "⏹ Cevap durduruldu"
NO_ANSWER_TEXT = "*Cevap gelmeden durduruldu.*"  # ilk parça gelmeden durdurulursa soru yine de sohbette kalır

_active = threading.local()  # betik iş parçacığına bağlı: her oturumun kendi turu


@dataclass(frozen=True)
class StoppedTurn:
    history_key: str
    mode: str
    user: dict
    answer: dict
    messages: list  # sorunun sorulduğu sohbetin mesaj listesi (ekrandaki sohbetle karşılaştırmak için)
    conversation_id: int | None  # o sohbetin veritabanındaki numarası (None: henüz kaydedilmemişti)


def stop_button(slot):
    """Üretim sürerken görünen Durdur düğmesi; `slot` (st.empty) temizlenince kaybolur."""
    slot.button("⏹ Durdur", key="stop-generation", help="Cevabı burada kes; o ana kadarki metin sohbette kalır.")


def begin_turn(
    history_key: str, mode: str, user_message: dict, messages: list, conversation_id: int | None = None
) -> None:
    pending = {
        "history_key": history_key, "mode": mode, "user": user_message, "messages": messages,
        "conversation_id": conversation_id, "chunks": [], "closed": False,
    }
    st.session_state[PENDING_KEY] = pending
    _active.pending = pending


def record_chunks(stream):
    """Akıştan geçen metin parçalarını turun sözlüğünde biriktirir ve aynen iletir."""
    pending = getattr(_active, "pending", None)
    for chunk in stream:
        if pending is not None:
            pending["chunks"].append(chunk)
        yield chunk


def close_turn() -> None:
    """Tur kendi yolundan bitti (cevap, hata ya da boş yanıt); kesinti sayılmaz. `st` çağırmaz."""
    pending = getattr(_active, "pending", None)
    if pending is not None:
        pending["closed"] = True


def stopped_answer(partial: str) -> dict:
    """Kesilen cevabın sohbete eklenecek hali; hiç metin gelmediyse yer tutucu metin."""
    return {"role": "assistant", "content": partial if partial.strip() else NO_ANSWER_TEXT, "metrics": STOPPED_NOTE}


def take_stopped_turn() -> StoppedTurn | None:
    """Önceki çalıştırma yarıda kesildiyse o turu (soru + gelen kısmi cevap ya da yer tutucu) döndürür."""
    pending = st.session_state.pop(PENDING_KEY, None)
    if not pending or pending["closed"]:
        return None
    answer = stopped_answer("".join(pending["chunks"]))
    return StoppedTurn(
        pending["history_key"], pending["mode"], pending["user"], answer, pending["messages"], pending["conversation_id"]
    )
