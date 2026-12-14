# 4. Deneyler ve Sonuçlar

Bu bölümde, uygulamada kullanılabilecek üç açık kaynak modelin hız ve cevap kalitesi bakımından karşılaştırıldığı deney, dokümanla sohbet (RAG) modunun değerlendirmesi ve kullanıcı testinin sonuçları sunulmaktadır.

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

Bir cevabın kalite puanı bu üç puanın ortalamasıdır. Puanlama kör yapılmıştır: model adları gizlenmiş, aynı sorunun cevapları karışık sırayla değerlendirilmiştir. Başlangıçta her cevabın en az iki kişi tarafından puanlanması planlanmış, ancak model karşılaştırmasında 81 cevabın tamamını proje ekibinden tek bir puanlayıcı değerlendirmiştir. Bu nedenle model karşılaştırması için puanlayıcılar arası uyum hesaplanamamıştır (Bölüm 5.2). RAG değerlendirmesinde (Bölüm 4.4) ise iki puanlayıcı yer almıştır.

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

*27 soru × 3 model = 81 cevap, bir puanlayıcı.*

![Kategoriye göre cevap kalitesi](../figures/kalite_kategori.png)

**Şekil 2:** Kategoriye göre ortalama kalite puanı

![Hız ve kalite dengesi](../figures/hiz_kalite.png)

**Şekil 3:** Modellerin üretim hızı ve ortalama kalite puanı

Kalitede en yüksek ortalamayı `gemma2:2b` almıştır (3,60). Fark en çok doğruluk ölçütündedir: `gemma2:2b`'nin cevaplarının %59'u doğrulukta 4 veya 5 puan alırken bu oran `qwen2.5:3b`'de %41, `llama3.2:3b`'de %30'dur. `gemma2:2b` özellikle mantık sorularında öne çıkmış (4,24), kod sorularında ise `qwen2.5:3b` ile benzer sonuç vermiştir (3,89 ve 3,94). `qwen2.5:3b` akıcılıkta `gemma2:2b`'ye yakındır (3,63) ancak bilgi ve mantık sorularında daha sık hata yapmıştır.

Kategoriler arasında en zayıf alan, üç model için de Türkçe dil bilgisi sorularıdır (ortalama 2,59; diğer kategorilerde 3,46–3,57). Deyim anlamı (`turkce-02`) ile "her şey / birçok" yazımı (`turkce-05`) sorularını hiçbir model doğru cevaplayamamıştır. Mantık bölümündeki iki "tuzak" soruyu da (`mantik-06`: kalem ile silgi, `mantik-07`: makine ve parça) hiçbir model doğru çözememiştir; kalem-silgi sorusunda üç model de yaygın yanlış cevap olan 10 TL'yi vermiştir. Buna karşılık basit bilgi, yüzde hesabı ve temel kod soruları (`genel-03`, `mantik-01`, `mantik-02`, `kod-01`, `kod-02`) üç modelce de doğru cevaplanmıştır.

İki hata türü öne çıkmaktadır:

- **Tekrar döngüsü:** 81 cevabın 5'inde model aynı ifadeyi defalarca tekrarlayıp 512 token sınırına kadar sürdürmüştür (Tablo 1); bunların dördü `llama3.2:3b`'ye, biri `gemma2:2b`'ye aittir. Örneğin tek satırlık yazım sorusunda (`turkce-05`) model, "sözcüklerinin before'inde (önce) kullanıldıklarında" ifadesini cevap kesilene kadar tekrarlamıştır.
- **Araya İngilizce karışması:** "calculated edilir", "themselves'inde", "list comprehension within" gibi İngilizce sözcük ve eklerin cümleye karıştığı cevapların neredeyse tamamı `llama3.2:3b`'ye aittir (15 cevap); diğer iki modelde yalnızca tek tük teknik terim (ör. "slicing") görülmüştür. Bu durum modelin Türkçe puanının en düşük çıkmasının başlıca nedenidir.

## 4.4 RAG değerlendirmesi

**Arama testi.** Değerlendirmeden önce, belge indeksinin doğru metin parçalarını bulup bulmadığı uygulamada kullanılan gömme modeliyle (`nomic-embed-text`) sınanmıştır. Kurgusal kütüphane yönergesi (`eval/docs/ornek_kutuphane_yonergesi.pdf`, 4 sayfa) 8 parçaya bölünerek indekslenmiş ve iki soru sorulmuştur (Tablo 3).

**Tablo 3:** Belge indeksinin kabul testi

| Soru | En benzer parça | Beklenen sayfa | Benzerlik |
|---|---|---|---|
| Kitabı geç getirirsem ne kadar ceza öderim? | s. 3, "gün başına 2,5 TL gecikme ücreti" | 3 ✓ | 0,70 |
| Lisans öğrencileri en fazla kaç kitap alabilir? | s. 2, "en fazla 6 kitabı 21 gün" | 2 ✓ | 0,73 |

