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

echo "[*] Creating launchable files in Important"
make_launcher() {
    local name="$1" script="$2"
    cat > "$IMPORTANT/$name" <<EOF
#!/bin/bash
exec python3 "\$(dirname "\$0")/.core/$script"
EOF
    chmod +x "$IMPORTANT/$name"
}

make_launcher "AI" "ai_alone.py"
make_launcher "CREATE" "creator.py"
make_launcher "SELECT" "selector.py"
make_launcher "SAVE" "saver.py"
make_launcher "ADMIN" "admin.py"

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
echo "    Launchable files in $IMPORTANT :"
echo "      AI      - standalone assistant (read-only)"
echo "      CREATE  - create logbooks / projects"
echo "      SELECT  - select month and logbook"
echo "      SAVE    - encrypted save to Documents/Backsave"
echo "      ADMIN   - admin panel (decryption, key, restore)"
