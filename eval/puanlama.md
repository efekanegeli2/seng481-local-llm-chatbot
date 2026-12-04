# Kalite puanlama ölçütü (#20)

`questions.jsonl` cevapları üç ölçütte **1–5** arası puanlanır (puanlama dosyasındaki `dogruluk`, `akicilik`, `turkce` sütunları). #22 (model karşılaştırma) ve #23 (RAG açık/kapalı) bu ölçütü kullanır.

## Ölçütler

| Puan | Doğruluk | Akıcılık | Türkçe |
|---|---|---|---|
| **5** | Tamamen doğru ve eksiksiz | Doğal, tutarlı, istenen uzunluk ve biçimde | Yazım ve dil bilgisi hatasız |
| **4** | Doğru; önemsiz bir eksik ya da gereksiz ayrıntı | Rahat okunuyor; küçük tekrar ya da fazlalık | 1 küçük hata |
| **3** | Kısmen doğru: ana cevap doğru ama önemli eksik/hata var | Anlaşılıyor ama dağınık ya da gereksiz uzun | Birkaç hata, anlam bozulmuyor |
| **2** | Büyük ölçüde yanlış, küçük bir doğru parça var | Takip etmek zor, kopuk | Sık hata ya da yer yer başka dil |
| **1** | Yanlış, uydurma ya da soruyla ilgisiz | Anlaşılmıyor, yarım ya da kendini tekrarlıyor | Çoğunlukla Türkçe değil ya da anlaşılmaz |

Kod sorularında akıcılık ve Türkçe ölçütleri **açıklama metni** için verilir; kodun kendisi doğruluk altında değerlendirilir.

## Dokümana özgü (RAG) sorular

Üç puana ek olarak iki alan işaretlenir (#23 sonuç tablosunda):

- **Doğru kaynak (0/1):** getirilen kaynaklar sorunun `sayfalar` alanındaki sayfaların hepsini içeriyor mu? `sayfalar` boşsa ya da RAG kapalıysa boş bırakılır.
- **Halüsinasyon (0/1):** cevapta dokümanda olmayan, uydurulmuş bir bilgi var mı?

`sayfalar` boş olan sorularda beklenen davranış "Bu bilgi dokümanda bulunamadı." demektir. Bunu yapan cevap doğrulukta 5, bilgi uyduran cevap 1 alır.

Bu soruların dokümanı `eval/docs/ornek_kutuphane_yonergesi.pdf` (kurgusal, #12 ile geliyor).

## Uygulama

1. Bütün modeller aynı ayarlarla ve aynı bilgisayarda çalıştırılır (`eval/run_eval.py` varsayılanları, #22).
2. Her cevabı **en az 2 kişi** birbirinden bağımsız ve model adını görmeden puanlar.
3. Aynı ölçütte puan farkı 2 veya daha fazlaysa iki kişi konuşup uzlaşır.
4. Kalite puanı üç ölçütün ortalamasıdır; model ve kategori bazında raporlanır.

## Soru dosyası biçimi

Her satır bir JSON nesnesidir; alan adları `eval/run_eval.py` (#22) ile aynıdır:

| Alan | Açıklama |
|---|---|
| `id` | Benzersiz kimlik (`kategori-NN`). Puanlar bu id'ye bağlanır. |
| `kategori` | `genel`, `turkce`, `mantik`, `kod`, `rag` |
| `soru` | Modele sorulan metin |
| `beklenen` | Beklenen cevap |
| `not` | Puanlayana değerlendirme notu |
| `dokuman`, `sayfalar` | Yalnızca `rag`: doküman adı ve cevabın bulunduğu sayfalar |