İki soruda da cevabı içeren parça ilk sırada gelmiştir. Ancak ilgisiz parçaların benzerlik puanları da 0,68–0,69 aralığındadır; doğru parça ile diğerleri arasındaki fark küçüktür. Bu nedenle uygulamada sabit bir benzerlik eşiği kullanılmamış, en benzer dört parça modele verilmiştir (Bölüm 3).

**RAG açık ve kapalı karşılaştırması.** Soru setindeki dokümana özgü dokuz soru, üç modele bir kez belge verilmeden (RAG kapalı), bir kez de dokümanla sohbet modunda (RAG açık) sorulmuş, böylece 54 cevap elde edilmiştir. Soruların yedisinin cevabı belgede bulunmakta, ikisininki bulunmamaktadır; bu iki soruda beklenen davranış, bilginin bulunamadığını söylemektir. Cevapları iki ekip üyesi, model adını ve RAG koşulunu görmeden, doğruluk (1–5) ve halüsinasyon (var/yok) bakımından puanlamıştır. İki puanlayıcının doğruluk ortalaması en az 4 olan cevaplar doğru sayılmıştır.

Ham puanlarda iki puanlayıcının doğruluk korelasyonu 0,64'tür ve cevapların %70'inde fark en fazla 1 puandır; halüsinasyonda cevapların %87'sinde aynı karar verilmiştir (Cohen kappa 0,74). Puanlayıcılardan biri en yüksek puan olarak 4'ü kullandığını belirttiği için bu puanlar 5'e çevrilmiş (korelasyon 0,67), ardından ortak kurallar uygulanmış ve kalan farklar uzlaşmayla giderilmiştir. Sonuçlar uzlaşma sonrası puanlara dayanır; yapılan bütün değişiklikler `eval/puanlama_rag/README.md` dosyasında kayıtlıdır. Formda sorulan akıcılık ve Türkçe ölçütlerinde uyum çok düşük olduğundan bu ölçütler raporlanmamıştır.

**Tablo 4:** RAG açık ve kapalıyken doğru cevap ve halüsinasyon oranları (model ve koşul başına 9 soru)

| Model | Doğru cevap, RAG kapalı | Doğru cevap, RAG açık | Halüsinasyon, RAG kapalı | Halüsinasyon, RAG açık | Doğru kaynak sayfası | Yanlış "bulunamadı" |
|---|---|---|---|---|---|---|
| qwen2.5:3b | %11 | **%89** | %78 | %0 | %71 | %14 |
| gemma2:2b | %11 | %78 | %44 | %0 | %71 | %29 |
| llama3.2:3b | %0 | %67 | %100 | %11 | %86 | %14 |

*Son iki sütun yalnızca RAG açıkken, cevabı belgede bulunan 7 soru üzerinden hesaplanmıştır.*

![RAG açık ve kapalıyken doğru cevap ve halüsinasyon oranları](../figures/rag.png)

**Şekil 4:** RAG açık ve kapalıyken doğru cevap ve halüsinasyon oranları

RAG, üç modelde de doğru cevap oranını belirgin biçimde artırmış, halüsinasyonu ise neredeyse ortadan kaldırmıştır (Tablo 4, Şekil 4). RAG kapalıyken hiçbir model cevabı belgede bulunan bir soruyu doğru cevaplayamamıştır; `qwen2.5:3b` ve `gemma2:2b`'deki %11'lik oran, cevabı belgede de bulunmayan birer soruda uydurmadan "bilmiyorum" demelerinden gelmektedir. Örneğin "Selvi Kütüphanesi'nin müdürü kimdir?" sorusuna `llama3.2:3b` RAG kapalıyken "Selim I. Sultan'dan sonra Selanik'te bulunan Selvi Kütüphanesi'nin müdürü…" diye başlayan uydurma bir cevap vermiş, RAG açıkken "Bu bilgi dokümanda bulunamadı." demiştir. RAG açıkken üç model de cevabı belgede olmayan iki sorunun ikisinde de bilgi uydurmamıştır.

Arama adımı, cevabı belgede bulunan yedi sorunun tamamında gerekli sayfaları getirmiştir. RAG açıkken kalan hatalar bu nedenle aramadan değil, modelin getirilen metni kullanmasından kaynaklanmaktadır. En sık hata, bilgi belgede bulunduğu hâlde "bulunamadı" denmesidir (%14–29); bu durum hesap yapmayı (`rag-04`) ya da iki sayfadaki bilgiyi birleştirmeyi (`rag-07`) gerektiren sorularda görülmüştür. RAG açıkken işaretlenen tek halüsinasyonda `llama3.2:3b`, belgede uzatılamayacağı yazan bir ödünç süresinin uzatılabileceğini söylemiştir (`rag-03`).

