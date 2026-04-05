#!/bin/bash
# ── install_mac.sh ──────────────────────────────────────────────────────────
# Installs the native messaging host for "Select → Run in Terminal" on macOS.
# Usage: bash install_mac.sh <your-extension-id>
# ───────────────────────────────────────────────────────────────────────────

set -e

EXTENSION_ID="${1}"
if [ -z "$EXTENSION_ID" ]; then
  echo "Usage: bash install_mac.sh <your-chrome-extension-id>"
  echo "  Find your extension ID at chrome://extensions after loading the unpacked extension."
  exit 1
fi

INSTALL_DIR="/usr/local/lib/run-in-terminal"
HOST_MANIFEST_DIR="$HOME/Library/Application Support/Google/Chrome/NativeMessagingHosts"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "→ Creating install directory: $INSTALL_DIR"
sudo mkdir -p "$INSTALL_DIR"

echo "→ Copying native host script"
sudo cp "$SCRIPT_DIR/run_in_terminal_mac.py" "$INSTALL_DIR/"
sudo chmod +x "$INSTALL_DIR/run_in_terminal_mac.py"

echo "→ Creating native messaging manifest"
mkdir -p "$HOST_MANIFEST_DIR"

cat > "$HOST_MANIFEST_DIR/com.select.runterminal.json" << EOF
{
  "name": "com.select.runterminal",
  "description": "Run selected text in Terminal",
  "path": "$INSTALL_DIR/run_in_terminal_mac.py",
  "type": "stdio",
  "allowed_origins": [
    "chrome-extension://$EXTENSION_ID/"
  ]
}
EOF

echo "→ Verifying Python 3 is available"
if ! command -v python3 &>/dev/null; then
  echo "  ✗ python3 not found. Please install Python 3 (https://python.org)."
  exit 1
fi

echo ""
echo "✓ Installation complete!"
echo "  Extension ID : $EXTENSION_ID"
echo "  Host script  : $INSTALL_DIR/run_in_terminal_mac.py"
echo "  Manifest     : $HOST_MANIFEST_DIR/com.select.runterminal.json"
echo ""
echo "Reload your Chrome extension and try selecting any command on a webpage."