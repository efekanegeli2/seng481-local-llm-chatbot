# 6. Sonuç ve Gelecek Çalışmalar

> **[Taslak notu — teslimden önce silinecek]** Bu bölüm #32 kapsamında yazılmaktadır. `[BEKLİYOR: …]` ile işaretli yerler ikinci puanlayıcı (#22), RAG değerlendirmesi (#23), kullanıcı testi (#24) ve varsayılan model kararı netleşince doldurulacaktır. Kaynak, tablo ve şekil numaraları doğrudan rapordaki ortak sıradadır.

## 6.1 Sonuç

Bu projede, büyük dil modelini tamamen kullanıcının bilgisayarında çalıştıran, Türkçe destekli bir sohbet uygulaması geliştirilmiştir. Modeller Ollama ile yerel olarak çalıştırılmış, arayüz Streamlit ile yazılmıştır. Uygulama akışlı ve çok turlu sohbet, hazır personalar, SQLite ile kalıcı sohbet geçmişi ve sohbetlerin Markdown ya da JSON olarak dışa aktarılmasını sunar. Belgeyle sohbet modunda cevaplar, kullanıcının yüklediği PDF ve TXT belgelerinden bulunan metin parçalarına dayandırılır ve cevabın dayandığı sayfa kaynak olarak gösterilir. Varsayılan kurulumda kullanıcının mesajları ve belgeleri cevap üretmek için dış bir servise gönderilmez; modeller indirildikten sonra uygulama internet bağlantısı olmadan çalışır. Ayarlar tek bir yapılandırma dosyasından ve ortam değişkenlerinden okunur, uygulamanın modülleri otomatik testlerle sınanmıştır.

Deneyler, projenin başlangıçtaki sorusuna iki yönlü bir cevap vermektedir. Birincisi, 2–3 milyar parametreli modeller sıradan bir dizüstü bilgisayarda sohbet için yeterince hızlıdır. Ekran kartlı bir bilgisayarda üç aday model saniyede 100 token'ın üzerinde üretim yapmış ve 0,05 saniyeden kısa sürede cevap vermeye başlamıştır (Tablo 4). Ekran kartı olmayan, 8 GB birleşik belleğe sahip bir bilgisayarda da aynı modeller saniyede 35–47 token hızla çalışmıştır (Tablo 1). Bu nedenle ekran kartlı bir bilgisayarda model seçimini hız değil, cevap kalitesi belirlemektedir.

İkincisi, küçük modellerin Türkçe cevap kalitesi sınırlıdır. Kör puanlamada en yüksek ortalama kalite puanını `gemma2:2b` almış (5 üzerinden 3,60), onu `qwen2.5:3b` (3,28) ve `llama3.2:3b` (2,94) izlemiştir (Tablo 5). Üç model için de en zayıf alan Türkçe dil bilgisi soruları olmuştur. `llama3.2:3b`'nin cevaplarında İngilizce sözcüklerin araya karışması ve kendini tekrar eden cevaplar öne çıkmıştır. Bu sonuçlar tek puanlayıcıya dayanan taslak sonuçlardır. `[BEKLİYOR: ikinci puanlayıcı sonucu ve varsayılan model kararı]`

Küçük modellerin bilgi sorularında var olmayan bilgiler üretebilmesi, cevabı belgeye dayandıran RAG modunun temel gerekçesidir. Belge indeksinin kabul testinde, iki soruda da cevabı içeren metin parçası ilk sırada bulunmuştur (Tablo 6). `[BEKLİYOR: #23 — RAG'ın doğru cevap ve doğru kaynak oranına etkisi, bir cümle]` `[BEKLİYOR: #24 — kullanıcı testinin ana bulgusu, bir cümle]`

Sonuç olarak proje, gizliliği koruyan ve internet bağlantısı gerektirmeyen bir sohbet uygulamasının sıradan bir bilgisayarda kullanılabilir hızda çalıştırılabildiğini göstermiştir. Cevapların doğruluğu ve Türkçesi ise kullanılan küçük modellerin sınırları içinde kalmaktadır; uygulama, bu sınırı belgeyle sohbet modunda cevabı belgeye dayandırarak ve kaynağını göstererek kısmen aşmaktadır.

## 6.2 Gelecek çalışmalar

- **Daha kapsamlı değerlendirme.** Soru seti kategori başına en az 15–20 soruya çıkarılabilir ve cevaplar en az iki puanlayıcı tarafından puanlanarak puanlayıcılar arası uyum raporlanabilir. Her soru farklı sıcaklık değerleriyle birden çok kez sorularak modellerin tutarlılığı da ölçülebilir.
- **Farklı donanımlar.** Hız ölçümleri yalnızca ekran kartı olan bir bilgisayarda yapılmıştır. Aynı deney ekran kartı olmayan ve daha az belleğe sahip bilgisayarlarda tekrarlanarak uygulamanın en düşük donanım gereksinimi belirlenebilir.
- **Tekrar ve dil karışması.** Ollama'nın tekrar cezası (`repeat_penalty`) gibi üretim ayarları ve Türkçe cevap vermeyi daha sıkı isteyen sistem promptları denenerek tekrar döngüleri ve araya İngilizce karışması azaltılabilir.
- **Daha iyi belge araması.** Doğru parça ile ilgisiz parçalar arasındaki benzerlik farkının küçük olması, aramanın iyileştirilebileceğini göstermektedir. Anahtar kelime aramasıyla vektör aramasını birleştiren karma arama, bulunan parçaları yeniden sıralayan bir model ve Türkçede daha başarılı çok dilli bir gömme modeli denenebilir. Taranmış PDF'ler için metin tanıma (OCR) desteği eklenebilir.
- **Daha büyük ve Türkçeye uyarlanmış modeller.** Daha fazla belleğe sahip bilgisayarlarda 7–8 milyar parametreli modeller ya da Türkçe metinlerle ince ayar yapılmış modeller denenebilir.
- **Lisans.** Uygulama ders projesi dışında kullanılacaksa, varsayılan model ticari kullanıma izin veren bir lisansla dağıtılan bir modelle değiştirilmelidir (Bölüm 5.2).
