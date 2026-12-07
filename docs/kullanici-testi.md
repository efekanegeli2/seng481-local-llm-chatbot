# Kullanıcı testi (#24)

Ekip dışı katılımcılar aynı uygulama sürümü ve aynı örnek PDF ile yaklaşık 8 dakikalık bir oturum yapar. Katılımcıyı K01–K05 koduyla kaydedin. Formda ad veya e-posta istemeyin. Teknik prova sonuçlarını katılımcı yanıtlarından ayrı tutun.

## Katılımcıya verilecek görevler

| Görev | Katılımcının göreceği yönerge | Gözlemcinin başarı ölçütü |
|---|---|---|
| Serbest sohbet | “Bir yazılım projesi için iki kısa test önerisi ver.” Ardından “İkinci öneriyi bir örnekle açıkla.” | Yanıt akışı görünür ve takip sorusu önceki yanıta dayanır. |
| Model değişimi | Farklı bir sohbet modeli seçin, yeni sohbet açın ve ilk soruyu yineleyin. | İki yanıtta da etkin model adı ve süre görünür. |
| Belgeyle sohbet | [Örnek yönergeyi](../eval/docs/ornek_kutuphane_yonergesi.pdf) yükleyin. Lisans öğrencilerinin kitap sınırını ve ödünç alma süresini sorun. | Katılımcı kaynak kutusunu açar. Yanıt **6 kitap, 21 gün** ve kaynak **s. 2**. |

İki sohbet modelini ve `nomic-embed-text` modelini önceden indirin. Model seçimi #9 ile birleşince üç görevi aynı sürümde deneyin. Her görev için tamamlanma durumunu ve karşılaşılan ilk sorunu kaydedin. Katılımcı takılırsa verdiğiniz yardımı not edin.

## Google Forms

Form adı **Yerel LLM Chatbot — Kullanıcı testi**. Başlık ve sorular [form betiğinde](../scripts/kullanici_testi_formu.gs) hazır. Google Apps Script içinde betiği çalıştırarak yayımlanmamış formu oluşturabilirsiniz. Çalıştırma günlüğünde düzenleme bağlantısı görünür. Katılımcıdan görevlerden sonra tek yanıt isteyin.

- Katılımcı kodu — K01–K05
- Her bir görev — Yardımsız tamamladım / Yardımla tamamladım / Tamamlayamadım
- Uygulamayı kullanmak ne kadar kolaydı? — 1 Çok zor, 5 Çok kolay
- Yanıt kalitesini nasıl değerlendirirsiniz? — 1 Çok düşük, 5 Çok yüksek
- Yanıt hızını nasıl değerlendirirsiniz? — 1 Çok yavaş, 5 Çok hızlı
- Nerede takıldınız veya neyin değişmesini isterdiniz? — İsteğe bağlı metin

## 4.5 Kullanıcı testi

7 Aralık 2026’da Google Forms yanıtları incelendi. Formda beş yanıt vardı. Ekip içi pilot olarak işaretlenen bir yanıt sayısal özete alınmadı. Aşağıdaki sonuçlar pilot dışındaki dört katılımcının kendi beyanlarına dayanır. Formda cihaz ve uygulama sürümü kaydedilmedi.

| Görev | Yardımsız | Yardımla | Tamamlanamadı |
|---|---:|---:|---:|
| Serbest sohbet | 3 | 1 | 0 |
| Model değiştirme | 1 | 1 | 2 |
| Belgeyle sohbet | 3 | 1 | 0 |

| Ölçüt (1–5) | Medyan | Ortalama |
|---|---:|---:|
| Kullanım kolaylığı | 4 | 3,75 |
| Yanıt kalitesi | 2,5 | 2,75 |
| Algılanan yanıt hızı | 4 | 3,50 |

Model değiştirme en çok zorluk yaşanan görevdi. İki kişi görevi tamamlayamadı ve geri bildirimde model seçicinin bulunamadığı belirtildi. Model seçimi [#9](https://github.com/efekanegeli2/seng481-local-llm-chatbot/issues/9) kapsamında izleniyor.

Açık uçlu geri bildirimlerde hatalı hesap, Türkçe yanıtlarda dil karışması, belgeyle sohbette kısa takip sorularının önceki turla ilişkilendirilmemesi ve kaynakta bulunan bilgiye yanlışlıkla “bulunamadı” denmesi bildirildi. Belgede bulunmayan bir bilgi için yanıt uydurulmaması olumlu bulundu. Belge sohbetindeki iki bulgu yeniden üretildi ve ayrı hata kayıtlarına alındı. [Takip sorusu #76](https://github.com/efekanegeli2/seng481-local-llm-chatbot/issues/76) · [Gecikme ücreti #77](https://github.com/efekanegeli2/seng481-local-llm-chatbot/issues/77)

### İlk token süresi

Bir katılımcı yanıtın başlaması için her mesajda yaklaşık 3 saniye beklediğini bildirdi. Bu gözlem, adres değişikliği öncesindeki kullanıcı testine aittir. Yanıt hızı puanı katılımcının algısını ölçer. Aşağıdaki ilk token süreleri ekip tarafından aynı Windows 10 / RTX 3060 bilgisayarında ölçüldü. [Teknik ölçüm ve düzeltme PR #70](https://github.com/efekanegeli2/seng481-local-llm-chatbot/pull/70)

| Teknik ölçüm koşulu | İlk token |
|---|---:|
| Düzeltme öncesi, `localhost`, model bellekte | yaklaşık 2,3 sn |
| PR dalında düzeltme sonrası, `127.0.0.1`, model bellekte | 0,24 sn |
| Düzeltme sonrası, Streamlit yeniden başlatıldıktan sonraki ilk soru | 5,42 sn, bunun yaklaşık 5,2 sn’si model yükleme |

Gecikme düzeltmesi 7 Aralık 2026 tarihinde PR #70 ile `main` dalına birleşti. #24, dört pilot dışı yanıt ve bir ekip içi pilot kaydıyla tamamlandı. Tablolardaki örneklem dört yanıttır.
