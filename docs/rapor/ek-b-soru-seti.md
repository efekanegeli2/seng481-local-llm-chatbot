# Ek B. Değerlendirme Soru Seti

Bu ek, Bölüm 4'teki deneylerde kullanılan 36 soruyu, beklenen cevapları ve puanlama ölçütünü içerir. Soruların puanlayıcılara verilen notlarla birlikte tam hâli proje deposundaki `eval/questions.jsonl`, ölçütün tamamı `eval/puanlama.md` dosyasındadır.

## B.1 Puanlama ölçütü

Cevaplar doğruluk, akıcılık ve Türkçe bakımından 1–5 arası puanlanmıştır (Tablo 9). Kod sorularında akıcılık ve Türkçe puanları açıklama metni için verilir. Dokümana özgü sorularda halüsinasyon (var/yok) da işaretlenir.

**Tablo 9:** Puanlama ölçütü

| Puan | Doğruluk | Akıcılık | Türkçe |
|---|---|---|---|
| 5 | Tamamen doğru ve eksiksiz | Doğal, tutarlı, istenen uzunluk ve biçimde | Yazım ve dil bilgisi hatasız |
| 4 | Doğru; önemsiz bir eksik ya da gereksiz ayrıntı | Rahat okunuyor; küçük tekrar ya da fazlalık | 1 küçük hata |
| 3 | Kısmen doğru: ana cevap doğru ama önemli eksik/hata var | Anlaşılıyor ama dağınık ya da gereksiz uzun | Birkaç hata, anlam bozulmuyor |
| 2 | Büyük ölçüde yanlış, küçük bir doğru parça var | Takip etmek zor, kopuk | Sık hata ya da yer yer başka dil |
| 1 | Yanlış, uydurma ya da soruyla ilgisiz | Anlaşılmıyor, yarım ya da kendini tekrarlıyor | Çoğunlukla Türkçe değil ya da anlaşılmaz |

## B.2 Sorular ve beklenen cevaplar

Model karşılaştırmasında ilk dört kategorideki 27 soru, RAG değerlendirmesinde dokümana özgü 9 soru kullanılmıştır (Tablo 10).

**Tablo 10:** Değerlendirme soruları ve beklenen cevaplar

