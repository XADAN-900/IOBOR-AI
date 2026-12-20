#!/bin/sh
# IOBOR AI installer for macOS and Linux
#   curl -fsSL <site>/install.sh | sh
# Optional: IOBOR_URL=<site> (where iobor.zip is downloaded from)
set -e

DEFAULT_URL="https://raw.githubusercontent.com/XADAN-900/IOBOR-AI/main"
BASE="${IOBOR_URL:-$DEFAULT_URL}"
BASE="${BASE%/}"
SELF_DIR="$(cd "$(dirname "$0")" 2>/dev/null && pwd)"
ZIP_LOCAL="${IOBOR_ZIP:-}"
[ -z "$ZIP_LOCAL" ] && [ -f "$SELF_DIR/iobor.zip" ] && ZIP_LOCAL="$SELF_DIR/iobor.zip"
[ -z "$BASE" ] && [ -z "$ZIP_LOCAL" ] && { echo "IOBOR AI: put iobor.zip next to install.sh, or use the command from the download page."; exit 1; }

HOME_DIR="${IOBOR_HOME:-$HOME/.iobor-ai}"
APP="$HOME_DIR/app"
OS="$(uname -s)"

say() { printf '\033[38;5;75m%s\033[0m\n' "$*"; }
need() { command -v "$1" >/dev/null 2>&1; }

say "  IOBOR AI installer"
say "  ------------------"

# ---- Python 3.10-3.13
PY=""
for v in python3.12 python3.11 python3.13 python3.10 python3; do
  if need "$v" && "$v" -c 'import sys; sys.exit(0 if (3,10)<=sys.version_info[:2]<=(3,13) else 1)' 2>/dev/null; then PY="$v"; break; fi
done
USE_UV=""
if [ -z "$PY" ]; then
  # No Python on this computer: get a private one with uv (no admin rights, nothing to install by hand)
  say "  Setting up Python..."
  need uv || { curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null; }
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
  need uv || { echo "  Could not set up Python. Check your internet connection and run the command again."; exit 1; }
  USE_UV=1
fi

# ---- download + unpack (keeps .venv and your data on updates)
say "  Downloading..."
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
if [ -n "$ZIP_LOCAL" ]; then cp "$ZIP_LOCAL" "$TMP/iobor.zip"; else curl -fsSL "$BASE/iobor.zip" -o "$TMP/iobor.zip"; fi
mkdir -p "$APP"
if [ -n "$USE_UV" ]; then uv venv --seed --python 3.12 "$APP/.venv" >/dev/null && PY="$APP/.venv/bin/python"; fi
"$PY" - "$TMP/iobor.zip" "$APP" <<'PYE'
import sys, zipfile
zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])
PYE
chmod +x "$APP/IOBOR.sh"

# ---- `iobor` command
BIN="$HOME/.local/bin"; mkdir -p "$BIN"
printf '#!/bin/sh\nexec "%s/IOBOR.sh" "$@"\n' "$APP" > "$BIN/iobor"
chmod +x "$BIN/iobor"
case ":$PATH:" in *":$BIN:"*) ;; *)
  for rc in "$HOME/.zshrc" "$HOME/.bashrc" "$HOME/.profile"; do
    [ -f "$rc" ] && ! grep -q '.local/bin' "$rc" 2>/dev/null && echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$rc"
  done ;;
esac

# ---- desktop icon with the logo
if [ "$OS" = "Darwin" ]; then
  A="$HOME/Applications/IOBOR AI.app"
  rm -rf "$A"; mkdir -p "$A/Contents/MacOS" "$A/Contents/Resources"
  cp "$APP/assets/iobor.icns" "$A/Contents/Resources/iobor.icns"
  cat > "$A/Contents/Info.plist" <<'PL'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>IOBOR AI</string>
<key>CFBundleDisplayName</key><string>IOBOR AI</string>
<key>CFBundleIdentifier</key><string>ai.iobor.app</string>
<key>CFBundleExecutable</key><string>iobor-launch</string>
<key>CFBundleIconFile</key><string>iobor</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>LSUIElement</key><false/>
</dict></plist>
PL
  cat > "$A/Contents/MacOS/iobor-launch" <<LA
#!/bin/sh
osascript -e 'tell application "Terminal" to activate' -e 'tell application "Terminal" to do script "clear; \"$APP/IOBOR.sh\""'
LA
  chmod +x "$A/Contents/MacOS/iobor-launch"
  rm -rf "$HOME/Desktop/IOBOR AI.app"; cp -R "$A" "$HOME/Desktop/IOBOR AI.app" 2>/dev/null || true
  say "  Desktop icon created: IOBOR AI"
else
  mkdir -p "$HOME/.local/share/applications" "$HOME/.local/share/icons"
  cp "$APP/assets/logo256.png" "$HOME/.local/share/icons/iobor-ai.png"
  D="$HOME/.local/share/applications/iobor-ai.desktop"
  cat > "$D" <<DE
[Desktop Entry]
Type=Application
Name=IOBOR AI
Comment=AI that thinks by moonlight
Exec=$APP/IOBOR.sh
Icon=$HOME/.local/share/icons/iobor-ai.png
Terminal=true
Categories=Utility;
DE
  chmod +x "$D"
  DESK="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
  if [ -d "$DESK" ]; then
    cp "$D" "$DESK/IOBOR AI.desktop"; chmod +x "$DESK/IOBOR AI.desktop"
    need gio && gio set "$DESK/IOBOR AI.desktop" metadata::trusted true 2>/dev/null || true
    say "  Desktop icon created: IOBOR AI"
  fi
fi

[ -n "$IOBOR_NO_START" ] && { say "  Installed. Type: iobor"; exit 0; }
say "  Installed. Starting IOBOR AI..."
echo
export PATH="$BIN:$PATH"
if [ -t 0 ]; then exec "$APP/IOBOR.sh"; else exec "$APP/IOBOR.sh" </dev/tty; fi
