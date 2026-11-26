"""Genera gli asset della watchface "Neon HUD" (450x450, Watch Face Format).
background.png  -> decorazioni statiche (anelli vuoti, linee, icone, etichette, cornici)
w_*.png          -> icone meteo
preview.png      -> anteprima con valori di esempio (stessa geometria di watchface.xml)
"""
import math, sys, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
FONT = sys.argv[2] if len(sys.argv) > 2 else "roboto_cond_semibold.ttf"
FONT_M = FONT.replace("semibold", "medium")
os.makedirs(OUT, exist_ok=True)

S = 4                      # supersampling
W = 450
CY = (79, 245, 240)        # ciano neon
CYD = (20, 70, 72)         # ciano spento (tracce)
RD = (255, 64, 52)         # rosso neon
RDD = (80, 18, 16)         # rosso spento
WH = (210, 255, 252)       # bianco-ciano


def P(v):
    return int(round(v * S))


def font(sz, medium=False):
    return ImageFont.truetype(FONT_M if medium else FONT, P(sz))


class Layer:
    """Strato disegnato in supersampling; il bagliore si ottiene sfocando una copia."""

    def __init__(self, w=W, h=W):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (P(w), P(h)), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def arc(self, cx, cy, r, a0, a1, col, th):
        # angoli WFF: 0 = ore 12, senso orario -> PIL: 0 = ore 3
        box = [P(cx - r), P(cy - r), P(cx + r), P(cy + r)]
        self.d.arc(box, a0 - 90, a1 - 90, fill=col, width=P(th))
        for a in (a0, a1):  # estremità arrotondate
            x = cx + r * math.sin(math.radians(a)) - 0
            y = cy - r * math.cos(math.radians(a))
            # raggio di disegno: PIL disegna lo spessore verso l'interno
            rr = r - th / 2
            x = cx + rr * math.sin(math.radians(a)); y = cy - rr * math.cos(math.radians(a))
            self.d.ellipse([P(x - th / 2), P(y - th / 2), P(x + th / 2), P(y + th / 2)], fill=col)

    def line(self, pts, col, th=2):
        self.d.line([(P(x), P(y)) for x, y in pts], fill=col, width=P(th), joint="curve")

    def poly(self, pts, col, outline=None, th=2):
        self.d.polygon([(P(x), P(y)) for x, y in pts], fill=col)
        if outline:
            self.line(pts + [pts[0]], outline, th)

    def ell(self, cx, cy, rx, ry, col=None, outline=None, th=2):
        self.d.ellipse([P(cx - rx), P(cy - ry), P(cx + rx), P(cy + ry)], fill=col,
                       outline=outline, width=P(th) if outline else 0)

    def rrect(self, x0, y0, x1, y1, r, col=None, outline=None, th=2):
        self.d.rounded_rectangle([P(x0), P(y0), P(x1), P(y1)], P(r), fill=col,
                                 outline=outline, width=P(th) if outline else 0)

    def text(self, x, y, s, sz, col, anchor="mm", medium=False):
        self.d.text((P(x), P(y)), s, font=font(sz, medium), fill=col, anchor=anchor)

    def render(self, glow=8, strength=2.0):
        g = self.im.filter(ImageFilter.GaussianBlur(P(glow) / 2))
        a = g.getchannel("A").point(lambda v: min(255, int(v * strength)))
        g.putalpha(a)
        out = Image.alpha_composite(g, self.im)
        return out.resize((self.w, self.h), Image.LANCZOS)


# ------------------------------------------------------------------ geometria
BAT = (116, 126, 35)       # cx, cy, r
HR = (225, 94, 46)
STP = (332, 0)
A0, SPAN = 225, 270        # anelli aperti in basso
TIME_Y = 251
DATE_Y = 311
ROW1 = (76, 342, 290, 372)  # calorie
ROW2 = (96, 377, 290, 407)  # distanza
WX = (298, 342, 362, 400)   # box meteo


def chamfer_box(x0, y0, x1, y1, c):
    return [(x0, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1), (x0 + c, y1), (x0, y1 - c)]