## 4.5 Kullanıcı testi

Uygulama ekip dışından dört katılımcıyla denenmiştir. Katılımcılar serbest sohbet, model değiştirme ve dokümanla sohbet görevlerini yapmış, ardından bir Google Forms anketini doldurmuştur. Formdaki beşinci yanıt ekip içi pilot olduğu için sonuçlara katılmamıştır. Sonuçlar katılımcıların kendi beyanlarına dayanır; formda cihaz ve uygulama sürümü kaydedilmemiştir.

**Tablo 5:** Kullanıcı testinde görevlerin tamamlanma durumu (4 katılımcı)

| Görev | Yardımsız | Yardımla | Tamamlanamadı |
|---|---|---|---|
| Serbest sohbet | 3 | 1 | 0 |
| Model değiştirme | 1 | 1 | 2 |
| Dokümanla sohbet | 3 | 1 | 0 |

Serbest sohbet ve dokümanla sohbet görevlerini bütün katılımcılar tamamlamış, model değiştirmeyi ise iki kişi tamamlayamamıştır (Tablo 5). 1–5 ölçeğinde kullanım kolaylığı 3,75 (medyan 4), algılanan yanıt hızı 3,50 (medyan 4), yanıt kalitesi 2,75 (medyan 2,5) ortalama puan almıştır. En düşük puanın yanıt kalitesinde çıkması, Bölüm 4.3'teki bulgularla uyumludur.

Açık uçlu yanıtlarda bildirilen sorunlar ve yapılanlar şöyledir:

- **Model seçici bulunamadı:** Test sırasında arayüzde model seçimi yoktu. Sonradan kenar çubuğuna model, persona, sıcaklık ve cevap uzunluğu ayarları eklenmiştir.
- **Kısa takip soruları önceki soruya bağlanmıyordu:** Dokümanla sohbette "Kaç gün?" gibi sorular artık önceki sorunun konusuyla birlikte aranmaktadır.
- **Her cevaptan önce yaklaşık 3 saniye bekleniyordu:** Gecikmenin Windows'ta `localhost` adresinin çözümlenmesinden kaynaklandığı bulunmuştur. Adres `127.0.0.1` yapılınca ekibin ölçtüğü ilk token süresi, model bellekteyken yaklaşık 2,3 saniyeden 0,24 saniyeye inmiştir.
- **Belgede bulunan bilgiye "bulunamadı" denmesi, hatalı hesap ve dil karışması:** Bunlar küçük modellerin sınırlılığı olarak değerlendirilmiş ve giderilmemiştir (Bölüm 4.3 ve 4.4).

Belgede bulunmayan bir bilgi için cevap uydurulmaması ise olumlu bulunmuştur. Düzeltmelerden sonra kullanıcı testi tekrarlanmamıştır.

# 5. Tartışma ve Sınırlılıklar

## 5.1 Bulguların yorumu

**Hız seçimi belirlemiyor.** Ekran kartlı bir dizüstü bilgisayarda üç model de saniyede 100 token'ın üzerinde üretim yapmış ve neredeyse anında cevap vermeye başlamıştır. Bu donanımda model seçimini hız değil, cevap kalitesi ve Türkçe başarımı belirlemektedir. Ekipteki başka bir bilgisayarda yapılan ön ölçümler (Bölüm 2.4) ise hızın bilgisayara göre büyük ölçüde değiştiğini göstermektedir; 8 GB birleşik belleğe sahip bu bilgisayarda aynı modeller 36–47 token/sn hızda çalışmıştır. 7B parametreli modeller ise bu tür makinelerde belleğe sığmadığı için birkaç kat yavaşlamaktadır.

**Cevap uzunluğu ve talimata uyum.** Kesilen cevaplar ve cevap uzunluğu farkları, küçük modellerin "kısa ve net cevap ver" talimatına farklı ölçüde uyduğunu göstermektedir. `qwen2.5:3b` en kısa cevapları vermiş ve hiçbir cevabı sınıra ulaşmamıştır; `llama3.2:3b` ise basit bir soruda bile tekrar döngüsüne girebilmiştir.

