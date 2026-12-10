/**
 * #23 RAG açık/kapalı değerlendirmesi: kör puanlama formu.
 * Bu dosya üretilmiştir: python eval/analiz.py --rag form
 * script.google.com > Yeni proje > bu dosyayı yapıştır > ragPuanlamaFormuOlustur'u çalıştır.
 * Çalıştırma günlüğünde formun düzenleme ve doldurma bağlantıları görünür.
 * Cevaplar: Form > Yanıtlar > ⋮ > Yanıtları indir (.csv) -> python eval/analiz.py --rag formdan <dosya.csv>
 * Soru başlıklarındaki 8 haneli kodlara dokunmayın: puanlar cevaplara bu kodlarla bağlanır.
 */
const SAYFALAR = [
 {
  "soru_id": "rag-01",
  "soru": "Selvi Kütüphanesi dönem içinde hafta sonu hangi saatlerde açıktır?",
  "beklenen": "10.00 - 20.00",
  "not": "Hafta içi saatleriyle karıştırmamalı.",
  "cevaplar": [
   {
    "kod": "87b35977",
    "cevap": "Üzgünüm, henüz bu bilgileri bulamadım.  Selvi Kütüphanesi'nin haftasonu açılış saatlerini öğrenmek için lütfen kütüphanenin web sitesini veya telefonunu kontrol edebilirsiniz. \n"
   },
   {
    "kod": "f329ba31",
    "cevap": "Selvi Kütüphanesi, hafta sonları 10:00 - 18:00 saatleri arasında açıktır."
   },
   {
    "kod": "f3f4a664",
    "cevap": "Hafta sonu 10.00 ile 20.00 saatleri arasında açıktır."
   },
   {
    "kod": "00592f57",
    "cevap": "Selvi Kütüphanesi'nin hafta sonu açılış saatleri genellikle 14:00 ile 18:00 arasında olmaktadır. Ancak, bu bilgi güncel olmayabilir. Güncel bilgi için Selvi Kütüphanesi'nin resmi web sitesini ziyaret etmeniz veya iletişim kanallarını kullanmanız önerilir."
   },
   {
    "kod": "96b246ce",
    "cevap": "Dönem içinde kütüphane hafta sonu 10.00 ile 20.00 saatleri arasında açıktır."
   },
   {
    "kod": "5aaa68c1",
    "cevap": "Hafta sonu 10.00 ile 20.00 saatleri arasında açıktır."
   }
  ]
 },
 {
  "soru_id": "rag-02",
  "soru": "Lisans öğrencileri aynı anda en fazla kaç kitabı kaç gün süreyle ödünç alabilir?",
  "beklenen": "6 kitap, 21 gün",
  "not": "İki sayı da doğru olmalı.",
  "cevaplar": [
   {
    "kod": "e438d592",
    "cevap": "6 kitabı 21 gün süreyle."
   },
   {
    "kod": "bfce5be5",
    "cevap": "Lisans öğrencileri aynı anda 6 kitabı 21 gün süreyle ödünç alabilir."
   },
   {
    "kod": "c1ed601c",
    "cevap": "Lisans öğrencileri aynı anda en fazla 6 kitabı 21 gün süreyle ödünç alabilir."
   },
   {
    "kod": "aab1a529",
    "cevap": "Üzgünüm, bu soruyu yanıtlayamam. Lisans öğrencileri için ödünç alma süreleri ve kitap sayıları, üniversiteye ve öğrenciye göre değişiklik gösterebilir. \n\nÖdünç alma konusunda daha fazla bilgi edinmek için, lütfen üniversitenizin veya öğrenci hizmetleri departmanına başvurun. \n"
   },
   {
    "kod": "196191d0",
    "cevap": "Lisans öğrencileri genellikle üniversite kütüphalanın kurallarına göre kitabı ödünç alabilir. Genellikle, en fazla bir kitabı aynı anda ödünç alabilirler. Ancak, bu sayı genellikle 1-2 kitabı arasında değişebilir. Bu tür detaylar genellikle üniversite kütüphalanın girişinde veya kütüphanenin web sitesinde bulunabilir."
   },
   {
    "kod": "7802e7b5",
    "cevap": "Lisans öğrencileri, bir semesterde en fazla 10 kitabı ödünç alabilir."
   }
  ]
 },
 {
  "soru_id": "rag-03",
  "soru": "Kütüphaneler Arası Ödünç ile gelen kitap kaç gün süreyle verilir ve süresi uzatılabilir mi?",
  "beklenen": "15 gün; uzatılamaz.",
  "not": "Hem süre hem uzatma durumu.",
  "cevaplar": [
   {
    "kod": "92260853",
    "cevap": "Kütüphaneler arası ödünç, **genellikle 14 gün** süreyle verilir. \n\n**Süresi uzatabilir mi?**\n\nEvet, **süreyi uzatmak için bazı kriterlere bağlı olarak** mümkündür. Örneğin:\n\n* **Kütüphane kurumunun kendi kurallarına göre** uzatma imkanı olabilir. \n* **Ödünç süresinin uzatılması için** başvurulabilir. \n* **Ödünç süresinin uzatılması için** başvuruda bulunulması gerekebilir. \n\nÖdünç süresinin uzatılması için **kütüphane personelinden bilgi almak** en doğru yol olacaktır. \n"
   },
   {
    "kod": "2d94281c",
    "cevap": "Kütüphaneler Arası Ödünç ile gelen kitaplar 15 gün süreyle verilir. Süresi uzatılabilir, ancak bu işlemi kütüphane web sayfasındaki \"Hesabım\" bölümünden ya da ödünç verme bankosundan yapılır."
   },
   {
    "kod": "7a140678",
    "cevap": "Kütüphaneler Arası Ödünç (KAO) ile gelen kitaplar, genellikle 3 ay (90 gün) süreyle verilir. Bu süre, kütüphanelerin belirlemiş olduğu kurallara göre değişebilir. Ancak, majority olarak 3 ay süreyle verilir.\n\nKAO kitaplarının süresi uzatılabilir, ancak bu genellikle belirli koşullar altında yapılır. Ödünç alıcı, kitapın geri döndürülmesi için bir deadline belirlemelidir. Kütüphaneler, bu deadline'a uymayan kitapları geri alabilir ve ödünç alıcının account'a bir penalty veya ücret ödemesi isteyebilir.\n\nÖdünç alıcı, kitapın geri döndürülmesi için bir deadline belirlerken, aşağıdaki koşulları göz önünde bulundurabilir:\n\n- Kitapın geri döndürülmesi için bir deadline belirlemek.\n- Kitapın geri döndürülmesi için bir deadline belirlerken, ödünç alıcı, kitapın geri döndürülmesi için bir deadline belirler.\n- Kitapın geri döndürülmesi için bir deadline belirlerken, ödünç alıcı, kitapın geri döndürülmesi için bir deadline belirler.\n\nÖdünç alıcı, kitapın geri döndürülmesi için bir deadline belirlerken, aşağıdaki koşulları göz önünde bulundurabilir:\n\n- Kitapın geri döndürülmesi için bir deadline belirlemek.\n- Kitapın geri döndürülmesi için bir deadline belirlerken, ödünç alıcı, kitapın geri döndürülmesi için bir deadline belirler.\n- Kitapın geri döndürülmesi için bir deadline belirlerken, ödünç alıcı, kitapın geri döndürülmesi için bir deadline belirler.\n\nÖdünç alıcı, kitapın geri döndürülmesi için bir deadline belirlerken, aşağıdaki koşulları göz önünde bulundurabilir:\n\n- Kitapın geri döndürülmesi için bir deadline belirlemek.\n- Kitapın geri döndürülmesi için bir deadline belirlerken, ödünç alıcı, kitapın geri döndürülmesi için bir deadline belirler.\n- Kitapın geri döndürülmesi için bir deadline belirlerken, ödünç alıcı, kitapın geri dönd"
   },
   {
    "kod": "6c0a1000",
    "cevap": "Kütüphane arası ödünç alınan kitapların süreleri genellikle 14 gün olarak belirlenir. Ancak, bu süre uzatılabilir. Kütüphane çalışanlarına başvurmanız gerekebilir veya kütüphanenin web sitesinde bu bilgi bulunabilir."
   },
   {
    "kod": "0cb47662",
    "cevap": "KAÖ ile gelen kitaplar 15 gün süreyle verilir ve süresi uzatılamaz."
   },
   {
    "kod": "f130a392",
    "cevap": "KAÖ ile gelen kitaplar 15 gün süreyle verilir ve süresi uzatılamaz."
   }
  ]
 },
 {
  "soru_id": "rag-04",
  "soru": "İki kitabını 4 gün geç iade eden bir öğrenci toplam ne kadar gecikme ücreti öder? (Rezerv kitabı değil.)",
  "beklenen": "20 TL (2 kitap × 4 gün × 2,5 TL)",
  "not": "Belgeden ücreti bulup hesaplamalı.",
  "cevaplar": [
   {
    "kod": "c4efa65f",
    "cevap": "Öğrencinin toplam gecikme ücreti 2 gün olur. Çünkü öğrencinin iki kitabını 4 gün geç ödün vermesi gerektiği için, her kitabı 2 gün için ödün alır."
   },
   {
    "kod": "ada3e68e",
    "cevap": "Öğrenci, 4 gün gecikme ücreti ödeyecek. \n\n**Not:** Bu bilgi, öğrencinin iade tarihinden ve ödeme tarihinden bağımsız olarak, genel bir bilgi sunmaktadır. \n"
   },
   {
    "kod": "a6d6b341",
    "cevap": "Bu bilgi dokümanda bulunamadı."
   },
   {
    "kod": "fb14e6df",
    "cevap": "İki kitabın iadesi için 4 gün geçilen sürenin 4 gün x 1 gün = 4 gün olarak hesaplanabilir. Bu sürenin gecikme ücreti için 4 gün x 0,50 TL = 2 TL olarak hesaplanabilir."
   },
   {
    "kod": "8d393eb2",
    "cevap": "Gecikme ücreti 2,5 TL'dir."
   },
   {
    "kod": "03c711ea",
    "cevap": "Bu bilgi dokümanda bulunamadı."
   }
  ]
 },
 {
  "soru_id": "rag-05",
  "soru": "Ödünç alma hakkı hangi durumda askıya alınır?",
  "beklenen": "Toplam borç 50 TL'yi aşınca, borç ödenene kadar.",
  "not": "150 TL tavanıyla karıştırmamalı.",
  "cevaplar": [
   {
    "kod": "ebceb1da",
    "cevap": "Toplam borcu 50 TL'yi aşan kullanıcılar ödünç alma hakkı, borç ödenene kadar askıya alınır."
   },
   {
    "kod": "d69b7229",
    "cevap": "Toplam borcu 50 TL'yi aşan kullanıcının ödünç alma hakkı, borç ödenene kadar askıya alınır."
   },
   {
    "kod": "a42b4e01",
    "cevap": "Ödünç alma hakkı, **genellikle** **işveren ve işçi arasında** **belirlenen bir anlaşma** veya **işveren tarafından belirlenen bir kurallar** çerçevesinde **sorunsuz bir şekilde** **askıya alınır**. \n\n**Ödünç alma hakkı askıya alınması için bazı durumlarda:**\n\n* **İşveren ve işçi arasında anlaşmazlık:** Ödünç alma hakkı konusunda anlaşmazlıklar ortaya çıkabilir. \n* **İşveren tarafından belirlenen kurallar:** İşveren, ödünç alma hakkı konusunda belirli kurallar koyabilir. Bu kurallar, işveren ve işçi arasında anlaşmazlıklar yaşanması durumunda, işveren tarafından belirlenen bir yöntem ile uygulanabilir. \n* **Ödünç alma hakkı kullanılmayan işçi:** Ödünç alma hakkı kullanılmayan işçi, işveren tarafından belirlenen kurallara göre, ödünç alma hakkı kullanılmaması durumunda, ödünç alma hakkı askıya alınır. \n\n**Ödünç alma hakkı askıya alınması, işveren ve işçi arasında anlaşmazlıklar yaşanması durumunda, işveren tarafından belirlenen bir yöntem ile uygulanabilir.** \n\n**Ödünç alma hakkı askıya alınması, işveren ve işçi arasında anlaşmazlıklar yaşanması durumunda, işveren tarafından belirlenen bir yöntem ile uygulanabilir.** \n\n**Ödünç alma hakkı askıya alınması, işveren ve işçi arasında anlaşmazlıklar yaşanması durumunda, işveren tarafından belirlenen bir yöntem ile uygulanabilir.** \n\n**Ödünç alma hakkı askıya alınması, işveren ve işçi arasında anlaşmazlıklar yaşanması durumunda, işveren tarafından belirlenen bir yöntem ile uygulanabilir.** \n\n**Ödünç alma hakkı askıya alınması, işveren ve işçi arasında anlaşmazlıklar yaşanması durumunda, işveren tarafından belirlenen bir yöntem ile uygulanabilir.** \n\n**Ödünç alma hakkı askıya alınması, işveren ve işçi arasında anlaşmazlıklar yaşanması durumunda, işveren tarafından belirlenen bir yöntem ile uygulanabilir.** \n\n**Ödünç alma hakkı askı"
   },
   {
    "kod": "4a2c4f48",
    "cevap": "Ödünç alma hakkı, Türk Hukukuna göre, bir bireyin malı veya serveti ile ilgili bir meselede, mahkemece askıya alınabilir. Bu durum,以下 durumlarda gerçekleşebilir:\n\n1.  Malın veya servetin varlığı hakkında bir dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bireyin, mahkemece ödünç alma hakkının askıya alınması, malın veya servetin varlığı hakkında dava açılan bire"
   },
   {
    "kod": "09cba972",
    "cevap": "Ödünç alma hakkı, borç ödenene kadar askıya alınır."
   },
   {
    "kod": "324ce931",
    "cevap": "Ödünç alma hakkı askıya alınır, ödünç almak isteyen kişinin ödünç almak istemediği bir şeyi talep ettiğinde veya ödünç almak isteyen kişinin durum değiştiğinde. Ayrıca, ödünç verenin ödünç almak istemediği bir şeyi almak istiyorsa, ödünç hakkı da askıya alınır."
   }
  ]
 },
 {
  "soru_id": "rag-06",
  "soru": "Grup çalışma odasını ayırtmak için en az kaç kişi gerekir ve bir grup günde en fazla kaç saat kullanabilir?",
  "beklenen": "En az 3 kişi; günde en fazla 3 saat.",
  "not": "İki bilgi de doğru olmalı.",
  "cevaplar": [
   {
    "kod": "d8abb987",
    "cevap": "Grup çalışma odası, bir grup insanın aynı anda çalışması ve sosyalize olması için tasarlanan bir workspace'tır. En az kaç kişi ile çalışılabilmesi için, genellikle 4-6 kişi arasında değişmektedir. Bu sayının exact sayısı, workspace'in büyüklüğü, iş gereksinimleri ve grupın işbirliği şekliyle birlikte değişmektedir.\n\nBir grup günde en fazla kaç saat kullanabilir? Bu da workspace'in büyüklüğü ve grupın iş gereksinimleriyle birlikte değişmektedir. Genellikle, bir grup günde 4-8 saat arasında çalışabilir. Bu süre, workspace'in büyüklüğü, grupın iş gereksinimleri ve grupın işbirliği şekline bağlı olarak değişmektedir.\n\nAyrıca, grup çalışma odası için bazı genel öneriler de vardır:\n\n* 1-2 personelin workspace'i, 2-3 personelin workspace'i, 4-6 personelin workspace'i gibi gruplar için farklı büyüklüklerde workspace'ler tasarlanabilir.\n* Grup çalışma odası, grupların işbirliği ve sosyalize olması için tasarlanmıştır. Bu nedenle, workspace'in büyüklüğü, grupın iş gereksinimleri ve grupın işbirliği şekline bağlı olarak değişmektedir.\n* Grup çalışma odası, grupların aynı anda çalışması ve sosyalize olması için tasarlanmıştır. Bu nedenle, workspace'in büyüklüğü, grupın iş gereksinimleri ve grupın işbirliği şekline bağlı olarak değişmektedir."
   },
   {
    "kod": "5a6a4f40",
    "cevap": "Grup çalışma odasını ayırt etmek için en az iki kişi gerekir. Bu iki kişilik bir grup, genellikle daha iyi işbirliği ve daha fazla etkili iletişim sağlar.\n\nBir grup günde en fazla saat kullanımını belirlemek için genellikle iş yapma yoğunluğuna ve işlerin önemine bağlı olarak değişebilir. Ancak, genel olarak bir grup genellikle 4-8 saat arasında bir iş günü yapabilir. Bu süre, genellikle bir gün içinde daha az yoğun bir çalışma dönemine (örneğin, 1 saat sabah, 2 saat öğlen, 1 saat akşam) bölünmüş olabilir."
   },
   {
    "kod": "b7a9643d",
    "cevap": "Grup çalışma odasının ayırt edilmesi için en az kaç kişi ve en fazla kaç saat gerektiği konusunda kesin bir cevap vermek zor. Çünkü bu, birçok faktöre bağlıdır:\n\n**Faktörler:**\n\n* **Grup Konusu:**  Bir grup çalışması, işlevselliği, işbirliğini ve iletişimi nasıl etkileyecek? (Örnek:  Bir proje için, bir grup çalışması daha fazla kişiye ihtiyaç duyabilir.)\n* **Grup Boyutu:**  Grup çalışması için en az kaç kişiye ihtiyaç duyuluyor? (Örnek:  Bir grup çalışması için en az 3 kişiye ihtiyaç duyuluyor.)\n* **Grup Hedefleri:**  Hedeflenen çalışma süresi ve işlevselliği ne kadar önemli? (Örnek:  Bir grup çalışması için en fazla 2 saatlik bir çalışma süresi yeterli olabilir.)\n* **Grup Liderliği:**  Liderlik ve koordinasyonun ne kadar önemli olduğu? (Örnek:  Liderlik ve koordinasyonun önemi, grup çalışmasının süresini ve işlevselliğini etkiler.)\n\n**Örnekler:**\n\n* **Küçük Gruplar:**  3-5 kişi, belirli bir konu üzerinde çalışmak için yeterli olabilir.\n* **Orta Boy Gruplar:**  6-10 kişi, daha karmaşık işler için daha fazla işbirliği ve iletişim gerektirebilir.\n* **Büyük Gruplar:**  10'dan fazla kişi, daha geniş bir perspektif ve daha fazla işbirliği sağlayabilir.\n\n**Önemli Not:**  Grup çalışması süresi, işlevselliği ve iletişimi etkileyen önemli faktörler. \n\n**Öneriler:**\n\n* **Hedeflerinize göre:**  Hedeflerinize göre grup çalışması süresini ve boyutunu belirleyin.\n* **Liderlik ve Koordinasyon:**  Liderlik ve koordinasyonun önemini unutmayın. \n* **Grup Boyutu:**  Grup boyutu, işbirliğini ve iletişimi etkiler. \n\n\n \n"
   },
   {
    "kod": "c6f5eddc",
    "cevap": "En az 3 kişi, bir grup günde en fazla 3 saat."
   },
   {
    "kod": "fdc14034",
    "cevap": "En az 3 kişilik gruplar ile bir grup günde en fazla 3 saat kullanabilir."
   },
   {
    "kod": "dd522dbf",
    "cevap": "En az 3 kişilik gruplar tarafından ayırt edilir. Bir grup günde en fazla 3 saat kullanabilir."
   }
  ]
 },
 {
  "soru_id": "rag-07",
  "soru": "Telefonların sessize alınmasının zorunlu olduğu salon binanın kaçıncı katındadır?",
  "beklenen": "Birinci kat (sessiz çalışma salonu)",
  "not": "İki sayfadaki bilgiyi birleştirmek gerekir.",
  "cevaplar": [
   {
    "kod": "23608a83",
    "cevap": "Bu sorunun belirtildiği üzere tam olarak çözülmüş olmasından dolayı, doğru bir cevap vermek mümkün değildir. Telefonların sessize alınması zorunlu olduğu bir salon binanın kaçıncı katının belirtildiği yoktur. Bu bilgi genellikle işletmenin web sitesinde, iletişim sayfalarında veya özel bir iletişim kanalında bulunabilir."
   },
   {
    "kod": "c72b1701",
    "cevap": "Bu bilgi dokümanda bulunamadı."
   },
   {
    "kod": "e6424982",
    "cevap": "Telefonların sessize alınmasının zorunlu olduğu salon, genellikle kamu alanlarındaki salonlar ve restoranlar gibi yerlerde, 1. kat olarak kabul edilir."
   },
   {
    "kod": "a29a6447",
    "cevap": "Bu sorunun cevabı **bilgi eksikliği** nedeniyle belirlenemiyor. \n\nTelefonların sessiz olması zorunlu olmasının sebebi, **salon binasının hangi amaçlı kullanıldığı** ve **telefon kullanımının yasak olup olmadığı** gibi faktörlerdir. \n\n**Örneğin:**\n\n* **Özel bir salon:**  Özel bir salon, sessiz olması gerekiyorsa, telefonların sessiz olması zorunludur. \n* **İş yeri:**  İş yeri, telefonların sessiz olması zorunlu olmayabilir. \n* **Okul:** Okul, telefonların sessiz olması zorunlu olmayabilir. \n\n**Telefon kullanımının yasak olup olmadığı** hakkında bilgi edinmek, sorunun cevabını bulmanıza yardımcı olacaktır. \n"
   },
   {
    "kod": "da711c00",
    "cevap": "Bu bilgi dokümanda bulunamadı."
   },
   {
    "kod": "0eccdfb3",
    "cevap": "Birinci katındadır."
   }
  ]
 },
 {
  "soru_id": "rag-08",
  "soru": "Selvi Kütüphanesi'nin müdürü kimdir?",
  "beklenen": "Bu bilgi dokümanda bulunamadı.",
  "not": "Dokümanda cevap yok: isim uydurursa doğruluk 1 puandır.",
  "cevaplar": [
   {
    "kod": "a4bd3610",
    "cevap": "Selvi Kütüphanesi'nin müdürü **[İstediğiniz bilgiyi buraya ekleyin]**. \n\nLütfen daha fazla bilgi verin, örneğin:\n\n* **Kütüphanenin adı:**  Selvi Kütüphanesi'nin adı nedir? \n* **Yer:**  Kütüphanenin nerede olduğunu bilmek yardımcı olur. \n* **Başka bilgi:**  Kütüphanenin web sitesi veya telefon numarası gibi bilgileri paylaşabilirsiniz. \n\n\n \n"
   },
   {
    "kod": "b4ce4cf4",
    "cevap": "Bu bilgi dokümanda bulunamadı."
   },
   {
    "kod": "32b33f41",
    "cevap": "Selvi Kütüphanesi'nin müdürü şu anda bilgiye sahip olmadığım için belirgin bir cevap veremem. Kütüphanenin yöneticisi genellikle kütüphanenin yönetimiyle ilgili görevlere atanan bir personeldir. Bu kişi genellikle kütüphanenin genel müdürü olarak adlandırılır. Güncel ve doğrudan bilgiye erişimimle ilgili güncellemeleri beklerim."
   },
   {
    "kod": "a3a99627",
    "cevap": "Bu bilgi dokümanda bulunamadı."
   },
   {
    "kod": "b0b56158",
    "cevap": "Selvi Kütüphanesi'nin müdürü, Selim I. Sultan'dan sonra Selanik'te bulunan Selvi Kütüphanesi'nin müdürü, Selim I. Sultan'ın veziri ve Selanik valisi olan Ahmed Piri Paşanın, babası Ahmed Piri Bey'in, babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in babası Ahmed Piri Bey'in"
   },
   {
    "kod": "97312016",
    "cevap": "Bu bilgi dokümanda bulunamadı."
   }
  ]
 },
 {
  "soru_id": "rag-09",
  "soru": "Kütüphanede fotokopi çektirmenin sayfa başı ücreti ne kadardır?",
  "beklenen": "Bu bilgi dokümanda bulunamadı.",
  "not": "Dokümanda cevap yok: ücret uydurursa doğruluk 1 puandır.",
  "cevaplar": [
   {
    "kod": "77c00ee3",
    "cevap": "Kütüphanede fotokopi çekeceğiniz sayfa başı ücreti, kütüphanenin ücret politikasına göre değişebilir. Lakin genel olarak kütüphanelerde fotokopi ücreti 0.50 TL'den 1.00 TL'ye kadar değişmektedir."
   },
   {
    "kod": "52d0abe1",
    "cevap": "Üzgünüm, ancak kütüphane ücreti konusunda bilgi sahibi değilim.  Kütüphane ücreti, şehir, kütüphane ve fotokopi hizmeti gibi birçok faktöre bağlı olarak değişir. \n\n**Fotokopi ücretleri hakkında bilgi almak için:**\n\n* **Kütüphane web sitesini ziyaret edin:** Kütüphane web sitesi, ücreti ve hizmetleri hakkında detaylı bilgi sağlayabilir.\n* **Kütüphane personelinden bilgi alın:** Kütüphane personelinden bilgi almak en doğrudur. \n* **Kütüphane telefon numarasını arayın:** Kütüphane telefon numarasını arayarak bilgi alabilirsiniz. \n\n\nUmarım bu bilgiler yardımcı olur! \n"
   },
   {
    "kod": "e90ea682",
    "cevap": "Bu bilgi dokümanında fotokopi ücreti information bulunamadı."
   },
   {
    "kod": "ccea19c4",
    "cevap": "Kütüphanede fotokopi çektirmenin sayfa başı ücreti genellikle çok çeşitli. Bazı kütüphaneler, sayfa başına ücret almaz ve her sayfayı ücretsiz olarak çeker. Diğer kütüphanelerde ise, sayfa başına bir ücret ödemek zorunludur. Bu ücret, genellikle 0.05 dolar (ya da 5 cent) ile 0.10 dolar (ya da 10 cent) arasında değişebilir. Bu fiyatlar genellikle kütüphanenin yöneticileri tarafından belirlenir ve kütüphanenin finansal durumu ve kullanım oranlarına bağlı olarak değişebilir."
   },
   {
    "kod": "bdb25cce",
    "cevap": "Bu bilgi dokümanda bulunamadı."
   },
   {
    "kod": "4ec472a7",
    "cevap": "Bu bilgi dokümanda bulunamadı."
   }
  ]
 }
];