def lightning(L, cx, cy, s, col):
    pts = [(0.15, -1), (-0.55, 0.12), (-0.05, 0.12), (-0.25, 1), (0.55, -0.15), (0.05, -0.15)]
    L.poly([(cx + x * s, cy + y * s) for x, y in pts], col)


def heart(L, cx, cy, s, col, ecg_col=(0, 0, 0, 255)):
    pts = []
    for i in range(80):
        t = 2 * math.pi * i / 80
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 16, cy + y * s / 16))
    L.poly(pts, col)
    e = s / 16
    L.line([(cx - 14 * e, cy - 1 * e), (cx - 6 * e, cy - 1 * e), (cx - 3 * e, cy - 8 * e), (cx + 1 * e, cy + 7 * e),
            (cx + 4 * e, cy - 4 * e), (cx + 6 * e, cy - 1 * e), (cx + 14 * e, cy - 1 * e)], ecg_col, 1.6)


def foot(L, cx, cy, s, col, flip=False):
    k = -1 if flip else 1
    L.ell(cx, cy, 0.42 * s, 0.62 * s, col)
    L.ell(cx + k * 0.05 * s, cy + 0.95 * s, 0.3 * s, 0.26 * s, col)


def flame(L, cx, cy, s, col):
    out = [(0.05, -1), (0.3, -0.6), (0.6, -0.25), (0.68, 0.2), (0.52, 0.62), (0.18, 0.92), (-0.22, 0.92),
           (-0.55, 0.62), (-0.68, 0.2), (-0.55, -0.2), (-0.32, 0.05), (-0.25, -0.45)]
    L.poly([(cx + x * s, cy + y * s) for x, y in out], col)
    inn = [(0.02, -0.05), (0.3, 0.3), (0.3, 0.62), (0.05, 0.8), (-0.25, 0.65), (-0.3, 0.35)]
    L.poly([(cx + x * s, cy + y * s) for x, y in inn], (0, 0, 0, 255))


def pin(L, cx, cy, s, col):
    L.ell(cx, cy - 0.3 * s, 0.5 * s, 0.5 * s, None, col, 2)
    L.poly([(cx - 0.43 * s, cy - 0.05 * s), (cx, cy + 0.75 * s), (cx + 0.43 * s, cy - 0.05 * s)], col)
    L.ell(cx, cy - 0.3 * s, 0.5 * s, 0.5 * s, col)
    L.ell(cx, cy - 0.3 * s, 0.2 * s, 0.2 * s, (0, 0, 0, 255))


def cloud(L, cx, cy, s, col, th=2.4):
    L.d.arc([P(cx - 0.95 * s), P(cy - 0.25 * s), P(cx - 0.25 * s), P(cy + 0.45 * s)], 90, 270, fill=col, width=P(th))
    L.d.arc([P(cx - 0.6 * s), P(cy - 0.75 * s), P(cx + 0.35 * s), P(cy + 0.2 * s)], 180, 330, fill=col, width=P(th))
    L.d.arc([P(cx + 0.05 * s), P(cy - 0.4 * s), P(cx + 0.95 * s), P(cy + 0.45 * s)], 260, 90, fill=col, width=P(th))
    L.line([(cx - 0.6 * s, cy + 0.45 * s), (cx + 0.5 * s, cy + 0.45 * s)], col, th)


