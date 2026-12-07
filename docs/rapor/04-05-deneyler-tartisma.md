# 4. Deneyler ve Sonuçlar

> **[Taslak notu — teslimden önce silinecek]** Bu bölüm #29 kapsamında yazılmaktadır. `[BEKLİYOR: …]` ile işaretli yerler kalite puanlaması (#22), RAG değerlendirmesi (#23) ve kullanıcı testi (#24) tamamlanınca doldurulacaktır. Hız değerleri 7 Aralık'ta, bilgisayar şarja takılıyken güncel ölçüm yöntemiyle alınmış tam ölçümdür (#66).

Bu bölümde, uygulamada kullanılabilecek üç açık kaynak modelin hız ve cevap kalitesi bakımından karşılaştırıldığı deney, belgeyle sohbet (RAG) modunun değerlendirmesi ve kullanıcı testinin sonuçları sunulmaktadır.

## 4.1 Deney kurulumu

**Donanım ve yazılım.** Tüm ölçümler aynı bilgisayarda yapılmıştır: Intel Core i7-12650H işlemci, 15,7 GB RAM, 6 GB belleğe sahip NVIDIA GeForce RTX 3060 Laptop GPU, Windows 10 ve Ollama 0.40.21 [1]. Ölçümler sırasında bilgisayar şarja takılıydı ve arka planda başka model yüklü değildi. Donanım bilgisi deney sırasında otomatik olarak kaydedilmiştir (`eval/results/donanim.json`).

**Modeller.** Bölüm 2.4'teki ön değerlendirmede aday olarak belirlenen üç model karşılaştırılmıştır: varsayılan model `qwen2.5:3b`, hafif alternatif `gemma2:2b` ve karşılaştırma modeli `llama3.2:3b`. Üç model de 4 bit kuantize edilmiş hâlleriyle Ollama üzerinden çalıştırılmış ve ekran kartı belleğine tamamen sığmıştır (1,8–2,4 GB).

**Soru seti.** Değerlendirme için ekip tarafından 36 soruluk bir soru seti hazırlanmıştır (`eval/questions.jsonl`). Sorular beş kategoriye ayrılır: genel bilgi (7), Türkçe dil bilgisi ve ifade (7), mantık ve matematik (7), kod (6) ve dokümana özgü sorular (9). Her soru için beklenen cevap ve puanlayıcıya yönelik bir değerlendirme notu yazılmıştır. Model karşılaştırmasında dokümana özgü sorular dışındaki 27 soru kullanılmış, dokümana özgü 9 soru RAG değerlendirmesine (Bölüm 4.4) ayrılmıştır.

**Ayarlar.** Karşılaştırmanın adil olması için bütün modeller aynı ayarlarla çalıştırılmıştır: `temperature=0`, `seed=42`, en fazla 512 cevap token'ı ve aynı sistem promptu ("Sen yardımsever bir asistansın. Türkçe, doğru ve net cevap ver."). Sıcaklığın sıfır olması, aynı soruya her çalıştırmada aynı cevabın üretilmesini sağlar; bu sayede puanlanan cevaplar tekrarlanabilir.

**Hız ölçümü.** Hız, uygulamanın arayüzde gösterdiği değerlerle aynı tanımları kullanan `app/metrics.py` modülüyle ölçülmüştür:

- **İlk token süresi:** isteğin gönderilmesinden cevabın ilk parçasının gelmesine kadar geçen süre,
- **Toplam süre:** cevabın tamamının üretilme süresi,
- **Üretim hızı:** saniyede üretilen token sayısı (token/sn).

Modelin belleğe yüklenmesi ilk isteği yavaşlattığı için her model ölçümden önce soru setinde bulunmayan bir soruyla ısıtılmış, bu ısıtma kaydedilmemiştir. Ollama aynı istemi önbellekten daha hızlı cevapladığından, her ölçüm turundan önce model bellekten boşaltılmıştır. Sonuçlarda tek tek ölçümlerdeki sıçramalardan etkilenmemek için ortalama yerine medyan kullanılmıştır. Deney `eval/run_eval.py` ile otomatik olarak yürütülmüş, 3 model × 27 soru = 81 cevap kaydedilmiştir.

**Kalite puanlaması.** Cevaplar, ekibin belirlediği ölçüte göre (`eval/puanlama.md`) üç boyutta 1–5 arası puanlanmıştır:

- **Doğruluk:** bilginin doğruluğu ve sorunun eksiksiz cevaplanması,
- **Akıcılık:** cevabın anlaşılır, düzenli ve istenen uzunlukta olması,
- **Türkçe:** yazım ve dil bilgisi hatalarının bulunmaması, araya başka dil karışmaması.

