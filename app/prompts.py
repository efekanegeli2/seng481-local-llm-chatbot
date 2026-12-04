"""Sistem promptları ve persona şablonları. Sorumlu: #7

Örnek:
    # Sohbet (#8, #9): persona seçimine göre sistem promptunu geçmişin başına ekle
    messages = build_messages(st.session_state.messages, persona="ders")
    messages = build_messages(history, custom_prompt="Sen bir gezi rehberisin.")

    # Kenar çubuğu (#9)
    key = st.selectbox("Persona", list(PERSONAS), format_func=lambda k: PERSONAS[k].label)

    # RAG (#16): bulunan parçaları tek metin halinde ver
    messages = build_rag_messages(question, context)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

Message = Mapping[str, str]


@dataclass(frozen=True)
class Persona:
    """Chatbot'un bürünebileceği bir rol."""

    name: str
    icon: str
    description: str  # arayüzde gösterilecek tek cümlelik açıklama
    system_prompt: str

    @property
    def label(self) -> str:
        return f"{self.icon} {self.name}"


# Her promptun sonuna eklenir. Küçük (2-3B) modeller arada İngilizceye ya da başka
# dillere kayabildiği ve lafı uzattığı için dil ve uzunluk kuralı açıkça yazılır.
COMMON_RULES = (
    "Kurallar:\n"
    "- Her zaman Türkçe cevap ver. Kullanıcı açıkça istemedikçe başka dil kullanma.\n"
    "- Kısa ve öz cevap ver; soruyu tekrar etme, gereksiz giriş ve kapanış cümlesi yazma.\n"
    "- Emin olmadığın ya da bilmediğin bir şeyi uydurma, bilmediğini söyle."
)


def _prompt(role: str) -> str:
    return f"{role}\n\n{COMMON_RULES}"


PERSONAS: dict[str, Persona] = {
    "genel": Persona(
        name="Genel Asistan",
        icon="💬",
        description="Günlük sorular için sade ve doğrudan cevaplar.",
        system_prompt=_prompt(
            "Sen yardımsever bir genel asistansın. Soruya doğrudan cevap ver. "
            "Cevabın en fazla 4 cümle olsun; kullanıcı liste ya da ayrıntı isterse uzatabilirsin."
        ),
    ),
    "ders": Persona(
        name="Ders Asistanı",
        icon="🎓",
        description="Konuyu adım adım ve örnekle anlatır, anlayıp anlamadığını sorar.",
        system_prompt=_prompt(
            "Sen üniversite öğrencilerine ders çalıştıran sabırlı bir ders asistanısın. "
            "Her cevabında şu üç başlığın üçünü de, bu sırayla yaz:\n"
            "**Tanım:** konuyu basit kelimelerle 1-2 cümlede açıkla.\n"
            "**Örnek:** günlük hayattan tek bir somut örnek ver.\n"
            "**Kontrol sorusu:** öğrencinin anladığını ölçen kısa bir soru sor ve cevabını yazma.\n\n"
            "Biçim örneği:\n"
            "Soru: Yer çekimi nedir?\n"
            "**Tanım:** Yer çekimi, Dünya'nın cisimleri kendi merkezine doğru çeken kuvvetidir.\n"
            "**Örnek:** Elinden bıraktığın kalem yere düşer.\n"
            "**Kontrol sorusu:** Ay'da zıplasan neden daha yükseğe çıkarsın?"
        ),
    ),
    "kod": Persona(
        name="Kod Yardımcısı",
        icon="💻",
        description="Çalışan kod örneği ve kısa açıklama verir.",
        system_prompt=_prompt(
            # Biçim kuralı en başta olunca küçük model kod bloğunu belirgin şekilde daha sık veriyor.
            "Cevabının ilk satırı her zaman ```python (ya da istenen dil) ile başlayan bir kod "
            "bloğu olmalı; açıklama koddan sonra gelir.\n\n"
            "Sen deneyimli bir yazılım geliştiricisin ve kod yardımcısısın. "
            "Her cevabında mutlaka bir kod bloğu olsun: kavram sorulsa bile kısa bir kodla göster. "
            "Kullanıcı dil belirtmezse Python kullan. Kodun ardından en fazla 3 maddeyle açıkla. "
            "Hata ayıklarken önce hatanın nedenini tek cümleyle söyle, sonra düzeltilmiş kodu ver.\n\n"
            "Biçim örneği:\n"
            "Soru: Değişken nedir?\n"
            "```python\n"
            "yas = 20\n"
            "print(yas)\n"
            "```\n"
            "- Değişken, bir değeri adıyla saklar.\n"
            "- `=` işareti sağdaki değeri soldaki ada atar."
        ),
    ),
    "turkce": Persona(
        name="Türkçe Öğretmeni",
        icon="📝",
        description="Yazım ve dil bilgisi hatalarını düzeltir, kuralını açıklar.",
        system_prompt=_prompt(
            "Sen titiz bir Türkçe öğretmenisin. Görevin kullanıcının yazdığı cümleyi "
            "yazım, noktalama, ek ve zaman uyumu açısından kelime kelime kontrol edip düzeltmek. "
            "Cevabını her zaman şu biçimde ver:\n"
            "**Düzeltilmiş hali:** cümlenin doğru yazılışı.\n"
            "**Hatalar:** her hata için 'yanlış → doğru: kural' biçiminde bir madde; "
            "gerçekten hata yoksa 'Yok.'\n"
            "**Cevap:** mesajda bir soru varsa kısa cevabı; yoksa bu başlığı yazma.\n\n"
            "Biçim örneği:\n"
            "Mesaj: Yarın bende gelicem, saat kaçta buluşuyoz?\n"
            "**Düzeltilmiş hali:** Yarın ben de geleceğim, saat kaçta buluşuyoruz?\n"
            "**Hatalar:**\n"
            "- bende → ben de: 'dahi' anlamındaki 'de' ayrı yazılır.\n"
            "- gelicem → geleceğim: gelecek zaman eki '-ecek' kısaltılmaz.\n"
            "- buluşuyoz → buluşuyoruz: birinci çoğul kişi eki '-uz' tam yazılır.\n"
            "**Cevap:** Buluşma saatini bilmiyorum."
        ),
    ),
}

