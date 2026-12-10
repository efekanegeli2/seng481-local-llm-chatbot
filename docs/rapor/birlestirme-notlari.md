# Rapor birleştirme notları (#32)

Bölüm 1–2 (#27), Bölüm 3 (#28), Bölüm 4–5 taslağı (#29) ve Bölüm 6 (#32) şablona yerleştirildi →
[SENG481_P02_Rapor_Taslak.docx](SENG481_P02_Rapor_Taslak.docx). Taslak `scripts/rapor_birlestir.py`
ile bölüm dosyalarından üretilir; bölüm dosyaları değişince script yeniden çalıştırılır.
Bu notlar bölüm sahiplerinin kendi dosyalarında yapması önerilen düzeltmelerdir.

## Ortak numaralar (script otomatik yapıyor, bilgi için)

| | Bölüm 1–2 | Bölüm 3 | Bölüm 4–5 | Bölüm 6 |
|---|---|---|---|---|
| Tablo | 1 | 2, 3 | 4, 5, 6 (dosyada 1, 2, 3) | — |
| Şekil | — | 1, 2, 3 | 4, 5, 6 (dosyada 1, 2, 3) | — |
| Kaynak | [1]–[18] | [9], [18]–[23] (dosyada [1]–[7]) | [9] (dosyada [1]) | — |

Bölüm 3'ün kaynak eşlemesi: [1] Ollama → [9], [2] nomic-embed-text model kartı → [19],
[3] Streamlit → [20], [4] Chroma → [18] (Bölüm 1–2'deki ile aynı adres, tek kaynak yapıldı),
[5] SQLite → [21], [6] pypdf → [22], [7] pytest → [23]. Yeni bir kaynak eklenirse **[24]**'ten başlar.

## Bölüm 1–2 (@cerenyuksels)

- [ ] **1.2 ve 2.4:** "Ollama'da yüklü modeller arasında arayüzden geçiş ve temperature …" ve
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
- [ ] **#9 cümleleri:** PR #83 (kenar çubuğu) 1.2 ve 2.4'teki cümlelerle uyumlu; birleşirse değişiklik gerekmez.

## Bölüm 3 (@efekanegeli2)

- [x] **Kısaltmaları ikinci kez açma:** 3.1'de yalnızca "LLM" ve "RAG" yazıyor.
- [x] **Tablo numaraları:** Dosyada da Tablo 2 ve Tablo 3; scriptteki tablo eşlemesi kaldırıldı.
- [x] **Terim birliği:** "embedding" yerine "gömme" kullanılıyor (ilk geçiş 2.3'te açıklanıyor).
- [x] **3.7 dışa aktarma:** #64 birleşti, paragraf eklendi; `app/export.py` Tablo 2'ye girdi.
- [ ] **3.4 ve 3.5 `[Güncellenecek, #9]`:** #9'u bekliyor.
- [ ] **3.8 test sayısı:** 296 olarak güncellendi (`python-docx` kuruluyken); teslimden hemen önce
  yeniden kontrol edilmeli.

## Bölüm 4–5 (@VarnaToent0)

Taslak, `feature/29-rapor-deneyler` dalındaki `04-05-deneyler-tartisma.md` dosyasından üretildi
(dal henüz main'de değil). Dosya main'e gelene kadar script bu bölüm için yer tutucu basar.

- [ ] **Şekiller:** `kalite_kategori.png` ve `hiz_kalite.png` yalnızca `feature/22-sonuclar` dalında;
  main'de yalnızca `hiz.png` var. Bu iki resim #29 ya da #22 ile birlikte main'e gelmeli, yoksa
  taslakta "Resim bulunamadı" yazar.
- [ ] **Terim birliği:** 4.4'te "gerçek embedding modeliyle" geçiyor; Bölüm 2–3'te "gömme modeli"
  kullanılıyor.
- [ ] **`[BEKLİYOR: …]` yerleri:** ikinci puanlayıcı (4.1, 4.3, 5.1, 5.2), RAG değerlendirmesi (4.4,
  5.1). Bölüm 6 ve özet de bu sonuçlara göre güncellenecek.
- [ ] **4.5 Kullanıcı testi:** Tamamlanan #24 kapsamındaki dört pilot dışı yanıtın özetini ve ilk token ölçüm koşullarını rapora aktar. [Kaynak metin](../kullanici-testi.md#45-kullanıcı-testi)
- [ ] **Varsayılan model:** 5.1'deki karar (gemma2:2b mi, qwen2.5:3b'nin gerekçesi mi) Bölüm 2.4,
  Bölüm 3, özet ve Bölüm 6 ile aynı olmalı; karar verilince hepsi birlikte güncellenmeli.

## Bölüm 6 ve özet (@eymenaslan-gh)

- [x] Bölüm 6 taslağı yazıldı: `06-sonuc.md`. Sayılar Bölüm 4'teki tablolardan alındı.
- [x] Özete hız ve kalite bulguları eklendi.
- [x] Ek A (Kurulum ve Çalıştırma) yazıldı: `ek-a-kurulum.md`, README ve `docs/KURULUM.md`'den özet.
  Ek B (@VarnaToent0) ve Ek C (@efekanegeli2) aynı biçimde `ek-b-….md` / `ek-c-….md` olarak
  yazılıp script'teki `APPENDICES` listesine dosya adı eklenirse taslağa girer.
- [ ] İkinci puanlayıcı, #23 ve #24 sonuçlarıyla Bölüm 6'daki `[BEKLİYOR: …]` yerleri ve özet
  tamamlanacak.

## Genel

- Ekip bölümleri Google Docs yerine repoda Markdown olarak yazıyor; bu yüzden final dosya
  script ile üretilecek. `docs/rapor/Bolum_1-2_Giris_ArkaPlan.docx` `.md` dosyasının bir
  kopyası; kaynak olarak `.md` kullanılıyor, ikisi ayrışırsa `.md` geçerli.
- Kapak bilgileri (ad soyad, öğrenci no, üniversite, öğretim üyesi) şablonda hâlâ `[ … ]`;
  herkesin kendi satırını doldurması gerekiyor.
- Teslimden önce taslak notları (`[Taslak notu …]`, `[BEKLİYOR: …]`) ve yönerge metinleri silinmeli.
- Word'de açınca İçindekiler ve şekil/tablo listeleri için alana sağ tık → **Alanı Güncelleştir**.
