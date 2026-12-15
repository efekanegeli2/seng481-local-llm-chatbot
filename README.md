# Yerel LLM Chatbot (SENG 481 · P02)

Tamamen kendi bilgisayarınızda çalışan, Türkçe destekli bir sohbet uygulaması. Açık ağırlıklı modeller **Ollama** ile yerel olarak çalışır, arayüz **Streamlit** ile yazılmıştır. Uygulama PDF ve TXT belgeleriniz hakkındaki soruları da kaynak göstererek cevaplar (RAG, **ChromaDB**).

API anahtarı gerekmez. Mesajlarınız ve belgeleriniz cevap üretmek için dış bir servise gönderilmez; modeller bir kez indirildikten sonra sohbet için internet de gerekmez.

![Serbest sohbet ekranı ve kenar çubuğundaki ayarlar](docs/figures/arayuz-sohbet.png)

## Özellikler

- **Akışlı, çok turlu sohbet:** Cevap üretildikçe ekrana yazılır, **Durdur** düğmesiyle kesilebilir.
- **Dokümanla sohbet (RAG):** PDF/TXT yükleyip soru sorun; cevabın altında dayandığı dosya ve sayfa gösterilir. Bilgi belgede yoksa modelden bunu söylemesi istenir.
- **Model ve davranış ayarları:** Model, persona (Genel Asistan, Ders Asistanı, Kod Yardımcısı, Türkçe Öğretmeni), özel sistem promptu, sıcaklık ve cevap uzunluğu kenar çubuğundan seçilir.
- **Sohbet geçmişi:** Sohbetler SQLite'ta saklanır; yeniden açılabilir, adlandırılabilir, silinebilir.
- **Dışa aktarma:** Açık sohbet Markdown ya da JSON olarak indirilir.
- **Performans ölçümü:** Her cevabın altında toplam süre, token/saniye ve ilk token süresi yazar.

## Hızlı başlangıç

**Gereksinimler:** Python 3.10+, Git, en az 8 GB RAM ve 7 GB boş disk. Ekran kartı zorunlu değildir, yalnızca cevaplar yavaşlar.

**1. Ollama'yı kurun:** <https://ollama.com/download>. Kurulumdan sonra yeni bir terminal açın.

**2. Projeyi indirin:**

```bash
git clone https://github.com/efekanegeli2/seng481-local-llm-chatbot.git
cd seng481-local-llm-chatbot
```

**3. Modelleri indirin.** Script dört modeli (yaklaşık 5,8 GB) indirir ve kısa bir test yapar:

```bash
bash scripts/setup.sh                                         # macOS / Linux
```

```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1    # Windows
```

Yalnızca denemek için iki model yeter: `ollama pull qwen2.5:3b` ve belgeyle sohbet için `ollama pull nomic-embed-text`.

**4. Python ortamını kurup uygulamayı başlatın.**

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/main.py
```

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app/main.py
```

Uygulama <http://localhost:8501> adresinde açılır. Ayrıntılı kurulum ve hata çözümleri: [docs/KURULUM.md](docs/KURULUM.md).

## Kullanım

**Serbest sohbet:** Mesajınızı yazın. Modeli, personayı ve sıcaklığı kenar çubuğundaki "Model ve davranış ayarları" bölümünden değiştirebilirsiniz; seçim sonraki mesajdan itibaren geçerli olur.

**Dokümanla sohbet:**

1. Kenar çubuğundan **Dokümanla sohbet** modunu seçin.
2. PDF ya da TXT yükleyip **Belgeleri indeksle** düğmesine basın. Denemek için hazır belge: [ornek_kutuphane_yonergesi.pdf](eval/docs/ornek_kutuphane_yonergesi.pdf).
3. Sorunuzu yazın, cevabın altındaki **Kaynaklar** kutusundan ilgili sayfaya bakın.

Taranmış (metin içermeyen) ve parola korumalı PDF'ler desteklenmez.

![Dokümanla sohbet: kaynak gösterimi ve belgede bulunmayan bilgi](docs/figures/arayuz-rag.png)

### Sık karşılaşılan sorunlar

| Belirti | Çözüm |
|---|---|
| "Ollama'ya bağlanılamadı" | Ollama uygulamasını açın; Linux'ta `ollama serve` çalıştırın. |
| Model bulunamadı | `ollama pull <model-adı>`; yüklü modeller: `ollama list`. |
| Windows'ta her cevap ~2 sn geç başlıyor | Ayarlarda `localhost` yerine `127.0.0.1` kullanın (varsayılan budur). |
| Cevaplar çok yavaş | `ollama ps` ile modelin GPU'da mı CPU'da mı çalıştığına bakın, daha küçük bir model deneyin (`gemma2:2b`). |

## Ayarlar

Uygulama hiçbir ayar dosyası olmadan varsayılanlarla çalışır. Model adı, Ollama adresi, sıcaklık, cevap ve bağlam uzunluğu ile veri klasörlerini kalıcı olarak değiştirmek için:

```bash
cp config.example.yaml config.yaml   # Windows: copy config.example.yaml config.yaml
cp .env.example .env                 # isteğe bağlı
```

