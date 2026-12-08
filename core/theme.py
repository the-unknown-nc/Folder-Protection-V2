#!/usr/bin/env python3
"""Dark / blue UI kit matching the reference mockup: flat dark surfaces,
blue accents, toggles, checkboxes, progress bars, sliders and a bar chart."""

import tkinter as tk
import tkinter.font as tkfont

BG = "#0b0f17"
BG2 = "#111827"
PANEL = "#151d2e"
PANEL2 = "#1a2337"
BORDER = "#24304a"
BLUE = "#3b82f6"
BLUE2 = "#2563eb"
BLUE_DIM = "#1d4ed8"
TXT = "#e5edff"
TXT_DIM = "#7c8db0"
OK = "#22c55e"
WARN = "#f59e0b"
ERR = "#ef4444"


def base_root(title, w=880, h=580):
    root = tk.Tk()
    root.title(title)
    root.configure(bg=BG)
    root.geometry("%dx%d" % (w, h))
    root.minsize(720, 520)
    try:
        root.tk.call("tk", "scaling", 1.2)
    except tk.TclError:
        pass
    return root


def header(root, title, subtitle=""):
    bar = tk.Frame(root, bg=PANEL, height=64)
    bar.pack(fill="x", side="top")
    bar.pack_propagate(False)
    tk.Frame(bar, bg=BLUE, width=4).pack(side="left", fill="y")
    box = tk.Frame(bar, bg=PANEL)
    box.pack(side="left", padx=18, pady=10)
    tk.Label(box, text=title, bg=PANEL, fg=TXT,
             font=("Segoe UI", 15, "bold")).pack(anchor="w")
    if subtitle:
        tk.Label(box, text=subtitle, bg=PANEL, fg=TXT_DIM,
                 font=("Segoe UI", 9)).pack(anchor="w")
    return bar


def statusbar(root, text=""):
    bar = tk.Frame(root, bg=PANEL, height=26)
    bar.pack(fill="x", side="bottom")
    bar.pack_propagate(False)
    lbl = tk.Label(bar, text=text, bg=PANEL, fg=TXT_DIM, font=("Segoe UI", 9))
    lbl.pack(side="left", padx=12)
    return lbl


def panel(parent, **pack):
    f = tk.Frame(parent, bg=PANEL, highlightbackground=BORDER, highlightthickness=1)
    f.pack(**pack)
    return f


def label(parent, text, size=10, color=TXT, bold=False, anchor="w"):
    return tk.Label(parent, text=text, bg=parent["bg"], fg=color,
                    font=("Segoe UI", size, "bold" if bold else "normal"),
                    anchor=anchor)


def field(parent, textvariable=None, width=34, show=None):
    e = tk.Entry(parent, textvariable=textvariable, width=width, show=show,
                 bg=BG2, fg=TXT, insertbackground=BLUE, relief="flat",
                 highlightthickness=1, highlightbackground=BORDER,
                 highlightcolor=BLUE, font=("Segoe UI", 10))
    return e


def big_field(parent, textvariable=None, width=36):
    e = tk.Entry(parent, textvariable=textvariable, width=width,
                 bg=BG2, fg=TXT, insertbackground=BLUE, relief="flat",
                 highlightthickness=1, highlightbackground=BORDER,
                 highlightcolor=BLUE, font=("Consolas", 11))
    return e


def button(parent, text, cmd, kind="blue", width=None):
    colors = {"blue": (BLUE, BLUE2), "ghost": (BG2, PANEL2), "danger": (ERR, "#b91c1c"),
              "ok": (OK, "#15803d")}
    normal, hover = colors.get(kind, colors["blue"])
    fg = "#ffffff" if kind in ("blue", "danger", "ok") else TXT
    b = tk.Button(parent, text=text, command=cmd, bg=normal, fg=fg,
                  activebackground=hover, activeforeground=fg,
                  relief="flat", bd=0, cursor="hand2",
                  font=("Segoe UI", 10, "bold"), padx=16, pady=7)
    if width:
        b.configure(width=width)
    b.bind("<Enter>", lambda e: b.configure(bg=hover))
    b.bind("<Leave>", lambda e: b.configure(bg=normal))
    return b


