# Değerlendirme

- `questions.jsonl` – soru seti (#20); biçim ve 1–5 puanlama ölçütü: `puanlama.md`
- `run_eval.py` – model karşılaştırma deneyi (#22)
- `analiz.py` – kör puanlama dosyaları, özet tablolar ve grafikler (#22)
- `docs/` – RAG örnek dokümanları (#12). `ornek_kutuphane_yonergesi.pdf` kurgusaldır, `scripts/ornek_dokuman_olustur.py` ile üretilir
- `results/` – çıktı CSV'leri ve donanım bilgisi (#22, #23)
- `puanlama/` – puanlayıcıların doldurduğu dosyalar (#22)

## Model karşılaştırma akışı (#22)

```powershell
# 1) Cevapları topla (Ollama açık olmalı). Yarıda kalırsa aynı komut kaldığı yerden devam eder.
python eval/run_eval.py
python eval/run_eval.py --models qwen2.5:3b llama3.2:3b gemma2:2b --tekrar 3

# 2) Her puanlayıcı kendi kör puanlama dosyasını oluşturur, Excel/Sheets ile doldurur
python eval/analiz.py sablon --puanlayan ali     # -> eval/puanlama/ali.csv

# 3) Özet tablolar ve grafikler
python eval/analiz.py rapor                      # -> eval/results/ozet.csv, kategori.csv, uzlasma.csv
                                                 #    docs/figures/hiz.png, kalite_kategori.png, hiz_kalite.png
```

- **Ayarlar:** `temperature=0`, `seed=42`, `max_tokens=512`; bütün modellere aynı sistem promptu
  (`--sistem` ile değiştirilebilir). `rag` kategorisi varsayılan olarak atlanır: RAG açık/kapalı karşılaştırması #23'te.
- **Hız:** `app/metrics.py` (#14) ile ölçülür, arayüzdeki sayılarla aynı tanımlar. Sorular tur tur
  sorulur (`--tekrar` = tur sayısı). Ollama aynı istemi önbellekten hızlı cevapladığı için her turdan önce model
  bellekten boşaltılır ve soru setinde olmayan bir soruyla ısıtılır; ısıtma kaydedilmez. Soğuk başlangıçlı
  ölçümler özete girmez.
- **Donanım:** her çalıştırmada `results/donanim.json` yazılır (işlemci, RAM, GPU, Ollama sürümü);
  modelin bellekte kapladığı yer `results.csv`'de `model_bellek_gb` / `model_vram_gb` sütunlarındadır.

## Puanlama

Puanlama dosyasında model adı yoktur, her cevabın sadece `kod`'u vardır; aynı sorunun cevapları her
puanlayıcıya farklı sırayla gelir. `dogruluk`, `akicilik`, `turkce` sütunlarına `puanlama.md`'deki ölçüte göre
1–5 yazılır, boş bırakılan satır rapora girmez. Kalite puanı üç ölçütün ortalamasıdır.

`rapor`, puanlayıcılar arası uyumu yazar ve aynı ölçütte 2 veya daha fazla puan fark olan cevapları
`results/uzlasma.csv`'ye çıkarır; `puanlama.md`'ye göre bunlar iki kişi konuşarak uzlaştırılır.
