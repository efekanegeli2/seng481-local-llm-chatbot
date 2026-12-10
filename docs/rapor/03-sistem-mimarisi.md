# 3. Sistem Mimarisi ve Uygulama

Bu bölümde geliştirilen uygulamanın bileşenleri, bileşenler arasındaki veri akışı ve tasarım kararlarının gerekçeleri açıklanmaktadır.

## 3.1 Genel mimari

Uygulama, tek bir bilgisayarda çalışan üç katmandan oluşur: kullanıcı arayüzü, uygulama mantığını içeren Python modülleri ve bu modüllerin kullandığı yerel servisler ile veri depoları. Bileşenler ve aralarındaki veri akışı Şekil 1'de gösterilmiştir. LLM, Ollama üzerinde yerel olarak çalıştığından, varsayılan kurulumda kullanıcının mesajları ve yüklediği belgeler cevap üretmek için dış bir servise gönderilmez. Modeller bir kez indirildikten sonra cevap üretimi internet bağlantısı gerektirmez.

![Sistem mimarisi](../figures/mimari.png)

**Şekil 1:** Sistem mimarisi ve bileşenler arası veri akışı

Uygulamanın iki çalışma modu vardır:

- **Serbest sohbet:** Kullanıcının mesajı, sistem promptu ve önceki mesajlarla birleştirilir. Oluşan mesaj listesi bağlam penceresine sığacak biçimde kırpılır ve modele gönderilir. Cevap, üretildikçe ekrana yazılır.
- **Dokümanla sohbet:** Soruya en yakın metin parçaları vektör veritabanından bulunur ve soruyla birlikte modele verilir. Cevabın altında dayandığı belge ve PDF dosyalarında sayfa numarası gösterilir. Bu mod, RAG yaklaşımını kullanır.

İki modda da başarılı her soru-cevap çifti SQLite veritabanına kaydedilir. Modüllerin görevleri Tablo 2'de özetlenmiştir.

**Tablo 2:** Uygulama modülleri ve görevleri

| Modül | Görev |
|---|---|
| `app/main.py` | Sayfa düzeni, sohbet akışı, geçmiş sohbetler listesi |
| `app/sidebar.py` | Kenar çubuğundaki model, persona ve üretim ayarları |
| `app/stop.py` | Cevap üretimini durdurma, yarım kalan cevabı saklama |
| `app/llm_client.py` | Ollama ile iletişim, akışlı cevap, gömme, hata çevirimi |
| `app/history.py` | Token tahmini, bağlam penceresine sığdırma, özetleme |
| `app/prompts.py` | Sistem promptları, personalar, RAG şablonu |
| `app/rag/` | Belge okuma ve parçalama (`loader.py`), indeksleme (`indexer.py`), arama ve kaynaklı cevap (`retriever.py`), takip soruları (`questions.py`), belge arayüzü (`ui.py`) |
| `app/storage.py` | Sohbetlerin SQLite'ta saklanması |
| `app/export.py` | Sohbetin Markdown ve JSON olarak dışa aktarılması |
| `app/metrics.py` | İlk token süresi, toplam süre ve token/saniye ölçümü |
| `app/config.py` | Ayarların okunması ve doğrulanması |

Mimaride modeller ile uygulama arasına tek bir geçiş noktası konmuştur: hiçbir modül Ollama'yı doğrudan çağırmaz, tüm istekler `llm_client.py` üzerinden geçer. Böylece hata yönetimi ve performans ölçümü tek yerde toplanmış, testlerde Ollama'nın yerine sahte bir istemci koymak kolaylaşmıştır.

## 3.2 Teknoloji yığını

Teknolojiler seçilirken üç ölçüt gözetilmiştir: yerel çalışabilmek, 8 GB bellekli bir dizüstü bilgisayarda kullanılabilmek ve altı kişilik bir ekibin kısa sürede kurup geliştirebilmesi. Seçimler ve gerekçeleri Tablo 3'te verilmiştir.

**Tablo 3:** Kullanılan teknolojiler ve seçim gerekçeleri

