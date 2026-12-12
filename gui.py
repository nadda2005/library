"""Nada's Library -- a Victorian-style Tkinter interface.

Everything on screen (the library hall at the entrance, the damask wallpaper,
the leather-bound catalogue with its turning pages, the candle and the quill)
is drawn with Tkinter's Canvas, so the app needs only the Python standard library.
"""
import math
import random
import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont
from collections import Counter
from datetime import datetime

from models import Book, Library, BookNotFoundError, DATA_FILE, RATING_WORDS, sort_key

OWNER = "Nada"
HEADER_H = 128

# ====================================================================== theme
BASE = {"gold": "#C9A24A", "gold_hi": "#ECCF85", "gold_lo": "#8C6A26",
        "oxblood": "#7B1E1E", "forest": "#2F5A3F", "navy": "#24365A", "amber": "#A8692A"}
DAY = dict(BASE, wall="#3A2317", motif="#4A2D1E", motif2="#553523", header="#26160D",
           paper="#F2E4C4", paper_edge="#DCC597", paper_dark="#C2A673", field="#FBF4E0",
           ink="#3B2A1A", muted="#7D6547", rule="#D3BE93", select="#EBD39B", flash="#D3E2B6",
           leather="#5A1F17", shadow="#1C100A", on_wall="#F2E4C4", on_wall_muted="#C9B28A",
           saved="#B7D39A", unsaved="#F0A56B")
NIGHT = dict(BASE, wall="#170F0A", motif="#21160E", motif2="#291B11", header="#0F0905",
             paper="#DCC9A0", paper_edge="#C6AE7E", paper_dark="#A68C5E", field="#E9D9B3",
             ink="#2B1E12", muted="#6B5538", rule="#BFA77A", select="#D6B66C", flash="#BCCF9B",
             leather="#3E140F", shadow="#070402", on_wall="#E6D3A8", on_wall_muted="#A38F6A",
             saved="#9DBB80", unsaved="#E39B6B")
GENRE_COLORS = ["#7B1E1E", "#2F5A3F", "#24365A", "#8A5A1F", "#5B2C4F",
                "#4E5B2A", "#1F5258", "#9C4A2A", "#4A3424", "#6E5A1E"]


def _rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def blend(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * t) for a, b in zip(_rgb(c1), _rgb(c2)))


def shade(c, amount):
    """amount > 0 lightens towards white, amount < 0 darkens towards black."""
    return blend(c, "#ffffff", amount) if amount > 0 else blend(c, "#000000", -amount)


def text_hash(s):
    return sum((i + 1) * ord(ch) for i, ch in enumerate(s))