# ------------------------------------------------------------------ sfondo
def background():
    L = Layer()
    # --- batteria
    cx, cy, r = BAT
    L.arc(cx, cy, r + 5, A0, A0 + SPAN, CYD + (255,), 9)
    L.arc(cx, cy, r - 7, A0 + 8, A0 + SPAN - 8, CY + (200,), 1.6)
    lightning(L, cx, cy + r + 2, 11, CY + (255,))
    L.text(cx, cy + r + 21, "BATTERIA", 13, CY + (255,))
    # --- battito
    cx, cy, r = HR
    L.arc(cx, cy, r + 5, A0, A0 + SPAN, RDD + (255,), 10)
    L.arc(cx, cy, r - 8, A0 + 8, A0 + SPAN - 8, RD + (190,), 1.6)
    heart(L, cx, cy + r + 1, 13, RD + (255,))
    L.text(cx, cy + r + 24, "FREQUENZA CARDIACA", 11.5, RD + (255,))
    # --- passi
    x = STP[0]
    foot(L, x - 7, 66, 9, CY + (255,))
    foot(L, x + 8, 76, 9, CY + (255,), True)
    L.rrect(x - 36, 147, x + 36, 167, 10, (10, 40, 42, 255), CY + (150,), 1.4)
    L.text(x, 157.5, "PASSI", 14, CY + (255,))
    # --- separatore superiore
    yA, yB = 202, 194
    L.line([(30, yA), (82, yA), (96, yB), (354, yB), (368, yA), (420, yA)], RD + (255,), 2)
    for i in range(3):
        L.line([(40, yA - 12 + i * 4), (56, yA - 12 + i * 4)], RD + (220,), 1.2)
        L.line([(394, yA - 12 + i * 4), (410, yA - 12 + i * 4)], RD + (220,), 1.2)
    L.ell(372, 184, 2.2, 2.2, RD + (255,))
    L.line([(372, 184), (392, 184), (399, 177)], RD + (255,), 1.6)
    L.rrect(384, 168, 400, 175, 1, None, RD + (255,), 1.2)
    # --- riga data: riquadro giorno + linee laterali
    L.poly(chamfer_box(74, DATE_Y - 14, 130, DATE_Y + 14, 6), RDD + (120,), RD + (255,), 2)
    L.line([(346, DATE_Y), (390, DATE_Y)], RD + (255,), 1.6)
    L.ell(346, DATE_Y, 2.6, 2.6, RD + (255,))
    # --- separatore inferiore
    yA, yB = 327, 334
    L.line([(36, yA), (90, yA), (100, yB), (350, yB), (360, yA), (414, yA)], RD + (255,), 2)
    L.poly([(219, yB - 2), (225, yB - 9), (231, yB - 2)], RD + (255,))
    L.ell(60, yA + 9, 2.4, 2.4, RD + (255,)); L.ell(68, yA + 9, 2.4, 2.4, RD + (255,))
    L.ell(382, yA + 9, 2.4, 2.4, RD + (255,)); L.ell(390, yA + 9, 2.4, 2.4, RD + (255,))
    # --- righe calorie / distanza
    for (x0, y0, x1, y1), label, icon in ((ROW1, "CALORIE", "flame"), (ROW2, "DISTANZA", "pin")):
        L.poly(chamfer_box(x0, y0, x1, y1, 6), (25, 4, 4, 255), RD + (230,), 1.4)
        if icon == "flame":
            flame(L, x0 + 13, y0 + 13, 8, RD + (255,))
        else:
            pin(L, x0 + 13, y0 + 12, 8, RD + (255,))
        L.text(x0 + 26, y0 + 10, label, 11.5, RD + (255,), anchor="lm")
        L.rrect(x0 + 26, y1 - 9, x1 - 10, y1 - 4, 2.5, RDD + (255,))
        L.text(x1 - 31, y0 + 13, "kcal" if icon == "flame" else "km", 12, RD + (255,), anchor="lm", medium=True)
    # --- box meteo
    x0, y0, x1, y1 = WX
    L.poly(chamfer_box(x0, y0, x1, y1, 9), (6, 34, 36, 255), CY + (255,), 2)
    return L.render()


# ------------------------------------------------------------------ icone meteo
WI = (40, 26)  # dimensioni icona


def wicon(kind):
    w, h = WI
    L = Layer(w, h)
    cx, cy = w / 2, h / 2 + 1
    c = CY + (255,)
    if kind == "sun":
        L.ell(cx, cy, 6, 6, c)
        for i in range(8):
            a = math.radians(i * 45)
            L.line([(cx + 9 * math.cos(a), cy + 9 * math.sin(a)), (cx + 12.5 * math.cos(a), cy + 12.5 * math.sin(a))], c, 2)
    elif kind == "moon":
        L.ell(cx, cy, 10, 10, c)
        L.ell(cx + 5, cy - 4, 8.5, 8.5, (0, 0, 0, 0))
        L.d.ellipse([P(cx - 3.5), P(cy - 12.5), P(cx + 13.5), P(cy + 4.5)], fill=(0, 0, 0, 0))
    else:
        cloud(L, cx, cy - 3, 10.5, c, 2.2)
        if kind == "rain":
            for dx in (-6, 0, 6):
                L.line([(cx + dx + 2, cy + 5), (cx + dx - 1, cy + 11)], c, 2)
        elif kind == "snow":
            for dx in (-6, 0, 6):
                L.ell(cx + dx, cy + 8, 1.6, 1.6, c)
        elif kind == "storm":
            lightning(L, cx, cy + 7, 6, c)
    return L.render(glow=4, strength=1.4)


