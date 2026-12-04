"""Persona ve RAG promptları testleri (#7)."""

import pytest

from app.prompts import (
    DEFAULT_PERSONA,
    PERSONAS,
    RAG_NOT_FOUND,
    RAG_PROMPT_TEMPLATE,
    build_messages,
    build_rag_messages,
    build_rag_prompt,
    build_system_prompt,
    get_persona,
)


def test_required_personas_exist():
    names = {p.name for p in PERSONAS.values()}
    assert {"Genel Asistan", "Ders Asistanı", "Kod Yardımcısı", "Türkçe Öğretmeni"} <= names
    assert DEFAULT_PERSONA in PERSONAS


@pytest.mark.parametrize("key", list(PERSONAS))
def test_every_persona_asks_for_short_turkish_answers(key):
    prompt = PERSONAS[key].system_prompt
    assert "Türkçe cevap ver" in prompt
    assert "Kısa ve öz" in prompt


def test_persona_prompts_are_distinct():
    prompts = [p.system_prompt for p in PERSONAS.values()]
    assert len(set(prompts)) == len(prompts)


def test_unknown_persona_raises():
    with pytest.raises(KeyError, match="Bilinmeyen persona"):
        get_persona("yok")


def test_custom_prompt_overrides_persona():
    assert build_system_prompt("kod", "  Sen bir gezi rehberisin. ") == "Sen bir gezi rehberisin."


@pytest.mark.parametrize("empty", [None, "", "   \n"])
def test_blank_custom_prompt_falls_back_to_persona(empty):
    assert build_system_prompt("kod", empty) == PERSONAS["kod"].system_prompt


def test_build_messages_replaces_old_system_message_without_mutating_input():
    history = [
        {"role": "system", "content": "eski"},
        {"role": "user", "content": "Merhaba"},
        {"role": "assistant", "content": "Selam"},
    ]
    original = [dict(m) for m in history]

    messages = build_messages(history, persona="ders")

    assert messages[0] == {"role": "system", "content": PERSONAS["ders"].system_prompt}
    assert messages[1:] == original[1:]
    assert history == original


def test_rag_template_has_required_fields():
    assert "{context}" in RAG_PROMPT_TEMPLATE
    assert "{question}" in RAG_PROMPT_TEMPLATE


def test_rag_prompt_keeps_braces_in_document_text():
    prompt = build_rag_prompt("{x} nedir?", "kod: {'a': 1} {context}")
    assert "kod: {'a': 1} {context}" in prompt
    assert "Soru: {x} nedir?" in prompt


def test_rag_prompt_with_empty_context():
    assert "(ilgili parça bulunamadı)" in build_rag_prompt("Soru?", "  ")


def test_rag_messages_shape():
    system, user = build_rag_messages("Kaç kitap?", "En fazla 6 kitap.")
    assert system["role"] == "system" and RAG_NOT_FOUND in system["content"]
    assert user["role"] == "user" and "En fazla 6 kitap." in user["content"]
