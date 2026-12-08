#!/usr/bin/env python3
"""SELECT — pick month + logbook, reopen it, attach more files,
add commands. Recommends the last touched project."""

import os
import subprocess
import sys
import time
import tkinter as tk
from tkinter import filedialog

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import theme as T

STATE_FILE = os.path.join(os.path.expanduser("~"), ".config", "logbook_state.txt")


def last_project():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            p = f.read().strip()
        if p and os.path.isdir(p):
            return p
    except OSError:
        pass
    return None


def remember_project(path):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        f.write(path)


def open_folder(path):
    for cmd in (["xdg-open", path], ["thunar", path], ["nautilus", path], ["dolphin", path]):
        try:
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except OSError:
            continue
    return False


class SelectorApp:
    def __init__(self):
        self.root = T.base_root("Logbook Selector", 920, 620)
        T.header(self.root, "SELECT LOGBOOK", "Pick a month and a logbook")
        self.status = T.statusbar(self.root, "Ready")
        self.project = None
        common.ensure_month_folder()
        self._build()
        self.refresh_months()
        self._recommend()
        self.root.mainloop()

    def _build(self):
        body = tk.Frame(self.root, bg=T.BG)
        body.pack(fill="both", expand=True)
        left = tk.Frame(body, bg=T.BG)
        left.pack(side="left", fill="both", expand=True, padx=18, pady=14)
        right = tk.Frame(body, bg=T.BG)
        right.pack(side="left", fill="both", expand=True, padx=(0, 18), pady=14)

        T.label(left, "Month", size=10, bold=True).pack(anchor="w")
        self.month_list = tk.Listbox(left, bg=T.BG2, fg=T.TXT, relief="flat",
                                     highlightthickness=1, highlightbackground=T.BORDER,
                                     font=("Segoe UI", 10), height=6, activestyle="none")
        self.month_list.pack(fill="x", pady=(4, 10))
        self.month_list.bind("<<ListboxSelect>>", self.on_month)

        T.label(left, "Logbooks", size=10, bold=True).pack(anchor="w")
        self.proj_list = tk.Listbox(left, bg=T.BG2, fg=T.TXT, relief="flat",
                                    highlightthickness=1, highlightbackground=T.BORDER,
                                    font=("Segoe UI", 10), height=12, activestyle="none")
        self.proj_list.pack(fill="both", expand=True, pady=(4, 10))
        self.proj_list.bind("<<ListboxSelect>>", self.on_project)

        row = tk.Frame(left, bg=T.BG)
        row.pack(fill="x")
        T.button(row, "OPEN", self.open_selected).pack(side="left")
        T.button(row, "OPEN IN FILE MANAGER", lambda: self.project and open_folder(self.project),
                 "ghost").pack(side="left", padx=8)

        T.label(right, "Recommended", size=10, bold=True).pack(anchor="w")
        self.reco_panel = T.panel(right)
        self.reco_panel.pack(fill="x", pady=(4, 10))
        self.reco_lbl = T.label(self.reco_panel, "—", size=10)
        self.reco_lbl.pack(anchor="w", padx=12, pady=8)
        self.reco_btn = T.button(self.reco_panel, "RESUME", self.resume, "ok")
        self.reco_btn.pack(anchor="w", padx=12, pady=(0, 10))

        T.label(right, "Actions on selection", size=10, bold=True).pack(anchor="w")
        act = T.panel(right)
        act.pack(fill="x", pady=(4, 10))
        a = tk.Frame(act, bg=T.PANEL)
        a.pack(padx=12, pady=10, fill="x")
        T.button(a, "ATTACH FILES", self.attach, "ghost").pack(side="left")
        T.button(a, "SHOW CONTENT", self.show_content, "ghost").pack(side="left", padx=8)
        T.button(a, "NEW LOGBOOK (this month)", self.goto_create).pack(side="left")

        T.label(right, "Content", size=10, bold=True).pack(anchor="w")
        self.content = T.log_box(right, height=16)
        self.content.pack(fill="both", expand=True, pady=(4, 0))

    # ----------------------------------------------------------- data
    def refresh_months(self):
        self.month_list.delete(0, "end")
        for m in reversed(common.list_month_folders()):
            self.month_list.insert("end", m)
        if self.month_list.size():
            self.month_list.selection_set(0)
            self.on_month()

    def on_month(self, event=None):
        sel = self.month_list.curselection()
        self.projects = []
        self.proj_list.delete(0, "end")
        if sel:
            month = self.month_list.get(sel[0])
            for cat, proj, path in common.list_projects(month):
                self.projects.append(path)
                self.proj_list.insert("end", cat + "  /  " + proj)

    def on_project(self, event=None):
        sel = self.proj_list.curselection()
        if sel:
            self.project = self.projects[sel[0]]
            self.show_content()

    def _recommend(self):
        last = last_project()
        if last:
            self.reco = last
            short = last.replace(common.important_dir(), "~").lstrip("/")
            self.reco_lbl.configure(text=short)
        else:
            self.reco = None
            self.reco_lbl.configure(text="No previous logbook")
            self.reco_btn.configure(state="disabled")

    def resume(self):
        if self.reco:
            self.select_path(self.reco)

    def open_selected(self):
        if self.project:
            self.select_path(self.project)

    def select_path(self, path):
        self.project = path
        remember_project(path)
        self.status.configure(text="Active: " + path)
        T.toast(self.root, "Logbook selected", T.OK)
        self.show_content()

    def attach(self):
        if not self.project:
            T.toast(self.root, "Select a logbook first", T.WARN)
            return
        files = filedialog.askopenfilenames(title="Attach files")
        for f in files:
            dest = common.attach_file(self.project, f)
            T.log_write(self.content, "+ " + os.path.relpath(dest, self.project), T.OK)

    def show_content(self):
        self.content.configure(state="normal")
        self.content.delete("1.0", "end")
        if not self.project or not os.path.isdir(self.project):
            self.content.configure(state="disabled")
            return
        T.log_write(self.content, self.project, T.TXT)
        for root, dirs, files in os.walk(self.project):
            dirs.sort()
            rel = os.path.relpath(root, self.project)
            if rel != ".":
                T.log_write(self.content, "[" + rel + "/]", T.BLUE)
            for f in sorted(files):
                p = os.path.join(root, f)
                T.log_write(self.content, "  " + f + "  (" + str(os.path.getsize(p)) + " B)", T.TXT_DIM)
        self.content.configure(state="disabled")

    def goto_create(self):
        self.root.destroy()
        os.system("python3 " + shlex_quote(os.path.join(os.path.dirname(os.path.abspath(__file__)), "creator.py")))


def shlex_quote(s):
    return "'" + s.replace("'", "'\\''") + "'"


if __name__ == "__main__":
    SelectorApp()
