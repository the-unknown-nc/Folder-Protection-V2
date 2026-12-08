#!/usr/bin/env python3
"""MAIN - the single launchable file. Lives at the top of the Important
folder (or next to core/ in the repository) and opens the dark menu that
spawns SELECT / CREATE / AI / SAVE / ADMIN. Run it with: python3 main.py"""

import os
import subprocess
import sys
import tkinter as tk

HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.isfile(os.path.join(HERE, "common.py")):
    CORE = HERE
elif os.path.isdir(os.path.join(HERE, ".core")):
    CORE = os.path.join(HERE, ".core")
elif os.path.isdir(os.path.join(HERE, "core")):
    CORE = os.path.join(HERE, "core")
else:
    sys.exit("Core engine not found next to main.py (expected core/ or .core).")
sys.path.insert(0, CORE)

import common
import theme

APPS = [
    ("SELECT", "Open a month and pick your logbook", "selector.py", "blue"),
    ("CREATE", "New logbook, attachments, commands", "creator.py", "blue"),
    ("AI", "Standalone assistant (read-only)", "ai_alone.py", "ghost"),
    ("SAVE", "Encrypted save to Documents/Backsave", "saver.py", "ok"),
    ("ADMIN", "Decrypt, randomize key, restore", "admin.py", "danger"),
]


def launch(script):
    subprocess.Popen([sys.executable, os.path.join(CORE, script)],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    common.ensure_month_folder()
    root = theme.base_root("MAIN MENU", 520, 470)
    theme.header(root, "LOGBOOK & PROJECTS", common.current_month_folder())

    body = tk.Frame(root, bg=theme.BG)
    body.pack(fill="both", expand=True)
    theme.label(body, "WHAT DO YOU WANT TO LAUNCH ?", size=10,
                color=theme.TXT_DIM).pack(pady=(18, 8))

    for name, desc, script, kind in APPS:
        row = tk.Frame(body, bg=theme.PANEL, highlightthickness=1,
                       highlightbackground=theme.BORDER)
        row.pack(fill="x", padx=60, pady=5, ipady=4)
        tk.Label(row, text=name, bg=theme.PANEL, fg=theme.TXT,
                 font=("Consolas", 12, "bold"), width=8,
                 anchor="w").pack(side="left", padx=(14, 4))
        tk.Label(row, text=desc, bg=theme.PANEL, fg=theme.TXT_DIM,
                 font=("Segoe UI", 9), anchor="w").pack(side="left",
                                                        fill="x", expand=True)
        theme.button(row, "RUN", lambda s=script: launch(s),
                     kind=kind).pack(side="right", padx=10)

    theme.label(body, "Month folder ready : " + common.current_month_folder(),
                size=8, color=theme.TXT_DIM).pack(side="bottom", pady=10)
    root.mainloop()


if __name__ == "__main__":
    main()
