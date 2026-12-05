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

## Açık doğrulamalar

- #24’teki beş katılımcının geri bildirimi geldikten sonra yeni bulgular yeniden üretilebilirlik ve demo etkisine göre önceliklendirilecek. Demo akışını engelleyen hatalar önce ele alınır.
- Tam demo provasında çevrimdışı açılış, persona ve model seçimi (#9), kayıtlı sohbeti yeniden açma (#11) ve dışa aktarma (#15) ekip dalları birleştiğinde doğrulanacak.
