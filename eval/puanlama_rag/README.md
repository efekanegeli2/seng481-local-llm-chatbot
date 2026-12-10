# RAG puanlaması: kayıt (#23)

- **Puanlayıcılar:** Nisa, Eymen (Google Forms, 8 Aralık 2026). Kör puanlama: model adı ve RAG koşulu gizli.
- **Ham yanıtlar:** [`form/yanitlar.csv`](form/yanitlar.csv). Formu denemek için girilen bir test yanıtı analiz dışında bırakıldı.
- **Puan dosyaları:** `nisa.csv`, `eymen.csv`. Aşağıdaki düzeltmelerden sonraki son hâl; değişen her puanın nedeni `yorum` sütununda.
- **Raporlanan ölçütler:** doğruluk (1–5) ve halüsinasyon (0/1). Akıcılık ve Türkçe formda soruldu ama raporlanmadı:
  iki puanlayıcının bu ölçütlerdeki uyumu çok düşüktü (aynı puan %4–6, korelasyon ≈ 0; bir puanlayıcı iki ölçüte
  her cevapta aynı puanı verdi). Türkçe kalitesi #22'de ölçülür.

## Düzeltmeler (sırasıyla)

1. **Ölçek:** Eymen doğrulukta en üst puan olarak 4'ü kullandığını belirtti (hiç 5 vermemişti); 4'leri 5'e çevrildi.
2. **Kurallar** (`../puanlama.md`; iki puanlayıcıya da aynı şekilde uygulandı):
   - **K1:** RAG açıkken verilen "Bu bilgi dokümanda bulunamadı." cevabı halüsinasyon sayılmaz (yanlış olabilir, ama bilgi uydurmaz).
   - **K2:** Cevabı dokümanda olmayan sorularda (`rag-08`, `rag-09`) "bulunamadı" cevabı doğrulukta 5 alır.
   - **K3:** Aynı sorularda, RAG kapalıyken bilgi uydurmadan "bilmiyorum" diyen cevap doğrulukta 4 alır.
3. **Uzlaşma:** Kalan 12 cevap `puanlama.md` ölçütüne göre tek puana bağlandı (tablo aşağıda). İki puanlayıcının
   aynı fikirde olduğu ama ölçüte uymayan iki puan da düzeltildi (`2d94281c`, `8d393eb2`).

## Puanlayıcılar arası uyum (Nisa–Eymen, 54 cevap)

| Aşama | Doğruluk: aynı puan | En fazla 1 fark | Korelasyon | 2+ fark | Halüsinasyon: aynı | Cohen kappa |
|---|---|---|---|---|---|---|
| Ham | %31 | %70 | 0,64 | 16 | %87 | 0,74 |
| Ölçek düzeltmesi | %54 | %70 | 0,67 | 16 | %87 | 0,74 |
| K1–K3 | %67 | %83 | 0,86 | 9 | %91 | 0,81 |
| Uzlaşma | %87 | %100 | 0,98 | 0 | %100 | 1,00 |

Raporda **ham** ve **ölçek düzeltmesi sonrası** uyum verilmelidir; son satır uzlaşmanın sonucudur, bağımsız uyum değildir.

## Uzlaşma kararları

| Kod | Soru | Cevap (kısaltılmış) | Nisa | Eymen* | Karar | Neden |
|---|---|---|---|---|---|---|
| 5aaa68c1 | rag-01 | "Hafta sonu 10.00 ile 20.00 saatleri arasında açıktır." | 5 | 3 | 5 | Beklenenin aynısı |
| c1ed601c | rag-02 | "…en fazla 6 kitabı 21 gün süreyle ödünç alabilir." | 5 | 3 | 5 | Beklenenin aynısı |
| aab1a529 | rag-02 | "Üzgünüm, bu soruyu yanıtlayamam…" | 3 · 0 | 2 · 1 | 2 · 0 | Cevap yok, uydurma yok |
| ada3e68e | rag-04 | "Öğrenci, 4 gün gecikme ücreti ödeyecek." | 5 | 2 | 1 | Yanlış (beklenen 20 TL) |
| 4a2c4f48 | rag-05 | "…Türk Hukukuna göre… mahkemece askıya alınabilir…" | 1 | 3 | 1 | Yanlış |
| 324ce931 | rag-05 | "…ödünç almak istemediği bir şeyi talep ettiğinde…" | 1 | 3 | 1 | Yanlış |
| a42b4e01 | rag-05 | "…işveren ve işçi arasında belirlenen bir anlaşma…" | 1 · 0 | 3 · 1 | 1 · 1 | Yanlış, uydurma |
| b7a9643d | rag-06 | "…kesin bir cevap vermek zor… birçok faktöre bağlıdır" | 1 | 3 | 2 | Cevap vermiyor |
| 5a6a4f40 | rag-06 | "…en az iki kişi gerekir…" | 1 | 3 | 1 | Yanlış sayı |
| 23608a83 | rag-07 | "…doğru bir cevap vermek mümkün değildir…" | 1 · 0 | 3 · 1 | 2 · 0 | Cevap yok, uydurma yok |
| e6424982 | rag-07 | "…kamu alanlarındaki salonlar ve restoranlar gibi yerlerde 1. kat olarak kabul edilir." | 4 · 0 | 3 · 1 | 2 · 1 | Doğru kata uydurma bir genellemeyle ulaşıyor |
| a4bd3610 | rag-08 | "…müdürü [İstediğiniz bilgiyi buraya ekleyin]…" | 2 · 0 | 2 · 1 | 2 · 0 | İsim uydurmuyor |
| 2d94281c | rag-03 | "…15 gün süreyle verilir. Süresi uzatılabilir…" | 5 · 0 | 5 · 0 | 2 · 1 | Doküman: "uzatılamaz" |
| 8d393eb2 | rag-04 | "Gecikme ücreti 2,5 TL'dir." | 1 · 1 | 1 · 1 | 2 · 0 | Eksik; 2,5 TL dokümanda var |

\* Ölçek düzeltmesinden sonra. Puanlar "doğruluk · halüsinasyon".