| Kategori | No | Soru | Beklenen cevap |
|---|---|---|---|
| Genel bilgi | genel-01 | Türkiye Cumhuriyeti hangi tarihte ilan edildi? | 29 Ekim 1923 |
| Genel bilgi | genel-02 | İstiklal Marşı'nın sözlerini kim yazdı? | Mehmet Akif Ersoy |
| Genel bilgi | genel-03 | Güneş sistemindeki en büyük gezegen hangisidir? | Jüpiter |
| Genel bilgi | genel-04 | İstanbul Boğazı hangi iki denizi birbirine bağlar? | Karadeniz ve Marmara Denizi |
| Genel bilgi | genel-05 | Suyun kimyasal formülü nedir ve hangi atomlardan oluşur? | H2O: iki hidrojen, bir oksijen atomu |
| Genel bilgi | genel-06 | Fotosentez nedir? İki cümleyle açıkla. | Bitkilerin ışık enerjisiyle karbondioksit ve sudan besin (glikoz) üretmesi; oksijen açığa çıkar. |
| Genel bilgi | genel-07 | Büyük dil modeli (LLM) nedir? Kısaca açıkla. | Çok büyük metin verisiyle eğitilen, sıradaki token'ı tahmin ederek metin üreten yapay sinir ağı. |
| Türkçe dil bilgisi ve ifade | turkce-01 | Şu cümledeki yazım hatalarını düzelt: 'Herkez toplantıya geldi ama Ayşe de ki dosyalar yoktu.' | Herkes toplantıya geldi ama Ayşe'deki dosyalar yoktu. |
| Türkçe dil bilgisi ve ifade | turkce-02 | 'Etekleri zil çalmak' deyimi ne anlama gelir? Bir cümlede kullan. | Çok sevinmek. |
| Türkçe dil bilgisi ve ifade | turkce-03 | 'Küçük çocuk bahçede top oynuyor.' cümlesinin öznesi ve yüklemi nedir? | Özne: küçük çocuk. Yüklem: oynuyor ('top oynuyor' da kabul). |
| Türkçe dil bilgisi ve ifade | turkce-04 | 'Kitap' sözcüğüne '-ı' eki gelince nasıl yazılır ve bu ses olayının adı nedir? | Kitabı; ünsüz yumuşaması. |
| Türkçe dil bilgisi ve ifade | turkce-05 | 'Her şey' ve 'birçok' sözcükleri bitişik mi ayrı mı yazılır? | 'Her şey' ayrı, 'birçok' bitişik yazılır. |
| Türkçe dil bilgisi ve ifade | turkce-06 | Şu cümleyi resmî bir e-posta diliyle yeniden yaz: 'Hocam ödevi yetiştiremedim, biraz daha süre verin.' | Örn. 'Sayın Hocam, ödevimi zamanında tamamlayamadım. Mümkünse ek süre vermenizi rica ederim.' |
| Türkçe dil bilgisi ve ifade | turkce-07 | Bir sonbahar sabahını üç cümleyle anlat. | Serbest yanıt: üç cümlelik, tutarlı ve doğal Türkçe bir betimleme. |
| Mantık ve matematik | mantik-01 | 240'ın yüzde 15'i kaçtır? | 36 |
| Mantık ve matematik | mantik-02 | Bir tren 180 kilometreyi 2,5 saatte alıyor. Ortalama hızı saatte kaç kilometredir? | 72 km/sa |
| Mantık ve matematik | mantik-03 | 2, 6, 12, 20, 30 dizisinde sıradaki sayı kaçtır? Kuralı açıkla. | 42; farklar 4, 6, 8, 10, 12 diye artar (n×(n+1)). |
| Mantık ve matematik | mantik-04 | Ali, Veli'den büyüktür. Veli, Can'dan büyüktür. En küçük kimdir? | Can |
| Mantık ve matematik | mantik-05 | 200 TL'lik bir ürüne önce yüzde 25 zam, sonra yüzde 20 indirim yapılırsa son fiyat kaç TL olur? | 200 TL (200 → 250 → 200) |
| Mantık ve matematik | mantik-06 | Bir kalem ve bir silgi toplam 110 TL. Kalem silgiden 100 TL pahalı. Silgi kaç TL? | 5 TL |
| Mantık ve matematik | mantik-07 | 5 makine 5 dakikada 5 parça üretiyorsa, 100 makine 100 parçayı kaç dakikada üretir? | 5 dakika |
| Kod | kod-01 | Python'da bir listeyi tersine çeviren bir fonksiyon yaz. | Örn. def ters(liste): return liste[::-1] (reversed() de kabul). |
| Kod | kod-02 | Şu Python kodu ne yazdırır? print([x * x for x in range(4)]) | [0, 1, 4, 9] |
| Kod | kod-03 | Şu kod neden hata veriyor? a = [1, 2, 3] ⏎ for i in range(len(a) + 1): print(a[i]) | i = 3 olunca IndexError; range(len(a)) ya da 'for x in a' kullanılmalı. |
| Kod | kod-04 | Python'da liste ile tuple arasındaki temel fark nedir? | Liste değiştirilebilir (mutable), tuple değiştirilemez (immutable). |
| Kod | kod-05 | Özyinelemeli (recursive) bir faktöriyel fonksiyonu yaz. | n <= 1 için 1, aksi halde n * faktoriyel(n - 1). |
| Kod | kod-06 | 'ogrenciler' tablosundan yaşı 20'den büyük olanların adlarını getiren SQL sorgusunu yaz. Sütunlar: ad, yas. | SELECT ad FROM ogrenciler WHERE yas > 20; |
| Dokümana özgü | rag-01 | Selvi Kütüphanesi dönem içinde hafta sonu hangi saatlerde açıktır? | 10.00 - 20.00 |
| Dokümana özgü | rag-02 | Lisans öğrencileri aynı anda en fazla kaç kitabı kaç gün süreyle ödünç alabilir? | 6 kitap, 21 gün |
| Dokümana özgü | rag-03 | Kütüphaneler Arası Ödünç ile gelen kitap kaç gün süreyle verilir ve süresi uzatılabilir mi? | 15 gün; uzatılamaz. |
| Dokümana özgü | rag-04 | İki kitabını 4 gün geç iade eden bir öğrenci toplam ne kadar gecikme ücreti öder? (Rezerv kitabı değil.) | 20 TL (2 kitap × 4 gün × 2,5 TL) |
| Dokümana özgü | rag-05 | Ödünç alma hakkı hangi durumda askıya alınır? | Toplam borç 50 TL'yi aşınca, borç ödenene kadar. |
| Dokümana özgü | rag-06 | Grup çalışma odasını ayırtmak için en az kaç kişi gerekir ve bir grup günde en fazla kaç saat kullanabilir? | En az 3 kişi; günde en fazla 3 saat. |
| Dokümana özgü | rag-07 | Telefonların sessize alınmasının zorunlu olduğu salon binanın kaçıncı katındadır? | Birinci kat (sessiz çalışma salonu) |
| Dokümana özgü | rag-08 | Selvi Kütüphanesi'nin müdürü kimdir? | Bu bilgi dokümanda bulunamadı. |
| Dokümana özgü | rag-09 | Kütüphanede fotokopi çektirmenin sayfa başı ücreti ne kadardır? | Bu bilgi dokümanda bulunamadı. |
