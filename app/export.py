"""Sohbeti dosya olarak dışa aktarma: Markdown (okunaklı) ve JSON (makine için). Sorumlu: #15

Örnek:
    info = ExportInfo(title="Kütüphane saatleri", model="qwen2.5:3b", persona="🎓 Ders Asistanı")
    md = to_markdown(messages, info)          # st.download_button(data=md, file_name=...)
    js = to_json(messages, info)
    export_filename(info, "md")               # "kutuphane-saatleri-2026-12-07.md"

`messages`, arayüzün session_state'te tuttuğu biçimdedir: {"role", "content"} ve varsa
"metrics" (metin) ile "sources" ([(etiket, önizleme), ...]). Sistem mesajları dosyaya yazılmaz.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Mapping, Sequence

FORMAT_NAME = "seng481-chat"
FORMAT_VERSION = 1

MODE_LABELS = {"chat": "Serbest sohbet", "document": "Dokümanla sohbet (RAG)"}
ROLE_HEADINGS = {"user": "🧑 Kullanıcı", "assistant": "🤖 Asistan"}
MONTHS = (
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
)
_ASCII = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


@dataclass(frozen=True)
class ExportInfo:
    title: str
    model: str
    persona: str | None = None  # None: persona kullanılmıyor (ör. RAG modu)
    mode: str = "chat"
    exported_at: datetime = field(default_factory=lambda: datetime.now().astimezone())
    created_at: datetime | None = None  # sohbet kaydedildiyse ilk mesajın zamanı


def _visible(messages: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    return [m for m in messages if m.get("role") in ROLE_HEADINGS]


def format_date(value: datetime) -> str:
    """7 Aralık 2026, 14:05"""
    return f"{value.day} {MONTHS[value.month - 1]} {value.year}, {value:%H:%M}"


# --------------------------------------------------------------------------- Markdown
def to_markdown(messages: Sequence[Mapping[str, Any]], info: ExportInfo) -> str:
    visible = _visible(messages)
    rows = [("Model", f"`{info.model}`")]
    if info.persona:
        rows.append(("Persona", info.persona))
    rows.append(("Mod", MODE_LABELS.get(info.mode, info.mode)))
    if info.created_at:
        rows.append(("Başlangıç", format_date(info.created_at)))
    rows.append(("Dışa aktarma", format_date(info.exported_at)))
    rows.append(("Mesaj sayısı", str(len(visible))))

    lines = [f"# {_one_line(info.title)}", ""]
    lines += [f"- **{key}:** {_one_line(value)}" for key, value in rows]
    lines += ["", "---", ""]

    if not visible:
        lines += ["_Bu sohbette henüz mesaj yok._", ""]
    for message in visible:
        lines += [f"### {ROLE_HEADINGS[message['role']]}", "", message["content"].strip(), ""]
        if metrics := message.get("metrics"):
            lines += [f"_{_one_line(metrics)}_", ""]
        if sources := message.get("sources"):
            lines += ["**Kaynaklar**", ""]
            for label, preview in sources:
                snippet = _one_line(preview)
                lines.append(f"- **{_one_line(label)}**" + (f": {snippet}" if snippet else ""))
            lines.append("")
    lines += ["---", "", "_Yerel LLM Chatbot (SENG 481 · P02) ile dışa aktarıldı._", ""]
    return "\n".join(lines)


def _one_line(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()



# --------------------------------------------------------------------------- JSON
def to_json(messages: Sequence[Mapping[str, Any]], info: ExportInfo) -> str:
    data = {
        "format": FORMAT_NAME,
        "version": FORMAT_VERSION,
        "title": info.title,
        "model": info.model,
        "persona": info.persona,
        "mode": info.mode,
        "created_at": info.created_at.isoformat(timespec="seconds") if info.created_at else None,
        "exported_at": info.exported_at.isoformat(timespec="seconds"),
        "messages": [_message_json(m) for m in _visible(messages)],
    }
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def _message_json(message: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"role": message["role"], "content": message["content"]}
    if message.get("metrics"):
        out["metrics"] = message["metrics"]
    if message.get("sources"):
        out["sources"] = [{"label": label, "preview": preview} for label, preview in message["sources"]]
    return out


# --------------------------------------------------------------------------- dosya adı
def export_filename(info: ExportInfo, extension: str) -> str:
    """Türkçe karakterleri sadeleştirilmiş, her işletim sisteminde güvenli dosya adı."""
    text = info.title.translate(_ASCII)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()[:50].rstrip("-") or "sohbet"
    return f"{slug}-{info.exported_at:%Y-%m-%d}.{extension.lstrip('.')}"
