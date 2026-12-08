#!/usr/bin/env python3
"""CREATE — new logbook / project: form, attachments auto-sorted,
command input with dark-gray completion overlay."""

import os
import sys
import tkinter as tk
from tkinter import filedialog

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import theme as T


class CreatorApp:
    def __init__(self):
        self.root = T.base_root("Logbook Creator", 940, 640)
        T.header(self.root, "CREATE LOGBOOK",
                 common.important_dir().replace(os.path.expanduser("~"), "~"))
        self.status = T.statusbar(self.root, "Ready")
        self.attachments = []
        self.commands = []
        self._build()
        common.ensure_month_folder()
        self._log("Month folder ready: " + common.current_month_folder())
        self.root.mainloop()

    def _build(self):
        body = tk.Frame(self.root, bg=T.BG)
        body.pack(fill="both", expand=True)

        left = tk.Frame(body, bg=T.BG)
        left.pack(side="left", fill="both", expand=True, padx=18, pady=14)

        form = T.panel(left)
        form.pack(fill="x")
        inner = tk.Frame(form, bg=T.PANEL)
        inner.pack(padx=16, pady=12)

        def row(parent, text, r):
            T.label(parent, text, size=9, color=T.TXT_DIM).grid(
                row=r, column=0, sticky="w", pady=4, padx=(0, 12))
            return r + 1

        self.months = common.list_month_folders()
        if common.current_month_folder() not in self.months:
            self.months.append(common.current_month_folder())
        self.var_month = tk.StringVar(value=common.current_month_folder())
        T.label(inner, "Month", size=9, color=T.TXT_DIM).grid(
            row=0, column=0, sticky="w", pady=4, padx=(0, 12))
        m = tk.OptionMenu(inner, self.var_month, *self.months)
        m.configure(bg=T.BG2, fg=T.TXT, activebackground=T.PANEL2,
                    relief="flat", font=("Segoe UI", 10), width=30)
        m.grid(row=0, column=1, sticky="w", pady=4)

        r = 1
        r = row(inner, "Category", r)
        self.var_cat = tk.StringVar(value="SI")
        T.field(inner, self.var_cat, 32).grid(row=r - 1, column=1, sticky="w", pady=4)

        r = row(inner, "Logbook name *", r)
        self.var_name = tk.StringVar()
        T.field(inner, self.var_name, 32).grid(row=r - 1, column=1, sticky="w", pady=4)

        r = row(inner, "Target", r)
        self.var_target = tk.StringVar()
        T.field(inner, self.var_target, 32).grid(row=r - 1, column=1, sticky="w", pady=4)

        r = row(inner, "Notes", r)
        self.var_notes = tk.StringVar()
        T.field(inner, self.var_notes, 32).grid(row=r - 1, column=1, sticky="w", pady=4)

        btns = tk.Frame(left, bg=T.BG)
        btns.pack(fill="x", pady=10)
        T.button(btns, "CREATE LOGBOOK", self.create).pack(side="left")
        T.button(btns, "ATTACH FILES", self.pick_files, "ghost").pack(side="left", padx=8)

        T.label(left, "Attachments (auto-sorted)", size=10, bold=True).pack(anchor="w", pady=(6, 2))
        self.att_box = T.log_box(left, height=7)
        self.att_box.pack(fill="both", expand=True)

        right = tk.Frame(body, bg=T.BG)
        right.pack(side="left", fill="both", expand=True, padx=(0, 18), pady=14)

        T.label(right, "Command input", size=10, bold=True).pack(anchor="w", pady=(0, 4))
        T.label(right, "Type an abbreviation (nm, go, hy...) then TAB to complete, ENTER to log.",
                size=8, color=T.TXT_DIM).pack(anchor="w", pady=(0, 6))

        cmd_panel = T.panel(right)
        cmd_panel.pack(fill="x")
        self.cmd_var = tk.StringVar()
        self.cmd_entry = T.big_field(cmd_panel, self.cmd_var, 36)
        self.cmd_entry.pack(fill="x", padx=12, pady=10)
        self.cmd_entry.bind("<KeyRelease>", self._cmd_changed)
        self.cmd_entry.bind("<Tab>", self._cmd_accept)
        self.cmd_entry.bind("<Return>", self._cmd_submit)
        self.suggest = tk.Label(cmd_panel, text="", bg=T.BG2, fg="#4a5568",
                                font=("Consolas", 11), anchor="w")
        self.suggest.pack(fill="x", padx=12, pady=(0, 10))

        T.label(right, "Logged commands", size=10, bold=True).pack(anchor="w", pady=(10, 2))
        self.cmds_box = T.log_box(right, height=12)
        self.cmds_box.pack(fill="both", expand=True)

    # ------------------------------------------------------------ actions
    def _log(self, msg, color=T.TXT):
        T.log_write(self.att_box, msg, color)
        self.status.configure(text=msg)

    def create(self):
        name = self.var_name.get().strip()
        cat = self.var_cat.get().strip() or "General"
        if not name:
            self._log("Logbook name is mandatory.", T.ERR)
            return
        month = self.var_month.get()
        try:
            path = common.create_logbook(month, cat, name,
                                         self.var_target.get(), self.var_notes.get())
        except FileExistsError:
            self._log("This logbook already exists.", T.ERR)
            return
        self._log("Created: " + path, T.OK)
        self.project_path = path
        n = 0
        for src in list(self.attachments):
            dest = common.attach_file(path, src)
            self._log("  attached " + os.path.basename(dest), T.OK)
            n += 1
        for c in list(self.commands):
            common.append_command(path, c)
            n += 1
        self._log("infos.txt written — %d attachment(s), %d command(s)." % (len(self.attachments), len(self.commands)), T.OK)
        T.toast(self.root, "Logbook created", T.OK)
        self.attachments.clear()
        self.commands.clear()
        self.cmds_box.configure(state="normal")
        self.cmds_box.delete("1.0", "end")
        self.cmds_box.configure(state="disabled")

    def pick_files(self):
        files = filedialog.askopenfilenames(title="Attach files")
        for f in files:
            self.attachments.append(f)
            T.log_write(self.att_box, "+ " + os.path.basename(f) + "  -> " + common.classify_file(f), T.TXT)

    # -------------------------------------------------------- command input
    def _cmd_changed(self, event=None):
        if event and event.keysym in ("Tab", "Return", "Escape"):
            return
        self.suggest.configure(text="")

    def _cmd_accept(self, event=None):
        prefix = self.cmd_var.get()
        comp = common.complete_command(prefix)
        if comp:
            self.cmd_var.set(comp)
            self.suggest.configure(text=comp, fg=T.TXT_DIM)
            self.cmd_entry.icursor("end")
        return "break"

    def _cmd_submit(self, event=None):
        text = self.cmd_var.get().strip()
        if not text:
            return "break"
        self.commands.append(text)
        T.log_write(self.cmds_box, "+ " + text, T.TXT)
        self.cmd_var.set("")
        self.suggest.configure(text="")
        return "break"


if __name__ == "__main__":
    CreatorApp()
