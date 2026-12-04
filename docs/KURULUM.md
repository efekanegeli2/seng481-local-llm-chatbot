# Ollama Kurulum Rehberi

Bu rehber, ekipteki herkesin kendi bilgisayarında **Ollama**'yı kurup projede kullandığımız modellerin aynısını indirmesi içindir. Görev: #2

> **Kısa yol:** Ollama'yı kurduktan sonra proje klasöründe kurulum script'ini çalıştırın. Script her şeyi kontrol eder, modelleri indirir ve hızlı bir test yapar.
>
> - macOS / Linux: `bash scripts/setup.sh`
> - Windows: `powershell -ExecutionPolicy Bypass -File scripts\setup.ps1`

---

## 1. Donanım gereksinimleri

| | Minimum | Önerilen |
|---|---|---|
| **RAM** | 8 GB | 16 GB |
| **Boş disk** | 7 GB (4 model ≈ 5,8 GB + pay) | 15 GB+ (ileride 7B modeller için) |
| **İşlemci** | 64-bit, son 5–6 yılın işlemcisi | Apple Silicon (M1+) veya NVIDIA ekran kartı |
| **İşletim sistemi** | Windows 10 22H2+, güncel macOS, 64-bit Linux | |

- Ekran kartı **zorunlu değil**. Ollama GPU yoksa CPU ile çalışır, sadece daha yavaş cevap verir.
- 8 GB RAM'de 3B'lik modeller rahat çalışır. Aynı anda Chrome'da çok sekme açıksa yavaşlayabilir.
- NVIDIA kart varsa sürücünün güncel olduğundan emin olun.

### İndireceğimiz modeller

| Model | Boyut | Ne için |
|---|---|---|
| `llama3.2:3b` | 2,0 GB | Sohbet (karşılaştırma) |
| `qwen2.5:3b` | 1,9 GB | Sohbet — **varsayılan model** |
| `gemma2:2b` | 1,6 GB | Sohbet (en hafif) |
| `nomic-embed-text` | 274 MB | RAG için embedding |

---

## 2. Ollama'yı kurun

### Windows

**Seçenek A — Kurulum dosyası (önerilen):**
1. <https://ollama.com/download> adresinden Windows sürümünü indirin ve `OllamaSetup.exe`'yi çalıştırın.
2. Kurulum yönetici izni istemez, kullanıcı klasörünüze kurulur.
3. Kurulumdan sonra Ollama arka planda çalışır, sistem tepsisinde (saatin yanında) simgesi görünür.

**Seçenek B — PowerShell:**
```powershell
irm https://ollama.com/install.ps1 | iex
```

Kurulumdan sonra **yeni bir terminal açın**, eski terminal `ollama` komutunu tanımayabilir.

### macOS

**Seçenek A — Uygulama (önerilen):** <https://ollama.com/download> → `Ollama.dmg`'yi indirin, Ollama'yı **Applications** klasörüne sürükleyin ve açın. İlk açılışta komut satırı aracını kurmak isteyip istemediğinizi sorarsa onaylayın.

**Seçenek B — Terminal:**
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

### Linux

```bash
curl -fsSL https://ollama.com/install.sh | sh
```
Script Ollama'yı kurar ve çoğu dağıtımda `systemd` servisi olarak başlatır. Servis yoksa ayrı bir terminalde `ollama serve` çalıştırın.

### Kurulumu doğrulayın

```bash
ollama --version
```
Bir sürüm numarası görüyorsanız kurulum tamam.

---

## 3. Modelleri indirin

### Script ile (önerilen)

Proje klasöründe (`seng481-local-llm-chatbot/`):

| İşletim sistemi | Komut |
|---|---|
| macOS / Linux | `bash scripts/setup.sh` |
| Windows | `powershell -ExecutionPolicy Bypass -File scripts\setup.ps1` |

Script sırasıyla şunları yapar:
1. Ollama kurulu mu bakar.
2. Sunucu çalışmıyorsa başlatır.
3. Boş disk alanını kontrol eder.
4. Dört modeli indirir.
5. `qwen2.5:3b` ile kısa bir Türkçe test yapar.
6. `ollama list` çıktısını gösterir.

Faydalı seçenekler:

| | macOS / Linux | Windows |
|---|---|---|
| Ollama yoksa otomatik kur | `--install` | `-Install` |
| Sondaki testi atla | `--skip-test` | `-SkipTest` |
| Sadece belirli modeller | `MODELS="qwen2.5:3b nomic-embed-text" bash scripts/setup.sh` | `-Models qwen2.5:3b,nomic-embed-text` |

İndirme yarıda kalırsa script'i tekrar çalıştırmanız yeterli, kaldığı yerden devam eder.

### Elle

```bash
ollama pull llama3.2:3b
ollama pull qwen2.5:3b
ollama pull gemma2:2b
ollama pull nomic-embed-text
```

---

## 4. Hızlı test

```bash
ollama run qwen2.5:3b "Merhaba! Kendini Türkçe tek bir cümleyle tanıt."
```
Birkaç saniye içinde Türkçe bir cevap gelmeli. İlk çalıştırmada model belleğe yüklendiği için biraz daha uzun sürer.

Etkileşimli sohbet için `ollama run qwen2.5:3b` yazın, çıkmak için `/bye` yazın.

