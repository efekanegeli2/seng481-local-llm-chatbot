# P02 – Yerel Açık Kaynak LLM ile Basit Chatbot · Proje Planı

**Ders:** SENG 481 – Introduction to Generative AI
**Konu:** P02 | Create Simple Chatbot with Open Source LLMs (LLM bilgisayarda çalışacak)
**Ekip (6 kişi):** @efekanegeli2 · @cakarburkayy · @eymenaslan-gh · @nisattm · @cerenyuksels · @EfekanCoskun

---

## 1. Kritik Tarihler

| Tarih | Olay |
|---|---|
| **2 Ara 2026 (Çar)** | Proje başlangıcı |
| **6 Ara 2026 (Paz)** | Hafta 1 sonu: model terminalden/arayüzden cevap veriyor |
| **12 Ara 2026 (Cmt)** | Hafta 2 sonu: tüm özellikler (geçmiş, ayarlar, RAG) çalışıyor — **özellik dondurma** |
| **18 Ara 2026 (Cum) 23:59** | **Teams teslimi: Final Rapor + PPTX (10–15 slayt)** |
| **21 Ara 2026 (Pzt)** | Demo hazır + genel prova bitmiş olmalı (sunum haftası başlıyor) |
| 21 Ara 2026 – 3 Oca 2027 | Sunumlar (sıra Teams'teki Excel kayıt listesine göre) |

> Sunum sıramızı bilmediğimiz için en kötü durumu (21 Aralık) hedefliyoruz. Sonrası sadece cila ve prova.

## 2. Ürün Tanımı

İnternete ihtiyaç duymadan, tamamen **kendi bilgisayarımızda çalışan** açık kaynak bir LLM ile konuşulabilen, Türkçe destekli bir sohbet uygulaması.

### Özellikler (MVP → ek)
1. **Sohbet (MVP):** Çok turlu konuşma, yanıtların akışlı (streaming) gelmesi.
2. **Model seçimi:** Ollama'da yüklü modeller arasında arayüzden geçiş (Llama 3.2 3B, Qwen 2.5, Gemma 2 vb.).
3. **Ayarlar & persona:** Temperature, max token, hazır sistem promptları (Genel Asistan, Ders Asistanı, Kod Yardımcısı…).
4. **Sohbet geçmişi:** SQLite'a kayıt, eski sohbeti açma/silme, Markdown/JSON dışa aktarma.
5. **Dokümanla sohbet (RAG):** PDF/TXT yükle → soru sor → cevap + kaynak sayfa gösterimi.
6. **Performans göstergeleri:** Yanıt süresi, ilk token süresi, token/saniye.

### Kapsam dışı
Bulut API'leri (OpenAI vb.), model eğitimi/fine-tuning, çok kullanıcılı giriş sistemi.

## 3. Teknoloji Yığını

| Katman | Seçim | Neden |
|---|---|---|
| LLM çalıştırma | **Ollama** | Tek komutla kurulum, quantize modeller, yerel REST API |
| Modeller | Llama 3.2 3B, Qwen 2.5 (3B/7B), Gemma 2 2B | 8 GB RAM'li laptopta çalışır, Türkçe desteği makul |
| Arayüz | **Streamlit** | Hazır chat bileşenleri, hızlı geliştirme |
| Embedding | `nomic-embed-text` (Ollama) | Yerel, ek servis gerektirmez |
| Vektör DB | **ChromaDB** | Dosya tabanlı, kurulumu kolay |
| PDF okuma | `pypdf` | Hafif |
| Kalıcılık | SQLite | Python'da hazır |
| Test | pytest | |

## 4. Mimari

```
Kullanıcı
   │
   ▼
Streamlit UI (app/main.py) ── kenar çubuğu: model, persona, temperature, sohbet listesi
   │
   ├── Sohbet modu ──► history.py (bağlam penceresi) ──► llm_client.py ──► Ollama :11434 ──► Llama / Qwen / Gemma
   │
   ├── Doküman modu ─► rag/loader.py (PDF→metin→parça)
   │                   rag/indexer.py (nomic-embed-text → ChromaDB)
   │                   rag/retriever.py (benzer parçalar → prompt) ──► llm_client.py
   │
   └── storage.py (SQLite: sohbetler, mesajlar)  ·  metrics (süre, token/s)
```

### Önerilen klasör yapısı
```
app/
  main.py          # Streamlit giriş noktası
  config.py        # ayarlar (config.yaml / .env)
  llm_client.py    # Ollama istemcisi (chat, stream, model listesi)
  prompts.py       # sistem promptları / personalar
  history.py       # bağlam penceresi yönetimi
  storage.py       # SQLite sohbet geçmişi
  rag/             # loader.py, indexer.py, retriever.py
eval/              # soru seti, değerlendirme script'i, sonuçlar
tests/             # pytest
scripts/           # setup.sh, setup.ps1 (Ollama + model indirme)
docs/              # plan, model seçimi, rapor taslakları
```

## 5. Takvim (4 Sprint)

| Sprint | Tarih | Hedef | Çıktı |
|---|---|---|---|
| **Hafta 1 – Kurulum & Temel Sohbet** | 2–6 Ara | Herkes Ollama'yı kurmuş, model cevap veriyor, temel arayüz var | Çalışan basit chat |
| **Hafta 2 – Özellikler & RAG** | 7–12 Ara | Ayarlar, geçmiş, RAG, metrikler, testler | Özellik tamam (12 Ara dondurma) |
| **Hafta 3 – Değerlendirme, Rapor & Sunum** | 11–18 Ara | Model karşılaştırma deneyi, rapor, slaytlar | **18 Ara Teams teslimi** |
| **Hafta 4 – Demo & Prova** | 19–21 Ara | Demo senaryosu, demo makinesi, zamanlı prova | Sunuma hazır |

Ayrıntılı görev listesi ve sorumlular: [Proje panosu](https://github.com/users/efekanegeli2/projects/1) · [Issues](https://github.com/efekanegeli2/seng481-local-llm-chatbot/issues)

Pano görünümleri: **Pano (kişiye göre)** · **Benim işlerim** · **Bu hafta** · **Gelecek hafta** · **Tüm plan** · **Zaman çizelgesi**

## 6. Görev Dağılımı (her kişiye 6 görev)

| Kişi | Ağırlıklı alan | Görevler |
|---|---|---|
| @efekanegeli2 | Altyapı & LLM istemcisi, teslim sorumlusu | Repo iskeleti, Ollama istemcisi, bağlam yönetimi, birim testleri, rapor-mimari, Teams teslimi |
| @cakarburkayy | Arayüz | Temel chat UI, uçtan uca entegrasyon, RAG arayüzü, kullanıcı testi, bug bash, demo senaryosu |
| @nisattm | Prompt & UX, sunum akışı | Persona/promptlar, kenar çubuğu ayarları, hata durumları, soru seti, sunum şablonu, genel prova |
| @eymenaslan-gh | Konfigürasyon & kalıcılık, rapor editörü | Config, SQLite geçmiş, dışa aktarma, rapor şablonu, README, rapor birleştirme |
| @cerenyuksels | RAG & literatür | Model araştırması, doküman yükleme/parçalama, RAG sorgu akışı, RAG değerlendirmesi, rapor-giriş, slayt içerikleri |
| @EfekanCoskun | Kurulum, vektör DB & deneyler | Ollama kurulum script'i, embedding+ChromaDB, performans metrikleri, model karşılaştırma deneyi, rapor-sonuçlar, demo makinesi |

## 7. Çalışma Kuralları

- Her görev bir **issue**. Başlarken panoda **In Progress**'e çek, PR açınca **In Review**, merge olunca **Done**.
- `main` dalına doğrudan push yok: `feature/<issue-no>-kisa-ad` dalı → PR → en az 1 onay → merge.
- PR açıklamasına `Closes #<no>` yaz, issue otomatik kapansın.
- Engelleyen (blocked by) görev bitmeden bağımlı görevi bekleme: mock/sahte veriyle başla.
- Her Pazar akşamı 15 dk kısa senkron: ne bitti, ne takıldı, sonraki hafta.

## 8. Sunum Planı (10–15 dk, ≤15 slayt, demo ağırlıklı)

**Zaman:** ~4–5 dk slayt + **~8 dk canlı demo** + 1–2 dk soru.

| # | Slayt |
|---|---|
| 1 | Başlık & ekip |
| 2 | Problem ve motivasyon: neden yerel LLM? (gizlilik, maliyet, çevrimdışı) |
| 3 | Açık kaynak modeller & model seçimimiz |
| 4 | Sistem mimarisi |
| 5 | Teknoloji yığını |
| 6 | Özellikler |
| 7 | RAG nasıl çalışıyor? |
| 8 | Deney kurulumu |
| 9 | Sonuçlar – hız (token/s, ilk token süresi) |
| 10 | Sonuçlar – kalite & RAG etkisi |
| 11 | Sınırlılıklar & gelecek çalışma |
| 12 | **CANLI DEMO** |
| 13 | Teşekkürler / Sorular |

**Demo akışı:** Wi-Fi'yi kapat (gerçekten yerel olduğunu göster) → Türkçe soru → persona değiştir → model değiştir ve hız farkını göster → PDF yükle ve kaynaklı cevap al → geçmiş sohbeti aç / dışa aktar.

## 9. Riskler

| Risk | Önlem |
|---|---|
| Laptop RAM'i yetersiz / model yavaş | 2–3B quantize modeller; demo en güçlü makinede |
| Windows'ta kurulum sorunları | `setup.ps1` + kurulum rehberi (Hafta 1) |
| Türkçe cevap kalitesi düşük | Qwen 2.5 / Gemma 2 karşılaştırması, sistem promptunda Türkçe talimatı |
| Demo günü bir şey çalışmaz | Modeller önceden indirilmiş, çevrimdışı test edilmiş + **yedek demo videosu** |
| Son güne yığılma | 12 Ara özellik dondurma, 17 Ara rapor taslağı tamam |
