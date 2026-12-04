# Değerlendirme

- `questions.jsonl` – soru seti (#20)
- `questions_ornek.jsonl` – biçim örneği; `questions.jsonl` gelene kadar `run_eval.py` bunu kullanır
- `run_eval.py` – model karşılaştırma deneyi (#22)
- `analiz.py` – kör puanlama dosyaları, özet tablolar ve grafikler (#22)
- `results/` – çıktı CSV'leri ve donanım bilgisi (#22, #23)
- `puanlama/` – puanlayıcıların doldurduğu dosyalar (#22)

## Soru dosyası biçimi (`questions.jsonl`)

Her satır bir JSON nesnesi. Boş satırlar ve `#` ile başlayan satırlar atlanır.

```json
{"id": "turkce-01", "kategori": "turkce", "soru": "...", "beklenen": "...", "not": "..."}
{"id": "rag-01", "kategori": "rag", "soru": "...", "beklenen": "...", "dokuman": "ornek_kutuphane_yonergesi.pdf"}
```

| Alan | Zorunlu | Açıklama |
|---|---|---|
| `id` | evet | Benzersiz, değişmeyen kimlik (`kategori-NN` önerilir). Puanlar bu id'ye bağlanır. |
| `kategori` | evet | `genel`, `turkce`, `mantik`, `kod`, `rag` |
| `soru` | evet | Modele aynen sorulan metin |
| `beklenen` | hayır | Doğru cevap ya da ana noktalar; puanlayıcıya gösterilir, modele gösterilmez |
| `not` | hayır | Puanlayıcıya not (ör. "sonuç yanlışsa doğruluk 1") |
| `dokuman` | `rag` için | Sorunun cevabının bulunduğu doküman (#23) |

## Deney akışı

```powershell
# 1) Cevapları topla (Ollama açık olmalı). Yarıda kalırsa aynı komut kaldığı yerden devam eder.
python eval/run_eval.py
python eval/run_eval.py --models qwen2.5:3b llama3.2:3b gemma2:2b --tekrar 3

# 2) Her puanlayıcı kendi kör puanlama dosyasını oluşturur, Excel/Sheets ile doldurur
python eval/analiz.py sablon --puanlayan ali     # -> eval/puanlama/ali.csv

# 3) Özet tablolar ve grafikler
python eval/analiz.py rapor                      # -> eval/results/ozet.csv, kategori.csv
                                                 #    docs/figures/hiz.png, kalite_kategori.png, hiz_kalite.png
```

- **Ayarlar:** `temperature=0`, `seed=42`, `max_tokens=512`; bütün modellere aynı sistem promptu
  (`--sistem` ile değiştirilebilir). `rag` kategorisi varsayılan olarak atlanır (#23'te RAG açık/kapalı ölçülür).
- **Hız:** `app/metrics.py` (#14) ile ölçülür, arayüzdeki sayılarla aynı tanımlar. Her modelde ilk soru bir
  kez ısıtma için sorulur ve kaydedilmez; soğuk başlangıçlı ölçümler özete girmez.
- **Donanım:** her çalıştırmada `results/donanim.json` yazılır (işlemci, RAM, GPU, Ollama sürümü);
  modelin bellekte kapladığı yer `results.csv`'de `model_bellek_gb` / `model_vram_gb` sütunlarındadır.

## Puanlama

Dosyada model adı yoktur, her cevabın sadece `kod`'u vardır. Aynı sorunun cevapları her puanlayıcıya farklı
sırayla gelir. Her cevaba 1–5 arası puan verin (kesin ölçüt metni #20'de belirlenir):

| Sütun | Soru |
|---|---|
| `dogruluk` | Bilgi doğru mu, soru eksiksiz cevaplanmış mı? |
| `akicilik` | Anlaşılır, düzenli, gereksiz tekrar yok mu? |
| `turkce` | Dil bilgisi ve yazım doğru mu, araya başka dil karışıyor mu? |

Boş bırakılan satırlar rapora girmez. Kalite puanı üç kriterin ortalamasıdır. Rapor, puanlayıcılar
arasındaki uyumu da yazar (ortak cevaplarda ortalama puan farkı).
