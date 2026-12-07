# Rapor birleştirme notları (#32)

Ön birleştirme: Bölüm 1–2 (#27) ve Bölüm 3 (#28) şablona yerleştirildi →
[SENG481_P02_Rapor_Taslak.docx](SENG481_P02_Rapor_Taslak.docx). Taslak `scripts/rapor_birlestir.py`
ile bölüm dosyalarından üretilir; bölüm dosyaları değişince script yeniden çalıştırılır.
Bu notlar bölüm sahiplerinin kendi dosyalarında yapması önerilen düzeltmelerdir.

## Ortak numaralar (script otomatik yapıyor, bilgi için)

| | Bölüm 1–2 | Bölüm 3 | Bölüm 4–5 (#29) başlangıç |
|---|---|---|---|
| Tablo | 1 | 2, 3 | **Tablo 4** |
| Şekil | — | 1, 2, 3 | **Şekil 4** |
| Kaynak | [1]–[18] | [9], [18]–[23] (dosyada [1]–[7]) | yeni kaynaklar **[24]**'ten başlar |

Bölüm 3'ün kaynak eşlemesi: [1] Ollama → [9], [2] nomic-embed-text model kartı → [19],
[3] Streamlit → [20], [4] Chroma → [18] (Bölüm 1–2'deki ile aynı adres, tek kaynak yapıldı),
[5] SQLite → [21], [6] pypdf → [22], [7] pytest → [23].

**@VarnaToent0 (#29) için:** Bölüm 4–5'te zaten listede olan bir kaynağı kullanırsanız
(ör. Ollama [9], qwen2.5 [6], Gemma 2 [7], RAG [11]) ortak numarayı yazın. Dosyanızı
`docs/rapor/04-deneyler-sonuclar.md` olarak, başlıkları "## 4. Deneyler ve Sonuçlar",
"### 4.1 Deney kurulumu" … biçiminde ve kaynakları en sonda "## Kaynakça" altında yazarsanız
script doğrudan okuyabilir. Tablo/şekil yazıları "**Tablo 4:** …" / "**Şekil 4:** …" biçiminde olsun.

## Bölüm 1–2 (@cerenyuksels)

- [ ] **1.2 ve 2.4:** "Ollama'da yüklü modeller arasında arayüzden geçiş ve temperature …" ve
  "gemma2:2b … llama3.2:3b arayüzde seçilebilir" cümleleri #9'a (kenar çubuğu ayarları) bağlı;
  #9 henüz birleşmedi. 12 Ara dondurmasına kadar birleşmezse bu cümleler yumuşatılmalı.
- [ ] **Terim birliği:** 2.3'te "gömme (embedding)", Bölüm 3'te "embedding" geçiyor. Öneri: ilk
  geçişte "gömme (embedding)", sonra "gömme modeli". (Bölüm 3 ile birlikte.)
- [ ] **Birim yazımı:** Metinde "token/saniye", Tablo 1'de "Token/s", arayüzde "tok/s". Öneri:
  metinde "token/saniye", tablolarda "token/sn".
- [ ] **GPU / ekran kartı:** 2.2 metninde "ekran kartı", Tablo 1 ve Bölüm 3'te "GPU". Öneri: ilk
  geçişte "ekran kartı (GPU)", sonra "GPU".

## Bölüm 3 (@efekanegeli2)

- [x] **Kısaltmaları ikinci kez açma:** 3.1'de yalnızca "LLM" ve "RAG" yazıyor.
- [x] **Tablo numaraları:** Dosyada da Tablo 2 ve Tablo 3; scriptteki tablo eşlemesi kaldırıldı.
- [x] **Terim birliği:** "embedding" yerine "gömme" kullanılıyor (ilk geçiş 2.3'te açıklanıyor).
- [x] **3.7 dışa aktarma:** #64 birleşti, paragraf eklendi; `app/export.py` Tablo 2'ye girdi.
- [ ] **3.4 ve 3.5 `[Güncellenecek, #9]`:** #9'u bekliyor.
- [ ] **3.8 test sayısı:** 296 olarak güncellendi (`python-docx` kuruluyken); teslimden hemen önce
  yeniden kontrol edilmeli.

## Genel

- Ekip bölümleri Google Docs yerine repoda Markdown olarak yazıyor; bu yüzden final dosya
  script ile üretilecek. `docs/rapor/Bolum_1-2_Giris_ArkaPlan.docx` `.md` dosyasının bir
  kopyası; kaynak olarak `.md` kullanılıyor, ikisi ayrışırsa `.md` geçerli.
- Kapak bilgileri (ad soyad, öğrenci no, üniversite, öğretim üyesi) şablonda hâlâ `[ … ]`;
  herkesin kendi satırını doldurması gerekiyor.
- Özet taslağı yazıldı; Bölüm 4 sonuçları gelince bir-iki cümle eklenecek. Bölüm 6 (Sonuç) da
  #29'dan sonra yazılacak.
- Word'de açınca İçindekiler ve şekil/tablo listeleri için alana sağ tık → **Alanı Güncelleştir**.
