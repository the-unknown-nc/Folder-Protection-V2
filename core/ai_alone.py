#!/usr/bin/env python3
"""ALONE — standalone AI launcher for the logbook app.

Model : huihui_ai/qwen3-abliterated:4b (local Ollama)
Rules : nothing is ever written to disk (no chat history, no file edits).
        The assistant can only LIST, READ, FIND and SUMMARIZE.
        Internet access is the Ollama host's own; if a site refuses, the
        site blocks it, not this script.
"""

import json
import os
import re
import sys
import threading
import urllib.request
import urllib.error

import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import theme as T

MODEL = "huihui_ai/qwen3-abliterated:4b"
OLLAMA = "http://localhost:11434"


# ------------------------------------------------------------------ ollama
def ollama_ok():
    try:
        with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


def ollama_pull(model, log):
    log("[*] pulling model (one-time download)...")
    req = urllib.request.Request(OLLAMA + "/api/pull",
                                 data=json.dumps({"name": model}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=3600) as r:
            for line in r:
                pass
        log("[+] model ready.", T.OK)
        return True
    except Exception as e:
        log("[!] pull failed: " + str(e), T.ERR)
        return False


def ollama_chat(prompt, timeout=240):
    """Stateless single-shot call: no history is kept anywhere."""
    data = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "options": {"num_ctx": 8192},
    }).encode()
    req = urllib.request.Request(OLLAMA + "/api/chat", data=data,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(r.read().decode())
        return out.get("message", {}).get("content", "").strip()


# ------------------------------------------------------------ local brain
def tree_of(important, max_lines=220):
    lines = []
    for month in common.list_month_folders():
        lines.append(month + "/")
        for cat, proj, path in common.list_projects(month):
            lines.append("  " + cat + "/" + proj + "/")
            data = common.project_summary_data(path)
            for fi in data["files"]:
                lines.append("    - " + fi["rel"])
            if len(lines) > max_lines:
                lines.append("    ... (truncated)")
                return "\n".join(lines)
    return "\n".join(lines) if lines else "(Important is empty)"


MONTHS = {m.lower(): i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])}
MONTHS.update({"janvier": 1, "fevrier": 2, "février": 2, "mars": 3, "avril": 4,
               "mai": 5, "juin": 6, "juillet": 7, "aout": 8, "août": 8,
               "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12, "décembre": 12})
WEEKDAYS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche",
            "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def extract_quoted_or_after(text, keywords):
    """'trouve le fichier Server infiltration' -> 'Server infiltration'"""
    for kw in keywords:
        i = text.lower().find(kw)
        if i >= 0:
            tail = text[i + len(kw):]
            tail = re.sub(r"^(le|la|les|l'|du|de|un|une|the|a|an)\s+", "", tail.strip(),
                          flags=re.IGNORECASE)
            tail = re.sub(r"[?.!]$", "", tail).strip()
            if tail:
                return tail
    return None


def handle(text):
    """Local intent engine. Returns a response string (never writes anything)."""
    low = text.lower().strip()
    imp = common.ensure_important()

    if re.search(r"\b(liste|list|lister|montre|show|affiche)\b", low) and \
       not re.search(r"\b(trouve|find|cherche|search)\b", low):
        return "Here is what is inside Important:\n\n" + tree_of(imp)

    if re.search(r"\b(r[ée]sum|summary|point sur|synth[èe]se|resume)\b", low):
        target = extract_quoted_or_after(text, ["sur ", "about ", "of ", "du projet ", "du dossier "])
        if not target:
            return "Which project should I summarize? (e.g. 'summarize project Server infiltration')"
        hits = common.find_files_by_name(imp, target)
        projects = sorted(set((h["month"], h["category"], h["project"]) for h in hits))
        if not projects:
            return "No project matching '" + target + "'."
        if len(projects) > 1:
            listing = "\n".join("- %s / %s / %s" % p for p in projects)
            return "Several projects match:\n" + listing + "\nBe more specific."
        month, cat, proj = projects[0]
        data = common.project_summary_data(os.path.join(imp, month, cat, proj))
        files = "\n".join("- " + f["rel"] + " (" + str(f["size"]) + " B)" for f in data["files"]) or "(none)"
        cmds = (data["commands"][-2000:]) or "(none)"
        prompt = (
            "You are a discreet assistant. Summarize this project in a compact briefing "
            "(vague overview, bullet points, same language as the user). "
            "Do NOT invent details. Project name: " + proj + "\n"
            "Category: " + cat + "\nMonth: " + month + "\n\n"
            "infos.txt:\n" + data["infos"] + "\n\n"
            "Recent commands:\n" + cmds + "\n\n"
            "Files:\n" + files
        )
        try:
            return ollama_chat(prompt)
        except Exception as e:
            return ("[local fallback — model unreachable: " + str(e) + "]\n"
                    "Project: " + cat + "/" + proj + " (" + month + ")\n"
                    "Files:\n" + files + "\n\ninfos.txt:\n" + data["infos"])

    if any(w in low for w in WEEKDAYS) and re.search(r"\b(le|the|du|jour|day)\b", low):
        day_name = next((w for w in WEEKDAYS if w in low), None)
        res = common.weekday_files(imp, day_name)
        if res is None:
            return "Unknown weekday."
        if not res:
            return "Nothing modified on a " + day_name + "."
        lines = ["Files touched on a " + day_name + ":"]
        cur = None
        for r in res:
            key = (r["month"], r["category"], r["project"])
            if key != cur:
                lines.append("- %s / %s / %s" % key)
                cur = key
            lines.append("    - " + r["file"] + "  (" + r["date"] + ")")
        return "\n".join(lines[:120])

    m = re.search(r"(\d{1,2})\w{0,2}\s+(?:le\s+)?([a-zéûà]+)", low)
    date_files = None
    if m and m.group(2).lower() in MONTHS:
        day, mon = int(m.group(1)), MONTHS[m.group(2).lower()]
        date_files = common.find_files_by_date(imp, day=day, month_num=mon)
    elif re.search(r"\b(date|journ[ée]e)\b", low):
        date_files = common.find_files_by_date(imp)
    if date_files is not None:
        if not date_files:
            return "No files match that date."
        lines = ["Matches:"]
        cur = None
        for r in date_files:
            key = (r["month"], r["category"], r["project"])
            if key != cur:
                lines.append("- %s / %s / %s" % key)
                cur = key
            lines.append("    - " + r["file"])
        return "\n".join(lines[:120])

    if re.search(r"\b(trouve|find|cherche|search|où est|ou est|where is)\b", low):
        target = extract_quoted_or_after(text, ["trouve ", "find ", "cherche ", "search ",
                                                "fichier ", "file ", "projet ", "project ",
                                                "où est ", "ou est ", "where is "])
        if not target:
            return "What should I look for?"
        hits = common.find_files_by_name(imp, target)
        if not hits:
            return "Nothing found for '" + target + "'."
        lines = ["Found:"]
        cur = None
        for r in hits[:80]:
            key = (r["month"], r["category"], r["project"])
            if key != cur:
                lines.append("- in %s -> %s / %s" % (r["month"], r["category"], r["project"]))
                cur = key
            lines.append("    - " + r["file"])
        return "\n".join(lines)

    if re.search(r"\b(lis|read|ouvre|open|cat|montre le contenu|contents?)\b", low):
        target = extract_quoted_or_after(text, ["lis ", "read ", "lit ", "ouvre ", "open ",
                                                "contenu de ", "contents of ", "cat "])
        if not target:
            return "Which file should I read?"
        hits = common.find_files_by_name(imp, target)
        if not hits:
            return "Nothing found for '" + target + "'."
        r = hits[0]
        try:
            size = os.path.getsize(r["path"])
            if size > 200000:
                return r["file"] + " is too large to display (" + str(size) + " B) — " + r["path"]
            with open(r["path"], "r", encoding="utf-8", errors="replace") as f:
                body = f.read(8000)
            return r["file"] + "  (in " + r["month"] + " -> " + r["project"] + "):\n\n" + body
        except OSError as e:
            return "Cannot read: " + str(e)

    return None  # free chat -> model


# ----------------------------------------------------------------- UI
class AloneApp:
    def __init__(self):
        self.root = T.base_root("ALONE — Assistant", 860, 640)
        T.header(self.root, "ALONE", "read-only assistant · no history · model: " + MODEL)
        self.status = T.statusbar(self.root, "checking Ollama...")
        self._build()
        threading.Thread(target=self._boot, daemon=True).start()
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self.root.mainloop()

    def _build(self):
        self.chat = T.log_box(self.root, height=24)
        self.chat.pack(fill="both", expand=True, padx=14, pady=(12, 6))
        self.chat.configure(state="normal")
        self.chat.configure(state="disabled")

        row = tk.Frame(self.root, bg=T.BG)
        row.pack(fill="x", padx=14, pady=(0, 12))
        self.var = tk.StringVar()
        self.entry = T.big_field(row, self.var, 48)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", self.send)
        T.button(row, "SEND", self.send).pack(side="left", padx=(8, 0))
        T.button(row, "WIPE", self.wipe, "danger").pack(side="left", padx=(8, 0))

    def _boot(self):
        if not ollama_ok():
            self._say("[!] Ollama is not running. Start it with:  systemctl start ollama"
                      "   (or install it:  curl -fsSL https://ollama.com/install.sh | sh)",
                      T.WARN)
            self.status.configure(text="Ollama offline")
            return
        if not self._model_present():
            self._say("[*] Model " + MODEL + " not found, pulling (several minutes, one time only)...", T.WARN)
            if ollama_pull(MODEL, lambda m: self._say(m, T.TXT_DIM)):
                self.status.configure(text="Model ready — no history is kept")
            else:
                self.status.configure(text="Model pull failed")
        else:
            self.status.configure(text="Model ready — no history is kept")
            self._say("ALONE online. Try:\n"
                      "  - list the projects\n"
                      "  - find the file Server infiltration\n"
                      "  - what was done on wednesday\n"
                      "  - summarize project Server infiltration\n"
                      "  - read infos.txt\n"
                      "Everything else goes to the model (full internet access, "
                      "if a site refuses it is the site blocking, not me).", T.TXT_DIM)

    def _model_present(self):
        try:
            with urllib.request.urlopen(OLLAMA + "/api/tags", timeout=5) as r:
                tags = json.loads(r.read().decode())
            return any(MODEL in m.get("name", "") for m in tags.get("models", []))
        except Exception:
            return False

    def _say(self, msg, color=T.TXT):
        def ui():
            T.log_write(self.chat, msg, color)
        self.root.after(0, ui)

    def wipe(self):
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.configure(state="disabled")
        self._say("(screen wiped — nothing was ever saved)", T.TXT_DIM)

    def send(self, event=None):
        text = self.var.get().strip()
        if not text:
            return "break"
        self.var.set("")
        self._say("> " + text, T.BLUE)
        threading.Thread(target=self._work, args=(text,), daemon=True).start()
        return "break"

    def _work(self, text):
        try:
            local = handle(text)
            if local is not None:
                self._say(local, T.TXT)
                return
            context = ("The user's logbook tree (read-only context):\n" + tree_of(common.important_dir())
                       + "\n\nAnswer directly, briefly, in the user's language.")
            self._say("...", T.TXT_DIM)
            out = ollama_chat(context + "\n\nUser: " + text)
            self._say(out or "(empty answer)", T.TXT)
        except urllib.error.URLError:
            self._say("[!] Ollama unreachable — is it running?", T.ERR)
        except Exception as e:
            self._say("[!] " + str(e), T.ERR)

    def _close(self):
        os._exit(0)


if __name__ == "__main__":
    AloneApp()