**Varsayılan model.** Hız sonuçları, Bölüm 2.4'te varsayılan model olarak seçilen `qwen2.5:3b` ile çelişmemektedir: model en kısa toplam süreye sahiptir ve hiçbir cevabı kesilmemiştir. Kalite sonuçlarında ise `gemma2:2b` öndedir (3,60'a karşı 3,28) ve fark özellikle doğruluk ölçütündedir. Buna karşılık `qwen2.5:3b` Türkçe dil (2,81'e karşı 2,62) ve kod (3,94'e karşı 3,89) kategorilerinde küçük farklarla, belgeye dayalı sorularda ise daha belirgin biçimde (doğru cevapta %89'a karşı %78) öndedir. Uygulamanın temel işlevleri Türkçe sohbet ve dokümanla sohbet olduğundan `qwen2.5:3b` varsayılan model olarak korunmuştur. Farklar küçük, örneklem dar ve kalite puanları tek puanlayıcıya dayalı olduğu için bu karar kesin bir üstünlük anlamına gelmez; `gemma2:2b` genel bilgi ve mantık sorularında daha iyi sonuç veren bir seçenek olarak arayüzden seçilebilir.

**RAG'ın katkısı.** Bölüm 2.4'teki ön denemede altı modelin hiçbiri "Türkiye'nin en uzun nehri" sorusuna doğru cevap verememiş, bazıları var olmayan nehir adları üretmiştir. Küçük modellerin bilgi sorularındaki bu halüsinasyon eğilimi, cevabın belgeye dayandırıldığı RAG modunun temel gerekçesidir. Bölüm 4.4'teki sonuçlar bu gerekçeyi desteklemektedir: RAG ile doğru cevap oranı %0–11'den %67–89'a çıkmış, halüsinasyon oranı %44–100'den %0–11'e inmiştir. Bunun karşılığında modeller zaman zaman aşırı temkinli davranmakta, belgede bulunan bilgiye de "bulunamadı" diyebilmektedir. Bir bilgi kaynağında eksik cevap, kaynağı olmayan yanlış bir cevaptan daha az zararlı olduğu için bu kabul edilebilir bir dengedir.

## 5.2 Sınırlılıklar

- **Tek bilgisayar.** Bölüm 4'teki hız ölçümleri tek bir ekran kartlı bilgisayarda yapılmıştır; sonuçlar ekran kartı olmayan ya da daha az belleğe sahip bilgisayarlara doğrudan genellenemez.
- **Ölçüm koşullarına duyarlılık.** Aynı deney, bilgisayar pille çalışırken ve arka planda uygulama açıkken tekrarlandığında üretim hızları %17–47 oranında düşmüştür. Raporlanan değerler şarja takılı ve arka planda başka model yüklü değilken yapılan ölçümdür; günlük kullanımda hız daha düşük olabilir.
- **Küçük soru seti.** Karşılaştırma 27 soruyla yapılmıştır; kategori başına 6–7 soru, kategoriler arası farkların güvenilir biçimde ayırt edilmesi için azdır.
- **Puanlayıcı sayısı.** Model karşılaştırmasındaki kalite puanları tek puanlayıcıya dayanmaktadır; bu nedenle puanlayıcılar arası uyum ölçülememiştir.
- **RAG değerlendirmesinin kapsamı.** RAG değerlendirmesi dokuz soru, tek bir kurgusal belge ve tek çalıştırmayla yapılmıştır; bir cevabın değişmesi oranı 11 puan değiştirir. Bazı puanlar ortak kurallar ve uzlaşmayla sonradan değiştirilmiştir.
- **Kullanıcı testinin kapsamı.** Kullanıcı testine dört kişi katılmıştır ve sonuçlar kendi beyanlarına dayanır; düzeltmelerden sonra test tekrarlanmamıştır.
- **Öznel puanlama.** Kalite puanları insan değerlendirmesine dayanır. Kör puanlama ve ortak ölçüt öznelliği azaltır ancak ortadan kaldırmaz.
- **Tek çalıştırma.** `temperature=0` ile her soru bir kez sorulmuştur; modellerin farklı sıcaklıklardaki davranışı ve cevapların çeşitliliği ölçülmemiştir.
- **Model boyutu.** Yalnızca 2–3 milyar parametreli modeller karşılaştırılmıştır. Daha büyük modeller Türkçede daha iyi sonuç verebilir ancak hedeflenen donanımda pratik değildir.
- **Lisans.** Varsayılan model `qwen2.5:3b` Qwen Research License ile dağıtılmaktadır ve ticari kullanımı kısıtlar. Ders projesi için sorun oluşturmaz; ürünleştirmede farklı lisanslı bir model gerekir.

## Bu bölümün kaynakları

> **[Birleştirme notu]** Numaralar ve tablo/şekil numaraları bu bölüme özeldir; ortak kaynakçada ve Word'deki resim yazılarıyla rapor genelinde yeniden numaralanacaktır (#32).

[1] Ollama, "Ollama," 2026. [Çevrimiçi]. Erişim: https://ollama.com [Erişim tarihi: 7 Ara 2026].
