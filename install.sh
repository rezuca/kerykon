#!/usr/bin/env bash
set -e
printf "\n  \033[38;2;59;68;255m  ██      ██  \033[0m\n  \033[38;2;96;76;255m  ██████████  \033[0m\n  \033[38;2;130;86;255m  ██  ██  ██  \033[0m\n  \033[38;2;164;98;255m██████████████\033[0m\n  \033[38;2;196;112;255m  ██████████  \033[0m\n  \033[38;2;226;128;255m  ██      ██  \033[0m\n\n  \033[1;38;2;96;110;255mKerykon Installer\033[0m\n\n"
ok() { printf "  \033[38;2;80;220;140m✓\033[0m %s\n" "$1"; }
OS=$(uname -s | tr '[:upper:]' '[:lower:]'); [ -n "${TERMUX_VERSION:-}" ] && OS="termux"
ok "Detected: $OS"
ok "Python $(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:3])))') found"
ok "Git already installed"
DIR="${KERYKON_DIR:-$HOME/kerykon}"
[ -d "$DIR/.git" ] && { git -C "$DIR" pull --quiet origin main || true; ok "Updated $DIR"; } || { git clone --quiet https://github.com/rezuca/kerykon.git "$DIR"; ok "Cloned into $DIR"; }
python3 -c "import httpx" >/dev/null 2>&1 || pip install --quiet httpx
ok "httpx dependency ready"
BIN="${PREFIX:-/usr/local}/bin"; mkdir -p "$BIN"
printf '#!/usr/bin/env bash\nPYTHONPATH="%s" exec python3 -m kerykon.cli "$@"\n' "$DIR" > "$BIN/kerykon"
chmod +x "$BIN/kerykon"; ok "Installed command: kerykon\n"
[ -t 0 ] && exec "$BIN/kerykon" onboard
