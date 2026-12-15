# Rapor birleştirme notları (#32)

Bölüm 1–2 (#27), Bölüm 3 (#28), Bölüm 4–5 taslağı (#29) ve Bölüm 6 (#32) şablona yerleştirildi →
[SENG481_P02_Rapor_Taslak.docx](SENG481_P02_Rapor_Taslak.docx). Taslak `scripts/rapor_birlestir.py`
ile bölüm dosyalarından üretilir; bölüm dosyaları değişince script yeniden çalıştırılır.
Bu notlar bölüm sahiplerinin kendi dosyalarında yapması önerilen düzeltmelerdir.

## Ortak numaralar (script otomatik yapıyor, bilgi için)

| | Bölüm 1–2 | Bölüm 3 | Bölüm 4–5 | Bölüm 6, ekler |
|---|---|---|---|---|
| Tablo | 1 | 2, 3 | 4–8 (dosyada 1–5) | 9–11 (Ek B, Ek C) |
| Şekil | — | 1, 2, 3 | 4–7 (dosyada 1–4) | — |
| Kaynak | [1]–[18] | [9], [18]–[23] (dosyada [1]–[7]) | [9] (dosyada [1]) | — |

Bölüm 3'ün kaynak eşlemesi: [1] Ollama → [9], [2] nomic-embed-text model kartı → [19],
[3] Streamlit → [20], [4] Chroma → [18] (Bölüm 1–2'deki ile aynı adres, tek kaynak yapıldı),
[5] SQLite → [21], [6] pypdf → [22], [7] pytest → [23]. Yeni bir kaynak eklenirse **[24]**'ten başlar.

## Bölüm 1–2 (@cerenyuksels)

- [x] **1.2 ve 2.4 (#9 birleşti, değişiklik gerekmedi):** "Ollama'da yüklü modeller arasında arayüzden geçiş ve temperature …" ve
  "gemma2:2b … llama3.2:3b arayüzde seçilebilir" cümleleri #9'a (kenar çubuğu ayarları) bağlı;
  #9 henüz birleşmedi. 12 Ara dondurmasına kadar birleşmezse bu cümleler yumuşatılmalı.
- [x] **Terim birliği:** 2.3'te "gömme (embedding)", Bölüm 3'te "embedding" geçiyor. Öneri: ilk
  geçişte "gömme (embedding)", sonra "gömme modeli". (Bölüm 3 ile birlikte.)
- [x] **Birim yazımı:** Metinde "token/saniye", Tablo 1'de "Token/s", arayüzde "tok/s". Öneri:
  metinde "token/saniye", tablolarda "token/sn".
- [x] **GPU / ekran kartı:** 2.2 metninde "ekran kartı", Tablo 1 ve Bölüm 3'te "GPU". Öneri: ilk
  geçişte "ekran kartı (GPU)", sonra "GPU".
- [x] **Varsayılan model (2.4):** qwen2.5:3b korunuyor; #22 ve #23 sonuçlarıyla gerekçe 2.4'e eklendi
  (PR #85). Bölüm 5.1, özet ve Bölüm 6 bununla uyumlu olmalı.
- [x] **#9 cümleleri:** PR #83 birleşti; 1.2 ve 2.4 ile uyumlu.

## Bölüm 3 (@efekanegeli2)

- [x] **Kısaltmaları ikinci kez açma:** 3.1'de yalnızca "LLM" ve "RAG" yazıyor.
- [x] **Tablo numaraları:** Dosyada da Tablo 2 ve Tablo 3; scriptteki tablo eşlemesi kaldırıldı.
- [x] **Terim birliği:** "embedding" yerine "gömme" kullanılıyor (ilk geçiş 2.3'te açıklanıyor).
- [x] **3.7 dışa aktarma:** #64 birleşti, paragraf eklendi; `app/export.py` Tablo 2'ye girdi.
- [x] **3.4 ve 3.5:** Ayarlar, persona seçimi ve durdurma yazıldı; Şekil 2 yenilendi.
- [x] **3.8 test sayısı:** 348 olarak güncellendi. `python-docx` artık `requirements.txt`'te (#90), bu yüzden
  sayı herkeste aynı; teslimden önce test eklenirse yeniden bakılmalı.

## Bölüm 4–5 (@VarnaToent0)

Bölüm tamamlandı: [`04-05-deneyler-tartisma.md`](04-05-deneyler-tartisma.md) (PR #67).

- [x] **Şekiller:** Bölümün dört resmi de main'de.
- [x] **Terim birliği:** 4.4'te "gerçek embedding modeliyle" geçiyor; Bölüm 2–3'te "gömme modeli"
  kullanılıyor.
- [x] **`[BEKLİYOR: …]` yerleri:** Bölüm 4–5'te kalmadı. #22'nin ikinci puanlaması repoda olmadığı için
  model karşılaştırması tek puanlayıcı olarak yazıldı. Bölüm 6 ve özet de güncellendi.
- [x] **4.5 Kullanıcı testi:** #24 kapsamındaki dört pilot dışı yanıtın özeti rapora aktarıldı. [Kaynak metin](../kullanici-testi.md#45-kullanıcı-testi)
- [x] **Varsayılan model:** 5.1, Bölüm 2.4 ile aynı: qwen2.5:3b korunuyor.

## Bölüm 6 ve özet (@eymenaslan-gh)

- [x] Bölüm 6 taslağı yazıldı: `06-sonuc.md`. Sayılar Bölüm 4'teki tablolardan alındı.
- [x] Özete hız ve kalite bulguları eklendi.
- [x] Ek A (Kurulum ve Çalıştırma) yazıldı: `ek-a-kurulum.md`, README ve `docs/KURULUM.md`'den özet.
- [x] Bölüm 6 ve özet #23 ve #24 sonuçlarıyla tamamlandı.
- [x] Ek B (`ek-b-soru-seti.md`) ve Ek C (`ek-c-gorev-dagilimi.md`) yazıldı.

## Genel

- Ekip bölümleri Google Docs yerine repoda Markdown olarak yazıyor; bu yüzden final dosya
  script ile üretilecek. `docs/rapor/Bolum_1-2_Giris_ArkaPlan.docx` `.md` dosyasının bir
  kopyası; kaynak olarak `.md` kullanılıyor, ikisi ayrışırsa `.md` geçerli.
- Kapak: adlar Ek C'den yazıldı. Öğrenci numaraları, üniversite, fakülte/bölüm ve öğretim üyesi
  `scripts/rapor_birlestir.py` içindeki `COVER` ve `TEAM` bölümüne yazılır; boş kalanlar için script uyarır.
- Taslak notları (`[Taslak notu …]`, `[BEKLİYOR: …]`, `[Birleştirme notu]`) ve yönerge metinleri
  üretilen taslakta kalmadı (15 Ara kontrolü); kalan tek `[ … ]` alanlar kapaktaki boş bilgiler.
- Son okuma (15 Ara): mod adı her yerde "dokümanla sohbet", "temperature" yerine "sıcaklık"; M3 hızı
  her yerde 36–47 token/sn.
- Word'de açınca İçindekiler ve şekil/tablo listeleri için alana sağ tık → **Alanı Güncelleştir**.
  Dizinleri dolu bir Word kopyası için: `rapor_pdf.py --docx` (bkz. [README](README.md#teslim-adımları)).
