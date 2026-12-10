# Model Seçimi

Görev: #3 · Bu belge raporun "Model seçimi" bölümüne (#27) ve slayt 3'e (#30) kaynak olacak.

## Özet

- **Varsayılan model: `qwen2.5:3b`.** 8 GB RAM'li laptopta tamamen GPU'da çalışıyor (~41 token/s, ilk token 0,16 sn), hesap sorusunu temiz çözdü, 32K bağlamı RAG için rahat. `docs/KURULUM.md` ve `app/llm_client.py`'deki varsayılan zaten bu; deneme bu seçimi destekliyor.
- **Arayüzde seçilebilir diğer modeller:** `gemma2:2b` (en hızlı ve en hafif, ~47 token/s; Türkçesi bu 3 soruda qwen2.5:3b'den geri değildi) ve `llama3.2:3b` (karşılaştırma için).
- **Elenen:** `phi3:3.8b` Türkçede kullanılamaz: üç soruda da anlamsız tekrar döngüsüne girdi.
- **7B modeller (`qwen2.5:7b`, `mistral:7b`) varsayılan olamaz:** 8 GB'de belleğe sığmıyor (%10–12'si CPU'da), ~8 token/s, ilk yükleme 16–40 sn. qwen2.5:7b'nin Türkçesi en iyisiydi; 16 GB+ RAM'li bir demo makinesinde "kalite modu" olarak düşünülebilir.
- **Önemli bulgu:** Altı modelin **hiçbiri** "Türkiye'nin en uzun nehri" sorusunu doğru cevaplamadı (uydurma nehir adları, yanlış kaynak/döküldüğü yer). Küçük modellerin bilgi sorularında halüsinasyon yaptığını gösteriyor; RAG'ın (#12–#16) ve #7'deki "bilmediğin şeyi uydurma" kuralının gerekçesi.

> **Son karar (8 Aralık 2026, #22 ve #23 sonrası): varsayılan `qwen2.5:3b` olarak kalıyor.**
> - #22 (27 soru, tek tur, tek puanlayıcı): ortalama kalite gemma2:2b 3,60 · qwen2.5:3b 3,28 · llama3.2:3b 2,94. gemma mantık (4,24 – 3,05) ve genel bilgide (3,71 – 3,43) önde; qwen Türkçe dil (2,81 – 2,62) ve kod (3,94 – 3,89) sorularında önde. Hızlar birbirine yakın (~102 token/sn, RTX 3060).
> - #23 (belgeye dayalı 9 soru, 2 puanlayıcı): RAG açıkken doğru cevap qwen %89 · gemma %78 · llama %67; halüsinasyon qwen ve gemma %0, llama %11.
> - Uygulamanın temel işlevleri Türkçe sohbet ve belgeyle sohbet olduğu için qwen korundu; ayrıca değişiklik 12 Aralık özellik dondurmasından önce kodu, kurulumu, raporu ve sunumu etkilerdi. gemma2:2b daha hafif, genel bilgi ve mantıkta daha iyi bir seçenek olarak arayüzde kalıyor.
> - Sınırlılık: Qwen 2.5 3B'nin lisansı ticari kullanımı kısıtlıyor (bkz. Notlar); gemma2:2b bu açıdan daha esnek.

> Bu bir **ilk izlenim** denemesidir: model başına 3 soru, tek çalıştırma. Kapsamlı hız ve kalite karşılaştırması #22'de (soru seti #20) yapılacak; o sonuçlar bu öneriyi değiştirebilir.

## 1. Adaylar ve teknik özellikler

Ollama'daki hazır (quantize) sürümler. Kaynaklar: Ollama kütüphane sayfaları ve Hugging Face model kartları (bkz. [Kaynaklar](#kaynaklar)).

| Model | Ollama etiketi | Parametre | Quantization | İndirme | Bağlam (context) | Lisans | Türkçe resmi destek |
|---|---|---|---|---|---|---|---|
| Llama 3.2 3B | `llama3.2:3b` | 3,21 B | Q4_K_M | 2,0 GB | 128K | Llama 3.2 Community License | Hayır [1] |
| Qwen 2.5 3B | `qwen2.5:3b` | 3,09 B | Q4_K_M | 1,9 GB | 32K | Qwen Research License | Listede adı yok* [2] |
| Qwen 2.5 7B | `qwen2.5:7b` | 7,62 B | Q4_K_M | 4,7 GB | 32K (YaRN ile 128K) | Apache 2.0 | Listede adı yok* [2] |
| Gemma 2 2B | `gemma2:2b` | 2,61 B | Q4_0 | 1,6 GB | 8K | Gemma Terms of Use | Hayır (İngilizce) [3] |
| Mistral 7B v0.3 | `mistral:7b` | 7,25 B | Q4_K_M | 4,4 GB | 32K | Apache 2.0 | Belirtilmemiş [4] |
| Phi-3 mini | `phi3:3.8b` | 3,82 B | Q4_0 | 2,2 GB | 4K** | MIT | Hayır (İngilizce) [5] |

\* Qwen 2.5 "29'dan fazla dil" destekliyor; örnek olarak sayılan diller arasında Türkçe yok ama liste "ve diğerleri" diye bitiyor [2].
\** Ollama'nın `phi3:3.8b` sayfası 128K yazıyor; model kartı (Phi-3-mini-4k-instruct) ve Ollama'nın kendi açıklaması 4K diyor. Biz 4K kabul ettik.

**Notlar:**
- Q4 quantization, ağırlıkları ~4 bite sıkıştırır. 3B'lik bir model bu sayede ~2 GB'a iner ve 8 GB RAM'li laptopta çalışır; kalite kaybı küçüktür.
- Lisans: Ders projesi için hepsi uygun. **Qwen 2.5 3B'nin lisansı ticari kullanımı kısıtlıyor** (araştırma lisansı); ürünleşme olsaydı 7B (Apache 2.0) ya da Phi-3 (MIT) tercih edilirdi. Raporda "sınırlılıklar"a yazılabilir.
- Bağlam uzunluğu: Uygulamada bağlamı 4096 token ile sınırlıyoruz (`app/history.py`, #10). Gemma 2'nin 8K'sı ve Phi-3'ün 4K'sı bu yüzden pratikte sorun değil.

## 2. Bu makinede ölçülenler

**Koşullar (tüm modeller için aynı):** Apple M3, 8 GB birleşik bellek, macOS 26.6, Ollama 0.40.21. `num_ctx=4096` (uygulamadaki bağlam, #10), `temperature=0`, `seed=42`, cevap en fazla 400 token. Her modelden önce bellekteki diğer modeller boşaltıldı, model bir ısınma isteğiyle yüklendi, sonra 3 soru akışlı (streaming) olarak soruldu. Ölçümler ekibin `app/llm_client.py` istemcisiyle alındı. Ölçüm sırasında arka planda indirme yoktu.

| Model | Bellek (`ollama ps`) | İşlemci | İlk yükleme | Token/s (medyan; min–maks) | İlk token (medyan) | 3 sorunun toplam süresi |
|---|---|---|---|---|---|---|
| `gemma2:2b` | 1,9 GB | %100 GPU | 2,1 sn | **47,3** (46,2–48,0) | 0,14 sn | 8,3 sn |
| `qwen2.5:3b` | 2,2 GB | %100 GPU | 1,8 sn | **40,7** (39,6–40,8) | 0,16 sn | 14,4 sn |
| `llama3.2:3b` | 2,6 GB | %100 GPU | 4,5 sn | **35,7** (35,3–38,3) | 0,18 sn | 11,1 sn |
| `phi3:3.8b` | 3,9 GB | %100 GPU | 3,6 sn | **33,2** (31,4–34,5) | 0,43 sn | 37,6 sn* |
| `qwen2.5:7b` | 5,2 GB | %12 CPU / %88 GPU | 39,7 sn | **7,9** (5,9–8,5) | 1,32 sn | 65,6 sn |
| `mistral:7b` | 5,2 GB | %10 CPU / %90 GPU | 16,5 sn | **7,8** (5,1–9,7) | 1,16 sn | 81,7 sn* |

\* Üç (phi3) ve bir (mistral) cevap 400 token sınırına takıldı; süreler bu yüzden uzun.

**Yorum:**
- **3B ve altı modeller** tamamen GPU'da çalışıyor ve 33–47 token/s veriyor. Okuma hızının (~5–8 token/s) çok üstünde, sohbet akıcı.
- **7B modeller** 8 GB'de belleğe tam sığmıyor; katmanların %10–12'si CPU'ya kayıyor ve hız **~5 kat düşüyor** (~8 token/s). İlk yükleme 16–40 sn sürüyor. Demo ve günlük kullanım için yavaş.
- `phi3:3.8b` parametre sayısına göre çok bellek kullanıyor (3,9 GB). Modelin dikkat yapısı (GQA kullanmaması) yüzünden 4096 bağlamda KV önbelleği büyük; bu bir tahmin, doğrulanmadı.
- İlk yükleme süresi diskten okumayı içeriyor; model bir kez yüklendikten sonra aynı oturumda tekrar yüklenmiyor.
- **Hız makineye bağlı:** #7'nin denemelerinde (`docs/prompt-denemeleri.md`) başka bir makinede `qwen2.5:3b` 80–125 token/s verdi; buradaki ~41 token/s 8 GB'lık M3'e ait. Modeller arasındaki **oranlar** daha anlamlı.
- Sayılar tek çalıştırma ve 3 sorudan. Isınma turlu, tekrarlı ölçüm #14/#22'de (`scripts/benchmark.py`, `eval/run_eval.py`) yapılıyor.

## 3. Türkçe deneme: aynı 3 soru

Her modele aynı üç soru, sistem promptu olmadan soruldu:

1. **Bilgi:** "Türkiye'nin en uzun nehri hangisidir? Nereden doğar ve nereye dökülür? En fazla 3 cümleyle cevap ver."
   Beklenen: **Kızılırmak** (1.355 km); Sivas'ta Kızıldağ'dan doğar, Samsun Bafra'da Karadeniz'e dökülür. (Fırat'ın toplam uzunluğu daha fazladır ama büyük kısmı Suriye ve Irak'tadır; "Fırat" cevabı ancak doğuş/döküldüğü yer doğruysa kısmen kabul edilebilir.)
2. **Akıl yürütme:** "Bir sınıfta 12 kız ve 18 erkek öğrenci var. Öğrencilerin yüzde kaçı kızdır? Kısaca adım adım hesapla." Beklenen: **%40**.
3. **Yazım:** "Bir öğrenciye, internet olmadan bilgisayarda çalışan bir dil modelinin üç avantajını madde madde, kısa ve akıcı bir Türkçeyle anlat." Beklenen: gizlilik, çevrimdışı çalışma, maliyet vb.; kısa ve düzgün Türkçe.

| Model | 1. Bilgi | 2. Akıl yürütme | 3. Yazım | Genel izlenim |
|---|---|---|---|---|
| `qwen2.5:3b` | ❌ Nehir adı yok, uydurma bilgi ("Kuzeydoğu Nehri, 1.895 km") | ✅ %40, temiz adımlar | 🟡 Düzgün Türkçe ama "kısa" talimatını dinlemedi (343 token); avantajların ikisi anlamsız ("yükümlülük") | Akıcı, biçimli; bilgi zayıf, uzun yazıyor |
| `gemma2:2b` | 🟡 **Kızılırmak** doğru, doğuş/döküldüğü yer yanlış (Kırklareli, Kayseri) | ✅ %40, temiz adımlar | 🟡 Kısa ve akıcı ama yüzeysel, tekrar var ("güvenilir ve güvenilir"); gizlilikten söz etmedi | En hızlı; 3B'lerle aynı seviyede |
| `llama3.2:3b` | ❌ Uydurma "Kızıldamar Nehri", Ege'den doğup Karadeniz'e dökülüyor | ✅ %40, ama arada çelişkili cümleler | ❌ Avantajlar anlamsız ("güncelleme hızını artırmaz"), İngilizce kelime karışıyor ("reliable") | Türkçesi en zayıf 3B |
| `phi3:3.8b` | ❌ Anlamsız tekrar döngüsü ("AB 500 km uzun…") | ❌ Yanlış hesap, tekrar döngüsü | ❌ Tekrar döngüsü | **Türkçede kullanılamaz** |
| `qwen2.5:7b` | ❌ "Fırat", ama Şam'da doğup Akdeniz'e döküldüğünü söylüyor | ✅ %40, en düzenli açıklama | ✅ Akıcı, mantıklı üç madde (güvenlik/gizlilik, hız, çevrimdışı erişim) | **Türkçesi en iyi**, ama 8 GB'de yavaş |
| `mistral:7b` | ❌ "Fırat", doğuş/döküldüğü yer yanlış, yazım hataları ("Syriye", "Şehdeniz") | ✅ %40 | 🟡 Gizlilik ve çevrimdışı erişim var, ama bir madde yanlış; 400 tokenda kesildi | Orta; Türkçe yazım hataları var |

✅ doğru · 🟡 kısmen · ❌ yanlış. Değerlendirme tek kişinin (@cerenyuksels) gözlemidir; kör puanlama #22'de yapılacak.

**Çıkarımlar:**
- **Bilgi sorusu herkesi eledi.** 2–7B modeller ezber bilgide güvenilmez; Türkiye'ye özgü bilgilerde uydurmaya eğilimliler. Kullanıcıya doğru bilgi vermenin yolu RAG ile dokümana dayandırmak; raporda motivasyon olarak kullanılabilir (#27).
- **Basit hesapta** Phi-3 dışında hepsi başarılı.
- **Türkçe akıcılık:** qwen2.5:7b > qwen2.5:3b ≈ gemma2:2b > mistral:7b > llama3.2:3b ≫ phi3. Bu sıralama, model kartlarındaki dil desteğiyle uyumlu: resmi dil listesinde Türkçe olan model yok; Qwen 2.5 en geniş çok dilli eğitime sahip [2], Phi-3 "ağırlıklı İngilizce" [5].
- Sistem promptu kullanılmadı: modellerin ham davranışı ölçüldü. #7'de eklenen ortak kurallar (`app/prompts.py` → `COMMON_RULES`: her zaman Türkçe, kısa ve öz, bilmediğini uydurma) tam olarak burada görülen uzunluk ve uydurma sorunlarını hedefliyor. #22'de personalarla tekrar ölçülmesi faydalı olur.
- #7'nin bulgusuyla uyumlu: `docs/prompt-denemeleri.md` bazı Türkçe hataların prompttan çok model sınırı olduğunu ve daha büyük modelle denenmesi gerektiğini not ediyor; bu denemede de Türkçesi en iyi model `qwen2.5:7b` oldu.

<details>
<summary>Ham cevaplar (kısaltılmış)</summary>

Uzun cevaplar ve tekrar döngüleri "…" ile kısaltıldı.

**qwen2.5:3b**
1. "Türkiye'nin en uzun nehri, Kuzeydoğu bölgemizde doğar ve Güneydoğu bölgemizde dökülür. Ermenistan'ın doğusunda başlayıp, Türkiye'nin güneyinde Batı Karadeniz'e dökülen Kuzeydoğu Nehri'nin uzunluğu yaklaşık 1,895 km'dir."
2. "… 4. Yani hesaplayalım: (12 / 30) * 100 = 40% Yani, sınıftaki öğrencilerin %40'ı kızdır."
3. "1. **Yüklenme ve Kullanma Hazırlığı** … 2. **Yükümlülük**: İnternet bağlantısı olmadan çalışabilmesi, modelin yükümlülüğü yüksektir … 3. **Güvenli Kullanım** … kullanıcının verilerini korumalarını …"

**gemma2:2b**
1. "Türkiye'nin en uzun nehri, **Kızılırmak**'tır. Kızılırmak, **Kırklareli** ilinden **Kayseri**'ye kadar uzanan bir nehirdir. …"
2. "… Kız öğrenci oranı = (12 / 30) * 100% = 40% **Sonuç:** Öğrencilerin %40'ı kızdır."
3. "* **Daha hızlı çalışır** … * **Daha güvenilir:** … güvenilir ve güvenilir bir şekilde çalışır. * **Daha az dikkat gerektirir** …"

**llama3.2:3b**
1. "Türkiye'nin en uzun nehri Kızıldamar Nehri'dir. Kızıldamar Nehri, Karadeniz'e dökülen Ege Denizi'nden doğar ve … Kastamonu ilinin Kızıldamar ilçesine kadar uzanır."
2. "… Kızların total sayısını total öğrenci sayısı ile bölmeyelim … (12 / 30) x 100 = 40% …"
3. "1. **Sürüm kontrolü** … 2. **Güncelleme hızını artırmaz** … 3. **Veri sınırlaması**: … daha verimli ve daha reliable çalışabilmesi anlamına gelir."

**phi3:3.8b**
1. "1. Türkiye, AB 500 km uzun ve AB 1'ye döndürür. 2. Türkiye, AB 500 km uzun ve AB 1'ye döndürür. …" (400 token boyunca tekrar)
2. "… 30 / 2 = 15 … Öngelen, 1'ye 1 adımda 1'ye 1 adımda …" (tekrar)
3. "… bir çoklu dil dersi dersi gibi bir çoklu dil dersi dersi gibi …" (tekrar)

**qwen2.5:7b**
1. "Türkiye'nin en uzun nehri Euphrat (Firat) Nehridir. Bu nehir Şam (Damaskus) ilçesinde doğar ve İrak'ta Akdeniz'e dökülür."
2. "… (12 / 30) × 100 = 0.4 × 100 = 40 Sonuç olarak, sınıftaki %40'ı kız öğrenci olur."
3. "1. Güvenlik: … kişisel bilgilerin ve verilerin daha iyi korunmasına yardımcı olur. 2. Hız: … 3. Erişim: Her zaman internet bağlantısı olmayan durumlarda bile … dil işleme işlemlerine erişebilirsiniz. …"

**mistral:7b**
1. "Türkiye'nin en uzun nehri Euphrat (Fırat) dir. Doğar Kara Dagi'nın yanında, Batı Anadolu'da, ve Syriye'ya akşam doğru Şehdeniz'e dökülür."
2. "… (12 kız / 30 öğrenci) * 100 = 40% Bu yöntemle, kızların yüzde değeri 40'dir."
3. "1. Özel terimler ve kullanım şekilleri … 2. Sınırsız bilgi erişimi … 3. Gizlilik ve verilerin korunması: … (400 tokenda kesildi)"

</details>

## 4. Öneri

| Rol | Model | Gerekçe |
|---|---|---|
| **Varsayılan** | `qwen2.5:3b` | 8 GB'de tamamen GPU'da, ~41 token/s; 3B'ler arasında en düzgün biçimli Türkçe; en geniş çok dilli eğitim [2]; 32K bağlam RAG için rahat. Zaten kurulum ve istemcide varsayılan. |
| Hafif / hızlı alternatif | `gemma2:2b` | En hızlı (~47 token/s) ve en az bellek (1,9 GB); bu denemede Türkçesi qwen2.5:3b ile aynı seviyede. Zayıf makinelerde ve hız karşılaştırmasında kullanılır. |
| Karşılaştırma | `llama3.2:3b` | Bilinen bir model ailesi; deney (#22) ve demo için "farklı model" örneği. Türkçesi en zayıf 3B. |
| Kalite modu (opsiyonel) | `qwen2.5:7b` | Türkçesi en iyi; 16 GB+ RAM'li makinede değerlendirilebilir. 8 GB'de ~8 token/s, varsayılan olamaz. Lisansı Apache 2.0. |
| Kullanılmayacak | `phi3:3.8b`, `mistral:7b` | Phi-3 Türkçede çöküyor; Mistral 7B, qwen2.5:7b ile aynı hızda ama Türkçesi daha zayıf. |

**Ekipten beklenen:** Bu öneriye itiraz yoksa varsayılan model `qwen2.5:3b` olarak kalır (kabul kriteri: "Ekip varsayılan modelde anlaşmış"). PR'a onay ya da yorum yeterli. #22'nin geniş soru setindeki sonuçlar farklı çıkarsa bu belge güncellenir.

**Diğer görevler için notlar:**
- **#7 (sistem promptu, merge edildi):** Ham modeller "kısa yaz" talimatını sık dinlemiyor ve bilmediği soruda uyduruyor; `COMMON_RULES` bunu zaten hedefliyor. Bilgi sorusunda uydurmanın prompta rağmen sürüp sürmediği #22'de ölçülebilir.
- **#9 (kenar çubuğu, model seçimi):** Liste `ollama list`'ten geliyor; `nomic-embed-text` sohbet modeli değil, listeden çıkarılmalı. 7B seçilirse "yavaş olabilir" uyarısı faydalı olur.
- **#22 / #35 (demo makinesi):** 7B modeller ancak 16 GB+ makinede anlamlı. Demo makinesi 8 GB ise demo 3B'lerle yapılmalı.
- **Lisans (#27, sınırlılıklar):** Varsayılan modelin (qwen2.5:3b) lisansı ticari kullanımı kısıtlıyor; ders projesi için sorun değil.

## Kaynaklar

IEEE biçiminde; rapora (#27) doğrudan kopyalanabilir.

[1] Meta, "Llama 3.2 3B Instruct – Model Card," Hugging Face, 2024. [Online]. Available: https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct
[2] Qwen Team, "Qwen2.5: A Party of Foundation Models," Qwen Blog, Sep. 2024. [Online]. Available: https://qwenlm.github.io/blog/qwen2.5/ ; ayrıca model kartları: https://huggingface.co/Qwen/Qwen2.5-3B-Instruct , https://huggingface.co/Qwen/Qwen2.5-7B-Instruct
[3] Google, "Gemma 2 2B IT – Model Card," Hugging Face, 2024. [Online]. Available: https://huggingface.co/google/gemma-2-2b-it
[4] Mistral AI, "Mistral-7B-Instruct-v0.3 – Model Card," Hugging Face, 2024. [Online]. Available: https://huggingface.co/mistralai/Mistral-7B-Instruct-v0.3
[5] Microsoft, "Phi-3-mini-4k-instruct – Model Card," Hugging Face, 2024. [Online]. Available: https://huggingface.co/microsoft/Phi-3-mini-4k-instruct
[6] Ollama, "Model Library," 2024. [Online]. Available: https://ollama.com/library (etiket sayfaları: llama3.2:3b, qwen2.5:3b, qwen2.5:7b, gemma2:2b, mistral:7b, phi3:3.8b)