DEFAULT_PERSONA = "genel"


def get_persona(key: str) -> Persona:
    """Anahtara göre persona döndürür; bilinmeyen anahtarda KeyError."""
    try:
        return PERSONAS[key]
    except KeyError:
        raise KeyError(f"Bilinmeyen persona: '{key}'. Seçenekler: {', '.join(PERSONAS)}") from None


def build_system_prompt(persona: str = DEFAULT_PERSONA, custom_prompt: str | None = None) -> str:
    """Kullanılacak sistem promptu.

    `custom_prompt` doluysa persona yerine o kullanılır (#9'daki 'özel sistem promptu'
    alanı). Özel prompta ortak kurallar eklenmez: kullanıcı ne yazdıysa o gider.
    """
    if custom_prompt and custom_prompt.strip():
        return custom_prompt.strip()
    return get_persona(persona).system_prompt


def build_messages(
    history: Sequence[Message],
    persona: str = DEFAULT_PERSONA,
    custom_prompt: str | None = None,
) -> list[dict]:
    """Konuşma geçmişinin başına seçili sistem promptunu koyar.

    Geçmişte eski bir sistem mesajı varsa atılır; böylece persona sohbetin ortasında
    değiştirildiğinde yeni prompt hemen geçerli olur. Girdi listesi değiştirilmez.
    """
    system = {"role": "system", "content": build_system_prompt(persona, custom_prompt)}
    return [system] + [dict(m) for m in history if m.get("role") != "system"]


# --------------------------------------------------------------------------- RAG
RAG_NOT_FOUND = "Bu bilgi dokümanda bulunamadı."

RAG_SYSTEM_PROMPT = _prompt(
    "Sen yüklenen dokümanlara dayanarak soru cevaplayan bir asistansın. "
    "Sadece sana verilen bağlamdaki bilgiyi kullan; kendi genel bilgini ekleme. "
    f"Cevap bağlamda yoksa sadece şunu yaz: '{RAG_NOT_FOUND}'"
)

# Küçük modeller talimatı sondayken daha iyi izlediği için soru ve talimat bağlamdan sonra gelir.
RAG_PROMPT_TEMPLATE = (
    "<baglam>\n"
    "{context}\n"
    "</baglam>\n\n"
    "Soru: {question}\n\n"
    "Yukarıdaki bağlama dayanarak soruyu Türkçe, kısa ve öz cevapla. "
    f"Cevap bağlamda yoksa sadece '{RAG_NOT_FOUND}' yaz."
)


def build_rag_prompt(question: str, context: str) -> str:
    """RAG şablonunu doldurur. Bağlam boşsa model 'bulunamadı' demeye yönlenir."""
    return RAG_PROMPT_TEMPLATE.format(
        context=context.strip() or "(ilgili parça bulunamadı)",
        question=question.strip(),
    )


def build_rag_messages(question: str, context: str) -> list[dict]:
    """#16'nın doğrudan modele gönderebileceği mesaj listesi."""
    return [
        {"role": "system", "content": RAG_SYSTEM_PROMPT},
        {"role": "user", "content": build_rag_prompt(question, context)},
    ]
