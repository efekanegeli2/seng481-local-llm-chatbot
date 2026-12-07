# Ek A. Kurulum ve Çalıştırma

Bu ek, uygulamanın yeni bir bilgisayarda kurulup çalıştırılması için gereken adımları özetler. Ayrıntılı rehber ve sık karşılaşılan hatalar proje deposundaki `docs/KURULUM.md` ve `README.md` dosyalarındadır.

## A.1 Gereksinimler

- **Donanım:** en az 8 GB RAM ve 7 GB boş disk. Ekran kartı zorunlu değildir; Ollama ekran kartı yoksa işlemciyle çalışır, ancak cevaplar daha yavaş gelir.
- **İşletim sistemi:** Windows 10 22H2 veya üstü, güncel macOS ya da 64 bit Linux.
- **Yazılım:** Python 3.10 veya üstü, Git ve Ollama.

## A.2 Ollama ve modeller

Ollama, https://ollama.com/download adresinden indirilip kurulur. Ardından proje klasöründe kurulum script'i çalıştırılır:

```
bash scripts/setup.sh                                          # macOS / Linux
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1     # Windows
```

Script, Ollama sunucusunun çalıştığını ve boş disk alanını kontrol eder, uygulamanın kullandığı dört modeli indirir (`qwen2.5:3b`, `gemma2:2b`, `llama3.2:3b` ve gömme modeli `nomic-embed-text`, toplam yaklaşık 5,8 GB) ve varsayılan modelle kısa bir Türkçe test yapar. Modeller elle de indirilebilir: `ollama pull qwen2.5:3b`.

## A.3 Uygulamayı çalıştırma

```
git clone https://github.com/efekanegeli2/seng481-local-llm-chatbot.git
cd seng481-local-llm-chatbot
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app/main.py
```

Uygulama tarayıcıda http://localhost:8501 adresinde açılır. Sohbet geçmişi `data/chat_history.db`, belge indeksi `chroma_db/` klasöründe saklanır; ikisi de kullanıcının bilgisayarında kalır.

## A.4 Ayarlar ve testler

Uygulama hiçbir ayar dosyası olmadan varsayılan değerlerle çalışır. Model adı, Ollama adresi, temperature, en fazla cevap uzunluğu ve bağlam uzunluğu `config.example.yaml` dosyası `config.yaml` adıyla kopyalanarak ya da ortam değişkenleriyle değiştirilebilir (ör. `CHATBOT_MODEL=gemma2:2b`). Öncelik sırası varsayılanlar, `config.yaml`, `.env` ve terminaldeki ortam değişkenleridir; sondaki geçerli olur.

Otomatik testler proje klasöründe `pytest` komutuyla çalıştırılır. Testler Ollama sunucusu ya da indirilmiş model gerektirmez; Ollama, gömme modeli ve ChromaDB sahte nesnelerle taklit edilir.

## A.5 Sık karşılaşılan sorunlar

| Belirti | Çözüm |
|---|---|
| Arayüzde "Ollama'ya bağlanılamadı" hatası | Ollama uygulamasını açın; Linux'ta `ollama serve` çalıştırın. |
| `model "…" not found` | Model indirilmemiştir: `ollama pull <model-adı>`. |
| `ollama` komutu tanınmıyor | Kurulumdan sonra yeni bir terminal açın. |
| Cevaplar çok yavaş | `ollama ps` ile modelin ekran kartında mı işlemcide mi çalıştığına bakın; daha küçük bir model (`gemma2:2b`) deneyin. |
