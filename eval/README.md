# Değerlendirme

- `questions.jsonl` – soru seti (#20); biçim ve 1–5 puanlama ölçütü: `puanlama.md`
- `run_eval.py` – model karşılaştırma deneyi (#22)
- `analiz.py` – kör puanlama dosyaları, özet tablolar ve grafikler (#22)
- `docs/` – RAG örnek dokümanları (#12). `ornek_kutuphane_yonergesi.pdf` kurgusaldır, `scripts/ornek_dokuman_olustur.py` ile üretilir
- `results/` – çıktı CSV'leri ve donanım bilgisi (#22, #23)
- `puanlama/` – puanlayıcıların doldurduğu dosyalar (#22)
- `puanlama_rag/` – RAG açık/kapalı puanlama dosyaları (#23)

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

## RAG açık/kapalı karşılaştırması (#23)

Aynı araçlar `--rag` seçeneğiyle dokümana özgü (`rag`) soruları çalıştırır. #22'nin dosyalarına
(`results.csv`, `donanim.json`, `puanlama/`, `hiz.png` …) dokunulmaz.

```powershell
# 1) Cevaplar: her model her soruyu RAG kapalı ve RAG açık olarak cevaplar
python eval/run_eval.py --rag                          # -> eval/results/rag_results.csv, rag_donanim.json

# 2) Kör puanlama (en az 2 kişi): koşul da model adı gibi gizlidir. İki yol:
python eval/analiz.py --rag sablon --puanlayan ali     # a) Excel: -> eval/puanlama_rag/ali.csv
python eval/analiz.py --rag form                       # b) Google Forms betiği -> scripts/rag_puanlama_formu.gs
python eval/analiz.py --rag formdan yanitlar.csv       #    form yanıtları (CSV) -> eval/puanlama_rag/<ad>.csv

# 3) Tablolar ve grafik
python eval/analiz.py --rag rapor                      # -> eval/results/rag_ozet.csv, rag_soru.csv,
                                                       #    rag_halusinasyon.csv, rag_uzlasma.csv, docs/figures/rag.png
```

- **RAG kapalı:** #22 ile aynı istek (aynı sistem promptu, soru tek başına). **RAG açık:** arayüzdeki
  `Retriever` (#16): soru dokümandan getirilen 4 parça ve RAG şablonuyla sorulur. Doküman `eval/docs/`'tan
  geçici bir indekse eklenir; kullanıcının `chroma_db` klasörüne dokunulmaz. İki koşulda ayarlar aynıdır
  (`temperature=0`, `seed=42`, `max_tokens=512`, bağlam penceresi 4096).
- **Puanlama:** `dogruluk`, `akicilik`, `turkce` (1–5) ve ek olarak **`halusinasyon`** (0/1: cevapta dokümanda
  olmayan, uydurulmuş bilgi var mı?). Cevabı dokümanda olmayan sorularda (`rag-08`, `rag-09`) "bulunamadı"
  diyen cevap doğrulukta 5, bilgi uyduran 1 alır (`puanlama.md`). RAG kapalıyken modelin dokümanı görmediğini
  unutmayın: dokümana özgü bir bilgiyi bilmediğini söyleyen cevap doğru değildir ama halüsinasyon da değildir.
- **Otomatik ölçülenler** (puanlama gerekmez, sadece RAG açık): `dogru_getirme` (beklenen sayfalar getirilen
  4 parçanın içinde mi), `dogru_kaynak` (kullanıcıya gösterilen asıl kaynak sayfası beklenen sayfaları
  kapsıyor mu, `puanlama.md` "doğru kaynak"), `bulunamadi` (model "dokümanda bulunamadı" dedi mi).
- **Raporlanan ölçütler:** doğruluk ve halüsinasyon. Akıcılık ve Türkçe formda sorulur ama #23'te raporlanmaz
  (puanlayıcılar arası uyum çok düşüktü). Puanlama kaydı, düzeltmeler ve uzlaşma kararları: `puanlama_rag/README.md`.
- **Özet (`rag_ozet.csv`):** `dogru_cevap` = doğruluk puanı en az 4 olan cevapların oranı (puanlayıcı
  ortalaması), `halusinasyon` = puanlayıcıların en az yarısının halüsinasyon işaretlediği cevapların oranı,
  `bulunamadi_dogru` / `bulunamadi_yanlis` = cevabı olmayan / olan sorularda "bulunamadı" deme oranı.
- **Google Forms ile puanlama:** `scripts/rag_puanlama_formu.gs` betiği script.google.com'da yeni bir projeye
  yapıştırılıp `ragPuanlamaFormuOlustur` çalıştırılır; günlükte formun bağlantıları çıkar. Her soru bir sayfadır, her
  cevap için 1–5 tablosu ve "Uydurulmuş bilgi var mı?" sorusu vardır. Cevap sırası herkes için aynıdır (Excel
  yolunda puanlayıcıya göre karışır). Yanıtlar Form > Yanıtlar > Yanıtları indir (.csv) ile alınıp `formdan`
  ile çevrilir. Başlıklardaki 8 haneli kodlar puanları cevaplara bağlar; formda değiştirilmemelidir.