# ------------------------------------------------------------------ anteprima
def preview(bg, sample):
    im = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    im.alpha_composite(bg)
    L = Layer()
    bat, hr, steps, temp = sample["bat"], sample["hr"], sample["steps"], sample["temp"]
    cx, cy, r = BAT
    L.arc(cx, cy, r + 5, A0, A0 + SPAN * bat / 100, CY + (255,), 9)
    L.text(cx, cy - 2, f"{bat}%", 27, CY + (255,))
    cx, cy, r = HR
    L.arc(cx, cy, r + 5, A0, A0 + SPAN * min(hr, 200) / 200, RD + (255,), 10)
    L.text(cx, cy - 2, f"{hr}", 36, RD + (255,))
    L.text(STP[0], 121, f"{steps}", 34, WH + (255,))
    # ora
    hh, mm, ss = sample["time"]
    L.text(225 - 98, TIME_Y, f"{hh:02d}", 84, CY + (255,))
    L.text(225 - 49, TIME_Y - 4, ":", 70, CY + (255,))
    L.text(225, TIME_Y, f"{mm:02d}", 84, CY + (255,))
    L.text(225 + 49, TIME_Y - 4, ":", 70, CY + (255,))
    L.text(225 + 98, TIME_Y, f"{ss:02d}", 84, CY + (255,))
    # data
    dow, day, mon, yr = sample["date"]
    L.text(102, DATE_Y, dow, 21, RD + (255,))
    L.text(160, DATE_Y, f"{day}", 30, CY + (255,))
    L.text(216, DATE_Y, mon, 30, WH + (255,))
    L.text(290, DATE_Y, f"{yr}", 30, RD + (255,))
    # calorie / distanza (stima dai passi)
    kcal = round(steps * 0.04); km = steps * 0.00075
    for (x0, y0, x1, y1), val, unit, frac in ((ROW1, f"{kcal}", "kcal", min(1, steps / 10000)),
                                             (ROW2, f"{int(km)},{int(km * 10) % 10}", "km", min(1, steps / 10000))):
        L.text(x1 - 34, y0 + 11, val, 21, RD + (255,), anchor="rm")
        L.rrect(x0 + 26, y1 - 9, x0 + 26 + (x1 - 10 - x0 - 26) * frac, y1 - 4, 2.5, RD + (255,))
    x0, y0, x1, y1 = WX
    L.text((x0 + x1) / 2 + 2, y0 + 43, f"{temp}°", 22, WH + (255,))
    im.alpha_composite(L.render())
    ic = wicon("rain")
    im.alpha_composite(ic, (int((x0 + x1) / 2 - WI[0] / 2), y0 + 5))
    return im


bg = background()
bg.save(f"{OUT}/background.png")
for k in ("sun", "moon", "cloud", "rain", "snow", "storm"):
    wicon(k).save(f"{OUT}/w_{k}.png")
pv = preview(bg, dict(bat=20, hr=168, steps=9000, temp=25, time=(16, 40, 8), date=("VEN", 23, "SET", 2022)))
# maschera rotonda per l'anteprima
m = Image.new("L", (W * 4, W * 4), 0); ImageDraw.Draw(m).ellipse([0, 0, W * 4 - 1, W * 4 - 1], fill=255)
m = m.resize((W, W), Image.LANCZOS)
out = Image.new("RGBA", (W, W), (0, 0, 0, 0)); out.paste(pv, (0, 0), m)
out.save(f"{OUT}/preview.png")
print("ok")
