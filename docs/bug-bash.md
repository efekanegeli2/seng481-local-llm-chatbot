# Demo öncesi hata kontrolü (#25)

5 Aralık 2026 · Windows, Python 3.11, Streamlit, Ollama `qwen2.5:3b` ve `nomic-embed-text`.

## Doğrulama

| Kontrol | Gözlem |
|---|---|
| Serbest sohbet, iki tarayıcı oturumu | Takip sorularında “Zümrüt” ve “Mavi” hatırlandı. Yanıt altında model, süre ve token/s gösterildi. |
| Yeni sohbet ve mod geçişi | Yeni sohbet aktif geçmişi temizledi. Serbest sohbet ile belge sohbeti ayrı kaldı. |
| Örnek PDF, iki tarayıcı oturumu | Kitap sorusuna 6 kitap ve 21 gün yanıtı geldi. Kaynak kutusunda örnek PDF’in 2. sayfası gösterildi. |
| Çoklu yükleme | PDF yeniden indekslenmedi. Geçerli TXT indekslendi ve YONCA-742 yanıtında kaynak gösterildi. Aynı yüklemedeki bozuk PDF için hata mesajı çıktı. |
| Belgede olmayan bilgi | “Bu bilgi dokümanda bulunamadı.” yanıtı geldi ve bu yanıtın kaynak kutusu açılmadı. |
| Uzun belge sorusu | 3.072 token bütçe için 4.266 tokenlık bir prompt yeniden üretildi. Düzeltmeden sonra uzun soru aramaya veya modele gitmeden açıklayıcı uyarı verdi. |
| Ollama kapalı | AppTest’te bağlantı hatası canlandırıldı. Uygulama `ollama serve` yönlendirmesini gösterdi ve hatalı turu geçmişe kaydetmedi. |

Port 8517 ve 8518’de `streamlit run app/main.py` ile tarayıcı kontrolleri yapıldı. Aşağıdaki komutla tüm pytest testleri geçti (**184 passed**).

```powershell
New-Item -ItemType Directory -Path data -Force | Out-Null
$pytestDizini = Join-Path (Get-Location) ("data/pytest-" + [guid]::NewGuid().ToString("N"))
.\.venv\Scripts\python.exe -m pytest -q --basetemp=$pytestDizini
```

## 7 Aralık düzeltme ve bulgu kaydı

| Bulgu | Durum |
|---|---|
| Her yanıtta ilk tokenın yaklaşık 2–3 saniye gecikmesi | Windows, `localhost` için önce IPv6 adresini deniyordu. [PR #70](https://github.com/efekanegeli2/seng481-local-llm-chatbot/pull/70) varsayılan Ollama adresini `127.0.0.1` yapıyor. Aynı bilgisayarda model bellekteyken ilk token yaklaşık **2,3 sn’den 0,24 sn’ye** düştü. Yeniden başlatma sonrası ilk soruda **5,42 sn** ölçüldü ve bunun yaklaşık **5,2 sn’si** model yüklemeydi. Düzeltme 7 Aralık 2026 tarihinde main dalına birleşti. |
| Belge sohbetinde kısa takip sorusu | “Kaç gün?” sorusu önceki turdaki bağlamı kullanmadı. [Hata #76](https://github.com/efekanegeli2/seng481-local-llm-chatbot/issues/76) |
| Gecikme ücreti sorusunda yanlış “bulunamadı” | Sayfa 3 aramada gelmesine rağmen yanıt bulunamadı. [Hata #77](https://github.com/efekanegeli2/seng481-local-llm-chatbot/issues/77) |
| Model değiştirme | Model seçiciyi bulamayan katılımcılar oldu. Özellik [#9](https://github.com/efekanegeli2/seng481-local-llm-chatbot/issues/9) kapsamında. |

İlk token gözleminin anket puanlarıyla ilişkisi ve ölçüm koşulları [kullanıcı testi raporunda](kullanici-testi.md#45-kullanıcı-testi) yer alır. [PR #71](https://github.com/efekanegeli2/seng481-local-llm-chatbot/pull/71) ile kayda alınan 7 Aralık prova süreleri de #70 öncesinde ölçüldü.

## Açık doğrulamalar

- [#24](https://github.com/efekanegeli2/seng481-local-llm-chatbot/issues/24) tamamlandı. Dört pilot dışı yanıtın [özeti](kullanici-testi.md#45-kullanıcı-testi) ve bu testten açılan iki hata kaydı hazır.
- #70 birleşti. Demo makinesinde model bellekteyken ilk token süresi tekrar ölçülecek. Yerel ayarlarda `localhost` yazıyorsa adres farkı ölçümde kayda geçirilecek.
- #11 ve #15 birleşti. Tam demo provasında geçmiş ve dışa aktarma kontrol edilebilir. Persona ve model seçimi sahneleri #9’a bağlı.
