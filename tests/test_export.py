import json
from datetime import datetime, timedelta, timezone

from app.export import FORMAT_NAME, ExportInfo, export_filename, format_date, to_json, to_markdown

TR = timezone(timedelta(hours=3))
WHEN = datetime(2026, 12, 7, 14, 5, tzinfo=TR)

MESSAGES = [
    {"role": "system", "content": "GİZLİ SİSTEM PROMPTU"},
    {"role": "user", "content": "Kütüphane kaçta kapanıyor?"},
    {"role": "assistant", "content": "Hafta içi **22.00**'de kapanır.", "metrics": "qwen2.5:3b · 1.2 sn · 24 tok/s"},
    {"role": "user", "content": "Hafta sonu?"},
    {
        "role": "assistant",
        "content": "Cumartesi 18.00.",
        "sources": [("yonerge.pdf · s.3", "Hafta sonu\n  18.00'e kadar | açık"), ("yonerge.pdf · s.4", "")],
    },
]


def info(**kw):
    base = dict(title="Kütüphane saatleri", model="qwen2.5:3b", persona="🎓 Ders Asistanı", exported_at=WHEN)
    return ExportInfo(**{**base, **kw})


def test_markdown_has_header_metadata_and_turns_in_order():
    md = to_markdown(MESSAGES, info(created_at=WHEN - timedelta(days=1)))
    assert md.startswith("# Kütüphane saatleri\n")
    for expected in (
        "- **Model:** `qwen2.5:3b`",
        "- **Persona:** 🎓 Ders Asistanı",
        "- **Mod:** Serbest sohbet",
        "- **Başlangıç:** 6 Aralık 2026, 14:05",
        "- **Dışa aktarma:** 7 Aralık 2026, 14:05",
        "- **Mesaj sayısı:** 4",
    ):
        assert expected in md
    order = [md.index(text) for text in ("Kütüphane kaçta", "**22.00**", "Hafta sonu?", "Cumartesi")]
    assert order == sorted(order)
    assert md.count("### 🧑 Kullanıcı") == 2 and md.count("### 🤖 Asistan") == 2
    assert "_qwen2.5:3b · 1.2 sn · 24 tok/s_" in md
    assert "<" not in md  # düz metin editöründe de temiz görünsün


def test_markdown_skips_system_prompt():
    assert "GİZLİ" not in to_markdown(MESSAGES, info())
    assert "GİZLİ" not in to_json(MESSAGES, info())


def test_markdown_sources_are_single_line_bullets():
    md = to_markdown(MESSAGES, info())
    assert "- **yonerge.pdf · s.3**: Hafta sonu 18.00'e kadar | açık" in md
    assert "- **yonerge.pdf · s.4**\n" in md


def test_markdown_without_persona_or_messages():
    md = to_markdown([], info(persona=None, mode="document"))
    assert "Persona" not in md
    assert "Dokümanla sohbet (RAG)" in md
    assert "henüz mesaj yok" in md
    assert "Başlangıç" not in md


def test_json_roundtrip():
    data = json.loads(to_json(MESSAGES, info()))
    assert data["format"] == FORMAT_NAME and data["version"] == 1
    assert (data["title"], data["model"], data["persona"], data["mode"]) == (
        "Kütüphane saatleri", "qwen2.5:3b", "🎓 Ders Asistanı", "chat",
    )
    assert data["exported_at"] == "2026-12-07T14:05:00+03:00"
    assert data["created_at"] is None
    assert [m["role"] for m in data["messages"]] == ["user", "assistant", "user", "assistant"]
    assert data["messages"][1]["metrics"].startswith("qwen2.5:3b")
    assert data["messages"][3]["sources"][0] == {"label": "yonerge.pdf · s.3", "preview": "Hafta sonu\n  18.00'e kadar | açık"}
    assert "metrics" not in data["messages"][0]


def test_json_keeps_turkish_characters_readable():
    assert "Kütüphane" in to_json(MESSAGES, info())  # ü kaçışı yok


def test_sources_loaded_from_storage_as_lists_also_work():
    message = {"role": "assistant", "content": "x", "sources": [["a.pdf · s.1", "önizleme"]]}
    assert "- **a.pdf · s.1**: önizleme" in to_markdown([message], info())
    assert json.loads(to_json([message], info()))["messages"][0]["sources"] == [{"label": "a.pdf · s.1", "preview": "önizleme"}]


def test_filename_is_ascii_and_dated():
    assert export_filename(info(), "md") == "kutuphane-saatleri-2026-12-07.md"
    assert export_filename(info(title="Çığ: öğrenci/şube İŞLERİ?"), ".json") == "cig-ogrenci-sube-isleri-2026-12-07.json"
    assert export_filename(info(title="???"), "md") == "sohbet-2026-12-07.md"
    long = export_filename(info(title="kelime " * 30), "md")
    assert len(long) <= len("-2026-12-07.md") + 50 and not long.startswith("-")


def test_format_date_uses_turkish_month_names():
    assert format_date(datetime(2026, 2, 1, 9, 3)) == "1 Şubat 2026, 09:03"
