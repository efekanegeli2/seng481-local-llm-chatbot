# Final rapor (#21)

**Şablon:** [SENG481_P02_Rapor_Sablonu.docx](SENG481_P02_Rapor_Sablonu.docx)
Kapak, özet, içindekiler, bölüm başlıkları ve sorumluları, şekil/tablo kuralları, IEEE kaynakça örnekleri içerir.
Yazım kuralları şablonun ikinci sayfasındadır; final dosyada o sayfa silinir.

| Bölüm | Sorumlu | Issue |
|---|---|---|
| Özet, 6. Sonuç | @eymenaslan-gh | #32 |
| 1. Giriş, 2. Arka plan | @cerenyuksels | #27 |
| 3. Sistem mimarisi ve uygulama | @efekanegeli2 | #28 |
| 4. Deneyler ve sonuçlar, 5. Tartışma | @VarnaToent0 | #29 |
| Kaynakça, ekler, birleştirme ve dil kontrolü | @eymenaslan-gh | #32 |

## Nasıl çalışıyoruz?

1. Her bölüm sahibi kendi bölümünü bu klasörde Markdown olarak yazar ve PR ile ekler
   (ör. `bolum-1-2-giris-arkaplan.md`, `03-sistem-mimarisi.md`). Başlıklar şablondakiyle aynıdır:
   `## 4. Deneyler ve Sonuçlar`, `### 4.1 Deney kurulumu` …
2. Şekiller `docs/figures/` klasörüne PNG olarak konur ve `![açıklama](../figures/ad.png)` ile
   eklenir. Rapor İngilizcedir (#32): yazılar `**Figure N:** …` ve `**Table N:** …` biçimindedir; şekil
   yazısı altta, tablo yazısı üstte. Grafiklerin İngilizcesi `python eval/analiz.py rapor --dil en` ile
   (`*_en.png`), mimari şemanınki `docs/figures/mimari_en.svg`'den üretilir. Kapak logosu
   `docs/figures/abu-logo-en.png` (ankarabilim.edu.tr kurumsal kimlik sayfası).
3. Kaynaklar bölüm dosyasının sonunda `## Kaynakça` altında IEEE biçiminde listelenir.
4. Rapor editörü (#32) bölümleri `scripts/rapor_birlestir.py` ile şablona yerleştirir; numaralar
   tek sıraya çevrilir → `SENG481_P02_Rapor_Taslak.docx`. Ortak numaralar ve bölüm sahiplerine
   notlar: [birlestirme-notlari.md](birlestirme-notlari.md).
5. PDF: `scripts/rapor_pdf.py` taslağı LibreOffice ile açar, İçindekiler ve şekil/tablo listelerini
   günceller ve PDF'e çevirir (Word gerekmez; LibreOffice'in Python'u ile çalışır, kullanımı dosyanın
   başında). Word ile de olur: alanlara sağ tık → **Alanı Güncelleştir**, sonra PDF olarak kaydet.
   Teslimden önce taslak notları ve yönerge metinleri silinmiş olmalıdır.
