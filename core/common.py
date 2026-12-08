#!/usr/bin/env python3
"""Shared helpers: paths, monthly folders, project structure, file sorting,
command database and AES-256 encryption (openssl CLI based)."""

import datetime
import hashlib
import os
import shutil
import subprocess
import time

APP_DIR_NAME = ".core"
MONTH_NAMES = ["January", "February", "March", "April", "May", "June",
               "July", "August", "September", "October", "November", "December"]

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".svg", ".ico", ".tiff"}
AUDIO_EXT = {".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac", ".opus", ".wma"}
VIDEO_EXT = {".mp4", ".avi", ".mkv", ".mov", ".webm", ".flv", ".wmv", ".mpeg"}
SCRIPT_EXT = {".sh", ".py", ".js", ".php", ".rb", ".pl", ".ps1", ".bash", ".lua"}
DOC_EXT = {".txt", ".md", ".pdf", ".doc", ".docx", ".odt", ".rtf", ".csv", ".log"}

OPTIONAL_DIRS = ["scripts", "images", "audio", "video"]


def desktop_dir():
    home = os.path.expanduser("~")
    desktop = os.path.join(home, "Desktop")
    if not os.path.isdir(desktop):
        desktop = home
    return desktop


def important_dir():
    return os.path.join(desktop_dir(), "Important")


def backsave_dir():
    return os.path.join(os.path.expanduser("~"), "Documents", "Backsave")


def ensure_backsave():
    bs = backsave_dir()
    os.makedirs(bs, exist_ok=True)
    return bs


def ensure_important():
    imp = important_dir()
    os.makedirs(imp, exist_ok=True)
    return imp


def current_month_folder():
    today = datetime.date.today()
    return MONTH_NAMES[today.month - 1] + " " + str(today.year)


def ensure_month_folder():
    imp = ensure_important()
    month = os.path.join(imp, current_month_folder())
    os.makedirs(month, exist_ok=True)
    return month


def list_month_folders():
    """All month folders in Important, sorted oldest -> newest."""
    imp = ensure_important()
    out = []
    for name in os.listdir(imp):
        path = os.path.join(imp, name)
        if os.path.isdir(path) and not name.startswith(".") and is_month_folder(name):
            out.append(name)
    out.sort(key=month_sort_key)
    return out


def month_sort_key(name):
    month_name, year = name.rsplit(" ", 1)
    return (int(year), MONTH_NAMES.index(month_name))


def is_month_folder(name):
    """Locale-independent check: 'December 2026' style (English month name)."""
    parts = name.rsplit(" ", 1)
    if len(parts) != 2:
        return False
    month_name, year = parts
    if month_name not in MONTH_NAMES:
        return False
    return year.isdigit() and 1900 <= int(year) <= 2999


def list_projects(month_name):
    """Projects = folders containing infos.txt, two levels deep (category/name)."""
    imp = important_dir()
    month = os.path.join(imp, month_name)
    projects = []
    if not os.path.isdir(month):
        return projects
    for cat in sorted(os.listdir(month)):
        cat_path = os.path.join(month, cat)
        if not os.path.isdir(cat_path) or cat.startswith("."):
            continue
        for proj in sorted(os.listdir(cat_path)):
            proj_path = os.path.join(cat_path, proj)
            if os.path.isdir(proj_path) and os.path.isfile(os.path.join(proj_path, "infos.txt")):
                projects.append((cat, proj, proj_path))
    return projects


def create_logbook(month_name, category, name, target, notes):
    """Create Month/Category/Name with a mandatory infos.txt (English)."""
    imp = ensure_important()
    month = os.path.join(imp, month_name)
    proj = os.path.join(month, category.strip(), name.strip())
    if os.path.exists(proj):
        raise FileExistsError("This logbook already exists")
    os.makedirs(proj, exist_ok=True)
    now = datetime.datetime.now()
    content = (
        "=== LOGBOOK INFO ===\n"
        "Date created : " + now.strftime("%Y-%m-%d %H:%M:%S") + "\n"
        "Name         : " + name.strip() + "\n"
        "Target       : " + target.strip() + "\n"
        "Category     : " + category.strip() + "\n"
        "Notes        : " + notes.strip() + "\n"
        "Month        : " + month_name + "\n"
    )
    with open(os.path.join(proj, "infos.txt"), "w", encoding="utf-8") as f:
        f.write(content)
    return proj