class Toggle(tk.Canvas):
    """On/Off switch like the mockup."""

    def __init__(self, parent, initial=False, cmd=None):
        super().__init__(parent, width=52, height=26, bg=parent["bg"],
                         highlightthickness=0, cursor="hand2")
        self.state = initial
        self.cmd = cmd
        self.bind("<Button-1>", lambda e: self.flip())
        self._draw()

    def _draw(self):
        self.delete("all")
        on = self.state
        color = BLUE if on else BORDER
        self.create_rounded(2, 3, 50, 23, 10, color)
        cx = 36 if on else 16
        self.create_oval(cx - 9, 4, cx + 9, 22, fill=TXT, outline="")

    def create_rounded(self, x1, y1, x2, y2, r, color):
        self.create_arc(x1, y1, x1 + 2 * r, y1 + 2 * r, start=90, extent=90,
                        fill=color, outline=color)
        self.create_arc(x2 - 2 * r, y1, x2, y1 + 2 * r, start=0, extent=90,
                        fill=color, outline=color)
        self.create_arc(x1, y2 - 2 * r, x1 + 2 * r, y2, start=180, extent=90,
                        fill=color, outline=color)
        self.create_arc(x2 - 2 * r, y2 - 2 * r, x2, y2, start=270, extent=90,
                        fill=color, outline=color)
        self.create_rectangle(x1 + r, y1, x2 - r, y2, fill=color, outline=color)
        self.create_rectangle(x1, y1 + r, x2, y2 - r, fill=color, outline=color)

    def flip(self):
        self.state = not self.state
        self._draw()
        if self.cmd:
            self.cmd(self.state)


class Check(tk.Canvas):
    def __init__(self, parent, text, initial=False, cmd=None):
        super().__init__(parent, width=200, height=26, bg=parent["bg"],
                         highlightthickness=0, cursor="hand2")
        self.checked = initial
        self.text = text
        self.cmd = cmd
        self.bind("<Button-1>", lambda e: self.flip())
        self._draw()

    def _draw(self):
        self.delete("all")
        c = BLUE if self.checked else BG2
        self.create_rectangle(3, 5, 21, 23, fill=c, outline=BLUE)
        if self.checked:
            self.create_line(7, 14, 11, 18, fill="#ffffff", width=2)
            self.create_line(11, 18, 17, 9, fill="#ffffff", width=2)
        self.create_text(28, 14, anchor="w", text=self.text,
                         fill=TXT, font=("Segoe UI", 10))

    def flip(self):
        self.checked = not self.checked
        self._draw()
        if self.cmd:
            self.cmd(self.checked)


class ProgressBar(tk.Canvas):
    def __init__(self, parent, width=320, height=10):
        super().__init__(parent, width=width, height=height, bg=parent["bg"],
                         highlightthickness=0)
        self.w = width
        self.set(0)

    def set(self, ratio):
        self.delete("all")
        ratio = max(0.0, min(1.0, ratio))
        self.create_rounded_rect(0, 0, self.w, 10, 5, BG2)
        if ratio > 0:
            self.create_rounded_rect(0, 0, max(10, self.w * ratio), 10, 5, BLUE)

    def create_rounded_rect(self, x1, y1, x2, y2, r, color):
        self.create_rectangle(x1 + r, y1, x2 - r, y2, fill=color, outline=color)
        self.create_rectangle(x1, y1 + r, x2, y2 - r, fill=color, outline=color)
        self.create_arc(x1, y1, x1 + 2 * r, y1 + 2 * r, start=90, extent=90,
                        fill=color, outline=color)
        self.create_arc(x2 - 2 * r, y1, x2, y1 + 2 * r, start=0, extent=90,
                        fill=color, outline=color)
        self.create_arc(x1, y2 - 2 * r, x1 + 2 * r, y2, start=180, extent=90,
                        fill=color, outline=color)
        self.create_arc(x2 - 2 * r, y2 - 2 * r, x2, y2, start=270, extent=90,
                        fill=color, outline=color)


