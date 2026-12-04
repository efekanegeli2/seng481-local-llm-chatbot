# Ollama kurulum kontrolü + proje modellerini indirme (Windows). Görev: #2
#
# Kullanım (PowerShell, proje klasöründe):
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -Install     # Ollama yoksa kur
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -SkipTest    # "ollama run" testini atla
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -Models qwen2.5:3b,nomic-embed-text
#
# macOS / Linux için: scripts/setup.sh

[CmdletBinding()]
param(
    [switch]$Install,
    [switch]$SkipTest,
    [string[]]$Models = @('llama3.2:3b', 'qwen2.5:3b', 'gemma2:2b', 'nomic-embed-text'),
    [string]$TestModel = 'qwen2.5:3b'
)

$ErrorActionPreference = 'Stop'
$RequiredGB = 7   # 4 model ~5,8 GB + pay
# "-File" ile çağrılınca "-Models a,b" tek metin olarak gelir; virgülden böl
$Models = @($Models | ForEach-Object { $_ -split ',' } | ForEach-Object { $_.Trim() } | Where-Object { $_ })
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

function Info($m) { Write-Host "==> $m" -ForegroundColor Cyan }
function Ok($m)   { Write-Host " [OK] $m" -ForegroundColor Green }
function Warn($m) { Write-Host " [!]  $m" -ForegroundColor Yellow }
function Fail($m) { Write-Host " [X]  $m" -ForegroundColor Red; exit 1 }

function Test-Ollama { [bool](Get-Command ollama -ErrorAction SilentlyContinue) }
function Test-Server {
    try { & ollama list *> $null; return ($LASTEXITCODE -eq 0) } catch { return $false }
}

# ---------------------------------------------------------------- 1. Ollama kurulu mu?
Info 'Ollama kontrol ediliyor'
if (-not (Test-Ollama)) {
    # Kurulu ama bu terminalin PATH'i eski olabilir
    $default = Join-Path $env:LOCALAPPDATA 'Programs\Ollama'
    if (Test-Path (Join-Path $default 'ollama.exe')) { $env:Path = "$default;$env:Path" }
}
if (-not (Test-Ollama)) {
    if ($Install) {
        Info 'Ollama bulunamadı, resmi kurulum script''i çalıştırılıyor'
        Invoke-RestMethod https://ollama.com/install.ps1 | Invoke-Expression
        $env:Path = [Environment]::GetEnvironmentVariable('Path', 'User') + ';' +
                    [Environment]::GetEnvironmentVariable('Path', 'Machine')
        if (-not (Test-Ollama)) { Fail 'Kurulum bitti ama ollama komutu bulunamadı. Yeni bir terminal açıp script''i tekrar çalıştırın.' }
    } else {
        Fail "Ollama kurulu değil. Kurmak için: powershell -ExecutionPolicy Bypass -File scripts\setup.ps1 -Install`n     (veya https://ollama.com/download, ayrıntı: docs\KURULUM.md)"
    }
}
Ok 'ollama komutu bulundu'

# ---------------------------------------------------------------- 2. Sunucu çalışıyor mu?
if (-not (Test-Server)) {
    Warn 'Ollama sunucusu çalışmıyor, başlatılıyor'
    Start-Process -FilePath 'ollama' -ArgumentList 'serve' -WindowStyle Hidden
    for ($i = 0; $i -lt 15 -and -not (Test-Server); $i++) { Start-Sleep -Seconds 1 }
    if (-not (Test-Server)) { Fail 'Sunucu başlatılamadı. Başlat menüsünden Ollama uygulamasını açın, sonra tekrar deneyin.' }
}
$hostUrl = if ($env:OLLAMA_HOST) { $env:OLLAMA_HOST } else { 'http://localhost:11434' }
Ok "Sunucu çalışıyor ($hostUrl)"
Ok ((& ollama --version) | Select-Object -First 1)

# ---------------------------------------------------------------- 3. Disk alanı
$modelDir = if ($env:OLLAMA_MODELS) { $env:OLLAMA_MODELS } else { Join-Path $env:USERPROFILE '.ollama' }
$checkPath = if (Test-Path -LiteralPath $modelDir) { (Resolve-Path -LiteralPath $modelDir).Path } else { $env:USERPROFILE }
$root = [System.IO.Path]::GetPathRoot($checkPath)
$freeGB = [math]::Floor((New-Object System.IO.DriveInfo($root)).AvailableFreeSpace / 1GB)
if ($freeGB -lt $RequiredGB) {
    Warn "Boş alan $freeGB GB, modeller için ~$RequiredGB GB önerilir. İndirme yarıda kalabilir."
} else {
    Ok "Boş alan: $freeGB GB ($root)"
}

# ---------------------------------------------------------------- 4. Modelleri indir
$failed = @()
foreach ($model in $Models) {
    Info "İndiriliyor: $model"
    & ollama pull $model
    if ($LASTEXITCODE -eq 0) { Ok "$model hazır" } else { Warn "$model indirilemedi"; $failed += $model }
}

# ---------------------------------------------------------------- 5. Hızlı test
if (-not $SkipTest) {
    Info "Hızlı test: $TestModel"
    & ollama run $TestModel 'Merhaba! Kendini Türkçe tek bir cümleyle tanıt.'
    if ($LASTEXITCODE -eq 0) { Ok 'Model cevap verdi' }
    else { Warn "Test başarısız. docs\KURULUM.md -> 'Sık karşılaşılan hatalar' bölümüne bakın."; $failed += "test:$TestModel" }
}

# ---------------------------------------------------------------- 6. Özet
Write-Host ''
Info 'Yüklü modeller (ollama list):'
& ollama list
Write-Host ''
if ($failed.Count -gt 0) { Fail ("Sorunlu adımlar: " + ($failed -join ', ')) }
Ok "Kurulum tamam. Yukarıdaki 'ollama list' çıktısını #2 numaralı issue'ya yorum olarak yazın."