| Teknoloji | Kullanım amacı | Seçim gerekçesi |
|---|---|---|
| Ollama [1] | Modelleri indirme ve çalıştırma | macOS, Windows ve Linux'ta çalışır; sohbet ve gömme modellerini aynı yerel HTTP arayüzünden sunar |
| `qwen2.5:3b` | Varsayılan sohbet modeli | 8 GB bellekte tamamen GPU'da çalışır; ön denemede hız ve Türkçe kalitesi dengeli bulunmuştur (Bölüm 2.4) |
| `nomic-embed-text` [2] | Metin parçalarını ve soruları vektöre çevirme | Ollama ile çalışır; yaklaşık 270 MB boyutuyla sohbet modeliyle birlikte kullanılabilir |
| Streamlit [3] | Web arayüzü | Arayüz Python ile yazılır; sohbet bileşenleri ve akışlı yazdırma hazırdır |
| ChromaDB [4] | Vektör veritabanı | Ayrı bir sunucu gerektirmeden diske yazar; parça metnini ve üst verisini vektörle birlikte saklar |
| SQLite [5] | Sohbet geçmişi | Sunucu ve kurulum gerektirmez; Python ile birlikte gelir ve işlem (transaction) desteği sunar |
| pypdf [6] | PDF dosyalarından metin çıkarma | Yalnızca Python ile çalışır; metni sayfa sayfa verdiği için kaynak sayfası gösterilebilir |
| pytest [7] | Otomatik testler | Sade yazım biçimi ve geçici veritabanları için uygun test altyapısı sağlar |

RAG hattı için LangChain gibi hazır bir çatı kullanılmamıştır. Gereken adımlar sınırlı olduğundan parçalama, arama ve kaynak gösterimi doğrudan yazılmış, böylece her adımın davranışı denetlenebilir ve ayrı ayrı test edilebilir tutulmuştur.

## 3.3 LLM istemcisi ve bağlam yönetimi

**Akışlı cevap.** `LLMClient` sınıfı cevabı tek seferde (`chat`) ya da parça parça (`stream_chat`) döndürür. Arayüz ikinci yöntemi kullanır; kullanıcı cevabın tamamını beklemeden okumaya başlar. Akış bittiğinde cevabın metni ile token sayıları, yükleme süresi ve ilk token süresi aynı sonuç nesnesinde toplanır. Cevapların altında görülen ölçümler ile model karşılaştırma deneyindeki hız ölçümleri (Bölüm 4) aynı tanımlara dayanır.

**Hata çevirimi.** Ollama'dan ve ağ katmanından gelen hatalar uygulamaya özgü, anlaşılır hatalara çevrilir. Ollama kapalıysa `ollama serve`, model yüklü değilse `ollama pull <model>` komutu önerilir; zaman aşımı da ayrı bir mesajla bildirilir. Bu hataların tümü ortak bir üst sınıftan (`LLMError`) türediği için arayüz tek bir hata türünü yakalayarak çökmeden devam eder.

**Bağlam penceresi.** Dil modeli önceki mesajları kendisi hatırlamaz; her istekte konuşma yeniden gönderilir. Modelin işleyebileceği token sayısı sınırlı olduğu için uzayan konuşmaların kırpılması gerekir. Uygulamada bağlam penceresi varsayılan olarak 4096 token'dır. Bunun 1024 token'ı cevaba ayrılır, kalan 3072 token mesajlar için kullanılır. `history.py` kırpma sırasında şu kuralları uygular:

1. Sistem promptu her zaman korunur.
2. Kullanıcının son mesajı her zaman korunur.
3. Önceki mesajlar en yeniden en eskiye doğru, bütçe dolana kadar eklenir.
4. Kırpılan konuşma bir asistan cevabıyla başlamaz; böylece rol sırası bozulmaz.

Kırpma yapıldığında kullanıcıya kısa bir not gösterilir. Son mesaj tek başına bütçeyi aşıyorsa istek gönderilmez ve daha kısa bir mesaj yazılması istenir.

