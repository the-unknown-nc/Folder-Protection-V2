#!/bin/bash
# Install the Logbook & Projects application on Kali Linux.
# Creates Desktop/Important, copies the engine into Important/.core and
# generates the launchable files at the top of Important.

set -e

HERE="$(cd "$(dirname "$0")" && pwd)"
HOME_DIR="$(eval echo ~${SUDO_USER:-$USER})"
DESKTOP="$HOME_DIR/Desktop"
IMPORTANT="$DESKTOP/Important"
CORE="$IMPORTANT/.core"

echo "[*] Logbook & Projects installer"

command -v python3 >/dev/null || { echo "[!] python3 is required"; exit 1; }
command -v openssl >/dev/null || { echo "[!] openssl is required"; exit 1; }
python3 -c "import tkinter" 2>/dev/null || {
    echo "[!] tkinter missing. Install it with : sudo apt install python3-tk"
    exit 1
}

echo "[*] Creating $IMPORTANT"
mkdir -p "$DESKTOP" "$CORE" "$HOME_DIR/Documents/Backsave"

echo "[*] Copying engine to $CORE"
cp "$HERE"/core/*.py "$CORE"/
chmod 644 "$CORE"/*.py

echo "[*] Creating the launchable file"
make_launcher() {
    local name="$1" script="$2"
    cat > "$IMPORTANT/$name" <<EOF
#!/bin/bash
exec python3 "\$(dirname "\$0")/.core/$script"
EOF
    chmod +x "$IMPORTANT/$name"
}

make_launcher "MAIN" "main.py"

echo "[*] Creating the current month folder"
python3 - "$IMPORTANT" <<'PYEOF'
import sys, os
sys.path.insert(0, os.path.join(sys.argv[1], ".core"))
import common
common.ensure_month_folder()
print("    month folder:", common.current_month_folder())
PYEOF

echo ""
echo "[+] Installation complete."
echo "    One launchable file in $IMPORTANT :"
echo "      MAIN    - menu that launches CREATE / SELECT / AI / SAVE / ADMIN"