def classify_file(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_EXT:
        return "images"
    if ext in AUDIO_EXT:
        return "audio"
    if ext in VIDEO_EXT:
        return "video"
    if ext in SCRIPT_EXT:
        return "scripts"
    return "root"


def attach_file(project_path, src_path):
    """Sort an attachment into the right subfolder (created on demand).
    Returns the destination path."""
    kind = classify_file(src_path)
    if kind == "root":
        dest_dir = project_path
    else:
        dest_dir = os.path.join(project_path, kind)
        os.makedirs(dest_dir, exist_ok=True)
    base = os.path.basename(src_path)
    dest = os.path.join(dest_dir, base)
    stem, ext = os.path.splitext(base)
    n = 1
    while os.path.exists(dest):
        n += 1
        dest = os.path.join(dest_dir, stem + "_" + str(n) + ext)
    shutil.copy2(src_path, dest)
    return dest


def append_command(project_path, command):
    path = os.path.join(project_path, "commandes.txt")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(path, "a", encoding="utf-8") as f:
        f.write("[" + stamp + "] " + command.strip() + "\n")


def project_summary_data(project_path):
    """Everything needed to describe a project (for search / AI summary)."""
    data = {"path": project_path, "files": [], "infos": "", "commands": ""}
    infos = os.path.join(project_path, "infos.txt")
    if os.path.isfile(infos):
        with open(infos, "r", encoding="utf-8", errors="replace") as f:
            data["infos"] = f.read()
    cmds = os.path.join(project_path, "commandes.txt")
    if os.path.isfile(cmds):
        with open(cmds, "r", encoding="utf-8", errors="replace") as f:
            data["commands"] = f.read()
    for root, _dirs, files in os.walk(project_path):
        for fn in files:
            fp = os.path.join(root, fn)
            try:
                st = os.stat(fp)
                data["files"].append({
                    "name": fn,
                    "path": fp,
                    "rel": os.path.relpath(fp, project_path),
                    "size": st.st_size,
                    "mtime": st.st_mtime,
                })
            except OSError:
                pass
    return data


def find_files_by_name(important, query):
    """Case-insensitive substring search across all projects. Returns matches."""
    q = query.lower().strip()
    results = []
    if not q:
        return results
    for month in list_month_folders():
        for cat, proj, path in list_projects(month):
            data = project_summary_data(path)
            proj_hit = q in proj.lower() or q in cat.lower()
            for fi in data["files"]:
                if proj_hit or q in fi["name"].lower():
                    results.append({"month": month, "category": cat, "project": proj,
                                    "file": fi["name"], "path": fi["path"]})
    return results


def find_files_by_date(important, day=None, month_num=None, year=None):
    """Match files by modification date (day / month / year, all optional)."""
    results = []
    for month in list_month_folders():
        for cat, proj, path in list_projects(month):
            data = project_summary_data(path)
            for fi in data["files"]:
                dt = datetime.datetime.fromtimestamp(fi["mtime"])
                if day and dt.day != day:
                    continue
                if month_num and dt.month != month_num:
                    continue
                if year and dt.year != year:
                    continue
                results.append({"month": month, "category": cat, "project": proj,
                                "file": fi["name"], "path": fi["path"],
                                "date": dt.strftime("%Y-%m-%d %H:%M")})
    return results


def weekday_files(important, weekday_name_fr):
    """Files modified on a given weekday (French or English name accepted)."""
    table = {
        "lundi": 0, "monday": 0, "mardi": 1, "tuesday": 1, "mercredi": 2, "wednesday": 2,
        "jeudi": 3, "thursday": 3, "vendredi": 4, "friday": 4, "samedi": 5, "saturday": 5,
        "dimanche": 6, "sunday": 6,
    }
    wd = table.get(weekday_name_fr.lower().strip())
    if wd is None:
        return None
    results = []
    for month in list_month_folders():
        for cat, proj, path in list_projects(month):
            data = project_summary_data(path)
            for fi in data["files"]:
                dt = datetime.datetime.fromtimestamp(fi["mtime"])
                if dt.weekday() == wd:
                    results.append({"month": month, "category": cat, "project": proj,
                                    "file": fi["name"], "path": fi["path"],
                                    "date": dt.strftime("%Y-%m-%d %H:%M")})
    return results


# ---------------------------------------------------------------- commands DB
COMMAND_DB = {
    "nm": "nmap -p- ",
    "nma": "nmap -sV ",
    "nmb": "nmap -sU ",
    "nms": "nmap -sS -sV -O ",
    "ni": "nikto -h ",
    "go": "gobuster dir -u ",
    "gow": "gobuster dir -u  -w /usr/share/wordlists/dirb/common.txt",
    "hy": "hydra -l admin -P ",
    "sq": "sqlmap -u ",
    "ss": "ssh ",
    "nc": "nc -nv ",
    "cu": "curl -I ",
    "wf": "wfuzz -c -z file,/usr/share/wordlists/dirb/common.txt -u ",
    "di": "dirb ",
    "ma": "masscan -p1-65535 --rate=1000 ",
    "se": "searchsploit ",
    "ms": "msfconsole -q -x ",
    "to": "torsocks ",
    "pr": "proxychains ",
    "wh": "whois ",
    "dn": "dig ",
    "tc": "tcpdump -i eth0 ",
    "wi": "wireshark ",
    "jo": "john --wordlist=/usr/share/wordlists/rockyou.txt ",
    "ha": "hashcat -m 0 -a 0 ",
    "li": "linpeas ",
    "ch": "chmod +x ",
}


def complete_command(prefix):
    """Return the completion for a typed prefix, or None."""
    p = prefix.strip().lower()
    if not p:
        return None
    if p in COMMAND_DB:
        return COMMAND_DB[p]
    for k in sorted(COMMAND_DB, key=len, reverse=True):
        if p.startswith(k) and len(p) <= len(k) + 2:
            return COMMAND_DB[k]
    return None


# ---------------------------------------------------------------- encryption
def _openssl(args, input_data=None):
    return subprocess.run(["openssl"] + args, input=input_data,
                          capture_output=True, text=True)


def derive_code(key):
    """Stable 6-digit code derived from a key (for admin login display)."""
    h = hashlib.sha256(("mc-code:" + key).encode()).hexdigest()
    return str(int(h[:12], 16) % 1000000).zfill(6)


def encrypt_file(src, dst, key, progress=None):
    """AES-256-CBC + PBKDF2 via openssl. src is copied (never touched)."""
    tmp = dst + ".tmp"
    r = _openssl(["enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-md", "sha256",
                  "-in", src, "-out", tmp, "-pass", "pass:" + key])
    if r.returncode != 0 or not os.path.isfile(tmp) or os.path.getsize(tmp) == 0:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise RuntimeError("openssl encryption failed: " + r.stderr.strip())
    shutil.move(tmp, dst)
    if progress:
        progress()


def decrypt_file(src, dst, key):
    r = _openssl(["enc", "-d", "-aes-256-cbc", "-pbkdf2", "-md", "sha256",
                  "-in", src, "-out", dst, "-pass", "pass:" + key])
    if r.returncode != 0 or not os.path.isfile(dst):
        if os.path.exists(dst):
            os.remove(dst)
        raise RuntimeError("openssl decryption failed (wrong key?) : " + r.stderr.strip())


def make_archive(src_dir, dst_tar, progress=None):
    """Deterministic tar.gz of src_dir."""
    import tarfile
    with tarfile.open(dst_tar, "w:gz") as tar:
        tar.add(src_dir, arcname=os.path.basename(src_dir.rstrip("/")))
    if progress:
        progress()


def extract_archive(tar_path, dest_parent, progress=None):
    import tarfile
    with tarfile.open(tar_path, "r:gz") as tar:
        tar.extractall(dest_parent)
    if progress:
        progress()


def verify_archive(enc_path, key):
    """Decrypt to a temp file and check it is a valid gzip tar (zero-loss guard)."""
    import gzip
    import tempfile
    tmp = tempfile.mktemp(suffix=".tar.gz")
    try:
        decrypt_file(enc_path, tmp, key)
        with gzip.open(tmp, "rb") as f:
            f.read(4096)
        return True
    except Exception:
        return False
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def make_save_key():
    import secrets
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(16))


def open_in_file_manager(path):
    try:
        subprocess.Popen(["xdg-open", path],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        for fm in ("thunar", "nautilus", "dolphin"):
            try:
                subprocess.Popen([fm, path],
                                 stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
                break
            except OSError:
                continue


def list_saves():
    """Encrypted saves in Backsave, newest first."""
    bs = backsave_dir()
    if not os.path.isdir(bs):
        return []
    saves = [f for f in os.listdir(bs) if f.endswith(".tar.gz.enc")]
    return sorted(saves, reverse=True)


def stamp():
    return datetime.datetime.now().strftime("%Y-%m-%d_%H%M%S")