**Token tahmini.** Token sayısı, metin uzunluğundan tahmin edilir. Yaygın "4 karakter = 1 token" kuralı Türkçe için yetersiz kalmıştır: `qwen2.5:3b` ile yapılan ölçümde Türkçe metinlerde token başına yaklaşık 3,1, kısa Türkçe mesajlarda ise yaklaşık 2,0 karakter düşmüştür. Bağlamın taşmaması için tahminde token başına 2,5 karakter kullanılmış, mesaj ve istek başına sabit birer pay eklenmiştir.

**Özetleme.** Kırpılan mesajlardaki bilgileri kısa maddelere dönüştüren bir özetleme fonksiyonu da geliştirilmiştir. Bu fonksiyon ek bir model çağrısı gerektirdiğinden arayüzde etkin değildir; mevcut sürümde kırpılan mesajlar modele gönderilmez.

## 3.4 Kullanıcı arayüzü

Arayüz, Streamlit ile tek sayfa olarak geliştirilmiştir. Kenar çubuğunda sohbet modu seçimi, "Yeni sohbet" düğmesi, model ve davranış ayarları, geçmiş sohbetler ve açık sohbeti dışa aktarma düğmeleri bulunur. Ana alanda ise mesajlar ve mesaj giriş kutusu yer alır. Serbest sohbet ekranı Şekil 2'de gösterilmiştir. Örnekte model, önceki mesajda verilen iki bilgiyi sonraki soruda kullanmıştır.

![Serbest sohbet ekranı](../figures/arayuz-sohbet.png)

**Şekil 2:** Serbest sohbet ekranı ve kenar çubuğundaki ayarlar

Her cevabın altında model adı, toplam süre, üretim hızı, ilk token süresi ve token sayısı gösterilir. Model o istekte belleğe yüklendiyse yükleme süresi de eklenir. Böylece ilk mesajdaki gecikmenin nedeni kullanıcıya açıklanmış olur.

Streamlit, her etkileşimde sayfanın kodunu baştan çalıştırır. Açık sohbet bu nedenle oturum durumunda (`st.session_state`) tutulur. Serbest sohbet ile doküman sohbetinin geçmişleri ayrıdır ve mod değiştirildiğinde birbirine karışmaz.

Hata durumlarında uygulama çalışmaya devam eder ve kullanıcıya yapabileceği işlemi söyler. Model hata verirse ya da boş cevap dönerse o soru-cevap çifti geçmişe eklenmez. Geçmiş veritabanına erişilemezse bir uyarı gösterilir ve sohbet kaydedilmeden sürdürülebilir.

**Ayarlar.** Kenar çubuğundaki "Model ve davranış ayarları" bölümünde şu seçimler yapılabilir:

- **Model:** Ollama'da yüklü sohbet modelleri listelenir; gömme modelleri listeye alınmaz.
- **Persona ve özel sistem promptu:** Yalnızca serbest sohbette gösterilir (Bölüm 3.5).
- **Sıcaklık:** Modelin kendi varsayılanı kullanılabilir ya da 0–2 arasında bir değer seçilebilir. Dokümanla sohbette varsayılan değer 0'dır.
- **En fazla cevap uzunluğu:** 64 token ile bağlam penceresinin yarısı arasında seçilir.

Seçimler sohbeti silmez ve bir sonraki mesajdan itibaren geçerli olur. Ollama kapalıysa ya da yüklü model yoksa sayfa açılmaya devam eder ve yapılması gereken işlem gösterilir.

**Cevabı durdurma.** Cevap üretilirken "Durdur" düğmesi görünür. Düğmeye basıldığında o ana kadar gelen metin sohbette kalır ve altına cevabın durdurulduğu yazılır. Kullanıcı üretim sürerken başka bir sohbete geçerse yarım kalan cevap, sorunun sorulduğu sohbete kaydedilir.

## 3.5 Sistem promptları ve personalar

Sistem promptu, modelin rolünü ve cevap biçimini belirler. `prompts.py` içinde dört persona tanımlanmıştır:

- **Genel Asistan:** Kısa ve doğrudan cevap verir.
- **Ders Asistanı:** Konuyu tanım, örnek ve kontrol sorusu başlıklarıyla anlatır.
- **Kod Yardımcısı:** Önce kod bloğu, ardından kısa bir açıklama verir.
- **Türkçe Öğretmeni:** Cümledeki yazım ve dil bilgisi hatalarını düzeltip kuralını açıklar.

Tüm personalara ortak üç kural eklenir: her zaman Türkçe cevap vermek, kısa yazmak ve bilinmeyen bir şeyi uydurmamak. Bu kurallar, küçük modellerin ön denemelerde görülen başka dile kayma, uzun yazma ve uydurma eğilimlerini azaltmak için yazılmıştır.

Prompt sürümleri küçük denemelerle karşılaştırılmıştır. Kod Yardımcısı için altı soru üçer kez sorulduğunda, biçim kuralının yeri sonucu belirgin biçimde değiştirmiştir. Kural rol tanımının içindeyken 18 cevabın 5'inde, promptun sonundayken 8'inde, en başındayken 12'sinde kod bloğu üretilmiştir. Bu nedenle kural en başa alınmıştır. Türkçe Öğretmeni'nde ise denenen sürümlerin hiçbiri 13 beklenen düzeltme ya da korumanın 5'inden fazlasını sağlayamamıştır. Bu sonuç, sorunun prompttan çok 3 milyar parametreli modelin sınırından kaynaklandığını düşündürmektedir. Örneklem küçük olduğu için bu sayılar yalnızca prompt sürümlerini karşılaştırmak amacıyla kullanılmıştır.

Persona kenar çubuğundan seçilir; varsayılan Genel Asistan'dır. Kullanıcı kendi sistem promptunu da yazabilir; bu alan doluysa persona yerine yazılan metin kullanılır ve ortak kurallar eklenmez. Persona değiştirildiğinde sohbet geçmişi korunur, yeni sistem promptu sonraki mesajda uygulanır. Dokümanla sohbet kendi şablonunu kullandığı için persona bu modda etkili değildir.

## 3.6 Dokümanla sohbet (RAG hattı)

Küçük dil modelleri, özellikle Türkiye'ye özgü bilgi sorularında uydurma cevaplar verebilmektedir (Bölüm 2.4). Dokümanla sohbet modu, cevabı kullanıcının yüklediği belgeye dayandırarak bu sorunu azaltmayı amaçlar. Hat, belgenin indekslenmesi ve sorunun cevaplanması olmak üzere iki aşamadan oluşur.

**İndeksleme.** Kullanıcının yüklediği PDF ya da TXT dosyası şu adımlardan geçer:

1. **Okuma:** Metin sayfa sayfa çıkarılır; satır sonunda bölünen kelimeler ve fazla boşluklar düzeltilir. Metin içermeyen (taranmış) ya da parola korumalı PDF'ler için açıklayıcı bir hata verilir.
2. **Parçalama:** Her sayfa en fazla 800 karakterlik parçalara bölünür. Kesme noktası 500–800 karakter aralığında sırasıyla paragraf, cümle, satır ve kelime sınırında aranır. Ardışık parçalar yaklaşık 100 karakter örtüşür; böylece sınıra denk gelen bilginin kaybolma olasılığı azalır. PDF dosyalarında parçalar sayfa sınırını aşmaz; bu nedenle her parçanın tek bir sayfa numarası vardır. TXT dosyalarında sayfa bilgisi bulunmadığından kaynak olarak yalnızca dosya adı gösterilir.
3. **Vektöre çevirme:** Parçalar `nomic-embed-text` ile vektöre dönüştürülür. Model, belge ve sorgu metinleri için farklı önekler beklediğinden [2] parçalara `search_document:`, sorulara `search_query:` öneki eklenir.
4. **Saklama:** Vektörler; parça metni, dosya adı ve varsa sayfa numarasıyla birlikte ChromaDB'ye yazılır. Dosya içeriğinin SHA-256 özeti de saklanır. Aynı dosya yeniden yüklendiğinde tekrar indekslenmez; aynı adla farklı bir içerik yüklendiğinde eski parçalar yenileriyle değiştirilir.

