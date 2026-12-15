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
   eklenir. Yazılar `**Şekil N:** …` ve `**Tablo N:** …` biçimindedir; şekil yazısı altta, tablo
   yazısı üstte.
3. Kaynaklar bölüm dosyasının sonunda `## Kaynakça` altında IEEE biçiminde listelenir.
4. Rapor editörü (#32) bölümleri `scripts/rapor_birlestir.py` ile şablona yerleştirir; numaralar
   tek sıraya çevrilir → `SENG481_P02_Rapor_Taslak.docx`. Ortak numaralar ve bölüm sahiplerine
   notlar: [birlestirme-notlari.md](birlestirme-notlari.md).
5. PDF: `scripts/rapor_pdf.py` taslağı LibreOffice ile açar, İçindekiler ve şekil/tablo listelerini
   günceller ve PDF'e çevirir (Word gerekmez; LibreOffice'in Python'u ile çalışır, kullanımı dosyanın
   başında). Word ile de olur: alanlara sağ tık → **Alanı Güncelleştir**, sonra PDF olarak kaydet.
   Teslimden önce taslak notları ve yönerge metinleri silinmiş olmalıdır.

## Teslim adımları

1. Kapak: `scripts/rapor_birlestir.py` içindeki `COVER` (üniversite, fakülte/bölüm, öğretim üyesi)
   ve `TEAM` (öğrenci numaraları) alanlarını doldurun.
2. Taslağı üretin: `python scripts/rapor_birlestir.py`. "Kapakta boş alan" uyarısı çıkmamalı.
3. PDF ve dizinleri dolu Word kopyası (Windows örneği; macOS/Linux komutları `rapor_pdf.py`'nin başında):

   ```powershell
   & "C:\Program Files\LibreOffice\program\python.exe" scripts\rapor_pdf.py docs\rapor\SENG481_P02_Rapor_Taslak.docx docs\rapor\SENG481_P02_Final_Raporu.pdf --docx
   ```

4. PDF'i baştan sona açıp kontrol edin: kapak, İçindekiler sayfa numaraları, şekiller, tablolar.
5. `SENG481_P02_Final_Raporu.pdf` ve `.docx` dosyalarını Drive klasörüne yükleyin; teslim #33'te yapılır.
