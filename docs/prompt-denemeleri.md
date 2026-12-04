# Prompt denemeleri (#7)

**Tarih:** 4 Aralık 2026 · **Model:** `qwen2.5:3b` (Q4_K_M) · **Ollama:** 0.40.21, GPU üzerinde, yaklaşık 80–125 token/s

Örneklem küçüktür; sayılar prompt sürümlerini karşılaştırmak içindir, model başarısı olarak genellenmemelidir.

## Kod Yardımcısı: kod bloğu verme oranı

6 soru × 3 tekrar, `temperature=0.3`.

| Sürüm | Kod bloklu cevap |
|---|---|
| Biçim kuralı rol tanımının içinde, biçim örneğiyle | 5/18 |
| "İlk satır kod bloğu olmalı" kuralı en sonda | 8/18 |
| **Aynı kural en başta (seçilen)** | **12/18** |

Kavram sorularında (ör. "Sözlük nedir?") model hâlâ bazen düz yazıyla cevap veriyor.

## Türkçe Öğretmeni: hata düzeltme

6 cümlede beklenen 13 düzeltme/koruma, `temperature=0`.

| Sürüm | Doğru |
|---|---|
| **Biçim örnekli, ortak kurallarla (seçilen)** | **5/13** |
| Sade talimat | 5/13 |
| İki örnekli | 4/13 |
| İki örnek ve sık hata listesi | 4/13 |

Denenen hiçbir sürümde model "yanlız", "birşey", "herşey" gibi yaygın hataları güvenilir biçimde düzeltemedi; "Hatalar" bölümüne çoğu zaman yanlışlıkla "Yok" yazıyor. Sorun bu denemelerde prompttan çok modelin sınırı gibi görünüyor. Daha büyük ya da farklı bir modelle (#22) tekrar denenmeli; demoda bu persona dikkatli kullanılmalı.

## Ders Asistanı ve Genel Asistan

Ders Asistanı biçim örneğiyle üç başlığı çoğu soruda veriyor; soru yazım hatalı bir şikâyet cümlesi olduğunda "Örnek" başlığını atlayabiliyor. İki personanın içerik doğruluğu zayıf kalabiliyor (ör. "Döngü nedir?" sorusunda programlama dışı, bulanık tanımlar).

Personalar biçim olarak birbirinden belirgin şekilde ayrılıyor (düz cevap / üç başlık / kod bloğu / düzeltme raporu).

## RAG şablonu

Değerlendirme soru setindeki (#20) 9 doküman sorusu, `temperature=0`. Gerçek arama (#13, #16) yerine bağlam olarak sorunun doğru sayfaları elle verildi; cevapsız sorularda ilk iki sayfa verildi.

| Sonuç | Sorular |
|---|---|
| Doğru (7/9) | rag-01 – rag-03, rag-05, rag-06, cevapsız rag-08 ve rag-09 ("dokümanda bulunamadı") |
| Yanlış (2/9) | rag-04 (hesap gerektiriyor), rag-07 (iki sayfayı birleştirmek gerekiyor) |

Sistem promptuna "gerekirse hesapla" talimatı eklemek iki soruyu da düzeltmediği için eklenmedi.

## Tekrar çalıştırma

```bash
python scripts/persona_dene.py          # personalar yan yana
python scripts/persona_dene.py --rag    # RAG şablonu
```

## Demo notu

Kurulumdan sonraki ilk istek yaklaşık 105 saniye sürdü; sonraki ilk istekler birkaç saniyede döndü. Demo makinesinde (#35) model sunumdan önce bir kez çalıştırılmalı.