Bir cevabın kalite puanı bu üç puanın ortalamasıdır. Puanlama kör yapılmıştır: puanlayıcılar model adlarını görmemiş, aynı sorunun cevaplarını her puanlayıcı farklı sırayla değerlendirmiştir. Yöntem, her cevabın en az iki kişi tarafından birbirinden bağımsız puanlanmasını ve aynı ölçütte iki veya daha fazla puan fark olan cevaplarda puanlayıcıların konuşarak uzlaşmasını öngörmektedir. Bu taslaktaki sonuçlar, proje ekibinden bir puanlayıcının 81 cevabın tamamını kör olarak puanlamasına dayanmaktadır. `[BEKLİYOR: ikinci puanlayıcı — puanlayıcı sayısı, uyum ve uzlaşma sayısı]`

## 4.2 Hız sonuçları

Üç modelin hız ölçümlerinin medyanları Tablo 1'de, üretim hızı ve ilk token süresi Şekil 1'de verilmiştir.

**Tablo 1:** Modellerin hız karşılaştırması (27 soru, medyan değerler)

| Model | İlk token (sn) | Token/sn | Toplam süre (sn) | Cevap uzunluğu (token) | 512 token'da kesilen cevap | Bellek (GB) |
|---|---|---|---|---|---|---|
| qwen2.5:3b | 0,031 | 103,6 | 0,65 | 65 | 0 | 2,01 |
| llama3.2:3b | 0,032 | 102,4 | 0,87 | 76 | 4 | 2,39 |
| gemma2:2b | 0,046 | 101,8 | 0,92 | 89 | 1 | 1,79 |

![Modellerin üretim hızı ve ilk token süresi](../figures/hiz.png)

**Şekil 1:** Modellerin üretim hızı (token/sn) ve ilk token süresi (sn), medyan değerler