def round_rect(canvas, x1, y1, x2, y2, r=12, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
           x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return canvas.create_polygon(pts, smooth=True, **kw)


def greeting():
    hour = datetime.now().hour
    return "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"


def roman(n):
    out = ""
    for value, letters in ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"),
                           (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"),
                           (5, "v"), (4, "iv"), (1, "i")):
        while n >= value:
            out, n = out + letters, n - value
    return out


def pick_font(root, names, fallback):
    families = {f.lower(): f for f in tkfont.families(root)}
    return next((families[n.lower()] for n in names if n.lower() in families), fallback)


# ============================================================= drawn ornaments
def draw_wallpaper(c, x1, y1, x2, y2, C, ox=0, oy=0, tags="bg"):
    """Victorian damask: stripes and lozenges. (ox, oy) keeps the pattern lined up
    across different canvases, as if it were one wall behind everything."""
    c.create_rectangle(x1, y1, x2, y2, fill=C["wall"], outline="", tags=tags)
    sx, sy = 46, 58
    gx0, gx1 = int((x1 + ox) // sx) - 1, int((x2 + ox) // sx) + 1
    gy0, gy1 = int((y1 + oy) // sy) - 1, int((y2 + oy) // sy) + 1
    for gx in range(gx0, gx1 + 1):
        if gx % 2 == 0:
            x = gx * sx - ox + sx / 4
            if x1 <= x <= x2:
                c.create_line(x, y1, x, y2, fill=C["motif"], tags=tags)
    for gy in range(gy0, gy1 + 1):
        for gx in range(gx0, gx1 + 1):
            x = gx * sx + (sx / 2 if gy % 2 else 0) - ox
            y = gy * sy - oy
            if not (x1 + 8 <= x <= x2 - 8 and y1 + 14 <= y <= y2 - 14):
                continue
            c.create_polygon(x, y - 14, x + 7, y, x, y + 14, x - 7, y,
                             fill=C["motif2"], outline="", tags=tags)
            c.create_polygon(x, y - 6, x + 3, y, x, y + 6, x - 3, y,
                             fill=C["wall"], outline="", tags=tags)
            for dx in (-13, 13):
                c.create_oval(x + dx - 2, y - 2, x + dx + 2, y + 2,
                              fill=C["motif2"], outline="", tags=tags)


def _curl(x, y, s, up=True, size=6.0):
    """Points of a little spiral curl starting at (x, y); s = +1 curls right, -1 left."""
    pts = []
    cy = y - size if up else y + size
    for i in range(15):
        a = i / 14 * 1.7 * math.pi
        r = size * (1 - 0.5 * a / (2 * math.pi))
        pts += [x + s * r * math.sin(a), cy + (r if up else -r) * math.cos(a)]
    return pts


def draw_flourish(c, x, y, half, color, tags=()):
    """A horizontal ornament:  ~@-----<>-----@~"""
    c.create_polygon(x, y - 5, x + 6, y, x, y + 5, x - 6, y, fill=color, outline="", tags=tags)
    for s in (-1, 1):
        end = x + s * (half - 10)
        c.create_line(x + s * 9, y, end, y, fill=color, tags=tags)
        c.create_oval(x + s * 15 - 2, y - 2, x + s * 15 + 2, y + 2, fill=color, outline="", tags=tags)
        c.create_line(*_curl(end, y, s, True, 6), fill=color, smooth=True, tags=tags)
        c.create_line(*_curl(end, y, s, False, 4), fill=color, smooth=True, tags=tags)


def draw_corner(c, x, y, sx, sy, color, size=20, tags=()):
    """An ornamental corner; (sx, sy) point into the frame."""
    c.create_line(x, y + sy * size, x, y, x + sx * size, y, fill=color, width=2, tags=tags)
    d = 6
    c.create_polygon(x + sx * d, y + sy * (d + 4), x + sx * (d + 4), y + sy * d,
                     x + sx * (d + 8), y + sy * (d + 4), x + sx * (d + 4), y + sy * (d + 8),
                     fill=color, outline="", tags=tags)
    c.create_line(*_curl(x + sx * size, y + sy * 4, -sx, sy < 0, 4), fill=color, smooth=True, tags=tags)
    c.create_line(x + sx * 4, y + sy * size, x + sx * 4, y + sy * (size + 6), fill=color, tags=tags)


def draw_parchment(c, x1, y1, x2, y2, C, seed=0, gutter=None, tags=()):
    """Aged paper: a darker rim, foxing stains, specks, and shading towards the spine."""
    rng = random.Random(seed)
    c.create_rectangle(x1, y1, x2, y2, fill=C["paper"], outline="", tags=tags)
    for _ in range(rng.randint(1, 3)):                       # faint foxing stains
        r = rng.uniform(14, 34)
        x, y = rng.uniform(x1 + r, x2 - r), rng.uniform(y1 + r, y2 - r)
        c.create_oval(x - r, y - r * 0.7, x + r, y + r * 0.7,
                      fill=blend(C["paper"], C["paper_edge"], 0.28), outline="", tags=tags)
    for _ in range(int((x2 - x1) * (y2 - y1) / 1500)):      # specks
        x, y = rng.uniform(x1 + 4, x2 - 4), rng.uniform(y1 + 4, y2 - 4)
        r = rng.choice((0.6, 0.8, 1.1))
        c.create_oval(x - r, y - r, x + r, y + r, outline="",
                      fill=blend(C["paper"], C["paper_dark"], rng.uniform(0.25, 0.6)), tags=tags)
    for i in range(6):                                       # darker, aged rim
        c.create_rectangle(x1 + i, y1 + i, x2 - i, y2 - i, tags=tags,
                           outline=blend(C["paper_dark"], C["paper"], (i + 1) / 6))
    if gutter:                                               # the page curves into the spine
        n, step = 14, 3
        for i in range(n):
            col = blend(C["paper_dark"], C["paper"], (i / n) ** 0.6)
            a = x2 - (i + 1) * step if gutter == "right" else x1 + i * step
            c.create_rectangle(a, y1, a + step, y2, fill=col, outline="", tags=tags)


def draw_quill(c, x, y, C, tags=()):
    """An inkwell with a quill standing in it."""
    c.create_oval(x - 24, y + 16, x + 24, y + 26, fill=C["shadow"], outline="", tags=tags)
    round_rect(c, x - 20, y - 4, x + 20, y + 22, r=9, fill="#2B2532", outline="#120D10", tags=tags)
    c.create_line(x - 12, y + 2, x - 12, y + 14, fill="#5A5266", width=2, tags=tags)
    c.create_rectangle(x - 8, y - 12, x + 8, y - 4, fill="#2B2532", outline="#120D10", tags=tags)
    c.create_rectangle(x - 11, y - 15, x + 11, y - 11, fill=C["gold"], outline=C["gold_lo"], tags=tags)
    # the quill: a curved shaft with a feather vane along it
    p0, p1, p2 = (x + 1, y - 10), (x + 6, y - 48), (x + 34, y - 74)

    def at(t):
        return ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])

    left, right = [], []
    for i in range(21):
        t = i / 20
        px, py = at(t)
        qx, qy = at(min(1, t + 0.01))
        tx, ty = qx - px, qy - py
        norm = math.hypot(tx, ty) or 1
        nx, ny = -ty / norm, tx / norm
        u = max(0.0, (t - 0.28) / 0.72)
        wl, wr = 11 * math.sin(math.pi * u) ** 0.8, 6 * math.sin(math.pi * u) ** 0.8
        left += [px + nx * wl, py + ny * wl]
        right = [px - nx * wr, py - ny * wr] + right
    c.create_polygon(*(left + right), smooth=True, fill="#F4EEDC", outline="#B8A782", tags=tags)
    for i in range(6, 19, 2):
        t = i / 20
        px, py = at(t)
        c.create_line(px, py, px - 7, py + 2, fill="#CDBF9E", tags=tags)
    c.create_line(*sum((list(at(i / 20)) for i in range(21)), []), smooth=True,
                  fill="#9E8E6C", width=2, tags=tags)


# ==================================================================== widgets
class FlatButton(tk.Label):
    """A raised, brass-plate style button that looks the same on every system."""

    def __init__(self, master, text, command, color, fg=None, font=None, padx=16, pady=6):
        super().__init__(master, text=text, font=font, padx=padx, pady=pady, cursor="hand2",
                         relief="raised", bd=2)
        self.command = command
        self.set_colors(color, fg or "#F2E4C4")
        self.bind("<Enter>", lambda e: self.config(bg=self.hover))
        self.bind("<Leave>", lambda e: self.config(bg=self.color))
        self.bind("<Button-1>", lambda e: self.command())

    def set_colors(self, color, fg=None):
        self.color, self.hover = color, shade(color, 0.14)
        self.config(bg=color, fg=fg or self["fg"])


class StarRating(tk.Frame):
    """Five clickable stars with hover preview. Click the same star again to clear."""

    def __init__(self, master, C, font, small_font, command=None):
        super().__init__(master, bg=C["field"])
        self.C, self.value, self.command = C, 0, command
        self.stars = []
        for i in range(1, 6):
            star = tk.Label(self, text="★", font=font, bg=C["field"], cursor="hand2", padx=1)
            star.pack(side="left")
            star.bind("<Enter>", lambda e, i=i: self._paint(i))
            star.bind("<Leave>", lambda e: self._paint(self.value))
            star.bind("<Button-1>", lambda e, i=i: self.set(0 if i == self.value else i, notify=True))
            self.stars.append(star)
        self.words = tk.Label(self, font=small_font, bg=C["field"], fg=C["muted"])
        self.words.pack(side="left", padx=(10, 6))
        self._paint(0)

    def _paint(self, n):
        for i, star in enumerate(self.stars, start=1):
            star.config(fg=self.C["gold"] if i <= n else self.C["rule"])
        self.words.config(text=RATING_WORDS[n])

    def set(self, n, notify=False):
        self.value = n
        self._paint(n)
        if notify and self.command:
            self.command()

    def get(self):
        return self.value


# ===================================================================== intro
class Intro:
    """The entrance: a grand library hall drawn in perspective. Enter walks into it."""
    ZF = 7.0                                  # depth of the far wall
    BOOKS = ("#7B1E1E", "#5A1F17", "#2F5A3F", "#24365A", "#8A5A1F", "#5B2C4F",
             "#6B4528", "#3E2A1C", "#9C4A2A", "#4E5B2A", "#B08A4A", "#1F5258")

    def __init__(self, root, C, F, owner, on_done):
        self.root, self.C, self.F, self.owner, self.on_done = root, C, F, owner, on_done
        self.c = tk.Canvas(root, bg="#120A06", highlightthickness=0, bd=0)
        self.c.place(x=0, y=0, relwidth=1, relheight=1)
        self.entering, self._job = False, None
        self.c.bind("<Configure>", self._resized)
        for key in ("<Return>", "<KP_Enter>", "<space>"):
            root.bind(key, self.enter)

    def _resized(self, event=None):
        if self.entering:
            return
        if self._job:
            self.c.after_cancel(self._job)
        self._job = self.c.after(60, self.draw)

    # ------------------------------------------------------------ the hall
    def draw(self):
        self._job = None
        c = self.c
        w, h = c.winfo_width(), c.winfo_height()
        if w < 200 or h < 200:
            return
        c.delete("all")
        self.cx, self.cy, self.vy = w / 2, h * 0.45, h * 0.6
        self.draw_hall(w, h)
        self.draw_plaque(w, h)

    def P(self, X, Y, Z):
        return self.cx + X * self.cx / Z, self.cy + Y * self.vy / Z

    def quad(self, pts, fill, **kw):
        flat = []
        for p in pts:
            flat += self.P(*p)
        return self.c.create_polygon(*flat, fill=fill, outline="", tags=("hall",), **kw)

    def fog(self, col, Z):
        """Far things fade into the warm window light; near things sink into shadow."""
        t = ((Z - 1) / (self.ZF - 1)) ** 1.35 * 0.78
        col = blend(col, "#E2AE62", t)
        return blend(col, "#000000", (1.9 - Z) * 0.4) if Z < 1.9 else col

    def draw_hall(self, w, h):
        c, ZF, rng = self.c, self.ZF, random.Random(7)
        c.create_rectangle(0, 0, w, h, fill="#120A06", outline="", tags=("hall",))
        # ceiling and floor, in depth slices so the fog can grade them
        Zs = [1 + i * 0.25 for i in range(int((ZF - 1) / 0.25) + 1)]
        for z0, z1 in zip(Zs, Zs[1:]):
            self.quad([(-1, -1.3, z0), (1, -1.3, z0), (1, -1.3, z1), (-1, -1.3, z1)],
                      self.fog("#24160E", z0))
            for j in range(8):                                   # checkerboard floor
                x0 = -1 + j * 0.25
                tile = "#D4BC8E" if (j + int(round((z0 - 1) / 0.25))) % 2 else "#3B291B"
                self.quad([(x0, 1, z0), (x0 + 0.25, 1, z0), (x0 + 0.25, 1, z1), (x0, 1, z1)],
                          self.fog(tile, z0 + 0.12))
        # the far wall, its shelves, and the glowing arched window
        self.quad([(-1, -1.3, ZF), (1, -1.3, ZF), (1, 1, ZF), (-1, 1, ZF)], self.fog("#3A2416", ZF))
        for side in (-1, 1):
            for lvl in range(9):
                yb = 1 - lvl * 0.25
                if yb - 0.22 < -1.3:
                    break
                x = 0.36
                while x < 0.98:
                    dx = rng.uniform(0.03, 0.06)
                    top = yb - 0.22 * rng.uniform(0.7, 0.95)
                    x0, x1 = side * x, side * (x + dx)
                    self.quad([(x0, top, ZF), (x1, top, ZF), (x1, yb, ZF), (x0, yb, ZF)],
                              self.fog(rng.choice(self.BOOKS), ZF - 0.3))
                    x += dx + 0.004
        wx, wy = self.P(0, -0.62, ZF)
        _, wb = self.P(0, 0.86, ZF)
        rpx = 0.3 * self.cx / ZF
        for k in range(10, 0, -1):                                # glow around the window
            r = rpx * (1 + k * 0.32)
            c.create_oval(wx - r, wy - r * 1.4 + (wb - wy) * 0.3, wx + r, wb + r * 0.4,
                          fill=blend("#FFF1C6", self.fog("#3A2416", ZF), k / 10), outline="",
                          tags=("hall",))
        pts = [wx - rpx, wb]
        for i in range(19):
            a = math.pi - math.pi * i / 18
            pts += [wx + rpx * math.cos(a), wy - rpx * math.sin(a)]
        pts += [wx + rpx, wb]
        c.create_polygon(*pts, fill="#FFF6DA", outline="#5A4230", width=2, tags=("hall",))
        c.create_line(wx, wy - rpx, wx, wb, fill="#6A5038", width=2, tags=("hall",))
        for t in (0.25, 0.5, 0.75):
            yy = wy + (wb - wy) * t
            c.create_line(wx - rpx, yy, wx + rpx, yy, fill="#6A5038", tags=("hall",))
        c.create_arc(wx - rpx * 0.55, wy - rpx * 0.55, wx + rpx * 0.55, wy + rpx * 0.55,
                     start=0, extent=180, style="arc", outline="#6A5038", tags=("hall",))
        # the two side walls, lined with books on two storeys
        for X in (-1, 1):
            for z0, z1 in zip(Zs, Zs[1:]):
                self.quad([(X, -1.3, z0), (X, -1.3, z1), (X, 1, z1), (X, 1, z0)], self.fog("#2B1A10", z0))
            storeys = [(1.0, -0.1, 6), (-0.2, -1.25, 5)]
            for bottom, top, levels in storeys:
                dy = (bottom - top) / levels
                for lvl in range(levels):
                    yb = bottom - lvl * dy
                    Z = 1.0
                    while Z < ZF:
                        dz = rng.uniform(0.035, 0.07) * (1 + (Z - 1) * 0.45)
                        if rng.random() > 0.03:
                            top_y = yb - dy * rng.uniform(0.66, 0.9)
                            col = shade(rng.choice(self.BOOKS), rng.uniform(-0.2, 0.15))
                            self.quad([(X, top_y, Z), (X, top_y, Z + dz), (X, yb - 0.01, Z + dz),
                                       (X, yb - 0.01, Z)], self.fog(col, Z))
                        Z += dz + 0.003
                    for z0, z1 in zip(Zs, Zs[1:]):                    # shelf plank
                        self.quad([(X, yb - 0.01, z0), (X, yb - 0.01, z1), (X, yb + 0.03, z1),
                                   (X, yb + 0.03, z0)], self.fog("#5E3C22", z0))
                Z = 1.0
                while Z < ZF:                                          # bookcase uprights
                    self.quad([(X, top, Z), (X, top, Z + 0.07), (X, bottom, Z + 0.07), (X, bottom, Z)],
                              self.fog("#3B2416", Z))
                    Z += 1.15
            # the gallery: a walkway with an iron railing between the two storeys
            g = X * 0.8
            for z0, z1 in zip(Zs, Zs[1:]):
                self.quad([(X, -0.12, z0), (g, -0.12, z0), (g, -0.12, z1), (X, -0.12, z1)],
                          self.fog("#1E130B", z0))
                self.quad([(g, -0.2, z0), (g, -0.2, z1), (g, -0.12, z1), (g, -0.12, z0)],
                          self.fog("#4A2E1A", z0))
                for yy, wd in ((-0.52, 3.2), (-0.28, 1.6)):
                    c.create_line(*self.P(g, yy, z0), *self.P(g, yy, z1), tags=("hall",),
                                  fill=self.fog("#1A110A", z0), width=max(1, wd / z0))
            Z = 1.0
            while Z < ZF:
                c.create_line(*self.P(g, -0.2, Z), *self.P(g, -0.52, Z), tags=("hall",),
                              fill=self.fog("#1A110A", Z), width=max(1, 2.6 / Z))
                Z += 0.1
        # a library ladder leaning on the right-hand shelves
        for zl in (2.3, 2.55):
            c.create_line(*self.P(0.84, 1, zl), *self.P(0.97, -0.12, zl), tags=("hall",),
                          fill=self.fog("#7A5332", zl), width=max(1, 5 / zl))
        for i in range(1, 9):
            t = i / 9
            Xr, Yr = 0.84 + 0.13 * t, 1 - 1.12 * t
            c.create_line(*self.P(Xr, Yr, 2.3), *self.P(Xr, Yr, 2.55), tags=("hall",),
                          fill=self.fog("#7A5332", 2.4), width=2)
        # ceiling beams and hanging lamps
        for zb in (1.4, 2.0, 2.8, 3.9, 5.3):
            self.quad([(-1, -1.3, zb), (1, -1.3, zb), (1, -1.3, zb + 0.12), (-1, -1.3, zb + 0.12)],
                      self.fog("#40281A", zb))
        for zl in (1.9, 3.2, 5.0):
            x, y0 = self.P(0, -1.3, zl)
            _, y1 = self.P(0, -0.78, zl)
            c.create_line(x, y0, x, y1, fill=self.fog("#1A110A", zl), tags=("hall",))
            r = 0.07 * self.cx / zl
            for k in range(5, 0, -1):
                rr = r * (1 + k * 0.6)
                c.create_oval(x - rr, y1 - rr * 0.6 + r, x + rr, y1 + rr * 0.6 + r, outline="",
                              fill=blend("#FFE6A0", self.fog("#24160E", zl), k / 5.5), tags=("hall",))
            c.create_oval(x - r, y1, x + r, y1 + r * 1.6, fill="#FFF2C4", outline="", tags=("hall",))

    def draw_plaque(self, w, h):
        c, C, F = self.c, self.C, self.F
        tags = ("plaque",)
        # a gilded frame around the whole picture
        for inset, col in ((12, C["gold"]), (18, C["gold_lo"])):
            c.create_rectangle(inset, inset, w - inset, h - inset, outline=col, width=2, tags=tags)
        for x, y, sx, sy in ((24, 24, 1, 1), (w - 24, 24, -1, 1), (24, h - 24, 1, -1), (w - 24, h - 24, -1, -1)):
            draw_corner(c, x, y, sx, sy, C["gold"], size=36, tags=tags)
        c.create_text(w / 2, 52, text="~  Ex Libris  ~", font=F["italic"], fill=C["gold"], tags=tags)

        cx = w / 2
        pw, ph = min(620, w - 100), 214
        py1 = min(h * 0.7 - ph / 2, h - ph - 44)
        px1 = cx - pw / 2
        c.create_rectangle(px1 + 6, py1 + 8, px1 + pw + 6, py1 + ph + 8, fill="#000000", outline="", tags=tags)
        c.create_rectangle(px1, py1, px1 + pw, py1 + ph, fill="#26150C", outline=C["gold"], width=2, tags=tags)
        c.create_rectangle(px1 + 7, py1 + 7, px1 + pw - 7, py1 + ph - 7, outline=C["gold_lo"], tags=tags)
        for x, y, sx, sy in ((px1 + 7, py1 + 7, 1, 1), (px1 + pw - 7, py1 + 7, -1, 1),
                             (px1 + 7, py1 + ph - 7, 1, -1), (px1 + pw - 7, py1 + ph - 7, -1, -1)):
            draw_corner(c, x, y, sx, sy, C["gold"], size=18, tags=tags)
        title = f"{self.owner}'s Library"
        c.create_text(cx + 2, py1 + 58 + 2, text=title, font=F["title_big"], fill="#000000", tags=tags)
        c.create_text(cx, py1 + 58, text=title, font=F["title_big"], fill=C["gold_hi"], tags=tags)
        draw_flourish(c, cx, py1 + 98, 150, C["gold"], tags=tags)
        c.create_text(cx, py1 + 120, text="A private collection of rare & beloved volumes",
                      font=F["italic"], fill="#E6D3A8", tags=tags)
        bt = ("plaque", "enter")
        btn = c.create_rectangle(cx - 118, py1 + 142, cx + 118, py1 + 178, fill=C["gold"],
                                 outline=C["gold_hi"], width=2, tags=bt)
        c.create_text(cx, py1 + 160, text="ENTER  THE  LIBRARY", font=F["bold"], fill="#2A1A0E", tags=bt)
        c.create_text(cx, py1 + 196, text="or press Enter", font=F["small_i"], fill="#A8916A", tags=tags)
        c.tag_bind("enter", "<Button-1>", self.enter)
        c.tag_bind("enter", "<Enter>", lambda e: (c.itemconfig(btn, fill=C["gold_hi"]), c.config(cursor="hand2")))
        c.tag_bind("enter", "<Leave>", lambda e: (c.itemconfig(btn, fill=C["gold"]), c.config(cursor="")))

    # ------------------------------------------------------- walking inside
    def enter(self, event=None):
        if self.entering:
            return
        if self._job:                      # entered before the first drawing: draw it now
            self.c.after_cancel(self._job)
            self.draw()
        self.entering = True
        for key in ("<Return>", "<KP_Enter>", "<space>"):
            self.root.unbind(key)
        c = self.c
        c.delete("plaque")
        c.config(cursor="")
        w, h = c.winfo_width(), c.winfo_height()
        cx, cy = w / 2, h * 0.45

        def zoom(i):
            if not c.winfo_exists():
                return
            if i < 12:
                c.scale("hall", cx, cy, 1.18, 1.18)
                c.after(15, zoom, i + 1)
            else:
                c.create_rectangle(0, 0, w, h, fill="#FBE7B5", outline="")
                c.after(120, finish)

        def finish():
            c.destroy()
            self.on_done()

        zoom(0)


# ================================================================ the book
class BookView:
    """The catalogue: an open leather-bound book whose pages really turn."""
    ROW_H, HEAD_H, FOOT_H, COVER = 50, 52, 36, 14

    def __init__(self, app, master):
        self.app = app
        self.c = tk.Canvas(master, highlightthickness=0, bd=0, bg=app.C["leather"])
        self.spread, self.animating, self.dirty = 0, False, False
        self.hits, self.hover_key, self._job = [], None, None
        c = self.c
        c.bind("<Configure>", lambda e: self.schedule())
        c.bind("<Button-1>", self.on_click)
        c.bind("<Double-1>", self.on_double)
        for button in ("<Button-3>", "<Button-2>"):          # right-click (Windows/Linux, macOS)
            c.bind(button, self.on_right)
        c.bind("<Motion>", self.on_motion)
        c.bind("<Leave>", lambda e: self.set_hover(None))
        c.bind("<Button-4>", lambda e: self.turn(-1))       # mouse wheel on Linux
        c.bind("<Button-5>", lambda e: self.turn(1))

    # ---------------------------------------------------------- geometry
    def geom(self):
        w, h = self.c.winfo_width(), self.c.winfo_height()
        L, R, T, B = self.COVER + 4, w - self.COVER - 4, self.COVER, h - self.COVER - 4
        return w, h, L, R, T, B, (L + R) / 2

    def per_page(self):
        _, _, _, _, T, B, _ = self.geom()
        return max(1, int((B - T - self.HEAD_H - self.FOOT_H) // self.ROW_H))

    def spreads(self):
        return max(1, math.ceil(len(self.app.visible) / (2 * self.per_page())))

    def schedule(self):
        if self._job:
            self.c.after_cancel(self._job)
        self._job = self.c.after(30, self.render)

    # ----------------------------------------------------------- drawing
    def render(self):
        self._job = None
        if self.animating:
            self.dirty = True
            return
        c = self.c
        c.delete("all")
        self.hits = []
        w, h, L, R, T, B, M = self.geom()
        if w < 300 or h < 200:
            return
        self.spread = max(0, min(self.spread, self.spreads() - 1))
        self.draw_cover()
        self.draw_page(0, 2 * self.spread, live=True)
        self.draw_page(1, 2 * self.spread + 1, live=True)
        self.draw_gutter()
        if not self.app.visible:
            self.draw_empty()
        self.draw_dogears()

    def draw_cover(self):
        c, C = self.c, self.app.C
        w, h, L, R, T, B, M = self.geom()
        round_rect(c, 0, 0, w, h, r=10, fill=C["leather"], outline=shade(C["leather"], -0.4))
        c.create_rectangle(5, 5, w - 5, h - 5, outline=C["gold_lo"])
        for i in (3, 2, 1):                                   # the thickness of the page block
            c.create_rectangle(L - i, T + i, R + i, B + i, fill=C["paper_edge"], outline=C["paper_dark"])

    def draw_gutter(self):
        c, C = self.c, self.app.C
        _, _, L, R, T, B, M = self.geom()
        c.create_line(M, T, M, B, fill=shade(C["paper_dark"], -0.25), width=2)

    def draw_page(self, side, page_no, live=False):
        c, C, F = self.c, self.app.C, self.app.F
        w, h, L, R, T, B, M = self.geom()
        x1, x2 = (L, M) if side == 0 else (M, R)
        draw_parchment(c, x1, T, x2, B, C, seed=page_no * 7 + 3, gutter="right" if side == 0 else "left")
        xl, xr = (x1 + 30, x2 - 24) if side == 0 else (x1 + 24, x2 - 30)

        # running head
        if side == 0:
            x = xl
            c.create_text(x, T + 24, anchor="w", text="Arranged by", font=F["small_i"], fill=C["muted"])
            x += self.app.measure("small_i", "Arranged by") + 10
            for field in self.app.SORTS:
                on = field == self.app.sort_by
                label = field.capitalize() + ((" ▼" if self.app.sort_desc else " ▲") if on else "")
                key = "small_b" if on else "small"
                c.create_text(x, T + 24, anchor="w", text=label, font=F[key],
                              fill=C["oxblood"] if on else C["ink"], tags=("sort:" + field,))
                x += self.app.measure(key, label) + 12
        else:
            c.create_text((xl + xr) / 2, T + 24, text=self.app.running_head(), font=F["small_i"],
                          fill=C["muted"])
        for dy in (T + 40, T + 43):
            c.create_line(xl, dy, xr, dy, fill=C["rule"])

        # the entries
        per = self.per_page()
        start = page_no * per
        books = self.app.visible[start:start + per]
        y = T + self.HEAD_H
        for book in books:
            self.draw_entry(book, xl, xr, y, live)
            y += self.ROW_H
        if books and start + per >= len(self.app.visible) and y + 34 < B - self.FOOT_H:
            draw_flourish(c, (xl + xr) / 2, y + 22, 46, C["gold_lo"])          # tailpiece: the end
        c.create_text((x1 + x2) / 2, B - 18, text=f"— {roman(page_no + 1)} —", font=F["small_i"],
                      fill=C["muted"])

    def draw_entry(self, book, xl, xr, y, live):
        c, C, F, app = self.c, self.app.C, self.app.F, self.app
        key = book.key
        c.create_rectangle(xl - 8, y + 3, xr + 8, y + self.ROW_H - 5, outline="",
                           fill=self.wash(key) or "", tags=("wash:" + key,))
        col = app.genre_color(book.genre)
        c.create_rectangle(xl, y + 9, xl + 12, y + 39, fill=col, outline=shade(col, -0.4))
        for yy in (y + 13, y + 35):
            c.create_line(xl + 1, yy, xl + 11, yy, fill=C["gold"])
        stars = book.stars if book.rating else "unrated"
        star_font = "stars" if book.rating else "small_i"
        room = xr - xl - 24 - app.measure(star_font, stars) - 12
        c.create_text(xl + 22, y + 17, anchor="w", text=app.fit(book.title, "entry", room),
                      font=F["entry"], fill=C["ink"])
        c.create_text(xr, y + 17, anchor="e", text=stars, font=F[star_font],
                      fill=C["gold_lo"] if book.rating else C["muted"])
        sub = f"by {book.author}   ·   {book.genre.capitalize()}   ·   {book.year}"
        c.create_text(xl + 22, y + 35, anchor="w", text=app.fit(sub, "small_i", xr - xl - 22),
                      font=F["small_i"], fill=C["muted"])
        c.create_line(xl, y + self.ROW_H - 3, xr, y + self.ROW_H - 3, fill=C["rule"], dash=(2, 3))
        if live:
            self.hits.append((xl - 8, y, xr + 8, y + self.ROW_H, key))

    def wash(self, key):
        C, app = self.app.C, self.app
        if key == app.flash_key:
            return C["flash"]
        if key == app.selected:
            return C["select"]
        if key == self.hover_key:
            return blend(C["paper"], C["select"], 0.4)
        return None

    def update_washes(self):
        for _, _, _, _, key in self.hits:
            self.c.itemconfig("wash:" + key, fill=self.wash(key) or "")

    def draw_empty(self):
        c, C, F, app = self.c, self.app.C, self.app.F, self.app
        _, _, L, R, T, B, M = self.geom()
        x, y = (L + M) / 2, (T + B) / 2
        if not app.library.books:
            lines = ("The shelves stand empty.", "Inscribe your first volume on the card to the left.")
        else:
            lines = ("No volume answers to that description.", "Press Esc to clear the search.")
        c.create_text(x, y - 16, text=lines[0], font=F["entry"], fill=C["ink"])
        c.create_text(x, y + 12, text=lines[1], font=F["small_i"], fill=C["muted"], width=M - L - 60,
                      justify="center")
        draw_flourish(c, x, y + 44, 70, C["gold_lo"])
        draw_flourish(c, (M + R) / 2, y, 90, C["gold_lo"])

    def draw_dogears(self):
        c, C, F = self.c, self.app.C, self.app.F
        _, _, L, R, T, B, M = self.geom()
        s = 30
        if self.spread > 0:
            c.create_polygon(L, B - s, L + s, B, L, B, fill=C["leather"], outline="", tags=("prev",))
            c.create_polygon(L, B - s, L + s, B, L + s, B - s, fill=C["paper_dark"],
                             outline=shade(C["paper_dark"], -0.3), tags=("prev",))
            c.create_text(L + s + 10, B - 16, anchor="w", text="‹ turn back", font=F["small_i"],
                          fill=C["oxblood"], tags=("prev",))
        if self.spread < self.spreads() - 1:
            c.create_polygon(R, B - s, R - s, B, R, B, fill=C["leather"], outline="", tags=("next",))
            c.create_polygon(R, B - s, R - s, B, R - s, B - s, fill=C["paper_dark"],
                             outline=shade(C["paper_dark"], -0.3), tags=("next",))
            c.create_text(R - s - 10, B - 16, anchor="e", text="turn the page ›", font=F["small_i"],
                          fill=C["oxblood"], tags=("next",))

    # --------------------------------------------------------- page turns
    def draw_leaf(self, cosv, sinv, face, rows=0):
        """One leaf rotating around the spine, seen from the front.
        cosv = +1 lies flat on the right, -1 flat on the left; face = paper | leather | endpaper."""
        c, C = self.c, self.app.C
        _, _, L, R, T, B, M = self.geom()
        xe = M + (R - M) * cosv if cosv >= 0 else M + (M - L) * cosv
        lift = (B - T) * 0.04 * sinv                # the free edge looks taller: it's nearer to us
        out = 1 if cosv >= 0 else -1
        # the leaf's shadow falls on the page beneath it, beyond the free edge
        reach = (34 * (1 - abs(cosv)) + 8) * sinv
        for k in range(4):
            a, b = xe + out * k * reach / 4, xe + out * (k + 1) * reach / 4
            if min(a, b) >= L and max(a, b) <= R:
                c.create_rectangle(a, T, b, B, outline="", tags=("leaf",),
                                   fill=blend(shade(C["paper"], -0.35), C["paper"], (k + 1) / 4.5))
        base = {"paper": C["paper"], "leather": C["leather"],
                "endpaper": blend(C["navy"], C["paper"], 0.25)}[face]
        light = 0.72 + 0.28 * abs(cosv)
        n = 10
        for i in range(n):
            a, b = i / n, (i + 1) / n
            xa, xb = M + (xe - M) * a, M + (xe - M) * b
            col = blend(shade(base, -0.3), base, ((a + b) / 2) ** 0.5)
            col = shade(col, -(1 - light))
            c.create_polygon(xa, T - lift * a, xb, T - lift * b, xb, B + lift * b, xa, B + lift * a,
                             fill=col, outline=col, tags=("leaf",))

        def edge_y(y, a):                            # follow the perspective of the free edge
            mid = (T + B) / 2
            return y + (y - mid) / ((B - T) / 2) * lift * a

        def seg(a0, a1, y, **kw):
            c.create_line(M + (xe - M) * a0, edge_y(y, a0), M + (xe - M) * a1, edge_y(y, a1),
                          tags=("leaf",), **kw)

        if face == "paper":                          # the text, too far turned to read
            ink = shade(blend(base, C["ink"], 0.3), -(1 - light))
            seg(0.1, 0.9, T + 40, fill=blend(base, C["rule"], 0.8))
            for r in range(rows):
                y = T + self.HEAD_H + r * self.ROW_H
                seg(0.12, 0.12 + 0.3 + (text_hash(str(r)) % 30) / 100, y + 17, fill=ink, width=3)
                seg(0.12, 0.5, y + 35, fill=blend(base, C["muted"], 0.5))
        elif face == "leather":                      # gilt tooling on the cover
            for inset in (16, 22):
                f0, f1 = inset / (R - M), 1 - inset / (R - M)
                seg(f0, f1, T + inset, fill=C["gold"])
                seg(f0, f1, B - inset, fill=C["gold"])
                for f in (f0, f1):
                    c.create_line(M + (xe - M) * f, edge_y(T + inset, f), M + (xe - M) * f,
                                  edge_y(B - inset, f), fill=C["gold"], tags=("leaf",))
            my = (T + B) / 2
            pts = []
            for f, dy in ((0.5, -34), (0.6, 0), (0.5, 34), (0.4, 0)):
                pts += [M + (xe - M) * f, edge_y(my + dy, f)]
            c.create_polygon(*pts, fill="", outline=C["gold"], width=2, tags=("leaf",))
        else:                                        # marbled endpaper swirls
            for k in range(6):
                y0 = T + (B - T) * (k + 0.5) / 6
                pts = []
                for i in range(11):
                    a = i / 10
                    pts += [M + (xe - M) * a, edge_y(y0 + 10 * math.sin(a * 9 + k), a)]
                c.create_line(*pts, smooth=True, fill=blend(base, C["gold"], 0.45), tags=("leaf",))
        c.create_line(xe, T - lift, xe, B + lift, fill=shade(base, -0.35), tags=("leaf",))

    def flip(self, direction, target):
        """Turn one leaf forward (direction=1) or back (-1), landing on spread `target`."""
        if self.animating or target == self.spread:
            return
        self.animating = True
        self.set_hover(None, redraw=False)
        c = self.c
        c.delete("all")
        self.hits = []
        cur, per = self.spread, self.per_page()
        self.draw_cover()
        if direction > 0:                     # beneath: this left page + the new right page
            self.draw_page(0, 2 * cur)
            self.draw_page(1, 2 * target + 1)
            front, back = 2 * cur + 1, 2 * target
        else:
            self.draw_page(0, 2 * target)
            self.draw_page(1, 2 * cur + 1)
            front, back = 2 * cur, 2 * target + 1
        self.draw_gutter()
        rows = lambda page: len(self.app.visible[page * per:(page + 1) * per])   # noqa: E731

        frames = 16

        def step(i):
            if not c.winfo_exists():
                return
            theta = math.pi * (1 - math.cos(math.pi * i / frames)) / 2
            cosv = math.cos(theta) if direction > 0 else -math.cos(theta)
            on_front = (cosv >= 0) == (direction > 0)
            c.delete("leaf")
            self.draw_leaf(cosv, math.sin(theta), "paper", rows(front if on_front else back))
            if i < frames:
                c.after(14, step, i + 1)
            else:
                self.animating = False
                self.spread = target
                self.render()

        step(0)

    def open_cover(self):
        """The first sight of the catalogue: its leather cover swings open."""
        if self.animating:
            return
        self.render()
        self.animating = True
        c, app = self.c, self.app
        w, h, L, R, T, B, M = self.geom()
        ox, oy = self.c.winfo_x(), self.c.winfo_y()
        frames = 22

        def desk(x_to):                       # the bare desk where the book is still shut
            draw_wallpaper(c, 0, 0, x_to, h, app.C, ox, oy, tags=("leaf",))

        def closed():
            c.delete("leaf")
            desk(M)
            self.draw_leaf(1.0, 0.0, "leather")
            c.create_text((M + R) / 2 + 2, (T + B) / 2 - 90 + 2, text=f"{app.owner}'s", font=app.F["title"],
                          fill="#000000", tags=("leaf",))
            c.create_text((M + R) / 2, (T + B) / 2 - 90, text=f"{app.owner}'s", font=app.F["title"],
                          fill=app.C["gold_hi"], tags=("leaf",))
            c.create_text((M + R) / 2, (T + B) / 2 + 90, text="CATALOGUE", font=app.F["bold"],
                          fill=app.C["gold"], tags=("leaf",))

        def step(i):
            if not c.winfo_exists():
                return
            theta = math.pi * (1 - math.cos(math.pi * i / frames)) / 2
            cosv = math.cos(theta)
            c.delete("leaf")
            desk(M if cosv >= 0 else M + (M - L) * cosv)
            self.draw_leaf(cosv, math.sin(theta), "leather" if cosv >= 0 else "endpaper")
            if i < frames:
                c.after(16, step, i + 1)
            else:
                self.animating = False
                self.render()

        closed()
        c.after(450, step, 1)

    def turn(self, d):
        target = self.spread + d
        if 0 <= target < self.spreads():
            self.flip(d, target)

    def show_key(self, key):
        """Turn to the spread that holds this book."""
        keys = [b.key for b in self.app.visible]
        if key not in keys:
            self.render()
            return
        target = keys.index(key) // (2 * self.per_page())
        if target == self.spread or self.animating:
            if not self.animating:
                self.render()
            return
        self.flip(1 if target > self.spread else -1, target)

    # ------------------------------------------------------------- mouse
    def row_at(self, x, y):
        return next((key for x1, y1, x2, y2, key in self.hits if x1 <= x <= x2 and y1 <= y <= y2), None)

    def on_click(self, event):
        if self.animating:
            return
        tags = self.c.gettags("current")
        if "prev" in tags:
            self.turn(-1)
        elif "next" in tags:
            self.turn(1)
        elif any(t.startswith("sort:") for t in tags):
            self.app.sort(next(t for t in tags if t.startswith("sort:"))[5:])
        else:
            key = self.row_at(event.x, event.y)
            if key:
                self.app.select(key)

    def on_double(self, event):
        if not self.animating and self.row_at(event.x, event.y):
            self.app.edit_selected()

    def on_right(self, event):
        key = None if self.animating else self.row_at(event.x, event.y)
        if key:
            self.app.select(key)
            self.app.open_menu(event, key)

    def on_motion(self, event):
        if self.animating:
            return
        tags = self.c.gettags("current")
        key = self.row_at(event.x, event.y)
        clickable = key or {"prev", "next"} & set(tags) or any(t.startswith("sort:") for t in tags)
        self.c.config(cursor="hand2" if clickable else "")
        self.set_hover(key)

    def set_hover(self, key, redraw=True):
        if key != self.hover_key:
            self.hover_key = key
            if redraw and not self.animating:
                self.update_washes()


# ======================================================================== app
class LibraryApp:
    FORM_FIELDS = ("title", "author", "genre", "year")
    SORTS = ("title", "author", "genre", "year", "rating")
    PLACEHOLDER = "Seek a title or an author..."
    CARD_W = 330

    def __init__(self, root: tk.Tk, library: Library, owner: str = OWNER, intro: bool = True):
        self.root, self.library, self.owner = root, library, owner
        self.dark, self.C = False, DAY
        self.sort_by, self.sort_desc = "title", False
        self.search_mode, self.genre_filter = "all", None
        self.unsaved = False
        self.selected, self.flash_key = None, None
        self.visible = []
        self.genre_colors = {}
        self.toast_job, self.hover_spine, self.flicker_job = None, None, None
        self.error_msg, self.editing = "", False
        for genre in sorted({b.genre.lower() for b in library.books.values()}):
            self.genre_color(genre)

        serif = pick_font(root, ("Palatino Linotype", "Book Antiqua", "Palatino", "Georgia", "Garamond",
                                 "Cambria", "DejaVu Serif", "Liberation Serif", "Times New Roman"), "Times")
        fancy = pick_font(root, ("Old English Text MT", "UnifrakturMaguntia", "UnifrakturCook",
                                 "Apple Chancery", "Luminari"), None)
        self.F = {
            "title": (fancy, 34) if fancy else (serif, 30, "bold italic"),
            "title_big": (fancy, 46) if fancy else (serif, 40, "bold italic"),
            "head": (serif, 16, "bold"), "body": (serif, 11), "bold": (serif, 11, "bold"),
            "italic": (serif, 12, "italic"), "small": (serif, 9), "small_b": (serif, 9, "bold"),
            "small_i": (serif, 10, "italic"), "entry": (serif, 12, "bold italic"),
            "stat": (serif, 17, "bold"), "stars": (serif, 13), "star_form": (serif, 19),
        }
        self.fobj = {k: tkfont.Font(root=root, font=v) for k, v in self.F.items()}

        root.title(f"{owner}'s Library")
        height = max(760, min(820, root.winfo_screenheight() - 80))
        root.geometry(f"1240x{height}")
        root.minsize(1100, 760)
        root.configure(bg="#120A06")
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        if intro:
            Intro(root, self.C, self.F, owner, lambda: self.start(opening=True))
        else:
            self.start(opening=False)

    def start(self, opening):
        self._shortcuts()
        self.build()
        self.refresh()
        self.entries["title"].focus_set()
        if opening:
            self.root.after(80, self.book.open_cover)
        self.root.after(2200 if opening else 600, lambda: self.show_toast(
            "Tip: click a spine on the shelf, or fold back a page corner to turn the page",
            self.C["navy"], ms=5000))

    # ------------------------------------------------------------- helpers
    def measure(self, font_key, text):
        return self.fobj[font_key].measure(text)

    def fit(self, text, font_key, width):
        """Shortens text with an ellipsis so it fits in `width` pixels."""
        if self.measure(font_key, text) <= width:
            return text
        while text and self.measure(font_key, text + "…") > width:
            text = text[:-1]
        return text.rstrip() + "…"

    def genre_color(self, genre):
        key = genre.strip().lower()
        if key not in self.genre_colors:
            self.genre_colors[key] = GENRE_COLORS[len(self.genre_colors) % len(GENRE_COLORS)]
        return self.genre_colors[key]

    def typing(self):
        return isinstance(self.root.focus_get(), (tk.Entry, ttk.Entry))

    def _shortcuts(self):
        r = self.root
        for mod in ("Control", "Command"):
            try:
                r.bind(f"<{mod}-s>", lambda e: self.save())
                r.bind(f"<{mod}-f>", lambda e: self.focus_search())
                r.bind(f"<{mod}-n>", lambda e: self.clear_form())
                r.bind(f"<{mod}-d>", lambda e: self.toggle_theme())
            except tk.TclError:          # "Command" only exists on macOS
                pass
        r.bind("<Escape>", lambda e: self.reset_view())
        r.bind("<Prior>", lambda e: self.book.turn(-1))
        r.bind("<Next>", lambda e: self.book.turn(1))
        r.bind("<Left>", lambda e: None if self.typing() else self.book.turn(-1))
        r.bind("<Right>", lambda e: None if self.typing() else self.book.turn(1))
        r.bind("<Up>", lambda e: None if self.typing() else self.move_selection(-1))
        r.bind("<Down>", lambda e: None if self.typing() else self.move_selection(1))
        r.bind("<Delete>", lambda e: None if self.typing() else self.remove_book())
        r.bind_all("<MouseWheel>", self._wheel)

    def _wheel(self, event):
        try:
            over = self.root.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):       # e.g. over a combobox drop-down
            return
        if over is self.book.c:
            self.book.turn(-1 if event.delta > 0 else 1)

    # ================================================================ build
    def build(self):
        C, F = self.C, self.F
        self.root.configure(bg=C["wall"])
        self._styles()
        self.desk = tk.Canvas(self.root, bg=C["wall"], highlightthickness=0, bd=0)
        self.desk.place(x=0, y=0, relwidth=1, relheight=1)
        self.desk.bind("<Configure>", self._desk_resized)
        self._desk_job, self._card_job, self.geo = None, None, {}

        self._build_card()

        # ---- search ----
        bar = self.search_bar = tk.Frame(self.desk, bg=C["paper"], highlightthickness=2,
                                         highlightbackground=C["gold"], highlightcolor=C["gold"])
        tk.Label(bar, text="Seek", font=F["entry"], bg=C["paper"], fg=C["oxblood"]).pack(side="left", padx=(14, 4))
        self.search_var = tk.StringVar()
        self.search_entry = tk.Entry(bar, textvariable=self.search_var, font=F["italic"], relief="flat",
                                     bg=C["paper"], fg=C["muted"], insertbackground=C["ink"],
                                     highlightthickness=0)
        self.search_entry.pack(side="left", fill="x", expand=True, padx=6, pady=8)
        self.placeholder_on = True
        self.search_var.set(self.PLACEHOLDER)
        self.search_var.trace_add("write", lambda *a: self.refresh())
        self.search_entry.bind("<FocusIn>", self._search_focus_in)
        self.search_entry.bind("<FocusOut>", self._search_focus_out)
        tk.Label(bar, text="in", font=F["small_i"], bg=C["paper"], fg=C["muted"]).pack(side="left")
        self.toggle = {}
        for mode in ("all", "title", "author"):
            b = FlatButton(bar, mode.capitalize(), lambda m=mode: self.set_search_mode(m),
                           C["oxblood"], font=F["small_b"], padx=10, pady=2)
            b.pack(side="left", padx=(6, 10 if mode == "author" else 0), pady=6)
            self.toggle[mode] = b

        # ---- genre ribbons, the book, the bottom bar ----
        self.chip_row = tk.Frame(self.desk, bg=C["wall"])
        self.book = BookView(self, self.desk)
        bottom = self.bottom = tk.Frame(self.desk, bg=C["wall"])
        FlatButton(bottom, "Remove volume", self.remove_book, C["oxblood"], font=F["bold"]).pack(side="left")
        FlatButton(bottom, "Save the ledger", self.save, C["forest"], font=F["bold"]).pack(side="left", padx=10)
        self.status = tk.Label(bottom, font=F["italic"], bg=C["wall"])
        self.status.pack(side="right")

        self.toast = tk.Frame(self.root)
        self.menu = tk.Menu(self.root, tearoff=0, bg=C["paper"], fg=C["ink"], font=F["body"],
                            activebackground=C["oxblood"], activeforeground=C["paper"], bd=1)

    def _styles(self):
        C = self.C
        style = ttk.Style(self.root)
        style.theme_use("clam")
        for name, edge in (("Lib.TCombobox", C["rule"]), ("Bad.TCombobox", C["oxblood"])):
            style.configure(name, fieldbackground=C["field"], background=C["paper_edge"],
                            foreground=C["ink"], arrowcolor=C["oxblood"], bordercolor=edge,
                            lightcolor=C["field"] if edge == C["rule"] else edge,
                            darkcolor=C["field"] if edge == C["rule"] else edge,
                            selectbackground=C["select"], selectforeground=C["ink"],
                            insertcolor=C["ink"], padding=5)
        for opt, val in (("background", C["field"]), ("foreground", C["ink"]), ("font", self.F["body"]),
                         ("selectBackground", C["oxblood"]), ("selectForeground", C["paper"])):
            self.root.option_add(f"*TCombobox*Listbox.{opt}", val)

    def _build_card(self):
        """The acquisition card on the left: the form, the collection's figures, the genre mix."""
        C, F = self.C, self.F
        card = self.card = tk.Canvas(self.desk, bg=C["paper"], highlightthickness=0, bd=0)
        card.bind("<Configure>", lambda e: self._schedule_card())
        self.entries = {}
        for field in self.FORM_FIELDS:
            if field == "genre":
                entry = ttk.Combobox(card, style="Lib.TCombobox", font=F["body"])
                entry.bind("<<ComboboxSelected>>", lambda e: self.on_form_typing("genre"))
            else:
                entry = tk.Entry(card, font=F["body"], relief="flat", bg=C["field"], fg=C["ink"],
                                 insertbackground=C["ink"], highlightthickness=1,
                                 highlightbackground=C["rule"], highlightcolor=C["gold"])
            entry.bind("<Return>", lambda e: self.add_book())
            entry.bind("<KeyRelease>", lambda e, fl=field: self.on_form_typing(fl))
            self.entries[field] = entry
        self.stars = StarRating(card, C, F["star_form"], F["small_i"])
        self.add_button = FlatButton(card, "Add to the catalogue", self.add_book, C["gold"],
                                     fg="#2A1A0E", font=F["bold"])
        self.clear_button = FlatButton(card, "Clear", self.clear_form, C["paper_edge"],
                                       fg=C["ink"], font=F["bold"])

    def _schedule_card(self):
        if self._card_job:
            self.card.after_cancel(self._card_job)
        self._card_job = self.card.after(20, self.draw_card)

    def _desk_resized(self, event=None):
        self.layout()
        if self._desk_job:
            self.desk.after_cancel(self._desk_job)
        self._desk_job = self.desk.after(40, self.draw_desk)

    def layout(self):
        w, h = self.desk.winfo_width(), self.desk.winfo_height()
        top = HEADER_H + 12
        mx = 24 + self.CARD_W + 22
        mw = w - mx - 24
        self.geo = {"card": (24, top, self.CARD_W, h - top - 34),
                    "book": (mx - 4, top + 98, mw + 8, h - top - 98 - 66)}
        self.card.place(x=24, y=top, width=self.CARD_W, height=h - top - 34)
        self.search_bar.place(x=mx, y=top, width=mw, height=46)
        self.chip_row.place(x=mx, y=top + 58, width=mw, height=32)
        bx, by, bw, bh = self.geo["book"]
        self.book.c.place(x=bx, y=by, width=bw, height=bh)
        self.bottom.place(x=mx, y=h - 60, width=mw, height=38)

    # ============================================================ drawing
    def draw_desk(self):
        self._desk_job = None
        d, C, F = self.desk, self.C, self.F
        w, h = d.winfo_width(), d.winfo_height()
        if w < 200:
            return
        d.delete("bg")
        draw_wallpaper(d, 0, HEADER_H, w, h, C, tags="bg")
        for x, y, ww, hh in self.geo.values():           # shadows under the card and the book
            d.create_rectangle(x + 7, y + 9, x + ww + 7, y + hh + 9, fill=C["shadow"], outline="", tags="bg")
        d.create_text(w / 2, h - 12, tags="bg", font=F["small_i"], fill=C["on_wall_muted"],
                      text="Ctrl+N  new volume    ·    Ctrl+F  seek    ·    Ctrl+S  save    ·    "
                           "Ctrl+D  night    ·    ← →  turn pages    ·    Del  remove    ·    Esc  reset")
        d.tag_lower("bg")
        self.draw_header()

    def draw_header(self):
        d, C, F = self.desk, self.C, self.F
        d.delete("header")
        self.hover_spine = None
        w = d.winfo_width()
        if w < 200:
            return
        tags = ("header",)
        d.create_rectangle(0, 0, w, HEADER_H, fill=C["header"], outline="", tags=tags)
        rng = random.Random(3)
        for _ in range(70):                                   # wood grain
            y, x = rng.uniform(2, HEADER_H - 8), rng.uniform(-100, w)
            d.create_line(x, y, x + rng.uniform(80, 400), y + rng.uniform(-1.5, 1.5), tags=tags,
                          fill=blend(C["header"], C["wall"], rng.uniform(0.3, 0.8)))
        d.create_line(0, HEADER_H - 7, w, HEADER_H - 7, fill=C["gold_lo"], tags=tags)
        d.create_line(0, HEADER_H - 2, w, HEADER_H - 2, fill=C["gold"], width=3, tags=tags)

        title = f"{self.owner}'s Library"
        d.create_text(32, 50, anchor="w", text=title, font=F["title"], fill="#000000", tags=tags)
        d.create_text(30, 48, anchor="w", text=title, font=F["title"], fill=C["gold_hi"], tags=tags)
        tw = self.measure("title", title)
        total = len(self.library.books)
        sub = f"{greeting()}, {self.owner}   ·   {total} volume{'' if total == 1 else 's'} upon your shelves"
        d.create_text(32, 100, anchor="w", text=sub, font=F["italic"], fill=C["on_wall_muted"], tags=tags)
        draw_flourish(d, 32 + tw / 2, 79, tw / 2, C["gold_lo"], tags=tags)
        candle_x = 32 + max(tw, self.measure("italic", sub)) + 64
        self.draw_candle(candle_x, HEADER_H - 14)

        # ---- day / night plate ----
        x2, y1 = w - 26, 12
        x1, y2 = x2 - 128, y1 + 28
        d.create_rectangle(x1, y1, x2, y2, fill=C["gold"], outline=C["gold_hi"], width=2, tags=("header", "toggle"))
        d.create_text((x1 + x2) / 2, (y1 + y2) / 2, fill="#2A1A0E", font=F["small_b"],
                      text="☀   Day mode" if self.dark else "☾   Night mode", tags=("header", "toggle"))
        d.tag_bind("toggle", "<Button-1>", lambda e: self.toggle_theme())
        d.tag_bind("toggle", "<Enter>", lambda e: d.config(cursor="hand2"))
        d.tag_bind("toggle", "<Leave>", lambda e: d.config(cursor=""))

        # ---- the bookshelf: one spine per book ----
        plank_y, right = HEADER_H - 16, w - 32
        x = right
        self.spine_keys, self.spine_x = [], []
        for idx, book in enumerate(sorted(self.library.books.values(), key=lambda b: b.key)):
            hsh = text_hash(book.key)
            sw, sh = 13 + hsh % 8, 40 + hsh % 22
            if x - sw < candle_x + 50:
                break
            color, tag = self.genre_color(book.genre), f"s{idx}"
            x -= sw
            d.create_rectangle(x, plank_y - sh, x + sw, plank_y, fill=color,
                               outline=shade(color, -0.45), tags=("header", "spine", tag))
            for yy in (plank_y - sh + 5, plank_y - sh + 8, plank_y - 9, plank_y - 6):
                d.create_line(x + 2, yy, x + sw - 2, yy, fill=C["gold"], state="disabled", tags=("header", tag))
            d.create_rectangle(x + 3, plank_y - sh + 13, x + sw - 3, plank_y - sh + 22, state="disabled",
                               fill=blend(color, C["paper"], 0.55), outline="", tags=("header", tag))
            if book.rating:                     # a gilt dot = a rated book
                d.create_oval(x + sw / 2 - 2, plank_y - 17, x + sw / 2 + 2, plank_y - 13,
                              fill=C["gold_hi"], outline="", state="disabled", tags=("header", tag))
            self.spine_x.append((x, x + sw))
            x -= 2
            self.spine_keys.append(book.key)
        if self.spine_keys:
            d.create_rectangle(x - 10, plank_y, right + 10, plank_y + 7, fill="#6B4528",
                               outline="#2A170C", tags=tags)
            for bx in (x + 6, right - 6):
                d.create_polygon(bx - 6, plank_y + 7, bx + 6, plank_y + 7, bx, plank_y + 15,
                                 fill=C["gold_lo"], outline="", tags=tags)
        else:
            d.create_text(right, plank_y - 24, anchor="e", text="Your shelf awaits its first volume",
                          fill=C["on_wall_muted"], font=F["italic"], tags=tags)
        d.bind("<Motion>", self._shelf_motion)
        d.bind("<Leave>", lambda e: self._spine_leave())
        d.bind("<Button-1>", self._shelf_click)

    def draw_candle(self, x, base):
        d, C = self.desk, self.C
        tags = ("header",)
        for k in range(6, 0, -1):                                  # warm halo
            r = 10 + k * 7
            d.create_oval(x - r, base - 74 - r * 0.9, x + r, base - 74 + r * 0.9, outline="", tags=tags,
                          fill=blend(C["header"], "#E9A94A", 0.1 + 0.07 * (6 - k)))
        d.create_oval(x - 26, base - 5, x + 26, base + 7, fill=C["gold_lo"], outline=C["gold"], tags=tags)
        d.create_rectangle(x - 9, base - 12, x + 9, base - 2, fill=C["gold"], outline=C["gold_lo"], tags=tags)
        d.create_rectangle(x - 7, base - 64, x + 7, base - 12, fill="#F1E6CC", outline="#CDBF9F", tags=tags)
        d.create_oval(x - 7, base - 67, x + 7, base - 61, fill="#FAF3E2", outline="#CDBF9F", tags=tags)
        d.create_line(x + 4, base - 62, x + 5, base - 48, fill="#E8DBBB", width=3, tags=tags)   # a drip
        d.create_line(x, base - 64, x, base - 70, fill="#2A1A0E", width=2, tags=tags)
        d.create_polygon(0, 0, 0, 0, smooth=True, fill="#F6B444", outline="", tags=("header", "flame"))
        d.create_polygon(0, 0, 0, 0, smooth=True, fill="#FFF3C4", outline="", tags=("header", "core"))
        self.flame = (x, base - 70)
        if self.flicker_job is None:
            self._flicker()

    def _flicker(self):
        """Sways the candle flame a little, forever."""
        try:
            x, y = self.flame
            sway, tall = random.uniform(-1.6, 1.6), random.uniform(20, 25)
            self.desk.coords("flame", x - 5, y, x - 6, y - 7, x + sway, y - tall, x + 6, y - 7, x + 5, y)
            self.desk.coords("core", x - 2, y, x - 3, y - 4, x + sway / 2, y - tall * 0.45, x + 3, y - 4, x + 2, y)
            self.flicker_job = self.root.after(110, self._flicker)
        except tk.TclError:          # the window is closing
            self.flicker_job = None

    # The shelf uses fixed hit areas (x ranges), so lifting a spine never moves it
    # out from under the mouse and the hover can't flicker.
    def _spine_at(self, x, y):
        if y < 46 or y > HEADER_H - 10:
            return None
        return next((i for i, (x1, x2) in enumerate(self.spine_x) if x1 <= x <= x2 + 2), None)

    def _shelf_motion(self, event):
        idx = self._spine_at(event.x, event.y)
        if idx == self.hover_spine:
            return
        self._spine_leave()
        if idx is not None:
            self._spine_enter(idx)

    def _shelf_click(self, event):
        idx = self._spine_at(event.x, event.y)
        if idx is not None:
            self.select_book(self.spine_keys[idx])

    def _spine_enter(self, idx):
        d, C, F = self.desk, self.C, self.F
        d.move(f"s{idx}", 0, -7)
        d.config(cursor="hand2")
        self.hover_spine = idx
        book = self.library.books[self.spine_keys[idx]]
        x1, y1, x2, y2 = d.bbox(f"s{idx}")
        mid = (y1 + y2) / 2
        rating = f"     {book.stars}" if book.rating else ""
        text = d.create_text(x1 - 18, mid, anchor="e", fill=C["ink"], font=F["small_b"],
                             text=f"{book.title}  —  {book.author}{rating}", tags=("tip",))
        bx1, by1, bx2, by2 = d.bbox(text)
        d.create_rectangle(bx1 - 10, by1 - 6, bx2 + 10, by2 + 6, fill=C["paper"], outline=C["gold"],
                           width=2, tags=("tip",))
        d.create_polygon(bx2 + 11, mid - 6, bx2 + 18, mid, bx2 + 11, mid + 6,
                         fill=C["gold"], outline="", tags=("tip",))
        d.tag_raise(text)

    def _spine_leave(self):
        if self.hover_spine is not None:
            self.desk.move(f"s{self.hover_spine}", 0, 7)
            self.hover_spine = None
        self.desk.delete("tip")
        self.desk.config(cursor="")

    def draw_card(self):
        self._card_job = None
        c, C, F = self.card, self.C, self.F
        w, h = c.winfo_width(), c.winfo_height()
        if w < 100:
            return
        c.delete("all")
        draw_parchment(c, 0, 0, w, h, C, seed=99)
        c.create_rectangle(9, 9, w - 9, h - 9, outline=C["muted"])
        c.create_rectangle(13, 13, w - 13, h - 13, outline=C["gold_lo"])
        for x, y, sx, sy in ((13, 13, 1, 1), (w - 13, 13, -1, 1), (13, h - 13, 1, -1), (w - 13, h - 13, -1, -1)):
            draw_corner(c, x, y, sx, sy, C["gold_lo"], size=18)
        draw_quill(c, w - 62, 64, C)

        c.create_text(30, 42, anchor="w", font=F["head"], fill=C["ink"], tags="ftitle")
        c.create_text(30, 66, anchor="w", font=F["small_i"], fill=C["muted"], tags="fsub")
        draw_flourish(c, w / 2, 98, w / 2 - 36, C["gold_lo"])

        fw = w - 60

        def field(name, x, y, width):
            c.create_text(x, y, anchor="w", text=name.upper(), font=F["small_b"], fill=C["muted"])
            c.create_window(x, y + 10, anchor="nw", window=self.entries[name], width=width, height=30)

        field("title", 30, 116, fw)
        field("author", 30, 170, fw)
        field("genre", 30, 224, fw * 0.6 - 6)
        field("year", 30 + fw * 0.6 + 6, 224, fw * 0.4 - 6)
        c.create_text(30, 278, anchor="w", text="YOUR RATING", font=F["small_b"], fill=C["muted"])
        c.create_window(30, 288, anchor="nw", window=self.stars)
        c.create_text(30, 334, anchor="w", font=F["small_i"], fill=C["oxblood"], width=fw, tags="error")
        c.create_window(30, 350, anchor="nw", window=self.add_button, width=fw * 0.68, height=36)
        c.create_window(30 + fw * 0.68 + 8, 350, anchor="nw", window=self.clear_button,
                        width=fw * 0.32 - 8, height=36)

        draw_flourish(c, w / 2, 408, w / 2 - 36, C["gold_lo"])
        c.create_text(w / 2, 428, text="THE  COLLECTION", font=F["small_b"], fill=C["ink"])
        for i, (key, label) in enumerate((("books", "volumes"), ("authors", "authors"),
                                          ("genres", "genres"), ("rating", "avg. rating"))):
            x = 30 + fw * (i + 0.5) / 4
            c.create_text(x, 456, text="", font=F["stat"], fill=C["oxblood"], tags=("stat:" + key,))
            c.create_text(x, 479, text=label, font=F["small_i"], fill=C["muted"])
        c.create_text(30, 506, anchor="w", text="YOUR GENRE MIX", font=F["small_b"], fill=C["muted"])
        c.create_text(30, 542, anchor="nw", font=F["small_i"], fill=C["muted"], width=fw, tags="gcaption")
        self.update_card()

    def update_card(self):
        c, C = self.card, self.C
        if not c.find_withtag("ftitle"):
            return
        c.itemconfig("ftitle", text="Amend this volume" if self.editing else "Add a volume")
        c.itemconfig("fsub", text="Change anything, then press Update" if self.editing
                     else "Inscribe a new book in the catalogue")
        c.itemconfig("error", text=self.error_msg)
        books = list(self.library.books.values())
        rated = [b.rating for b in books if b.rating]
        stats = {"books": len(books), "authors": len({b.author.lower() for b in books}),
                 "genres": len({b.genre.lower() for b in books}),
                 "rating": f"{sum(rated) / len(rated):.1f}★" if rated else "–"}
        for key, value in stats.items():
            c.itemconfig("stat:" + key, text=value)
        self.draw_genres(books)

    def draw_genres(self, books):
        c, C = self.card, self.C
        c.delete("gbar")
        w = c.winfo_width()
        x1, x2, y = 30, w - 30, 518
        counts = Counter(b.genre.strip().lower() for b in books)
        total = sum(counts.values())
        c.create_rectangle(x1 - 2, y - 2, x2 + 2, y + 14, fill=C["paper_edge"], outline=C["gold_lo"], tags="gbar")
        ordered = counts.most_common()
        if self.genre_filter in counts:
            ordered.sort(key=lambda gn: gn[0] != self.genre_filter)      # active one first
        x = x1
        for genre, n in ordered:
            seg = (x2 - x1) * n / total
            faded = self.genre_filter and genre != self.genre_filter
            color = blend(self.genre_color(genre), C["paper"], 0.7) if faded else self.genre_color(genre)
            item = c.create_rectangle(x, y, x + seg, y + 12, fill=color, outline=C["paper"], tags="gbar")
            c.tag_bind(item, "<Button-1>",
                       lambda e, g=genre: self.set_genre_filter(None if g == self.genre_filter else g))
            c.tag_bind(item, "<Enter>", lambda e: c.config(cursor="hand2"))
            c.tag_bind(item, "<Leave>", lambda e: c.config(cursor=""))
            x += seg
        if total:
            top, n = counts.most_common(1)[0]
            c.itemconfig("gcaption", text=f"Mostly {top.capitalize()} ({n} of {total}). "
                                          f"Click a colour, or a ribbon above the book, to filter.")
        else:
            c.itemconfig("gcaption", text="Add volumes to see your genre mix.")

    def draw_chips(self, books):
        if getattr(self, "_drawing_chips", False):       # measuring can trigger a resize event
            return
        self._drawing_chips = True
        try:
            self._draw_chips(books)
        finally:
            self._drawing_chips = False

    def _draw_chips(self, books):
        C, F = self.C, self.F
        for child in self.chip_row.winfo_children():
            child.destroy()
        counts = Counter(b.genre.strip().lower() for b in books)
        if not counts:
            return
        on = self.genre_filter is None
        FlatButton(self.chip_row, f"All  {sum(counts.values())}", lambda: self.set_genre_filter(None),
                   C["gold"] if on else blend(C["gold"], C["wall"], 0.6),
                   fg="#2A1A0E" if on else C["on_wall"], font=F["small_b"], padx=12, pady=3
                   ).pack(side="left", padx=(0, 8))
        self.chip_row.update_idletasks()
        room = (self.geo.get("book", (0, 0, 780))[2] or 780) - 90      # leave space for "+N more"
        shown = 0
        ordered = counts.most_common()
        if self.genre_filter in counts:
            ordered.sort(key=lambda gn: gn[0] != self.genre_filter)      # active ribbon first
        for genre, n in ordered:
            color = self.genre_color(genre)
            active = genre == self.genre_filter
            bg = shade(color, 0.08) if active else blend(color, C["wall"], 0.45)
            text = f"{genre.capitalize()}  {n}" + ("   ✕" if active else "")
            chip = FlatButton(self.chip_row, text,
                              lambda g=genre: self.set_genre_filter(None if g == self.genre_filter else g),
                              bg, fg=C["on_wall"], font=F["small_b"] if active else F["small"],
                              padx=12, pady=3)
            chip.pack(side="left", padx=(0, 6))
            self.chip_row.update_idletasks()
            if self.chip_row.winfo_reqwidth() > room and shown:
                chip.destroy()
                break
            shown += 1
        if len(counts) > shown:
            tk.Label(self.chip_row, text=f"+{len(counts) - shown} more", font=F["small_i"],
                     bg=C["wall"], fg=C["on_wall_muted"]).pack(side="left", padx=4)

    # ============================================================= refresh
    def query(self):
        return "" if self.placeholder_on else self.search_var.get().strip()

    def running_head(self):
        bits = []
        if self.query():
            bits.append(f"seeking “{self.query()}”")
        if self.genre_filter:
            bits.append(f"in {self.genre_filter.capitalize()}")
        if bits:
            return f"{len(self.visible)} volume{'' if len(self.visible) == 1 else 's'} " + " ".join(bits)
        return f"The Catalogue of {self.owner}'s Library"

    def visible_books(self):
        text = self.query()
        try:
            if not text:
                books = list(self.library.books.values())
            elif self.search_mode == "title":
                books = self.library.search_by_title(text)
            elif self.search_mode == "author":
                books = self.library.search_by_author(text)
            else:
                books = self.library.search(text)
        except BookNotFoundError:
            books = []
        if self.genre_filter:
            books = [b for b in books if b.genre.lower() == self.genre_filter]
        return sorted(books, key=lambda b: sort_key(b, self.sort_by), reverse=self.sort_desc)

    def refresh(self):
        C = self.C
        self.visible = self.visible_books()
        if self.selected not in self.library.books:
            self.selected = None
        all_books = list(self.library.books.values())
        for mode, button in self.toggle.items():
            on = mode == self.search_mode
            button.set_colors(C["oxblood"] if on else C["paper_edge"], C["paper"] if on else C["ink"])
        self.entries["genre"]["values"] = sorted({b.genre for b in all_books}, key=str.lower)
        self.update_card()
        self.draw_chips(all_books)
        self.draw_header()
        self.book.render()
        shown = f"Showing {len(self.visible)} of {len(all_books)}"
        if self.unsaved:
            self.status.config(text=f"●  unsaved changes      {shown}", fg=C["unsaved"])
        else:
            self.status.config(text=f"✓  all changes saved      {shown}", fg=C["saved"])

    # ============================================================== events
    def _search_focus_in(self, event=None):
        if self.placeholder_on:
            self.placeholder_on = False
            self.search_entry.config(fg=self.C["ink"])
            self.search_var.set("")

    def _search_focus_out(self, event=None):
        if not self.search_var.get():
            self.placeholder_on = True
            self.search_entry.config(fg=self.C["muted"])
            self.search_var.set(self.PLACEHOLDER)

    def focus_search(self):
        self.search_entry.focus_set()
        self.search_entry.select_range(0, "end")

    def set_search_mode(self, mode):
        self.search_mode = mode
        self.refresh()

    def set_genre_filter(self, genre):
        self.genre_filter = genre
        self.book.spread = 0
        self.refresh()

    def reset_view(self):
        self.genre_filter = None
        if not self.placeholder_on:
            self.search_var.set("")
            self.book.c.focus_set()
            self._search_focus_out()
        self.selected = None
        self.refresh()

    def sort(self, col):
        if col == self.sort_by:
            self.sort_desc = not self.sort_desc
        else:
            self.sort_by, self.sort_desc = col, col == "rating"     # best-rated first
        self.refresh()
        if self.selected:
            self.book.show_key(self.selected)

    def mark(self, field, bad=True):
        widget = self.entries[field]
        if isinstance(widget, ttk.Combobox):
            widget.config(style="Bad.TCombobox" if bad else "Lib.TCombobox")
        else:
            widget.config(highlightbackground=self.C["oxblood"] if bad else self.C["rule"],
                          highlightcolor=self.C["oxblood"] if bad else self.C["gold"],
                          highlightthickness=2 if bad else 1)

    def set_error(self, text):
        self.error_msg = text
        self.card.itemconfig("error", text=text)

    def on_form_typing(self, field):
        self.mark(field, False)
        self.set_error("")
        self.editing = self.entries["title"].get().strip().lower() in self.library.books
        self.update_card()
        C = self.C
        if self.editing:
            self.add_button.config(text="Update the entry")
            self.add_button.set_colors(C["navy"], C["paper"])
        else:
            self.add_button.config(text="Add to the catalogue")
            self.add_button.set_colors(C["gold"], "#2A1A0E")

    def show_toast(self, text, color, action=None, action_text="UNDO", ms=2800):
        if self.toast_job:
            self.root.after_cancel(self.toast_job)
        for child in self.toast.winfo_children():
            child.destroy()
        C, F = self.C, self.F
        self.toast.config(bg=C["paper"], highlightthickness=2, highlightbackground=C["gold"])
        tk.Frame(self.toast, bg=color, width=8).pack(side="left", fill="y")
        tk.Label(self.toast, text=text, bg=C["paper"], fg=C["ink"], font=F["italic"],
                 padx=14, pady=10).pack(side="left")
        if action:
            btn = tk.Label(self.toast, text=action_text, bg=C["oxblood"], fg=C["paper"], font=F["small_b"],
                           padx=14, pady=6, cursor="hand2", relief="raised", bd=2)
            btn.pack(side="left", padx=(0, 10))
            btn.bind("<Button-1>", lambda e: (self.hide_toast(), action()))
            ms = 6000
        self.toast.place(relx=1.0, rely=1.0, x=-24, y=-22, anchor="se")
        self.toast.lift()
        self.toast_job = self.root.after(ms, self.hide_toast)

    def hide_toast(self):
        self.toast_job = None
        self.toast.place_forget()

    def clear_form(self):
        for field, entry in self.entries.items():
            entry.delete(0, "end")
            self.mark(field, False)
        self.stars.set(0)
        self.set_error("")
        self.selected = None
        self.book.update_washes()
        self.on_form_typing("title")
        self.entries["title"].focus_set()

    def fill_form(self, book):
        for field in self.FORM_FIELDS:
            self.entries[field].delete(0, "end")
            self.entries[field].insert(0, str(getattr(book, field)))
            self.mark(field, False)
        self.stars.set(book.rating)
        self.on_form_typing("title")

    def select(self, key):
        self.selected = key
        self.fill_form(self.library.books[key])
        self.book.update_washes()

    def edit_selected(self):
        if self.selected:
            self.entries["author"].focus_set()
            self.entries["author"].select_range(0, "end")

    def select_book(self, key):
        if key not in {b.key for b in self.visible}:    # hidden by a search / filter -> show everything
            self.genre_filter = None
            if not self.placeholder_on:
                self.search_var.set("")
                self._search_focus_out()
            self.refresh()
        self.select(key)
        self.book.show_key(key)

    def move_selection(self, d):
        keys = [b.key for b in self.visible]
        if not keys:
            return
        i = keys.index(self.selected) + d if self.selected in keys else 0
        self.select_book(keys[max(0, min(i, len(keys) - 1))])

    def open_menu(self, event, key):
        book = self.library.books[key]
        C, menu = self.C, self.menu
        menu.delete(0, "end")
        menu.add_command(label=f"  {book.title}", state="disabled")
        menu.add_separator()
        menu.add_command(label="  ✎   Amend", command=self.edit_selected)
        for n in range(5, 0, -1):
            stars = "★" * n + "☆" * (5 - n)       # (kept outside the f-string for Python < 3.12)
            menu.add_command(label=f"  {stars}   {RATING_WORDS[n]}",
                             command=lambda n=n: self.rate(key, n),
                             foreground=C["gold_lo"] if n == book.rating else C["ink"])
        if book.rating:
            menu.add_command(label="  Clear rating", command=lambda: self.rate(key, 0))
        menu.add_command(label=f"  Show only {book.genre}",
                         command=lambda: self.set_genre_filter(book.genre.lower()))
        menu.add_separator()
        menu.add_command(label="  ✕   Remove", command=self.remove_book, foreground=C["oxblood"])
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    # ============================================================= actions
    def flash(self, key):
        self.flash_key = key
        self.refresh()
        self.book.show_key(key)

        def stop():
            if self.flash_key == key:
                self.flash_key = None
                self.book.update_washes()
        self.root.after(1500, stop)

    def add_book(self):
        values = {f: self.entries[f].get() for f in self.FORM_FIELDS}
        for f in (f for f, v in values.items() if not v.strip()):
            self.mark(f)
        try:
            book = Book(*(values[f] for f in self.FORM_FIELDS), self.stars.get())
        except ValueError as e:
            if "Year" in str(e):
                self.mark("year")
            self.set_error("⚠  " + str(e))
            return
        is_new = self.library.add(book)
        self.genre_color(book.genre)
        self.unsaved = True
        self.clear_form()
        self.flash(book.key)
        if is_new:
            self.show_toast(f"'{book.title}' has joined the collection", self.C["forest"])
        else:
            self.show_toast(f"'{book.title}' amended", self.C["navy"])

    def rate(self, key, n):
        old = self.library.books[key]
        self.library.add(Book(old.title, old.author, old.genre, old.year, n))
        self.unsaved = True
        if self.selected == key:
            self.stars.set(n)
        self.flash(key)
        self.show_toast(f"★  '{old.title}': {RATING_WORDS[n]}", self.C["gold"])

    def remove_book(self):
        if not self.selected:
            self.show_toast("Choose a volume in the catalogue first", self.C["amber"])
            return
        try:
            book = self.library.remove(self.selected)
        except BookNotFoundError as e:
            self.show_toast(str(e), self.C["oxblood"])
            return
        self.unsaved = True
        self.clear_form()
        self.refresh()
        self.show_toast(f"'{book.title}' was taken off the shelf", self.C["oxblood"],
                        action=lambda: self.undo_remove(book))

    def undo_remove(self, book):
        self.library.add(book)
        self.flash(book.key)
        self.show_toast(f"'{book.title}' is back on the shelf", self.C["forest"])

    def save(self):
        try:
            count = self.library.save()
        except OSError as e:
            messagebox.showerror("Could not save", str(e), parent=self.root)
            return
        self.unsaved = False
        self.refresh()
        self.show_toast(f"The ledger is saved: {count} volume{'' if count == 1 else 's'}", self.C["forest"])

    def toggle_theme(self):
        state = {
            "form": {f: e.get() for f, e in self.entries.items()},
            "rating": self.stars.get(),
            "search": None if self.placeholder_on else self.search_var.get(),
            "selected": self.selected,
            "spread": self.book.spread,
        }
        self.hide_toast()
        if self.flicker_job:
            self.root.after_cancel(self.flicker_job)
            self.flicker_job = None
        for child in self.root.winfo_children():
            child.destroy()
        self.dark = not self.dark
        self.C = NIGHT if self.dark else DAY
        self.build()
        for f, v in state["form"].items():
            self.entries[f].insert(0, v)
        self.stars.set(state["rating"])
        if state["search"]:
            self._search_focus_in()
            self.search_var.set(state["search"])
        self.selected = state["selected"]
        self.book.spread = state["spread"]
        self.refresh()
        self.on_form_typing("title")

    def on_close(self):
        if self.unsaved:
            answer = messagebox.askyesnocancel("Unsaved changes", "Save your changes before closing?",
                                               parent=self.root)
            if answer is None:
                return
            if answer:
                try:
                    self.library.save()
                except OSError as e:
                    messagebox.showerror("Could not save", str(e), parent=self.root)
                    return
        self.root.destroy()


def run_gui(filename=DATA_FILE, intro=True):
    library = Library(filename)
    library.load()
    try:
        root = tk.Tk()
    except tk.TclError:
        print("No screen found. Colab can't open windows -- run this on your own computer "
              "(Jupyter / VS Code), or run:  python main.py")
        return
    LibraryApp(root, library, intro=intro)
    if library.load_warnings:
        messagebox.showwarning("Some rows were skipped", "\n".join(library.load_warnings), parent=root)
    root.mainloop()


if __name__ == "__main__":
    run_gui()