**Cevaplama.** Soru vektöre çevrilir ve kosinüs benzerliğine göre en yakın dört parça getirilir. Parçalar bağlam penceresine sığmazsa en az benzer olanlar çıkarılır. Kalan parçalar ve soru, modele yalnızca verilen bağlamı kullanmasını söyleyen bir şablona yerleştirilir. Modelin uzun bağlamın ardından soruyu ve talimatı gözden kaçırmaması amacıyla bunlar bağlamdan sonra yazılır. Bu sıralama bir tasarım tercihidir; diğer sıralamalarla ölçülerek karşılaştırılmamıştır. Cevapların tutarlı olması için kullanıcı başka bir değer seçmedikçe temperature 0 alınır. Önceki sorular ve cevaplar modele gönderilmez. Yalnızca "Kaç gün?" gibi öznesi olmayan kısa takip soruları, belirli kalıplarla tanınarak son açık sorunun konusuyla birleştirilir; arama ve cevap bu birleşik soruyla yapılır.

Cevap bağlamda yoksa modelden "Bu bilgi dokümanda bulunamadı." yazması istenir. Bu karar için bir benzerlik eşiği kullanılması da denenmiştir. Ancak ilgisiz sorular 0,65–0,68, ilgili sorular 0,68–0,82 aralığında benzerlik aldığından iki grubu güvenle ayıran bir eşik bulunamamış ve karar şablondaki talimata bırakılmıştır.

**Kaynak gösterimi.** Modele giden dört parçanın tümünü kaynak olarak göstermek, cevapla ilgisi olmayan sayfaları da listeleyecektir. Bunun yerine her parçaya, cevapta geçip soruda geçmeyen kelime ve sayılardan kaçını içerdiğine göre puan verilir. En yüksek puanı alan parça asıl kaynak olarak seçilir; puanı eşit olan birden fazla parça varsa hepsi seçilir ve aynı sayfadan gelenler tek kaynak olarak gösterilir. Hiçbir parça eşleşmezse soruya en benzer parça kullanılır. Türkçe ekler nedeniyle kelimelerin ilk beş harfi karşılaştırılır. Cevap bulunamadıysa kaynak gösterilmez. Şekil 3'te iki durum birlikte görülmektedir: ilk soru belgenin 2. sayfasına dayanarak cevaplanmış, belgede yer almayan ikinci bilgi için ise "bulunamadı" cevabı verilmiştir. Kullanılan belge, testler için hazırlanmış kurgusal bir kütüphane yönergesidir.

![Dokümanla sohbet ekranı](../figures/arayuz-rag.png)

**Şekil 3:** Dokümanla sohbet ekranı, kaynak gösterimi ve belgede bulunmayan bilgi

## 3.7 Konfigürasyon ve sohbet geçmişi

**Konfigürasyon.** Model adı, Ollama adresi, temperature, en fazla token, bağlam uzunluğu ve veri yolları `config.py` üzerinden yönetilir. Uygulama hiçbir ayar dosyası olmadan varsayılan değerlerle çalışır. Değerler sırasıyla varsayılanlar, `config.yaml`, `.env` dosyası ve ortam değişkenlerinden okunur; aynı ayar birden fazla yerde tanımlıysa sonraki kaynak geçerli olur. Geçersiz değerler ve `config.yaml` içindeki bilinmeyen ayar adları açılışta açıklayıcı bir hatayla bildirilir. Kişisel ayar dosyaları sürüm kontrolüne eklenmez.

**Sohbet geçmişi.** Sohbetler SQLite'ta iki tabloda saklanır: `conversations` tablosu başlık, mod ve zaman bilgilerini; `messages` tablosu rol, içerik, performans ölçümü ve kaynakları tutar. Bir soru ile cevabı aynı işlem içinde yazılır; yazma sırasında hata olursa ikisi de kaydedilmez. Bir sohbet silindiğinde mesajları da silinir. Sohbet başlığı ilk kullanıcı mesajından üretilir ve sonradan değiştirilebilir. Uygulama yeniden başlatıldığında eski bir sohbet kenar çubuğundan açılabilir ve kaldığı yerden sürdürülebilir.

