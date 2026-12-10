# Canlı demo konuşma metni (#34)

Slayt 12 için **8:00**. Konuşmacılar ve süreler [sunum akışındaki](akis.md) dağılıma dayanır. Demo sırasında aynı tarayıcı sekmesi kullanılır.

## Demo öncesi

- Ollama’yı açın. `qwen2.5:3b`, `gemma2:2b` ve `nomic-embed-text` modellerini `ollama list` ile kontrol edin. Bunları internet bağlantısı açıkken indirin.
- `streamlit run app/main.py` komutuyla uygulamayı açın. PDF olarak [örnek kütüphane yönergesini](../../eval/docs/ornek_kutuphane_yonergesi.pdf) kullanın. Belge seçicinin açacağı klasörü önceden hazırlayın.
- Model karşılaştırması için her iki modeli aynı soru ve ayarlarla birer kez çalıştırın. Sıcak ve soğuk başlangıç sürelerini karıştırmamak için ekrandaki yükleme bilgisini okuyun.
- #9, #11 ve #15 birleştiğinde kesintisiz tam provayı yapın. Prova için yeniden açılabilecek örnek bir sohbet kaydedin ve yedek video için #35 ile aynı senaryoyu kullanın.

## Konuşma ve ekran akışı

| Zaman | Konuşmacı | Söylenecek ve gösterilecek |
|---|---|---|
| 0:00–1:15 | Burkay Çakar | “Modelleri önceden indirdik. Wi-Fi’yi kapatıp aynı uygulamadan Türkçe bir soru soracağım.” Serbest sohbeti açın. “Bir Python projesi için iki kısa test önerisi ver.” diye sorun ve yanıtın akmasını bekleyin. |
| 1:15–2:40 | Nisa Atım | “Persona, modelin yanıt biçimini değiştiriyor.” Kod Yardımcısı personasına geçin. “İkinci öneriyi küçük bir Python örneğiyle açıkla.” diye sorun. Önceki yanıtla bağlantıyı ve kod biçimini gösterin. |
| 2:40–4:00 | Efekan Coşkun | “Aynı soruyu farklı iki yerel modele sorup süre ve üretim hızını ekrandan okuyalım.” `qwen2.5:3b` ve `gemma2:2b` için ayrı yeni sohbetlerde “Bir Python projesi için iki kısa test önerisi ver.” sorusunu kullanın. Her yanıtın altındaki model adını, süreyi ve token/s değerini işaret edin. |
| 4:00–6:05 | Efekan Egeli | “Şimdi yanıtı bir belgeye dayandıracağız.” Dokümanla sohbet modunu seçin. `ornek_kutuphane_yonergesi.pdf` dosyasını ekleyip **Belgeleri indeksle** butonuna basın. “Lisans öğrencileri kaç kitabı kaç gün ödünç alabilir?” diye sorun. Beklenen yanıt **6 kitap, 21 gün**. “Ceren, cevabın dayandığı sayfayı gösterelim.” |
| 6:05–6:25 | Ceren Yüksel | **Kaynaklar** kutusunu açın, **s. 2** etiketini ve alıntıyı gösterin. “Kütüphane müdürünün adı nedir?” diye sorun. Beklenen yanıt “Bu bilgi dokümanda bulunamadı.” |
| 6:25–8:00 | Eymen Aslan | “Kayıtlı bir sohbeti açıp kaldığımız yerden devam edebiliyoruz.” Hazır sohbeti geçmişten açın. Markdown ve JSON dışa aktarma seçeneklerini gösterin, Markdown dosyasını açıp başlık ve mesajları işaret edin. |

PDF yanıtı beklenenden farklıysa **Kaynaklar** kutusunda ilgili pasajı gösterin ve çıktıyı olduğu gibi açıklayın. Ayrılan süre aşılırsa #35’teki yedek videonun ilgili bölümüne geçin.

## Olası sorular

- **İnternet kapalıyken model nasıl çalışıyor?** Model ve embedding ağırlıkları önceden indirilir. Streamlit, Ollama’ya yerel adresten bağlanır ve belge dizini yerel ChromaDB’de durur.
- **Belge sohbeti modeli yeniden eğitiyor mu?** Belge metni parçalara ayrılır. Soruya yakın parçalar bulunup her istekte bağlam olarak modele verilir.
- **Kaynak kutusundaki sayfa nasıl seçiliyor?** Yükleme sırasında her parçaya dosya adı ve sayfa numarası eklenir. Sorgu katmanı yanıta katkı verdiğini belirlediği parçaların bu bilgilerini arayüze döndürür.
- **Küçük model neden farklı veya hatalı yanıt verebilir?** Belge getirme ve yanıt üretimi ayrı aşamalardır. Doğru parça bulunmuş olsa bile küçük model soruyu ya da verilen kuralı yanlış yorumlayabilir.
- **Token/s ile yanıt süresi arasındaki fark ne?** Token/s modelin üretim hızıdır. Yanıt süresi, modelin belleğe yüklenmesi ve ilk tokenı bekleme gibi süreleri de içerir.

[Prova ve hata kontrolü](https://github.com/efekanegeli2/seng481-local-llm-chatbot/issues/25)