Öncelik (sondaki kazanır): varsayılanlar → `config.yaml` → `.env` → terminaldeki ortam değişkenleri. Tek seferlik örnek:

```bash
CHATBOT_MODEL=gemma2:2b streamlit run app/main.py                  # macOS / Linux
```

```powershell
$env:CHATBOT_MODEL = "gemma2:2b"; .venv\Scripts\python -m streamlit run app/main.py   # Windows
```

Sohbet geçmişi `data/chat_history.db` dosyasında, belge indeksi `chroma_db/` klasöründe tutulur. Bunlar, `config.yaml` ve `.env` git'e eklenmez. Kodda ayarlara `from app.config import settings` ile erişilir.

## Nasıl çalışır?

![Sistem mimarisi](docs/figures/mimari.png)

```
app/
  main.py          Streamlit giriş noktası, sohbet akışı
  sidebar.py       Model, persona, sıcaklık ve cevap uzunluğu ayarları
  llm_client.py    Ollama istemcisi (tüm model çağrıları buradan geçer)
  prompts.py       Sistem promptları ve personalar
  history.py       Bağlam penceresi yönetimi
  storage.py       SQLite sohbet geçmişi
  export.py        Markdown / JSON dışa aktarma
  stop.py          Cevap üretimini durdurma
  metrics.py       Süre ve token/saniye ölçümü
  config.py        Ayarlar (config.yaml / .env)
  rag/             loader · indexer · questions · retriever · ui
eval/              Soru seti, değerlendirme script'leri, sonuçlar
scripts/           Kurulum, terminal araçları, demo kontrolü, rapor üretimi
tests/             pytest testleri
docs/              Kurulum rehberi, plan, rapor, sunum, şekiller
```

Uygulamayı açmadan terminalden denemek için `python scripts/chat_cli.py` (sohbet) ve `python scripts/rag_cli.py` (belge indeksi) kullanılabilir.

## Sonuçlar

Üç model, RTX 3060'lı bir dizüstü bilgisayarda aynı sorularla karşılaştırıldı:

| Model | Hız (token/sn) | Kalite (1–5) | RAG'siz doğru cevap | RAG ile doğru cevap |
|---|---|---|---|---|
| `qwen2.5:3b` (varsayılan) | 103,6 | 3,28 | %11 | **%89** |
| `gemma2:2b` | 101,8 | **3,60** | %11 | %78 |
| `llama3.2:3b` | 102,4 | 2,94 | %0 | %67 |

Hız ve kalite 27 genel soruya (kalite tek puanlayıcı), RAG sütunları belgeye özgü 9 soruya (iki puanlayıcı) dayanır. Örneklem küçüktür. Küçük modeller bilgi ve Türkçe dil bilgisi sorularında hata yapabilir; önemli bilgileri doğrulayın.

Ayrıntılar: [rapor, Bölüm 4–5](docs/rapor/04-05-deneyler-tartisma.md) · [model seçimi](docs/model-secimi.md) · [değerlendirmeyi yeniden çalıştırma](eval/README.md)

## Geliştirme

### Testler

Testler Ollama sunucusu ya da indirilmiş model gerektirmez: Ollama, embedding ve ChromaDB sahte (fake) nesnelerle taklit edilir. Her PR'da GitHub Actions ile de çalışır.

```bash
pytest                                  # tüm testler
pytest tests/test_llm_client.py         # tek dosya
pytest -k embed                         # adında "embed" geçen testler
pytest -x -q                            # ilk hatada dur, kısa çıktı
```

### Çalışma kuralları

1. Görevini panoda **In Progress**'e çek.
2. `main`'den dal aç: `git switch -c feature/<issue-no>-kisa-ad` (ör. `feature/5-llm-client`).
3. Küçük ve anlamlı commit'ler at, dalı push'la.
4. PR aç; açıklamaya `Closes #<issue-no>` yaz, kartı **In Review**'a çek.
5. Testler yeşilse ve en az 1 ekip arkadaşı onayladıysa merge et; issue otomatik kapanır ve **Done**'a geçer.

`main` dalına doğrudan push yapma.

## Proje belgeleri

- [Proje planı](docs/PROJE_PLANI.md) · [Proje panosu](https://github.com/users/efekanegeli2/projects/1) · [Issues](https://github.com/efekanegeli2/seng481-local-llm-chatbot/issues)
- [Rapor](docs/rapor/README.md) · [Sunum](docs/sunum/SENG481_P02_sunum.pptx) · [Demo senaryosu](docs/sunum/demo-senaryosu.md)
- [Kullanıcı testi](docs/kullanici-testi.md) · [Ekip ve görev dağılımı](docs/rapor/ek-c-gorev-dagilimi.md)

Teslim: 18 Aralık 2026 23:59 (rapor ve PPTX). Sunumlar: 21 Aralık 2026 – 3 Ocak 2027.

Modellerin lisansları farklıdır: varsayılan `qwen2.5:3b` ticari kullanımı kısıtlayan Qwen Research License ile dağıtılır.
