# Demo makinesi hazırlığı ve yedek video (#35)

Amaç: sunum günü hiçbir şeyin internete ya da şansa bağlı olmaması. Konuşma metni ve sahneler: [demo-senaryosu.md](demo-senaryosu.md).

## Demo makinesi

| | |
|---|---|
| **Bilgisayar** | @VarnaToent0 — Intel i7-12650H, 16 GB RAM, NVIDIA RTX 3060 Laptop (6 GB), Windows 10 |
| **Neden** | Ekipteki en hızlı GPU; üç model de tamamen ekran kartında çalışıyor (~104–110 tok/s, #22) |
| **Modeller** | `qwen2.5:3b`, `gemma2:2b`, `nomic-embed-text` (+ `llama3.2:3b`) — kurulu |
| **Yedek makine** | `[ekip kararı]` — aynı modeller kurulu olmalı; demo günü yanında getirilsin |

> **Şarj şart.** Aynı deney pildeyken %18–48 daha yavaş çalıştı (#22). Demo boyunca şarj kablosu takılı olmalı.

## Demodan önceki gün

1. Güncel kodu al ve kur (internet açıkken):
   ```powershell
   git switch main
   git pull
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ollama pull qwen2.5:3b; ollama pull gemma2:2b; ollama pull nomic-embed-text
   python -m pytest -q
   ```
2. **Çevrimdışı prova:** Wi-Fi'yi kapat, sonra:
   ```powershell
   python scripts/demo_kontrol.py --cevrimdisi
   streamlit run app/main.py
   ```
   Senaryodaki altı sahneyi baştan sona, süre tutarak oynat ve aşağıdaki tabloyu doldur.
3. Geçmişten açılacak örnek sohbeti kaydet (sahne 6).
4. Yedek videoyu çek (aşağıda).

### Çevrimdışı prova kontrol tablosu

| Sahne | Ne yapılıyor | Beklenen | Sonuç |
|---|---|---|---|
| 1 | Serbest sohbet: "Bir Python projesi için iki kısa test önerisi ver." | Türkçe cevap akarak gelir | ✓ 7 Ara, çevrimdışı (3,1 sn) |
| 2 | Kod Yardımcısı personası + takip sorusu | Önceki cevaba bağlı, kod bloğu | ☐ (#9 gerekli) |
| 3 | Aynı soru `qwen2.5:3b` ve `gemma2:2b` ile | Cevap altında model, süre, tok/s | ☐ (#9 gerekli) |
| 4 | PDF yükle → **Belgeleri indeksle** → "Lisans öğrencileri kaç kitabı kaç gün ödünç alabilir?" | **6 kitap, 21 gün** | ✓ 7 Ara, çevrimdışı (2,6 sn, kaynak s. 2) |
| 5 | **Kaynaklar** → s. 2; "Kütüphane müdürünün adı nedir?" | "Bu bilgi dokümanda bulunamadı." | ✓ 7 Ara, çevrimdışı (2,6 sn) |
| 6 | Geçmişten sohbet aç, Markdown/JSON dışa aktar | Dosya iner, başlık ve mesajlar görünür | ✓ 7 Ara (.md ve .json indi, Türkçe karakterler düzgün) |

## Demo günü (başlamadan ~15 dk önce)

1. Şarj kablosunu tak; Wi-Fi'yi kapat.
2. `python scripts/demo_kontrol.py --cevrimdisi` → hepsi ✓ (ya da yalnızca bilinen ⚠) olmalı.
   Script modelleri ısıtır: demodaki ilk soru ve ilk belge indekslemesi beklemeden cevaplanır.
   Isıtmada demo soruları kullanılmaz, sahne 3'teki süreler gerçekçi kalır.
3. `streamlit run app/main.py`, tarayıcıyı tam ekran yap (F11).
4. PDF'i seçicinin açacağı klasöre önceden koy (`eval\docs\`).

## Projeksiyon / HDMI

- Win + P → **Çoğalt**: ekrana bakarak konuşulabilir.
- Çözünürlük: projeksiyonun yerel çözünürlüğü (genelde 1920×1080). Görüntü kesilirse 1280×720'yi dene.
- Tarayıcı yakınlaştırması %125–150: arka sıradan okunabilsin. Streamlit açık tema.
- Bildirimleri kapat (Odak yardımı / Rahatsız etme), yer imleri çubuğunu gizle, uyku modunu kapat.
- Laptopun HDMI çıkışını ve sınıftaki kabloyu önceden dene; gerekiyorsa adaptör getir.

## Yedek video (5–8 dk)

Canlı demoda bir şey ters giderse ilgili sahnenin videosuna geçilir.

- **Kayıt:** Win + Alt + R (Xbox Game Bar, etkin pencereyi kaydeder) ya da OBS. 1080p, 30 fps, ses gerekmez.
- **Senaryo:** demo-senaryosu.md'deki altı sahne, aynı sorularla, aynı sırayla. Wi-Fi kapalı ve bu açıkça görünsün (görev çubuğu).
- **Bölümler:** videoda her sahnenin başladığı saniyeyi not et (ör. sahne 4 = 3:10) ve bu dosyaya yaz; konuşmacı doğrudan oraya atlayabilsin.
- **Saklama:** video git'e konmaz (büyük dosya). Ortak Drive'a yükle, linki #35'e ve buraya yaz.

| Sahne | Videoda başlangıç |
|---|---|
| 1 | `…` |
| 2 | `…` |
| 3 | `…` |
| 4 | `…` |
| 5 | `…` |
| 6 | `…` |

**Video linki:** `…`

## Bilinen riskler (kullanıcı testi ve deneylerden)

- **#9 merge edilmeden sahne 2 ve 3 yapılamaz.** Kullanıcı testinde model seçimi arayüzde bulunamadı; #25 ve tam provadan önce bitmeli. (#15 merge edildi, sahne 6 provada çalıştı.)
- **Dokümanla sohbette takip sorusu çalışmıyor:** "Kaç gün?" gibi kısa sorular önceki mesajı görmediği için "bulunamadı" döner. Senaryodaki gibi **tam soruyu** sorun.
- **Bazı belge sorularında yanlış "bulunamadı":** "Kitabı geç getirirsem ne kadar ceza öderim?" sorusunda bilgi s. 3'te olduğu hâlde model "bulunamadı" dedi. Senaryodaki kitap sınırı sorusu sorunsuz çalışıyor; soruyu değiştirmeyin.
- **Her soruda ~2 sn gecikme (düzeltildi, #70):** Windows'ta `localhost` önce IPv6'yı denediği için her bağlantı ~2,2 sn bekliyordu; 7 Aralık provasındaki 2,6–3,1 sn'lik süreler bu yüzden. Varsayılan adres `127.0.0.1` yapıldı, ilk token 0,24 sn'ye indi. Demo makinesindeki `config.yaml` / `.env` içinde `localhost` kalmadığından emin olun.
- **İlk istek yavaş:** model ve embedding modeli belleğe yüklenirken ilk soru 9 sn, ilk indeksleme 27 sn sürebilir → demo_kontrol.py ile ısıtın.