class RingProgress(tk.Canvas):
    def __init__(self, parent, size=90, label=""):
        super().__init__(parent, width=size, height=size + 18, bg=parent["bg"],
                         highlightthickness=0)
        self.size = size
        self.lbl = label
        self.set(0)

    def set(self, ratio):
        self.delete("all")
        s = self.size
        c = s / 2
        r = s / 2 - 8
        self.create_oval(c - r, c - r, c + r, c + r, outline=BG2, width=8)
        ratio = max(0.0, min(1.0, ratio))
        if ratio > 0.01:
            self.create_arc(c - r, c - r, c + r, c + r, start=90,
                            extent=-360 * ratio, outline=BLUE, width=8,
                            style="arc")
        self.create_text(c, c, text=str(int(ratio * 100)) + "%",
                         fill=TXT, font=("Segoe UI", 12, "bold"))
        self.create_text(c, s + 8, text=self.lbl, fill=TXT_DIM,
                         font=("Segoe UI", 9))


class BarChart(tk.Canvas):
    def __init__(self, parent, data=None, width=380, height=140):
        super().__init__(parent, width=width, height=height, bg=PANEL,
                         highlightthickness=0)
        self.w, self.h = width, height
        self.data = data or {}

    def render(self, data):
        self.data = data
        self.delete("all")
        if not data:
            self.create_text(self.w / 2, self.h / 2, text="no data",
                             fill=TXT_DIM, font=("Segoe UI", 9))
            return
        n = len(data)
        maxv = max(data.values()) or 1
        area_w = self.w - 20
        bw = min(38, area_w / n * 0.6)
        step = area_w / n
        x = 10 + (step - bw) / 2
        for k, v in data.items():
            h = (self.h - 36) * (v / maxv)
            y0 = self.h - 24 - h
            self.create_rectangle(x, y0, x + bw, self.h - 24, fill=BLUE, outline="")
            self.create_text(x + bw / 2, self.h - 12, text=str(k),
                             fill=TXT_DIM, font=("Segoe UI", 8))
            self.create_text(x + bw / 2, y0 - 8, text=str(v),
                             fill=TXT, font=("Segoe UI", 8))
            x += step


def slider(parent, from_=0, to=100, cmd=None, initial=0):
    s = tk.Scale(parent, from_=from_, to=to, orient="horizontal", command=cmd,
                 bg=parent["bg"], fg=TXT, troughcolor=BG2, highlightthickness=0,
                 activebackground=BLUE, bg=parent["bg"],
                 font=("Segoe UI", 8), length=240, showvalue=True,
                 bd=0, sliderrelief="flat")
    s.configure(troughcolor=BG2)
    try:
        s.set(initial)
    except Exception:
        pass
    return s


def log_box(parent, height=14):
    box = tk.Text(parent, height=height, bg=BG2, fg=TXT, insertbackground=BLUE,
                  relief="flat", font=("Consolas", 10), wrap="word",
                  highlightthickness=1, highlightbackground=BORDER)
    box.configure(state="disabled")
    return box


def log_write(box, text, color=TXT):
    box.configure(state="normal")
    box.insert("end", text + "\n")
    box.tag_add(str(color), "end-2l", "end-1l")
    box.tag_config(str(color), foreground=color)
    box.see("end")
    box.configure(state="disabled")


def toast(root, text, color=OK, ms=2600):
    top = tk.Toplevel(root)
    top.overrideredirect(True)
    top.configure(bg=PANEL2)
    x = root.winfo_x() + root.winfo_width() // 2 - 140
    y = root.winfo_y() + root.winfo_height() - 90
    top.geometry("280x44+%d+%d" % (x, y))
    tk.Label(top, text=text, bg=PANEL2, fg=color,
             font=("Segoe UI", 10, "bold")).pack(expand=True)
    top.after(ms, top.destroy)
