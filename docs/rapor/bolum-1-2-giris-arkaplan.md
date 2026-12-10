# Rapor · Bölüm 1–2: Giriş, Arka Plan ve İlgili Çalışmalar

Sorumlu: @cerenyuksels · Issue #27

> Bu dosya ortak rapor dokümanına (`SENG481_P02_Rapor_Sablonu.docx` → Google Docs) yapıştırılacak metnin kaynağıdır.
> Başlıklar şablondakiyle birebir aynıdır. Kaynak numaraları ([1], [2] …) bu iki bölümdeki ilk geçiş sırasına göredir.
> Rapor sırasında ilk bölümler bunlar olduğu için numaralar birleştirmede (#32) büyük olasılıkla aynı kalır.
> Tablo 1 de raporun ilk tablosudur; Bölüm 3'teki iki tablo (PR #62) Tablo 2 ve 3, şablondaki hız tablosu (4.2) ise birleştirmede Tablo 4 olur.
> Word / Google Docs'ta tablo yazısı Resim Yazısı Ekle ile eklenmelidir.

---

## 1. Giriş

### 1.1 Problem tanımı ve motivasyon

Büyük dil modelleri (Large Language Model, LLM), soru cevaplama, metin özetleme ve kod yazma gibi pek çok işi doğal dilde yapabilen modellerdir [1], [2]. Bu modellere bugün en yaygın erişim yolu bulut tabanlı servislerdir. Kullanıcı sorusunu bir uygulama programlama arayüzü (API) üzerinden sağlayıcının sunucusuna gönderir, cevap da yine internet üzerinden döner. Bu yaklaşım kullanımı kolaylaştırsa da üç önemli soruna yol açar:

- **Gizlilik:** Gönderilen her metin, örneğin kişisel notlar, öğrenci belgeleri veya kurum içi yönergeler, üçüncü taraf bir sunucuya iletilir. Türkiye'de kişisel verilerin yurt dışındaki bir sunucuya aktarılması 6698 sayılı Kişisel Verilerin Korunması Kanunu'na tabidir [3]. Bu nedenle pek çok kurum, hassas belgeleri bulut servislerine gönderememektedir.
- **Maliyet:** Bulut API'leri genellikle token başına ücretlendirilir. Sürekli kullanılan bir sohbet uygulamasında kullanıcı sayısı ve konuşma uzunluğu arttıkça maliyet de doğrusal olarak artar.
- **Bağımlılık ve çevrimdışı kullanım:** İnternet bağlantısı olmadığında ya da servis erişilemez olduğunda uygulama çalışmaz. Sağlayıcının modeli değiştirmesi veya fiyatlandırma politikasını güncellemesi de uygulamanın davranışını kullanıcının kontrolü dışında etkiler.

Son yıllarda ağırlıkları açık olarak paylaşılan modellerin [4]–[7] ve bu modelleri sıkıştıran kuantizasyon yöntemlerinin [8] gelişmesi, birkaç milyar parametrelik modellerin sıradan bir dizüstü bilgisayarda çalıştırılmasını mümkün kılmıştır. Ollama [9] gibi araçlar ise bu modellerin indirilip yerel olarak çalıştırılmasını tek bir komuta indirmektedir. Yerel çalışan bir modelde veriler bilgisayardan dışarı çıkmaz, kullanım başına ücret yoktur ve uygulama internet olmadan da çalışır.

Yerel modellerin de sınırlılıkları vardır. Küçük modeller, bulut modellerine göre daha az bilgi içerir ve özellikle Türkçe gibi eğitim verisinde az temsil edilen dillerde daha zayıf kalabilir. Ayrıca bilmedikleri sorulara akıcı ama yanlış cevaplar üretebilirler; bu duruma halüsinasyon denir [10]. Model seçimi için yaptığımız ön denemede altı açık modelin hiçbiri "Türkiye'nin en uzun nehri hangisidir?" sorusunu doğru cevaplayamamış, bazı modeller var olmayan nehir adları uydurmuştur (Bölüm 2.4). Bu bulgu, modelin cevabını kullanıcının kendi belgelerine dayandıran **erişimle zenginleştirilmiş üretim** (Retrieval-Augmented Generation, RAG) [11] yaklaşımını projeye eklememizin temel gerekçesidir.

### 1.2 Amaç ve kapsam

Bu projenin amacı, açık kaynaklı bir LLM ile tamamen kullanıcının bilgisayarında çalışan, Türkçe destekli bir sohbet uygulaması geliştirmek ve farklı açık modelleri sıradan bir dizüstü bilgisayar üzerinde hız ve cevap kalitesi açısından karşılaştırmaktır. Uygulama şu özellikleri içerir:

- Çok turlu sohbet ve akışlı (streaming) cevap gösterimi,
- Ollama'da yüklü modeller arasında arayüzden geçiş ve temperature, en fazla token sayısı gibi üretim ayarları,
- Hazır sistem promptları (personalar) ve Türkçe cevap kuralları,
- Sohbet geçmişinin SQLite veritabanında kalıcı olarak saklanması ve dışa aktarılması,
- PDF ve TXT belgeleri yükleyip bu belgeler hakkında soru sorma (RAG) ve cevabın dayandığı kaynak sayfanın gösterilmesi,
- İlk token süresi, saniye başına token ve toplam süre gibi performans göstergeleri.

Proje, ders kapsamında ve kısıtlı bir sürede yapıldığı için şu konular bilinçli olarak **kapsam dışı** bırakılmıştır: bulut API'leri (OpenAI vb.), modellerin yeniden eğitilmesi veya ince ayarı (fine-tuning) ve çok kullanıcılı giriş sistemi. Hedef donanım, ayrı bir ekran kartı (GPU) olmayan, 8–16 GB belleğe sahip dizüstü bilgisayarlardır.

### 1.3 Raporun düzeni

Bölüm 2, projenin dayandığı kavramları özetler: Transformer tabanlı dil modelleri ve kullanılan açık model aileleri, modellerin kuantizasyon ve Ollama ile yerel olarak çalıştırılması, RAG yaklaşımı ve modellerin karşılaştırılarak varsayılan modelin seçilmesi. Bölüm 3 sistem mimarisini, teknoloji yığınını ve uygulamanın bileşenlerini (LLM istemcisi, arayüz, promptlar, RAG hattı, sohbet geçmişi ve testler) anlatır. Bölüm 4, modellerin hız ve cevap kalitesi karşılaştırmasını, RAG değerlendirmesini ve kullanıcı testinin sonuçlarını sunar. Bölüm 5 bu bulguları yorumlar ve çalışmanın sınırlılıklarını tartışır. Bölüm 6 ise sonuçları özetleyip gelecek çalışmalar için öneriler verir.

## 2. Arka Plan ve İlgili Çalışmalar

### 2.1 Büyük dil modelleri ve açık kaynak modeller

Günümüz dil modellerinin büyük çoğunluğu, Vaswani ve arkadaşlarının önerdiği **Transformer** mimarisine dayanır [1]. Transformer, metni token adı verilen küçük birimlere (kelime ya da kelime parçalarına) böler ve her token'ın diğer token'larla ilişkisini **öz-dikkat** (self-attention) mekanizmasıyla hesaplar. Bu yapı, uzun metinlerdeki bağlantıları yakalamayı ve eğitimi paralel olarak yapmayı mümkün kılar. Sohbet modelleri genellikle yalnızca kod çözücüden (decoder-only) oluşan bir Transformer kullanır. Bu modeller, kendisine verilen metnin devamındaki token'ı tahmin edecek şekilde eğitilir ve cevabı token token üretir. Brown ve arkadaşları, bu tür modeller yeterince büyütüldüğünde yalnızca birkaç örnekle yeni görevleri yapabildiğini göstermiştir [2]. Üretilen her token bir öncekine bağlı olduğundan cevap süresi büyük ölçüde modelin saniyede kaç token üretebildiğine bağlıdır. Projede ölçülen "token/saniye" değeri bu nedenle önemlidir.

Bir modelin cevap üretirken aynı anda dikkate alabildiği en fazla token sayısına **bağlam penceresi** (context window) denir. Sistem promptu, sohbet geçmişi, RAG ile eklenen belge parçaları ve modelin cevabı bu pencereye sığmak zorundadır. Bu projede bellek kullanımını sınırlamak için bağlam penceresi 4096 token olarak belirlenmiştir.

Meta'nın LLaMA modelleri [4], yüksek kaliteli modellerin ağırlıklarının araştırmacılarla açık olarak paylaşılabileceğini göstermiş ve açık model ekosisteminin hızla büyümesini sağlamıştır. Bu projede değerlendirilen model aileleri şunlardır:

- **Llama 3.2 (Meta):** Llama 3 ailesinin [5] cihaz üzerinde çalışmak için tasarlanmış 1B ve 3B parametrelik küçük sürümleridir. 128K token'lık bağlam penceresine sahiptir. Resmî olarak desteklenen sekiz dil arasında Türkçe yoktur [12].
- **Qwen 2.5 (Alibaba):** 0,5B ile 72B arasında değişen boyutlarda sunulan, yaklaşık 18 trilyon token ile eğitilmiş ve 29'dan fazla dili destekleyen bir model ailesidir [6]. Değerlendirilen aileler arasında en geniş çok dilli eğitime sahip olandır.
- **Gemma 2 (Google):** Google'ın Gemini çalışmalarından türetilmiş 2B, 9B ve 27B boyutlu modellerdir. Küçük modeller, daha büyük bir modelden bilgi damıtma (knowledge distillation) yöntemiyle eğitilmiştir [7].
- **Diğer adaylar:** Karşılaştırma için Mistral 7B [13] ve Microsoft'un küçük modeli Phi-3-mini (3,8B) [14] de denenmiştir. Phi-3-mini, ağırlıklı olarak İngilizce verilerle eğitilmiştir.

Bu modellerin "açık" olması, ağırlıklarının indirilip yerel olarak çalıştırılabildiği anlamına gelir. Lisansları ise birbirinden farklıdır. Örneğin Qwen 2.5'in 3B sürümü ticari kullanımı kısıtlayan bir araştırma lisansıyla dağıtılırken 7B sürümü Apache 2.0 lisanslıdır [6]. Bu fark, bir ders projesi için sorun oluşturmasa da ürünleştirme aşamasında dikkate alınmalıdır.

### 2.2 LLM'lerin yerel çalıştırılması

Bir modelin çalışması için ağırlıklarının belleğe yüklenmesi gerekir. Modeller genellikle parametre başına 16 bit (2 bayt) ile eğitilir. Bu durumda 3 milyar parametrelik bir model yaklaşık 6 GB, 7 milyar parametrelik bir model ise yaklaşık 14 GB bellek gerektirir. Bu da 8 GB belleğe sahip bir dizüstü bilgisayar için çok fazladır. **Kuantizasyon** (quantization), ağırlıkları daha az bitle (örneğin 4 bit) temsil ederek modelin boyutunu küçültür. Frantar ve arkadaşlarının GPTQ çalışması, büyük modellerin yeniden eğitilmeden 3–4 bite indirilebildiğini ve bu sırada doğrulukta yalnızca küçük bir kayıp oluştuğunu göstermiştir [8].

Yerel çalıştırmada en yaygın kullanılan araçlardan biri, modelleri sıradan işlemciler ve Apple Silicon gibi tümleşik GPU'lar üzerinde verimli çalıştıran açık kaynaklı **llama.cpp** projesidir [15]. llama.cpp, kuantize edilmiş modelleri tek dosyalık **GGUF** biçiminde saklar. Q4_0 ve Q4_K_M gibi 4 bitlik biçimlerde ağırlık başına ortalama 4,5–5 bit kullanılır. Bu sayede 3B parametrelik bir model yaklaşık 2 GB'a, 7B parametrelik bir model ise yaklaşık 4,5 GB'a iner (bkz. Tablo 1).

**Ollama** [9], llama.cpp üzerine kurulu, modellerin indirilmesini, saklanmasını ve çalıştırılmasını kolaylaştıran açık kaynaklı bir araçtır. `ollama pull qwen2.5:3b` gibi tek bir komutla hazır kuantize edilmiş bir model indirilir. Ollama, yerel bilgisayarda (varsayılan olarak `localhost:11434` adresinde) bir REST API sunar. Uygulamamız modelle bu API üzerinden konuşur. Böylece modeli değiştirmek için uygulama kodunu değiştirmek gerekmez.

Donanım açısından belirleyici olan, modelin ve bağlam için ayrılan önbelleğin (KV önbelleği) belleğe tamamen sığıp sığmadığıdır. Apple Silicon işlemcilerde işlemci ile GPU aynı belleği paylaşır. Model bu belleğe sığdığında tüm hesaplama GPU'da yapılır. Sığmadığında ise katmanların bir bölümü işlemciye kayar ve hız belirgin biçimde düşer. Bölüm 2.4'te bu etki ölçülmüştür.

### 2.3 Erişimle zenginleştirilmiş üretim (RAG)

Dil modelleri yalnızca eğitim verilerinde gördükleri bilgileri bilir. Kullanıcının kendi belgelerinden (örneğin bir kurum yönergesinden) haberleri yoktur ve bilgileri eğitim tarihinde kalır. Bu bilgileri modele yeniden eğitimle eklemek pahalıdır. Lewis ve arkadaşlarının önerdiği **RAG** yaklaşımı [11] bunun yerine, soruyla ilgili belge parçalarını bir arama adımıyla bulur ve modele bağlam olarak verir. Böylece model cevabını parametrelerinde sakladığı bilgiye değil, verilen metne dayandırır. Gao ve arkadaşlarının derlemesi [16], bugün yaygın olarak kullanılan RAG hattını şu adımlarla özetler:

1. **Parçalama (chunking):** Belgeler, modelin bağlam penceresine birkaç tanesi birlikte sığacak boyutta, birbiriyle kısmen örtüşen parçalara bölünür.
2. **Gömme (embedding):** Her parça, bir gömme modeliyle anlamını temsil eden sabit uzunlukta bir sayı vektörüne dönüştürülür. Benzer anlamlı metinlerin vektörleri birbirine yakın olur.
3. **Vektör veritabanı:** Vektörler, hızlı benzerlik araması yapabilen bir veritabanında saklanır.
4. **Benzerlik araması:** Kullanıcının sorusu aynı gömme modeliyle vektöre çevrilir ve soruya en yakın *k* parça (genellikle kosinüs benzerliği ile) bulunur.
5. **Prompt'a bağlam ekleme:** Bulunan parçalar, kaynak bilgileriyle birlikte prompt'a eklenir. Modelden yalnızca bu bağlama dayanarak cevap vermesi, bağlamda cevap yoksa bunu açıkça söylemesi istenir.

Projemizde gömme modeli olarak yine yerelde Ollama ile çalışan **nomic-embed-text** [17], vektör veritabanı olarak da açık kaynaklı ve diske kalıcı kayıt yapabilen **ChromaDB** [18] kullanılmıştır. Böylece belgeler de bilgisayardan dışarı çıkmaz. RAG, Bölüm 1.1'de değinilen halüsinasyon sorununu tamamen ortadan kaldırmaz. Ancak cevabı doğrulanabilir hâle getirir, çünkü kullanıcıya cevabın dayandığı belge ve sayfa da gösterilir. RAG hattının uygulamadaki ayrıntıları Bölüm 3.6'da, değerlendirmesi ise Bölüm 4.4'te verilmiştir.

### 2.4 Model seçimi

Varsayılan modeli seçmek için ekipteki 8 GB'lık bir dizüstü bilgisayarda (Apple M3, 8 GB birleşik bellek, Ollama 0.40.21) altı açık model denenmiştir. Bütün modeller Ollama'nın hazır 4 bitlik sürümleriyle ve aynı koşullarda çalıştırılmıştır: bağlam penceresi 4096 token, `temperature=0` ve cevap başına en fazla 400 token. Her model, ısınma isteğiyle yüklendikten sonra akışlı olarak üç Türkçe soruyla denenmiştir: bir bilgi sorusu, bir yüzde hesabı ve kısa bir yazma görevi. Sonuçlar Tablo 1'de özetlenmiştir. Ayrıntılı ölçümler ve modellerin ham cevapları proje deposundaki `docs/model-secimi.md` dosyasındadır.

**Tablo 1:** Aday modellerin özellikleri ve 8 GB'lık dizüstü bilgisayarda ölçülen hızları

| Model | Parametre | Dosya boyutu (4 bit) | Bağlam | Bellek / çalıştığı yer | Token/sn | İlk token | Türkçe ön deneme |
|---|---|---|---|---|---|---|---|
| gemma2:2b | 2,6B | 1,6 GB | 8K | 1,9 GB · %100 GPU | 47,3 | 0,14 sn | İyi |
| qwen2.5:3b | 3,1B | 1,9 GB | 32K | 2,2 GB · %100 GPU | 40,7 | 0,16 sn | İyi |
| llama3.2:3b | 3,2B | 2,0 GB | 128K | 2,6 GB · %100 GPU | 35,7 | 0,18 sn | Zayıf |
| phi3:3.8b | 3,8B | 2,2 GB | 4K | 3,9 GB · %100 GPU | 33,2 | 0,43 sn | Kullanılamaz |
| qwen2.5:7b | 7,6B | 4,7 GB | 32K | 5,2 GB · %88 GPU | 7,9 | 1,32 sn | En iyi |
| mistral:7b | 7,3B | 4,4 GB | 32K | 5,2 GB · %90 GPU | 7,8 | 1,16 sn | Orta |

*Token/sn: üç cevabın medyanı. Tek çalıştırma ve üç soruyla elde edilmiş ilk izlenim ölçümleridir. Tekrarlı ve kör puanlamalı karşılaştırma Bölüm 4'te verilmiştir.*

Ön denemeden dört bulgu çıkmıştır:

- **Boyut ve hız:** 3B ve daha küçük modeller belleğe tamamen sığmış ve saniyede yaklaşık 36–47 token üretmiştir. Bu hız, insanların okuma hızının çok üzerindedir. 7B modellerde ise katmanların %10–12'si işlemciye kaymış ve hız yaklaşık beş kat düşerek saniyede 8 token civarına inmiştir. 7B modellerin ilk yüklenmesi de 16–40 saniye sürmüştür.
- **Türkçe:** Türkçesi en akıcı model qwen2.5:7b olmuştur. 3B ve daha küçük modeller arasında qwen2.5:3b ve gemma2:2b öne çıkmıştır. llama3.2:3b'nin cevaplarında anlamsız ifadeler ve İngilizce kelimeler görülmüştür. Phi-3-mini ise üç soruda da aynı ifadeyi tekrarlayan anlamsız bir döngüye girmiştir. Bu sıralama, model kartlarında belirtilen dil desteğiyle uyumludur [6], [12], [14].
- **Akıl yürütme:** Basit yüzde hesabını Phi-3-mini dışındaki bütün modeller doğru yapmıştır.
- **Bilgi:** "Türkiye'nin en uzun nehri" sorusunu hiçbir model doğru cevaplayamamıştır. Yalnızca gemma2:2b nehrin adını (Kızılırmak) doğru vermiş, ancak nehrin doğduğu ve döküldüğü yerleri yanlış söylemiştir. qwen2.5:3b ve llama3.2:3b var olmayan nehir adları uydurmuş; qwen2.5:7b ve mistral:7b ise "Fırat" demiş, ancak nehrin doğduğu ve döküldüğü yerleri yanlış vermiştir. Phi-3-mini ise anlamlı bir cevap üretememiş, aynı ifadeyi tekrarlayan bir döngüye girmiştir. Bu sonuç, küçük modellerde bilgi sorularına güvenilemeyeceğini göstermektedir. Belgeye dayalı cevap verilmesi gereken durumlar için RAG kullanılmasının gerekçesi de budur (Bölüm 2.3).

Bu sonuçlara göre **qwen2.5:3b varsayılan model** olarak seçilmiştir. Ön denemede bu modelin Türkçesi gemma2:2b ile benzer düzeydedir. Seçimde belirleyici olan üç özelliği vardır: 8 GB bellekte tamamen GPU'da çalışması, 32K'lık bağlam penceresiyle (gemma2:2b'de 8K) RAG için yeterli alan sağlaması ve değerlendirilen aileler arasında en geniş çok dilli eğitime sahip olması [6]. Daha hafif ve daha hızlı bir seçenek olarak gemma2:2b, karşılaştırma modeli olarak da llama3.2:3b arayüzde seçilebilir. Phi-3-mini Türkçede kullanılamadığı için, Mistral 7B ise qwen2.5:7b ile aynı hızda çalışmasına rağmen Türkçesi daha zayıf olduğu için elenmiştir. qwen2.5:7b, 16 GB veya daha fazla belleğe sahip makinelerde "kalite modu" olarak kullanılabilir.

Bölüm 4'teki tekrarlı ve kör puanlamalı karşılaştırma bu seçimi açık bir şekilde ne doğrulamış ne de çürütmüştür. gemma2:2b ortalama kalite puanında (1–5 ölçeğinde 3,60'a karşı 3,28) özellikle mantık ve genel bilgi sorularıyla öne geçmiştir; bu karşılaştırma tek puanlayıcıya dayanmaktadır. qwen2.5:3b ise Türkçe dil ve kod sorularında, ayrıca iki puanlayıcının değerlendirdiği belgeye dayalı sorularda (doğru cevap oranı %89'a karşı %78) daha iyi sonuç vermiştir. Modellerin hızları birbirine yakındır. Uygulamanın temel işlevleri Türkçe sohbet ve belgeye dayalı cevap verme olduğundan qwen2.5:3b varsayılan model olarak korunmuştur. gemma2:2b, genel bilgi ve mantık sorularında daha iyi sonuç veren daha hafif bir seçenektir.

## Kaynakça (Bölüm 1–2)

[1] A. Vaswani, N. Shazeer, N. Parmar, J. Uszkoreit, L. Jones, A. N. Gomez, Ł. Kaiser ve I. Polosukhin, "Attention is all you need," *Advances in Neural Information Processing Systems* içinde, c. 30, 2017, ss. 5998–6008.

[2] T. Brown vd., "Language models are few-shot learners," *Advances in Neural Information Processing Systems* içinde, c. 33, 2020, ss. 1877–1901.

[3] "Kişisel Verilerin Korunması Kanunu," Kanun No. 6698, *T.C. Resmî Gazete*, sy. 29677, 7 Nis. 2016.

[4] H. Touvron vd., "LLaMA: Open and efficient foundation language models," arXiv:2302.13971, 2023.

[5] A. Grattafiori vd., "The Llama 3 herd of models," arXiv:2407.21783, 2024.

[6] Qwen Team, "Qwen2.5 technical report," arXiv:2412.15115, 2024.

[7] Gemma Team, "Gemma 2: Improving open language models at a practical size," arXiv:2408.00118, 2024.

[8] E. Frantar, S. Ashkboos, T. Hoefler ve D. Alistarh, "GPTQ: Accurate post-training quantization for generative pre-trained transformers," *International Conference on Learning Representations (ICLR)* içinde, 2023.

[9] Ollama, "Ollama," 2026. [Çevrimiçi]. Erişim: https://ollama.com [Erişim tarihi: 6 Ara 2026].

[10] Z. Ji vd., "Survey of hallucination in natural language generation," *ACM Computing Surveys*, c. 55, sy. 12, ss. 1–38, 2023.

[11] P. Lewis vd., "Retrieval-augmented generation for knowledge-intensive NLP tasks," *Advances in Neural Information Processing Systems* içinde, c. 33, 2020, ss. 9459–9474.

[12] Meta, "Llama 3.2 3B Instruct – Model card," Hugging Face, 2024. [Çevrimiçi]. Erişim: https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct [Erişim tarihi: 6 Ara 2026].

[13] A. Q. Jiang vd., "Mistral 7B," arXiv:2310.06825, 2023.

[14] M. Abdin vd., "Phi-3 technical report: A highly capable language model locally on your phone," arXiv:2404.14219, 2024.

[15] G. Gerganov vd., "llama.cpp: LLM inference in C/C++," GitHub, 2026. [Çevrimiçi]. Erişim: https://github.com/ggml-org/llama.cpp [Erişim tarihi: 6 Ara 2026].

[16] Y. Gao vd., "Retrieval-augmented generation for large language models: A survey," arXiv:2312.10997, 2023.

[17] Z. Nussbaum, J. X. Morris, B. Duderstadt ve A. Mulyar, "Nomic Embed: Training a reproducible long context text embedder," arXiv:2402.01613, 2024.

[18] Chroma, "Chroma: the open-source AI-native database," 2026. [Çevrimiçi]. Erişim: https://docs.trychroma.com [Erişim tarihi: 6 Ara 2026].
