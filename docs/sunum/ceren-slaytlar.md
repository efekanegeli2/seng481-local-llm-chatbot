# Sunum · Ceren Yüksel'in slaytları (#30)

Slaytlar 3, 7, 10, 11 ve demo adım 5 ([`akis.md`](akis.md)). Her slayt için **slayta yazılacak** metin ve **konuşmacı notu** var.
Bu dosya `.pptx`'e aktarılacak; `.pptx` birden fazla dalda değiştirilirse git birleştiremez, aktarmayı tek kişi yapmalı.

> ⏳ işaretli yerler sonuç bekliyor: #22'nin ikinci puanlayıcısı, #23'ün kör puanlaması (Google Form) ve varsayılan model kararı.

---

## Slayt 3 · Açık kaynak modeller ve seçimimiz (0:25)

**Tablo** (şablondaki tabloya; kaynak [`model-secimi.md`](../model-secimi.md), #3)

| Model | İndirme boyutu | RAM ihtiyacı* | Lisans | Türkçe izlenimi |
|---|---|---|---|---|
| qwen2.5:3b (varsayılan) | 1,9 GB | 2,2 GB | Qwen Research License | Akıcı, biçimli; uzun yazıyor |
| llama3.2:3b | 2,0 GB | 2,6 GB | Llama 3.2 Community License | En zayıfı; İngilizce kelime karışıyor |
| gemma2:2b | 1,6 GB | 1,9 GB | Gemma Terms of Use | qwen'e yakın; en hızlı ve en hafif |

\* Model yüklüyken kapladığı bellek (`ollama ps`, Apple M3 8 GB, 4096 bağlam).

**DOLDURULACAK kutusu yerine (seçim gerekçesi):**
- 6 model denendi; 7B'ler 8 GB'ye sığmadı (~8 token/sn), Phi-3 Türkçede tekrar döngüsüne girdi
- qwen2.5:3b: tamamen GPU'da, 32K bağlam, en geniş çok dilli eğitim

> ⏳ #22'de tek puanlayıcıyla gemma2:2b kalitede önde (3,60 – qwen 3,28). Ekip varsayılanı değiştirirse "(varsayılan)" etiketi ve gerekçe güncellenir.

**Konuşmacı notu** (~60 kelime):
> "Altı açık kaynak modeli 8 GB RAM'li bir dizüstünde denedik. 7 milyarlık modeller belleğe sığmadı ve saniyede 8 token'a düştü; Phi-3 Türkçede aynı cümleyi tekrarlayıp durdu. Elimizde üç küçük model kaldı. Varsayılan olarak qwen2.5:3b'yi seçtik: tamamen ekran kartında çalışıyor, 32 bin token bağlamı var ve çok dilli eğitimi en geniş olan model. Diğer ikisi uygulamadan seçilebiliyor."

---

## Slayt 7 · RAG nasıl çalışıyor? (0:30)

Şablondaki 5 adım kodla uyumlu (500–800 karakter, ~100 karakter örtüşme, `nomic-embed-text` + ChromaDB, en yakın 4 parça; #12, #16). Değişiklik gerekmiyor.

**DOLDURULACAK kutusu yerine:** [`docs/figures/arayuz-rag.png`](../figures/arayuz-rag.png) (raporda Şekil 3). Ekranda "6 kitap, 21 gün · s. 2" cevabı ve "bulunamadı" cevabı birlikte görünüyor.

**Konuşmacı notu** (~70 kelime):
> "Model bizim dokümanımızı bilmiyor; bu yüzden cevabı dokümana dayandırıyoruz. Yüklenen PDF sayfa sayfa okunuyor ve 500–800 karakterlik parçalara bölünüyor. Her parça vektöre çevrilip ChromaDB'ye yazılıyor. Soru gelince ona en yakın dört parçayı bulup soruyla birlikte modele veriyoruz. Model cevabı bu parçalardan yazıyor, biz de cevabın dayandığı sayfayı gösteriyoruz. Parçalarda cevap yoksa model 'Bu bilgi dokümanda bulunamadı' diyor."

---

## Slayt 10 · Sonuçlar: kalite ve RAG etkisi (0:30)

**Sol (model kalitesi):** [`docs/figures/kalite_kategori.png`](../figures/kalite_kategori.png) (#22).
> ⏳ Şu an tek puanlayıcı var; ikinci puanlama gelince `analiz.py rapor` ile grafik yeniden üretilir.

**Sağ tablo (doküman soruları, #23).** Şablondaki satırlar:

| Ölçüt | RAG kapalı | RAG açık |
|---|---|---|
| Doğru cevap oranı | ⏳ | ⏳ |
| Doğru kaynak sayfa | — (doküman yok) | %71–86 |
| Uydurma cevap sayısı | ⏳ | ⏳ |

Puanlamasız, şimdiden kesin olanlar (`eval/results/rag_ozet.csv`, 3 model × 9 soru):
- Doğru sayfalar **her soruda** getirilen 4 parçanın içinde (7/7, üç modelde de)
- Cevabı olmayan 2 soruda üç model de **"bulunamadı"** dedi (2/2)
- Ama cevabı olan sorularda da %14–29 "bulunamadı" (hesap ve iki sayfa gerektiren sorular)

**DOLDURULACAK kutuları:**
- Halüsinasyon örneği: ⏳ kör puanlama bitince `rag_halusinasyon.csv`'den seçilecek (puanlayanları etkilememek için şimdi seçilmedi).
- Ana mesaj: ⏳ "RAG uydurmayı …'den …'e düşürdü; varsayılan model …" Sonuçlar ve model kararı gelince yazılır.

**Konuşmacı notu** (taslak, ~60 kelime):
> "Önce modeller: Türkçe, kod, mantık ve genel sorularda … [⏳ #22]. Sonra RAG'ın etkisi: aynı dokuz doküman sorusunu RAG kapalı ve açık sorduk. Kapalıyken modeller … [⏳ #23]. Açıkken doğru sayfa her soruda bulundu ve dokümanda olmayan bilgide modeller uydurmak yerine 'bulunamadı' dedi. Zayıf nokta: hesap gerektiren ya da iki sayfayı birleştiren sorularda bazen cevap varken de 'bulunamadı' diyor."

---

## Slayt 11 · Sınırlılıklar ve gelecek çalışma (0:20)

**Sınırlılıklar** (şablondaki metnin yerine):
- Küçük modeller hesapta ve Türkçede zayıf; dil karışıyor (#22, #24)
- Hesap ya da iki sayfa gerektiren doküman sorularında yanlışlıkla "bulunamadı" (#23)
- Belge sohbetinde takip soruları önceki soruya bağlanmıyor (#76)
- Hız donanıma bağlı; varsayılan modelin lisansı ticari kullanıma kapalı

**Gelecek çalışma** (Bölüm 6.2 ile aynı):
- Daha büyük ya da Türkçeye uyarlanmış modeller
- Karma arama ve yeniden sıralama
- Daha geniş soru seti, daha fazla puanlayıcı

**DOLDURULACAK kutusu:** yukarıdaki maddelerle güncellendi; kutu silinir.

**Konuşmacı notu** (~50 kelime):
> "Sınırlılıklar: küçük modeller hesapta ve Türkçede hâlâ hata yapıyor. Dokümanda iki sayfayı birleştirmek ya da hesap yapmak gerektiğinde, cevap varken 'bulunamadı' diyebiliyor; kullanıcı testinde de bunu gördük. Gelecekte daha büyük ve Türkçeye uyarlanmış modelleri, daha iyi parça aramayı ve daha geniş bir soru setini denemek istiyoruz."

---

## Demo adım 5 · Kaynağı ve "bulunamadı" cevabını göster (0:20)

[`demo-senaryosu.md`](demo-senaryosu.md) 6:05–6:25 ile aynı:
1. Burkay'ın "6 kitap, 21 gün" cevabının altındaki **Kaynaklar** kutusunu aç; **s. 2** etiketini ve alıntıyı göster.
2. "Selvi Kütüphanesi'nin müdürü kimdir?" diye sor. Beklenen: "Bu bilgi dokümanda bulunamadı."

**Söylenecek:**
> "Cevabın dayandığı yer burada: ikinci sayfa, ilgili paragraf. Şimdi dokümanda olmayan bir şey soralım: kütüphanenin müdürü kim? … Model isim uydurmuyor, bilginin dokümanda olmadığını söylüyor."

Not: #23 deneyinde bu soruyu RAG açıkken üç model de "bulunamadı" diye cevapladı; demoda risk düşük. Takip sorusu olarak sorma (#76): önceki cevaba bağlanmıyor, ayrı soru olarak sor.