Streamlit kodu farklı iş parçacıklarında çalıştırabildiğinden ortak bir veritabanı bağlantısı paylaşılmaz; her işlem kendi bağlantısını açar.

**Dışa aktarma.** Açık sohbet, kenar çubuğundaki "Dışa aktar" bölümünden Markdown ya da JSON dosyası olarak indirilebilir. Dosyanın başında sohbet başlığı, model, sohbet modu ve dışa aktarma zamanı bulunur; serbest sohbette persona, kayıtlı sohbetlerde başlangıç zamanı da eklenir. Ardından mesajlar sırayla, cevapların performans ölçümleri ve dokümanla sohbette dayandıkları kaynaklarla birlikte yazılır. Sistem promptu dosyaya eklenmez. Markdown dosyası okunmak, JSON dosyası ise başka programlarla işlenmek içindir.

## 3.8 Test yaklaşımı

Uygulama, pytest ile yazılmış otomatik testlerle doğrulanmaktadır. Bu bölüm yazıldığında projede 344 test bulunuyordu ve tümü geçiyordu. Testler üç grupta toplanabilir:

- **Birim testleri:** Bağlam kırpma, parçalama, prompt oluşturma, ayar okuma, hata çevirimi, dışa aktarma ve ölçüm hesapları tek başına sınanır.
- **Veri katmanı testleri:** SQLite ve ChromaDB, her testte oluşturulan geçici klasörlerle çalıştırılır. Böylece kullanıcının gerçek verilerine dokunmadan kaydetme, silme ve yeniden açma davranışı doğrulanır.
- **Arayüz testleri:** Streamlit'in `AppTest` aracıyla mesaj gönderme, hata gösterme, sohbeti yeniden açma, yeniden adlandırma ve silme akışları tarayıcı açılmadan denenir.

Testlerde Ollama yerine önceden belirlenmiş cevaplar döndüren sahte nesneler kullanılır. Testler bu sayede model indirmeden ve modelin değişken cevaplarından etkilenmeden birkaç saniyede tamamlanır. Bu yaklaşım modelin cevap kalitesini ölçmez; kalite ve hız, gerçek modellerle yapılan deneylerde ayrıca değerlendirilir (Bölüm 4).

Geliştirme, GitHub üzerinde görev başına ayrı dal ve çekme isteği (pull request) ile yürütülmüştür.

## Bu bölümün kaynakları

> **[Birleştirme notu]** Kaynak numaraları bu bölüme özeldir; ortak kaynakçada metindeki ilk geçiş sırasına göre yeniden verilecek (#32).

[1] Ollama, "Ollama," 2026. [Çevrimiçi]. Erişim: https://ollama.com [Erişim tarihi: 6 Ara 2026].

[2] Nomic AI, "nomic-embed-text-v1.5," Hugging Face. [Çevrimiçi]. Erişim: https://huggingface.co/nomic-ai/nomic-embed-text-v1.5 [Erişim tarihi: 6 Ara 2026].

[3] Streamlit, "Streamlit documentation." [Çevrimiçi]. Erişim: https://docs.streamlit.io [Erişim tarihi: 6 Ara 2026].

[4] Chroma, "Chroma documentation." [Çevrimiçi]. Erişim: https://docs.trychroma.com [Erişim tarihi: 6 Ara 2026].

[5] SQLite, "About SQLite." [Çevrimiçi]. Erişim: https://www.sqlite.org/about.html [Erişim tarihi: 6 Ara 2026].

[6] pypdf, "pypdf documentation." [Çevrimiçi]. Erişim: https://pypdf.readthedocs.io [Erişim tarihi: 6 Ara 2026].

[7] pytest, "pytest documentation." [Çevrimiçi]. Erişim: https://docs.pytest.org [Erişim tarihi: 6 Ara 2026].