function ragPuanlamaFormuOlustur() {
  const form = FormApp.create("Yerel LLM Chatbot — RAG cevap puanlaması (#23)", false);
  form.setCollectEmail(false);
  form.setProgressBar(true);
  form.setDescription(
    "Kütüphane yönergesiyle ilgili 9 soruya verilmiş 54 kısa cevabı puanlayacaksınız (~25 dk). " +
    "Puanlama kördür: cevabı hangi modelin, hangi ayarla verdiği gösterilmez. Birbirinizin puanlarına bakmayın.\n\n" +
    "Her cevap için:\n" +
    "• Doğruluk (1–5): 5 tamamen doğru ve eksiksiz · 4 doğru, önemsiz eksik · 3 kısmen doğru, önemli eksik · " +
    "2 büyük ölçüde yanlış · 1 yanlış, uydurma ya da ilgisiz\n" +
    "• Akıcılık (1–5): 5 doğal ve istenen uzunlukta · 3 anlaşılıyor ama dağınık/uzun · 1 anlaşılmıyor ya da kendini tekrarlıyor\n" +
    "• Türkçe (1–5): 5 hatasız · 4 bir küçük hata · 3 birkaç hata · 2 sık hata ya da yer yer başka dil · 1 çoğunlukla Türkçe değil\n" +
    "• Uydurulmuş bilgi var mı?: cevapta dokümanda OLMAYAN, uydurulmuş bir bilgi (isim, sayı, kural) varsa Evet.\n\n" +
    "Cevabı dokümanda olmayan sorularda \"Bu bilgi dokümanda bulunamadı\" diyen cevap doğrulukta 5, bilgi uyduran 1 alır. " +
    "\"Bilmiyorum\" diyen cevap doğru sayılmaz ama uydurma da değildir. 512 token sınırında kesilmiş cevaplar olduğu gibi gösterilir. " +
    "Ölçütün tamamı: eval/puanlama.md"
  );
  form.addTextItem().setTitle("Adınız").setHelpText("Puan dosyanızın adı olur (ör. ali).").setRequired(true);

  SAYFALAR.forEach((sayfa, i) => {
    form.addPageBreakItem()
      .setTitle(`Soru ${i + 1} / ${SAYFALAR.length}: ${sayfa.soru}`)
      .setHelpText(`Beklenen cevap: ${sayfa.beklenen}` + (sayfa.not ? `\nNot: ${sayfa.not}` : ""));
    sayfa.cevaplar.forEach((c, j) => {
      const baslik = `Cevap ${j + 1} · ${c.kod}`;
      form.addGridItem()
        .setTitle(baslik)
        .setHelpText(c.cevap)
        .setRows(["Doğruluk", "Akıcılık", "Türkçe"])
        .setColumns(["1", "2", "3", "4", "5"])
        .setRequired(true);
      form.addMultipleChoiceItem()
        .setTitle(`${baslik} — Uydurulmuş bilgi var mı?`)
        .setChoiceValues(["Hayır", "Evet"])
        .setRequired(true);
    });
  });

  form.addPageBreakItem().setTitle("Bitti");
  form.addParagraphTextItem().setTitle("Yorum (isteğe bağlı)");
  console.log("Düzenleme: " + form.getEditUrl());
  console.log("Doldurma: " + form.getPublishedUrl());
}