Projenin Python istemcisiyle test (sanal ortam kurulduktan sonra, bkz. README):
```bash
python scripts/chat_cli.py --list     # yüklü modeller
python scripts/chat_cli.py            # terminalden sohbet
```

---

## 5. Ekibe teyit

Kurulum bitince şu komutun çıktısını **#2 numaralı issue'ya yorum** olarak yazın:

```bash
ollama list
```

Dört modelin (`llama3.2:3b`, `qwen2.5:3b`, `gemma2:2b`, `nomic-embed-text:latest`) listede görünmesi gerekiyor. Kabul kriteri: ekipteki 6 kişinin hepsinde bu liste tam.

---

## 6. Sık karşılaşılan hatalar

| Belirti | Çözüm |
|---|---|
| `ollama: command not found` / `'ollama' is not recognized` | Kurulumdan sonra **yeni terminal** açın. Windows'ta hâlâ yoksa bilgisayarı yeniden başlatın. |
| `could not connect to ollama app` / `Ollama'ya bağlanılamadı` | Sunucu çalışmıyor. Windows/macOS'ta Ollama uygulamasını açın. Linux'ta `ollama serve` çalıştırın ya da `sudo systemctl start ollama`. |
| `address already in use` (port 11434) | Ollama zaten çalışıyor, ikinci kez `ollama serve` çalıştırmanıza gerek yok. |
| `model "..." not found, try pulling it first` | Model indirilmemiş: `ollama pull <model-adı>`. Adı `ollama list` ile karşılaştırın (ör. `qwen2.5:3b`, `qwen2.5` değil). |
| İndirme çok yavaş veya yarıda kesildi | Aynı `ollama pull` komutunu tekrar çalıştırın, kaldığı yerden devam eder. Okul/ortak ağlarda mümkünse mobil hotspot deneyin. |
| `no space left on device` / disk dolu | Gereksiz modelleri silin: `ollama rm <model>`. Windows'ta modelleri başka bir diske taşımak için aşağıdaki **OLLAMA_MODELS** notuna bakın. |
| Cevaplar çok yavaş (birkaç token/sn) | GPU kullanılmıyor olabilir. Daha küçük model deneyin (`gemma2:2b`), diğer ağır programları kapatın. `ollama ps` çıktısındaki **PROCESSOR** sütunu GPU/CPU kullanımını gösterir. |
| Bilgisayar kasıyor / bellek yetersiz hatası | Aynı anda tek model çalıştırın. Açık modeli kapatmak için `ollama stop <model>`. |
| Windows: `Download failed for https://ollama.com/download/OllamaSetup.exe` / `bağlantı uzaktaki bir ana bilgisayar tarafından zorla kapatıldı` | Ollama kurulum dosyası inerken bağlantı koptu (`-Install` adımı). <https://ollama.com/download/OllamaSetup.exe> adresini tarayıcıda açıp indirin (kesilirse Ctrl+J → **Devam et**), çift tıklayıp kurun, sonra script'i `-Install` olmadan tekrar çalıştırın. |
| Windows: indirme çubuğu durdu, pencere başlığında **"Seç"** / **"Select"** yazıyor | Pencereye tıklayınca PowerShell seçim moduna geçer ve çıktıyı (indirmeyi de) duraklatır. **Esc** veya Enter'a basın, indirme kaldığı yerden devam eder. İndirme sürerken pencereye tıklamayın. |
| Windows: `running scripts is disabled on this system` | Script'i `powershell -ExecutionPolicy Bypass -File scripts\setup.ps1` şeklinde çalıştırın. |
| Windows: terminalde Türkçe karakterler veya ilerleme çubuğu bozuk görünüyor | Windows Terminal kullanın ya da terminal yazı tipini değiştirin. Kurulumu etkilemez. |
| macOS: "Ollama geliştiricisi doğrulanamıyor" uyarısı | Uygulamaya sağ tıklayıp **Aç**'ı seçin ya da Sistem Ayarları → Gizlilik ve Güvenlik'ten izin verin. |

### Modelleri başka diske taşıma (Windows)

Modeller varsayılan olarak `C:\Users\<kullanıcı>\.ollama` altında durur. Başka diske almak için:
1. Ayarlar'da "ortam değişkenleri" diye arayın → **hesabınız için ortam değişkenlerini düzenleyin**.
2. `OLLAMA_MODELS` adında yeni değişken oluşturup hedef klasörü yazın (ör. `D:\ollama-models`).
3. Sistem tepsisinden Ollama'yı kapatıp yeniden açın.

### Faydalı komutlar

| Komut | İşlev |
|---|---|
| `ollama list` | Yüklü modeller |
| `ollama ps` | Şu an bellekte çalışan modeller (GPU/CPU bilgisiyle) |
| `ollama stop <model>` | Modeli bellekten çıkar |
| `ollama rm <model>` | Modeli sil |
| `ollama show <model>` | Model bilgisi (boyut, context uzunluğu) |

### Ayrıntılı loglar

| İşletim sistemi | Log yeri |
|---|---|
| Windows | `%LOCALAPPDATA%\Ollama\server.log` |
| macOS | `~/.ollama/logs/server.log` |
| Linux (systemd) | `journalctl -u ollama -e` |

Çözemediğiniz bir hata olursa hata mesajını ve `ollama --version` çıktısını #2'ye yorum olarak yazın.
