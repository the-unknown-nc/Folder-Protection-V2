#!/usr/bin/env python3
"""SAVE launcher: compress Desktop/Important, encrypt it invisibly into
Documents/Backsave with a user-chosen key, then verify the result.
Originals are never touched. Zero-loss: the new save is verified before
anything is reported as done."""

import os
import sys
import threading
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import theme


class SaverApp:
    def __init__(self):
        self.root = theme.base_root("SAVE LOGBOOKS", 760, 560)
        theme.header(self.root, "ENCRYPTED SAVE",
                     "Desktop/Important  ->  Documents/Backsave (AES-256)")

        self.key_var = tk.StringVar()
        self.confirm_var = tk.StringVar()
        self.show_var = tk.BooleanVar(value=False)

        left = theme.panel(self.root, side="left", fill="y", padx=(12, 6), pady=10)
        right = theme.panel(self.root, side="left", fill="both", expand=True,
                            padx=(6, 12), pady=10)

        theme.label(left, "SAVE KEY", size=11, color=theme.BLUE, bold=True)
        theme.label(left, "Chosen by you. Needed to restore.", size=8, color=theme.TXT_DIM)
        self.key_entry = theme.field(left, textvariable=self.key_var, width=26,
                                     show="*")
        self.key_entry.pack(pady=(2, 8))
        self.confirm_entry = theme.field(left, textvariable=self.confirm_var,
                                         width=26, show="*")
        self.confirm_entry.pack(pady=(0, 6))
        theme.label(left, "Confirm key", size=8, color=theme.TXT_DIM)

        row = tk.Frame(left, bg=theme.PANEL)
        row.pack(fill="x", pady=2)
        theme.Check(row, "Show keys", variable=self.show_var,
                    cmd=self._toggle_show).pack(side="left")

        self.start_btn = theme.button(left, "START SAVE", self.start, kind="blue")
        self.start_btn.pack(fill="x", pady=(16, 6))
        theme.button(left, "OPEN BACKSAVE", self.open_backsave,
                     kind="ghost").pack(fill="x", pady=2)

        theme.label(left, "PROGRESS", size=11, color=theme.BLUE,
                    bold=True).pack(pady=(18, 4))
        self.progress = theme.ProgressBar(left, width=240)
        self.progress.pack(pady=(0, 8))

        theme.label(left, "INTEGRITY CHECK", size=11, color=theme.BLUE,
                    bold=True).pack(pady=(8, 4))
        self.check_ring = theme.RingProgress(left, size=80, label="")
        self.check_ring.pack()

        theme.label(right, "OPERATIONS", size=11, color=theme.BLUE, bold=True)
        self.log = theme.log_box(right, height=22)
        self.log.pack(fill="both", expand=True, pady=(4, 0))

        self.running = False
        self._write("Important folder : " + common.important_dir(), theme.TXT_DIM)
        self._write("Backsave folder  : " + common.backsave_dir(), theme.TXT_DIM)
        self._write("Ready. Enter your key, then START SAVE.", theme.BLUE)
        self.root.mainloop()

    # ---------------------------------------------------------------- UI
    def _write(self, text, color=theme.TXT):
        self.root.after(0, lambda: theme.log_write(self.log, text, color))

    def _toggle_show(self):
        show = "" if self.show_var.get() else "*"
        self.key_entry.config(show=show)
        self.confirm_entry.config(show=show)

    def _set_progress(self, ratio):
        self.root.after(0, lambda: self.progress.set(ratio))

    def open_backsave(self):
        common.ensure_backsave()
        theme.toast(self.root, "Backsave folder opened")
        common.open_in_file_manager(common.backsave_dir())

    # ------------------------------------------------------------ flow
    def start(self):
        if self.running:
            return
        key = self.key_var.get()
        confirm = self.confirm_var.get()
        if not key:
            theme.toast(self.root, "Enter a key", theme.ERR)
            return
        if key != confirm:
            theme.toast(self.root, "Keys do not match", theme.ERR)
            return
        if not os.path.isdir(common.important_dir()):
            theme.toast(self.root, "Important folder not found", theme.ERR)
            return
        self.running = True
        self.start_btn.config(state="disabled")
        self.check_ring.set(0.0)
        threading.Thread(target=self._run, args=(key,), daemon=True).start()

    def _run(self, key):
        try:
            imp = common.important_dir()
            bs = common.ensure_backsave()
            tmp_tar = os.path.join(bs, ".save_tmp_" + common.stamp() + ".tar.gz")

            self._write("[1/4] Compressing Important ...", theme.TXT_DIM)
            self._set_progress(0.1)
            common.make_archive(imp, tmp_tar)

            dst = os.path.join(bs, "save_" + common.stamp() + ".tar.gz.enc")
            self._write("[2/4] Encrypting with AES-256 (pbkdf2) ...", theme.TXT_DIM)
            self._set_progress(0.45)
            common.encrypt_file(tmp_tar, dst, key)

            self._write("[3/4] Verifying new save (zero-loss check) ...",
                        theme.TXT_DIM)
            self._set_progress(0.7)
            ok = common.verify_archive(dst, key)
            self._set_progress(1.0)
            if ok:
                self.check_ring.set(1.0)
                self._write("[4/4] VERIFIED : archive decrypts and extracts.",
                            theme.OK)
                os.remove(tmp_tar)
                mb = os.path.getsize(dst) / (1024 * 1024)
                code = common.derive_code(key)
                self._write("Saved to : " + dst, theme.OK)
                self._write("Size : %.1f MB" % mb, theme.TXT_DIM)
                self._write("6-digit code for this key : " + code, theme.BLUE)
                self._write("Write the key down. Without it, nothing can be "
                            "restored.", theme.WARN)
                theme.toast(self.root, "Save complete and verified", theme.OK)
            else:
                self.check_ring.set(0.0)
                self._write("VERIFICATION FAILED : encrypted file removed. "
                            "Nothing is reported as saved.", theme.ERR)
                os.remove(dst)
                theme.toast(self.root, "Verification failed, retry", theme.ERR)
        except Exception as exc:
            self._write("ERROR : " + str(exc), theme.ERR)
            theme.toast(self.root, "Save failed", theme.ERR)
        finally:
            self.running = False
            self.root.after(0, lambda: self.start_btn.config(state="normal"))


if __name__ == "__main__":
    SaverApp()
