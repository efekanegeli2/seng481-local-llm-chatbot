# Yerel LLM Chatbot (SENG 481 · P02)

Tamamen bilgisayarda çalışan açık kaynak bir LLM (Ollama) ile Türkçe destekli sohbet uygulaması. Arayüz Streamlit, doküman ile sohbet için RAG (ChromaDB).

- 📋 **Proje planı:** [docs/PROJE_PLANI.md](docs/PROJE_PLANI.md)
- ✅ **Görevler:** [Proje panosu](https://github.com/users/efekanegeli2/projects/1) · [Issues](https://github.com/efekanegeli2/seng481-local-llm-chatbot/issues)
- 📅 **Teslim:** 18 Aralık 2026 23:59 (Rapor + PPTX) · Sunumlar 21 Aralık 2026 – 3 Ocak 2027

## Geliştirme ortamı

Gereksinimler: **Python 3.10+**, **Git**, **Ollama** (kurulum rehberi #2 ile `docs/KURULUM.md`'ye gelecek).

```bash
git clone https://github.com/efekanegeli2/seng481-local-llm-chatbot.git
cd seng481-local-llm-chatbot

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

pytest                              # testler
streamlit run app/main.py           # uygulama → http://localhost:8501
```

### Ayarlar

Model adı, Ollama adresi, temperature, max token ve bağlam uzunluğu `app/config.py` üzerinden yönetilir. Hiçbir dosya olmadan varsayılanlarla çalışır. Değiştirmek için:

```bash
cp config.example.yaml config.yaml   # Windows: copy config.example.yaml config.yaml
cp .env.example .env                 # isteğe bağlı
```

Öncelik (sondaki kazanır): varsayılanlar → `config.yaml` → `.env` → terminaldeki ortam değişkenleri.
Örnek: `CHATBOT_MODEL=gemma2:2b streamlit run app/main.py`. Kodda ayarlara `from app.config import settings` ile erişilir (`settings.model`, `settings.ollama_host` …). `config.yaml` ve `.env` git'e eklenmez.

## Proje yapısı

```
app/
  main.py          Streamlit giriş noktası
  config.py        Ayarlar (config.yaml / .env)
  llm_client.py    Ollama istemcisi
  prompts.py       Sistem promptları / personalar
  history.py       Bağlam penceresi yönetimi
  storage.py       SQLite sohbet geçmişi
  metrics.py       Süre / token-s ölçümü
  rag/             loader.py · indexer.py · retriever.py
eval/              Soru seti, değerlendirme script'i, sonuçlar
tests/             pytest
scripts/           Kurulum script'leri
docs/              Plan, rapor taslakları, şekiller
```

## Testler

Testler Ollama sunucusu ya da indirilmiş model gerektirmez: Ollama, embedding ve ChromaDB sahte (fake) nesnelerle taklit edilir. Tüm set birkaç saniyede biter.

```bash
pytest                                  # tüm testler
pytest tests/test_llm_client.py         # tek dosya
pytest -k embed                         # adında "embed" geçen testler
pytest -x -q                            # ilk hatada dur, kısa çıktı
```

PR açmadan önce `pytest`'in yeşil olduğundan emin olun.

## Çalışma kuralları

1. Görevini panoda **In Progress**'e çek.
2. `main`'den dal aç: `git switch -c feature/<issue-no>-kisa-ad` (ör. `feature/5-llm-client`).
3. Küçük ve anlamlı commit'ler at, dalı push'la.
4. PR aç; açıklamaya `Closes #<issue-no>` yaz, kartı **In Review**'a çek.
5. En az 1 ekip arkadaşının onayından sonra merge et; issue otomatik kapanır ve **Done**'a geçer.

`main` dalına doğrudan push yapma.
