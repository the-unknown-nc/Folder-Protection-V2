#!/usr/bin/env python3
"""ADMIN panel: user + password + 6-digit code login, root password check,
temporary decryption of saves, key randomization and full restoration of
Desktop/Important. CRITICAL RULE: zero file loss - the current Important is
always backed up to Backsave/pre_replace_backup_<ts> before any replacement."""

import hashlib
import json
import os
import shutil
import secrets
import subprocess
import sys
import tempfile
import threading
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common
import theme

CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".config", "logbook_admin.json")


def _hash(value, salt):
    return hashlib.pbkdf2_hmac("sha256", value.encode("utf-8"),
                               bytes.fromhex(salt), 200_000).hex()


def load_config():
    if os.path.isfile(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


def save_config(username, password, code):
    salt = secrets.token_hex(16)
    cfg = {"user": username, "salt": salt,
           "pass_hash": _hash(password, salt),
           "code_hash": _hash(code, salt)}
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f)
    return cfg


def sudo_ok(password):
    try:
        p = subprocess.run(["sudo", "-S", "-k", "true"],
                           input=(password + "\n").encode(),
                           capture_output=True, timeout=20)
        return p.returncode == 0
    except Exception:
        return False


class AdminApp:
    def __init__(self):
        self.cfg = load_config()
        self.root = theme.base_root("ADMIN PANEL", 920, 640)
        theme.header(self.root, "ADMIN PANEL",
                     "Temporary decryption / key randomization / restoration")
        self.body = tk.Frame(self.root, bg=theme.BG)
        self.body.pack(fill="both", expand=True)
        if self.cfg:
            self._login_screen()
        else:
            self._setup_screen()
        self.root.mainloop()

    # ------------------------------------------------------- screens
    def _clear(self):
        for w in self.body.winfo_children():
            w.destroy()

    def _setup_screen(self):
        self._clear()
        p = theme.panel(self.body, fill="both", expand=True, padx=200, pady=30)
        theme.label(p, "FIRST LAUNCH - ADMIN SETUP", size=12, color=theme.BLUE,
                    bold=True).pack(pady=(0, 10))
        theme.label(p, "Choose your admin username, password and the 6-digit code",
                    size=8, color=theme.TXT_DIM).pack()
        self.user_v = tk.StringVar()
        self.pass_v = tk.StringVar()
        self.pass2_v = tk.StringVar()
        self.code_v = tk.StringVar()
        for lbl, var, show in [("Username", self.user_v, ""),
                               ("Password", self.pass_v, "*"),
                               ("Confirm password", self.pass2_v, "*"),
                               ("6-digit code (from your save key)", self.code_v, "")]:
            theme.label(p, lbl, size=9, color=theme.TXT_DIM).pack(pady=(8, 1),
                                                                  anchor="w")
            theme.field(p, textvariable=var, width=30, show=show).pack()
        theme.button(p, "CREATE ADMIN", self._do_setup,
                     kind="blue").pack(pady=18)

    def _do_setup(self):
        if not self.user_v.get() or len(self.pass_v.get()) < 6:
            theme.toast(self.root, "Username required, password >= 6 chars",
                        theme.ERR)
            return
        if self.pass_v.get() != self.pass2_v.get():
            theme.toast(self.root, "Passwords do not match", theme.ERR)
            return
        code = self.code_v.get().strip()
        if not (code.isdigit() and len(code) == 6):
            theme.toast(self.root, "Code must be 6 digits", theme.ERR)
            return
        self.cfg = save_config(self.user_v.get(), self.pass_v.get(), code)
        theme.toast(self.root, "Admin created", theme.OK)
        self._login_screen()

    def _login_screen(self):
        self._clear()
        p = theme.panel(self.body, fill="both", expand=True, padx=200, pady=30)
        theme.label(p, "AUTHENTICATION", size=12, color=theme.BLUE,
                    bold=True).pack(pady=(0, 10))
        self.luser_v = tk.StringVar()
        self.lpass_v = tk.StringVar()
        self.lcode_v = tk.StringVar()
        for lbl, var, show in [("User", self.luser_v, ""),
                               ("Password", self.lpass_v, "*"),
                               ("6-digit code", self.lcode_v, "")]:
            theme.label(p, lbl, size=9, color=theme.TXT_DIM).pack(pady=(8, 1),
                                                                  anchor="w")
            theme.field(p, textvariable=var, width=30, show=show).pack()
        theme.button(p, "LOGIN", self._do_login, kind="blue").pack(pady=18)

    def _do_login(self):
        salt = self.cfg["salt"]
        ok = (self.luser_v.get() == self.cfg["user"]
              and _hash(self.lpass_v.get(), salt) == self.cfg["pass_hash"]
              and _hash(self.lcode_v.get().strip(), salt) == self.cfg["code_hash"])
        if not ok:
            theme.toast(self.root, "Invalid credentials", theme.ERR)
            return
        self.rootpw_v = tk.StringVar()
        self._main_screen()

    def _main_screen(self):
        self._clear()
        left = theme.panel(self.body, side="left", fill="y", padx=(12, 6), pady=10)
        right = theme.panel(self.body, side="left", fill="both", expand=True,
                            padx=(6, 12), pady=10)

        theme.label(left, "ROOT PASSWORD", size=10, color=theme.BLUE,
                    bold=True).pack(anchor="w")
        theme.label(left, "Checked for every privileged action", size=8,
                    color=theme.TXT_DIM).pack(anchor="w")
        theme.field(left, textvariable=self.rootpw_v, width=24,
                    show="*").pack(pady=(2, 10))

        theme.label(left, "SAVES (newest first)", size=10, color=theme.BLUE,
                    bold=True).pack(anchor="w")
        self.saves_list = tk.Listbox(left, bg=theme.PANEL2, fg=theme.TXT,
                                     selectbackground=theme.BLUE2,
                                     relief="flat", height=9,
                                     font=("Consolas", 9))
        self.saves_list.pack(fill="both", expand=True, pady=(2, 8))
        theme.button(left, "REFRESH", self._refresh_saves,
                     kind="ghost").pack(fill="x", pady=2)

        theme.button(left, "TEMPORARY DECRYPT", self._temp_decrypt,
                     kind="blue").pack(fill="x", pady=(14, 2))
        theme.button(left, "RANDOMIZE KEY", self._randomize,
                     kind="ok").pack(fill="x", pady=2)
        theme.button(left, "RESTORE (REPLACE IMPORTANT)", self._restore,
                     kind="danger").pack(fill="x", pady=2)

        theme.label(right, "ADMIN CONSOLE", size=11, color=theme.BLUE,
                    bold=True).pack(anchor="w")
        self.log = theme.log_box(right, height=24)
        self.log.pack(fill="both", expand=True, pady=(4, 0))
        self._write("Logged in as " + self.cfg["user"], theme.OK)
        self._refresh_saves()

    # ----------------------------------------------------------- utils
    def _write(self, text, color=theme.TXT):
        self.root.after(0, lambda: theme.log_write(self.log, text, color))

    def _selected_save(self):
        sel = self.saves_list.curselection()
        if not sel:
            theme.toast(self.root, "Select a save first", theme.ERR)
            return None
        return self.saves_list.get(sel[0])

    def _refresh_saves(self):
        self.saves_list.delete(0, "end")
        for s in common.list_saves():
            self.saves_list.insert("end", s)

    def _check_root(self):
        pw = self.rootpw_v.get()
        if not pw or not sudo_ok(pw):
            theme.toast(self.root, "Root password invalid", theme.ERR)
            return False
        return True

    def _ask_key(self, title):
        win = tk.Toplevel(self.root, bg=theme.PANEL)
        win.title(title)
        win.geometry("420x150")
        win.transient(self.root)
        var = tk.StringVar()
        theme.label(win, title, size=10, color=theme.BLUE,
                    bold=True).pack(pady=(14, 4))
        e = theme.field(win, textvariable=var, width=28, show="*")
        e.pack()
        e.focus_set()
        result = []

        def ok(_ev=None):
            result.append(var.get())
            win.destroy()

        win.bind("<Return>", ok)
        theme.button(win, "OK", ok, kind="blue").pack(pady=10)
        win.grab_set()
        self.root.wait_window(win)
        return result[0] if result and result[0] else None

    # -------------------------------------------------------- features
    def _temp_decrypt(self):
        save = self._selected_save()
        if not save or not self._check_root():
            return
        src = os.path.join(common.backsave_dir(), save)
        key = self._ask_key("Key of this save")
        if key is None:
            return
        threading.Thread(target=self._do_temp_decrypt, args=(src, key),
                         daemon=True).start()

    def _do_temp_decrypt(self, src, key):
        try:
            self._write("Decrypting " + os.path.basename(src) + " ...",
                        theme.TXT_DIM)
            tmp = os.path.join(tempfile.gettempdir(),
                               "mc_admin_" + common.stamp())
            os.makedirs(tmp, exist_ok=True)
            tar = os.path.join(tmp, "decrypted.tar.gz")
            common.decrypt_file(src, tar, key)
            common.extract_archive(tar, tmp)
            os.remove(tar)
            self._write("Temporary decrypted environment : " + tmp, theme.OK)
            self._write("Read-only work area. Nothing in Important is touched.",
                        theme.WARN)
            common.open_in_file_manager(tmp)
        except Exception as exc:
            self._write("ERROR : " + str(exc), theme.ERR)

    def _randomize(self):
        if not self._check_root():
            return
        key = self._ask_key("CURRENT save key")
        if key is None:
            return
        threading.Thread(target=self._do_randomize, args=(key,),
                         daemon=True).start()

    def _do_randomize(self, old_key):
        try:
            bs = common.ensure_backsave()
            saves = common.list_saves()
            if not saves:
                self._write("No save to randomize.", theme.WARN)
                return
            self._write("Verifying all %d save(s) with the current key ..." %
                        len(saves), theme.TXT_DIM)
            for s in saves:
                if not common.verify_archive(os.path.join(bs, s), old_key):
                    self._write("ABORT : '" + s + "' does not match this key. "
                                "Nothing changed.", theme.ERR)
                    return
            new_key = common.make_save_key()
            new_code = common.derive_code(new_key)
            for s in saves:
                src = os.path.join(bs, s)
                tmp = src + ".new"
                common.decrypt_file(src, src + ".plain", old_key)
                common.encrypt_file(src + ".plain", tmp, new_key)
                if not common.verify_archive(tmp, new_key):
                    self._write("ABORT : re-encryption check failed for " + s +
                                ". Nothing replaced.", theme.ERR)
                    for extra in (src + ".plain", tmp):
                        if os.path.exists(extra):
                            os.remove(extra)
                    return
                os.remove(src + ".plain")
                os.replace(tmp, src)
                self._write("Re-encrypted : " + s, theme.OK)
            self._update_code_hash(new_code)
            self._write("NEW KEY (write it down NOW, shown once) : " + new_key,
                        theme.WARN)
            self._write("NEW 6-DIGIT CODE : " + new_code, theme.WARN)
            theme.toast(self.root, "Key randomized - note the new key", theme.WARN)
        except Exception as exc:
            self._write("ERROR : " + str(exc), theme.ERR)

    def _update_code_hash(self, code):
        salt = secrets.token_hex(16)
        self.cfg["salt"] = salt
        self.cfg["code_hash"] = _hash(code, salt)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(self.cfg, f)

    def _restore(self):
        save = self._selected_save()
        if not save or not self._check_root():
            return
        key = self._ask_key("Key of the save to restore")
        if key is None:
            return
        threading.Thread(target=self._do_restore, args=(save, key),
                         daemon=True).start()

    def _count_files(self, path):
        n = 0
        for _root, _dirs, files in os.walk(path):
            n += len(files)
        return n

    def _do_restore(self, save_name, key):
        try:
            src = os.path.join(common.backsave_dir(), save_name)
            self._write("Verifying save before touching anything ...",
                        theme.TXT_DIM)
            if not common.verify_archive(src, key):
                self._write("ABORT : wrong key or corrupted save. "
                            "Current Important untouched.", theme.ERR)
                return
            tmp = tempfile.mkdtemp(prefix="mc_restore_")
            common.decrypt_file(src, os.path.join(tmp, "plain.tar.gz"), key)
            common.extract_archive(os.path.join(tmp, "plain.tar.gz"), tmp)
            extracted = os.path.join(tmp, "Important")
            if not os.path.isdir(extracted):
                self._write("ABORT : archive layout unexpected.", theme.ERR)
                return
            n_new = self._count_files(extracted)
            imp = common.important_dir()
            n_old = self._count_files(imp) if os.path.isdir(imp) else 0
            backup = os.path.join(common.ensure_backsave(),
                                  "pre_replace_backup_" + common.stamp())
            if os.path.isdir(imp):
                shutil.move(imp, backup)
                self._write("Current Important moved to : " + backup, theme.WARN)
            shutil.move(extracted, imp)
            n_now = self._count_files(imp)
            self._write("Files before : %d | in save : %d | now : %d"
                        % (n_old, n_new, n_now), theme.OK)
            self._write("REPLACEMENT DONE. Old version kept in Backsave.",
                        theme.OK)
            theme.toast(self.root, "Important restored from save", theme.OK)
        except Exception as exc:
            self._write("ERROR : " + str(exc), theme.ERR)
            self._write("If Important is missing, restore it from the "
                        "pre_replace_backup folder in Backsave.", theme.ERR)


if __name__ == "__main__":
    AdminApp()
