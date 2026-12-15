#!/usr/bin/env bash
set -e
cat << 'ART'

[38;2;255;105;75m    ██      ██
[38;2;255;72;52m    ██████████
[38;2;245;42;38m    ██  ██  ██
[38;2;220;24;32m  ██████████████
[38;2;185;16;28m    ██████████
[38;2;145;10;22m    ██      ██[0m

  KERYKON — Pocket Autonomous AI Agent
ART

echo ""
echo "[1/3] Checking Python & installing httpx..."
command -v python3 >/dev/null || { echo "Install Python 3.10+ first."; exit 1; }
python3 -m pip install -q --upgrade httpx

DIR="$HOME/kerykon"
if [ -d "$DIR/.git" ]; then
  echo "[2/3] Updating $DIR..."
  git -C "$DIR" pull -q
else
  echo "[2/3] Cloning rezuca/kerykon..."
  git clone -q https://github.com/rezuca/kerykon.git "$DIR"
fi

echo "[3/3] Linking kerykon command..."
BIN_DIR="${PREFIX:-$HOME/.local}/bin"
mkdir -p "$BIN_DIR"
cat << LAUNCH > "$BIN_DIR/kerykon"
#!/usr/bin/env bash
PYTHONPATH="$DIR" exec python3 -m kerykon.cli "\$@"
LAUNCH
chmod +x "$BIN_DIR/kerykon"

echo ""
if [ -e /dev/tty ]; then
  "$BIN_DIR/kerykon" onboard </dev/tty
else
  echo "Installed! Run: kerykon onboard"
fi