Ölçülen donanımda üç model arasında hız bakımından belirgin bir fark yoktur. Üretim hızları 102–104 token/sn aralığındadır (fark %2'nin altında), ilk token süreleri ise 0,05 saniyenin altındadır. Bu hızlarda yaklaşık 100 token'lık tipik bir cevap bir saniyeden kısa sürede tamamlanır; dolayısıyla üç model de kullanıcı açısından anlık cevap verir.

Toplam süredeki farklar modelin hızından çok cevap uzunluğundan kaynaklanmaktadır. `qwen2.5:3b` en kısa cevapları vermiş (medyan 65 token) ve toplam sürede en hızlı model olmuştur. `gemma2:2b` en uzun cevapları ürettiği için (medyan 89 token) toplam sürede en yavaş kalmıştır. Cevap uzadıkça üretim hızı da bir miktar düşmektedir: 200 token'ı aşan kod cevaplarında `llama3.2:3b` 91–97, `gemma2:2b` 96–100 token/sn'ye inmiştir. `llama3.2:3b`'nin dört cevabı 512 token sınırına ulaşıp kesilmiştir; bunlardan biri tek cümlelik bir yazım sorusudur (`turkce-05`) ve modelin kendini tekrar eden bir döngüye girdiğini düşündürmektedir. Bu durum hızdan çok bir kalite sorunu olduğu için Bölüm 4.3'te ele alınmıştır.

## 4.3 Cevap kalitesi

Modellerin üç ölçütteki ortalama puanları Tablo 2'de, kategorilere göre kalite puanları Şekil 2'de, hız ile kalite arasındaki denge Şekil 3'te gösterilmiştir.

**Tablo 2:** Modellerin ortalama kalite puanları (1–5)

| Model | Doğruluk | Akıcılık | Türkçe | Kalite (ortalama) |
|---|---|---|---|---|
| gemma2:2b | 3,41 | 3,67 | 3,74 | **3,60** |
| qwen2.5:3b | 2,81 | 3,63 | 3,41 | 3,28 |
| llama3.2:3b | 2,85 | 2,96 | 3,00 | 2,94 |

*27 soru × 3 model = 81 cevap, bir puanlayıcı (taslak).*

![Kategoriye göre cevap kalitesi](../figures/kalite_kategori.png)

**Şekil 2:** Kategoriye göre ortalama kalite puanı

![Hız ve kalite dengesi](../figures/hiz_kalite.png)

**Şekil 3:** Modellerin üretim hızı ve ortalama kalite puanı

Kalitede en yüksek ortalamayı `gemma2:2b` almıştır (3,60). Fark en çok doğruluk ölçütündedir: `gemma2:2b`'nin cevaplarının %59'u doğrulukta 4 veya 5 puan alırken bu oran `qwen2.5:3b`'de %41, `llama3.2:3b`'de %30'dur. `gemma2:2b` özellikle mantık sorularında öne çıkmış (4,24), kod sorularında ise `qwen2.5:3b` ile benzer sonuç vermiştir (3,89 ve 3,94). `qwen2.5:3b` akıcılıkta `gemma2:2b`'ye yakındır (3,63) ancak bilgi ve mantık sorularında daha sık hata yapmıştır.

Kategoriler arasında en zayıf alan, üç model için de Türkçe dil bilgisi sorularıdır (ortalama 2,59; diğer kategorilerde 3,46–3,57). Deyim anlamı (`turkce-02`) ile "her şey / birçok" yazımı (`turkce-05`) sorularını hiçbir model doğru cevaplayamamıştır. Mantık bölümündeki iki "tuzak" soruyu da (`mantik-06`: kalem ile silgi, `mantik-07`: makine ve parça) hiçbir model doğru çözememiştir; kalem-silgi sorusunda üç model de yaygın yanlış cevap olan 10 TL'yi vermiştir. Buna karşılık basit bilgi, yüzde hesabı ve temel kod soruları (`genel-03`, `mantik-01`, `mantik-02`, `kod-01`, `kod-02`) üç modelce de doğru cevaplanmıştır.

İki hata türü öne çıkmaktadır:

- **Tekrar döngüsü:** 81 cevabın 7'sinde model aynı cümleyi defalarca tekrarlayıp 512 token sınırına kadar sürdürmüştür; bunların dördü `llama3.2:3b`'ye aittir. Örneğin tek satırlık yazım sorusunda (`turkce-05`) model, "sözcüklerinin before'inde (önce) kullanıldıklarında" ifadesini cevap kesilene kadar tekrarlamıştır.
- **Araya İngilizce karışması:** "calculated edilir", "themselves'inde", "list comprehension within" gibi İngilizce sözcük ve eklerin cümleye karıştığı cevapların neredeyse tamamı `llama3.2:3b`'ye aittir (15 cevap); diğer iki modelde yalnızca tek tük teknik terim (ör. "slicing") görülmüştür. Bu durum modelin Türkçe puanının en düşük çıkmasının başlıca nedenidir.

`[BEKLİYOR: ikinci puanlayıcı tamamlanınca puanlayıcılar arası uyum (ortalama puan farkı, en fazla 1 puan fark oranı) ve uzlaşma sayısı.]`

## 4.4 RAG değerlendirmesi

`[BEKLİYOR: @cerenyuksels (#23) — RAG açık ve kapalı cevapların karşılaştırması, doğru cevap oranı, doğru kaynak (sayfa) oranı, sonuç tablosu ve grafiği, 1–2 halüsinasyon örneği.]`

Değerlendirmeden önce, belge indeksinin doğru metin parçalarını bulup bulmadığı gerçek embedding modeliyle (`nomic-embed-text`) sınanmıştır. Kurgusal kütüphane yönergesi (`eval/docs/ornek_kutuphane_yonergesi.pdf`, 4 sayfa) 8 parçaya bölünerek indekslenmiş ve iki soru sorulmuştur (Tablo 3).

**Tablo 3:** Belge indeksinin kabul testi

| Soru | En benzer parça | Beklenen sayfa | Benzerlik |
|---|---|---|---|
| Kitabı geç getirirsem ne kadar ceza öderim? | s. 3, "gün başına 2,5 TL gecikme ücreti" | 3 ✓ | 0,70 |
| Lisans öğrencileri en fazla kaç kitap alabilir? | s. 2, "en fazla 6 kitabı 21 gün" | 2 ✓ | 0,73 |

İki soruda da cevabı içeren parça ilk sırada gelmiştir. Ancak ilgisiz parçaların benzerlik puanları da 0,68–0,69 aralığındadır; doğru parça ile diğerleri arasındaki fark küçüktür. Bu nedenle uygulamada sabit bir benzerlik eşiği kullanılmamış, en benzer dört parça modele verilmiştir (Bölüm 3).

## 4.5 Kullanıcı testi

`[BEKLİYOR: @cakarburkayy (#24) — docs/kullanici-testi.md: katılımcı sayısı, görevler (serbest sohbet, model değiştirme, dokümanla sohbet), tamamlanma oranları, kullanım kolaylığı / kalite / hız puanları, öne çıkan bulgular ve #25'te yapılan düzeltmeler.]`

# 5. Tartışma ve Sınırlılıklar

## 5.1 Bulguların yorumu

**Hız seçimi belirlemiyor.** Ekran kartlı bir dizüstü bilgisayarda üç model de saniyede 100 token'ın üzerinde üretim yapmış ve neredeyse anında cevap vermeye başlamıştır. Bu donanımda model seçimini hız değil, cevap kalitesi ve Türkçe başarımı belirlemektedir. Ekip üyelerinin farklı donanımlarında yapılan ön ölçümler (Bölüm 2.4) ise hızın bilgisayara göre büyük ölçüde değiştiğini göstermektedir; 8 GB birleşik belleğe sahip bir bilgisayarda aynı modeller 35–47 token/sn hızda çalışmıştır. 7B parametreli modeller ise bu tür makinelerde belleğe sığmadığı için birkaç kat yavaşlamaktadır.

**Cevap uzunluğu ve talimata uyum.** Kesilen cevaplar ve cevap uzunluğu farkları, küçük modellerin "kısa ve net cevap ver" talimatına farklı ölçüde uyduğunu göstermektedir. `qwen2.5:3b` en kısa cevapları vermiş ve hiçbir cevabı sınıra ulaşmamıştır; `llama3.2:3b` ise basit bir soruda bile tekrar döngüsüne girebilmiştir.

**Varsayılan model.** Hız sonuçları, Bölüm 2.4'te varsayılan model olarak seçilen `qwen2.5:3b` ile çelişmemektedir: model en kısa toplam süreye sahiptir ve hiçbir cevabı kesilmemiştir. Kalite sonuçlarında ise `gemma2:2b` öndedir (3,60'a karşı 3,28) ve fark özellikle doğruluk ölçütündedir. Hızlar arasındaki fark %2'nin altında olduğu için bu bulgu varsayılan model seçiminin yeniden değerlendirilmesini gerektirmektedir. `[BEKLİYOR: ikinci puanlayıcı sonucu ve ekip kararı — varsayılan modelin gemma2:2b yapılması ya da qwen2.5:3b'nin gerekçesinin (ör. lisans, kod başarımı) yazılması]`

**RAG'ın katkısı.** `[BEKLİYOR: #23 sonuçları]` Bölüm 2.4'teki ön denemede altı modelin hiçbiri "Türkiye'nin en uzun nehri" sorusuna doğru cevap verememiş, var olmayan nehir adları üretmiştir. Küçük modellerin bilgi sorularındaki bu halüsinasyon eğilimi, cevabın belgeye dayandırıldığı RAG modunun temel gerekçesidir.

## 5.2 Sınırlılıklar

- **Tek bilgisayar.** Hız ölçümleri tek bir ekran kartlı bilgisayarda yapılmıştır; sonuçlar ekran kartı olmayan ya da daha az belleğe sahip bilgisayarlara doğrudan genellenemez.
- **Ölçüm koşullarına duyarlılık.** Aynı deney, bilgisayar pille çalışırken ve arka planda uygulama açıkken tekrarlandığında üretim hızları %17–47 oranında düşmüştür. Raporlanan değerler şarja takılı ve arka planda başka model yüklü değilken yapılan ölçümdür; günlük kullanımda hız daha düşük olabilir.
- **Küçük soru seti.** Karşılaştırma 27 soruyla yapılmıştır; kategori başına 6–7 soru, kategoriler arası farkların güvenilir biçimde ayırt edilmesi için azdır.
- **Puanlayıcı sayısı.** Bu taslaktaki kalite sonuçları tek puanlayıcıya dayanmaktadır; puanlayıcılar arası uyum henüz ölçülmemiştir.
- **Öznel puanlama.** Kalite puanları insan değerlendirmesine dayanır. Kör puanlama, ortak ölçüt ve uzlaşma adımı öznelliği azaltır ancak ortadan kaldırmaz.
- **Tek çalıştırma.** `temperature=0` ile her soru bir kez sorulmuştur; modellerin farklı sıcaklıklardaki davranışı ve cevapların çeşitliliği ölçülmemiştir.
- **Model boyutu.** Yalnızca 2–3 milyar parametreli modeller karşılaştırılmıştır. Daha büyük modeller Türkçede daha iyi sonuç verebilir ancak hedeflenen donanımda pratik değildir.
- **Lisans.** Varsayılan model `qwen2.5:3b` Qwen Research License ile dağıtılmaktadır ve ticari kullanımı kısıtlar. Ders projesi için sorun oluşturmaz; ürünleştirmede farklı lisanslı bir model gerekir.

## Bu bölümün kaynakları

> **[Birleştirme notu]** Numaralar ve tablo/şekil numaraları bu bölüme özeldir; ortak kaynakçada ve Word'deki resim yazılarıyla rapor genelinde yeniden numaralanacaktır (#32).

[1] Ollama, "Ollama," 2026. [Çevrimiçi]. Erişim: https://ollama.com [Erişim tarihi: 7 Ara 2026].
