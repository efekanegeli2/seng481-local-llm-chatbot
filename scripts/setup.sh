#!/usr/bin/env bash
# Ollama kurulum kontrolü + proje modellerini indirme (macOS / Linux). Görev: #2
#
# Kullanım:
#   bash scripts/setup.sh                 # kontrol et, modelleri indir, hızlı test yap
#   bash scripts/setup.sh --install       # Ollama yoksa resmi script ile kur
#   bash scripts/setup.sh --skip-test     # sondaki "ollama run" testini atla
#   MODELS="qwen2.5:3b nomic-embed-text" bash scripts/setup.sh   # sadece bu modeller
#
# Windows için: scripts/setup.ps1

set -euo pipefail

DEFAULT_MODELS="llama3.2:3b qwen2.5:3b gemma2:2b nomic-embed-text"
MODELS="${MODELS:-$DEFAULT_MODELS}"
TEST_MODEL="${TEST_MODEL:-qwen2.5:3b}"
REQUIRED_GB=7   # 4 model ~5,8 GB + pay

INSTALL=0
SKIP_TEST=0
for arg in "$@"; do
  case "$arg" in
    --install)   INSTALL=1 ;;
    --skip-test) SKIP_TEST=1 ;;
    -h|--help)   sed -n '2,10p' "$0"; exit 0 ;;
    *) echo "Bilinmeyen seçenek: $arg (yardım: --help)" >&2; exit 2 ;;
  esac
done

info() { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
ok()   { printf '\033[1;32m ✓\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m !\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31m ✗\033[0m %s\n' "$*" >&2; exit 1; }

# ---------------------------------------------------------------- 1. Ollama kurulu mu?
info "Ollama kontrol ediliyor"
if ! command -v ollama >/dev/null 2>&1; then
  if [ "$INSTALL" -eq 1 ]; then
    info "Ollama bulunamadı, resmi kurulum script'i çalıştırılıyor"
    curl -fsSL https://ollama.com/install.sh | sh
  else
    fail "Ollama kurulu değil. Kurmak için: bash scripts/setup.sh --install
   (veya https://ollama.com/download adresinden indirin, ayrıntı: docs/KURULUM.md)"
  fi
fi
ok "$(ollama --version 2>/dev/null | head -n1)"

# ---------------------------------------------------------------- 2. Sunucu çalışıyor mu?
server_up() { ollama list >/dev/null 2>&1; }

if ! server_up; then
  warn "Ollama sunucusu çalışmıyor, başlatılıyor"
  if [ "$(uname)" = "Darwin" ] && [ -d "/Applications/Ollama.app" ]; then
    open -a Ollama
  else
    nohup ollama serve >/tmp/ollama-serve.log 2>&1 &
  fi
  for _ in $(seq 1 15); do server_up && break; sleep 1; done
  server_up || fail "Sunucu başlatılamadı. Ollama uygulamasını açın ya da başka bir terminalde 'ollama serve' çalıştırın."
fi
ok "Sunucu çalışıyor (${OLLAMA_HOST:-http://localhost:11434})"

# ---------------------------------------------------------------- 3. Disk alanı
MODEL_DIR="${OLLAMA_MODELS:-$HOME/.ollama}"
CHECK_DIR="$MODEL_DIR"; [ -d "$CHECK_DIR" ] || CHECK_DIR="$HOME"
FREE_GB=$(df -Pk "$CHECK_DIR" | awk 'NR==2 {printf "%d", $4/1024/1024}')
if [ "$FREE_GB" -lt "$REQUIRED_GB" ]; then
  warn "Boş alan ${FREE_GB} GB, modeller için ~${REQUIRED_GB} GB önerilir. İndirme yarıda kalabilir."
else
  ok "Boş alan: ${FREE_GB} GB"
fi

# ---------------------------------------------------------------- 4. Modelleri indir
FAILED=()
for model in $MODELS; do
  info "İndiriliyor: $model"
  if ollama pull "$model"; then
    ok "$model hazır"
  else
    warn "$model indirilemedi"
    FAILED+=("$model")
  fi
done

# ---------------------------------------------------------------- 5. Hızlı test
if [ "$SKIP_TEST" -eq 0 ]; then
  info "Hızlı test: $TEST_MODEL"
  if ollama run "$TEST_MODEL" "Merhaba! Kendini Türkçe tek bir cümleyle tanıt."; then
    ok "Model cevap verdi"
  else
    warn "Test başarısız. docs/KURULUM.md → 'Sık karşılaşılan hatalar' bölümüne bakın."
    FAILED+=("test:$TEST_MODEL")
  fi
fi

# ---------------------------------------------------------------- 6. Özet
echo
info "Yüklü modeller (ollama list):"
ollama list
echo
if [ "${#FAILED[@]}" -gt 0 ]; then
  fail "Sorunlu adımlar: ${FAILED[*]}"
fi
ok "Kurulum tamam. Yukarıdaki 'ollama list' çıktısını #2 numaralı issue'ya yorum olarak yazın."
