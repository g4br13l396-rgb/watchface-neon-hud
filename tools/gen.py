"""Genera gli asset della watchface "Neon HUD" (450x450, Watch Face Format v2).

Tutta la grafica è disegnata in BIANCO e la luminosità è codificata nell'alpha:
sull'orologio ogni strato viene colorato con tintColor scelto dall'utente.

bg_primary.png  -> decorazioni del colore principale (ciano di default)
bg_accent.png   -> decorazioni del colore secondario (rosso di default)
w_*.png         -> icone meteo (colore principale)
preview.png     -> anteprima con i colori di default e valori di esempio
preview_alt.png -> anteprima con un'altra coppia di colori (solo controllo)

Uso: python3 tools/gen.py <cartella_uscita> tools/roboto_cond_semibold.ttf
"""
import math, sys, os
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

OUT = sys.argv[1] if len(sys.argv) > 1 else "out"
FONT = sys.argv[2] if len(sys.argv) > 2 else "roboto_cond_semibold.ttf"
FONT_M = FONT.replace("semibold", "medium")
os.makedirs(OUT, exist_ok=True)

S = 4                       # supersampling
W = 450
FULL = (255, 255, 255, 255)
HOLE = "HOLE"               # foro trasparente (es. linea ECG dentro il cuore)


def A(a):                   # bianco con alpha = luminosità relativa
    return (255, 255, 255, a)


DIM_P = A(70)               # tracce spente colore principale
DIM_A = A(75)               # tracce spente colore secondario


def P(v):
    return int(round(v * S))


def font(sz, medium=False):
    return ImageFont.truetype(FONT_M if medium else FONT, P(sz))


class Layer:
    def __init__(self, w=W, h=W):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (P(w), P(h)), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.mask = Image.new("L", self.im.size, 0)      # fori
        self.md = ImageDraw.Draw(self.mask)

    def _pick(self, col):
        if col == HOLE:
            return self.md, 255
        return self.d, col

    def arc(self, cx, cy, r, a0, a1, col, th):
        # angoli WFF: 0 = ore 12, senso orario; PIL disegna lo spessore verso l'interno del raggio r
        box = [P(cx - r), P(cy - r), P(cx + r), P(cy + r)]
        self.d.arc(box, a0 - 90, a1 - 90, fill=col, width=P(th))
        rr = r - th / 2
        for a in (a0, a1):
            x = cx + rr * math.sin(math.radians(a)); y = cy - rr * math.cos(math.radians(a))
            self.d.ellipse([P(x - th / 2), P(y - th / 2), P(x + th / 2), P(y + th / 2)], fill=col)

    def line(self, pts, col, th=2):
        d, c = self._pick(col)
        d.line([(P(x), P(y)) for x, y in pts], fill=c, width=P(th), joint="curve")

    def poly(self, pts, col, outline=None, th=2):
        d, c = self._pick(col)
        d.polygon([(P(x), P(y)) for x, y in pts], fill=c)
        if outline:
            self.line(pts + [pts[0]], outline, th)

    def ell(self, cx, cy, rx, ry, col=None, outline=None, th=2):
        box = [P(cx - rx), P(cy - ry), P(cx + rx), P(cy + ry)]
        if col is not None:
            d, c = self._pick(col)
            d.ellipse(box, fill=c)
        if outline is not None:
            self.d.ellipse(box, outline=outline, width=P(th))

    def rrect(self, x0, y0, x1, y1, r, col=None, outline=None, th=2):
        self.d.rounded_rectangle([P(x0), P(y0), P(x1), P(y1)], P(r), fill=col,
                                 outline=outline, width=P(th) if outline else 0)

    def text(self, x, y, s, sz, col, anchor="mm", medium=False):
        self.d.text((P(x), P(y)), s, font=font(sz, medium), fill=col, anchor=anchor)

    def render(self, glow=8, strength=2.0):
        g = self.im.filter(ImageFilter.GaussianBlur(P(glow) / 2))
        g.putalpha(g.getchannel("A").point(lambda v: min(255, int(v * strength))))
        out = Image.alpha_composite(g, self.im)
        out.putalpha(ImageChops.subtract(out.getchannel("A"), self.mask))
        out = out.resize((self.w, self.h), Image.LANCZOS)
        # bianco puro: solo l'alpha porta l'informazione
        white = Image.new("RGBA", out.size, (255, 255, 255, 0)); white.putalpha(out.getchannel("A"))
        return white


# ------------------------------------------------------------------ geometria (uguale a watchface.xml)
BAT = (116, 126, 35)
HR = (225, 94, 46)
STP = (332, 0)
A0, SPAN = 225, 270
TIME_Y = 251
DATE_Y = 311
ROW1 = (76, 342, 290, 372)
ROW2 = (96, 377, 290, 407)
WX = (298, 342, 362, 400)
WI = (40, 26)


def chamfer_box(x0, y0, x1, y1, c):
    return [(x0, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1), (x0 + c, y1), (x0, y1 - c)]


def lightning(L, cx, cy, s, col):
    pts = [(0.15, -1), (-0.55, 0.12), (-0.05, 0.12), (-0.25, 1), (0.55, -0.15), (0.05, -0.15)]
    L.poly([(cx + x * s, cy + y * s) for x, y in pts], col)


def heart(L, cx, cy, s, col):
    pts = []
    for i in range(80):
        t = 2 * math.pi * i / 80
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s / 16, cy + y * s / 16))
    L.poly(pts, col)
    e = s / 16
    L.line([(cx - 14 * e, cy - e), (cx - 6 * e, cy - e), (cx - 3 * e, cy - 8 * e), (cx + e, cy + 7 * e),
            (cx + 4 * e, cy - 4 * e), (cx + 6 * e, cy - e), (cx + 14 * e, cy - e)], HOLE, 1.6)


def foot(L, cx, cy, s, col, flip=False):
    k = -1 if flip else 1
    L.ell(cx, cy, 0.42 * s, 0.62 * s, col)
    L.ell(cx + k * 0.05 * s, cy + 0.95 * s, 0.3 * s, 0.26 * s, col)


def flame(L, cx, cy, s, col):
    out = [(0.05, -1), (0.3, -0.6), (0.6, -0.25), (0.68, 0.2), (0.52, 0.62), (0.18, 0.92), (-0.22, 0.92),
           (-0.55, 0.62), (-0.68, 0.2), (-0.55, -0.2), (-0.32, 0.05), (-0.25, -0.45)]
    L.poly([(cx + x * s, cy + y * s) for x, y in out], col)
    inn = [(0.02, -0.05), (0.3, 0.3), (0.3, 0.62), (0.05, 0.8), (-0.25, 0.65), (-0.3, 0.35)]
    L.poly([(cx + x * s, cy + y * s) for x, y in inn], HOLE)


def pin(L, cx, cy, s, col):
    L.poly([(cx - 0.43 * s, cy - 0.05 * s), (cx, cy + 0.75 * s), (cx + 0.43 * s, cy - 0.05 * s)], col)
    L.ell(cx, cy - 0.3 * s, 0.5 * s, 0.5 * s, col)
    L.ell(cx, cy - 0.3 * s, 0.2 * s, 0.2 * s, HOLE)


def cloud(L, cx, cy, s, col, th=2.4):
    L.d.arc([P(cx - 0.95 * s), P(cy - 0.25 * s), P(cx - 0.25 * s), P(cy + 0.45 * s)], 90, 270, fill=col, width=P(th))
    L.d.arc([P(cx - 0.6 * s), P(cy - 0.75 * s), P(cx + 0.35 * s), P(cy + 0.2 * s)], 180, 330, fill=col, width=P(th))
    L.d.arc([P(cx + 0.05 * s), P(cy - 0.4 * s), P(cx + 0.95 * s), P(cy + 0.45 * s)], 260, 90, fill=col, width=P(th))
    L.line([(cx - 0.6 * s, cy + 0.45 * s), (cx + 0.5 * s, cy + 0.45 * s)], col, th)


# ------------------------------------------------------------------ sfondo: due strati
def backgrounds():
    Lp, La = Layer(), Layer()      # principale, secondario
    # batteria (principale)
    cx, cy, r = BAT
    Lp.arc(cx, cy, r + 5, A0, A0 + SPAN, DIM_P, 9)
    Lp.arc(cx, cy, r - 7, A0 + 8, A0 + SPAN - 8, A(200), 1.6)
    lightning(Lp, cx, cy + r + 2, 11, FULL)
    Lp.text(cx, cy + r + 21, "BATTERIA", 13, FULL)
    # battito (secondario)
    cx, cy, r = HR
    La.arc(cx, cy, r + 5, A0, A0 + SPAN, DIM_A, 10)
    La.arc(cx, cy, r - 8, A0 + 8, A0 + SPAN - 8, A(190), 1.6)
    heart(La, cx, cy + r + 1, 13, FULL)
    La.text(cx, cy + r + 24, "FREQUENZA CARDIACA", 11.5, FULL)
    # passi (principale)
    x = STP[0]
    foot(Lp, x - 7, 66, 9, FULL)
    foot(Lp, x + 8, 76, 9, FULL, True)
    Lp.rrect(x - 36, 147, x + 36, 167, 10, A(32), A(150), 1.4)
    Lp.text(x, 157.5, "PASSI", 14, FULL)
    # separatore superiore (secondario)
    yA, yB = 202, 194
    La.line([(30, yA), (82, yA), (96, yB), (354, yB), (368, yA), (420, yA)], FULL, 2)
    for i in range(3):
        La.line([(40, yA - 12 + i * 4), (56, yA - 12 + i * 4)], A(220), 1.2)
        La.line([(394, yA - 12 + i * 4), (410, yA - 12 + i * 4)], A(220), 1.2)
    La.ell(372, 184, 2.2, 2.2, FULL)
    La.line([(372, 184), (392, 184), (399, 177)], FULL, 1.6)
    La.rrect(384, 168, 400, 175, 1, None, FULL, 1.2)
    # riga data (secondario)
    La.poly(chamfer_box(74, DATE_Y - 14, 130, DATE_Y + 14, 6), A(40), FULL, 2)
    La.line([(346, DATE_Y), (390, DATE_Y)], FULL, 1.6)
    La.ell(346, DATE_Y, 2.6, 2.6, FULL)
    # separatore inferiore (secondario)
    yA, yB = 327, 334
    La.line([(36, yA), (90, yA), (100, yB), (350, yB), (360, yA), (414, yA)], FULL, 2)
    La.poly([(219, yB - 2), (225, yB - 9), (231, yB - 2)], FULL)
    for xx in (60, 68, 382, 390):
        La.ell(xx, yA + 9, 2.4, 2.4, FULL)
    # righe calorie / distanza (secondario)
    for (x0, y0, x1, y1), label, icon in ((ROW1, "CALORIE", "flame"), (ROW2, "DISTANZA", "pin")):
        La.poly(chamfer_box(x0, y0, x1, y1, 6), A(22), A(230), 1.4)
        (flame if icon == "flame" else pin)(La, x0 + 13, y0 + (13 if icon == "flame" else 12), 8, FULL)
        La.text(x0 + 26, y0 + 10, label, 11.5, FULL, anchor="lm")
        La.rrect(x0 + 26, y1 - 9, x1 - 10, y1 - 4, 2.5, DIM_A)
        La.text(x1 - 31, y0 + 13, "kcal" if icon == "flame" else "km", 12, FULL, anchor="lm", medium=True)
    # box meteo (principale)
    x0, y0, x1, y1 = WX
    Lp.poly(chamfer_box(x0, y0, x1, y1, 9), A(32), FULL, 2)
    return Lp.render(), La.render()


def wicon(kind):
    w, h = WI
    L = Layer(w, h)
    cx, cy = w / 2, h / 2 + 1
    if kind == "sun":
        L.ell(cx, cy, 6, 6, FULL)
        for i in range(8):
            a = math.radians(i * 45)
            L.line([(cx + 9 * math.cos(a), cy + 9 * math.sin(a)), (cx + 12.5 * math.cos(a), cy + 12.5 * math.sin(a))], FULL, 2)
    elif kind == "moon":
        L.ell(cx, cy, 10, 10, FULL)
        L.ell(cx + 5, cy - 4, 8.5, 8.5, HOLE)
    else:
        cloud(L, cx, cy - 3, 10.5, FULL, 2.2)
        if kind == "rain":
            for dx in (-6, 0, 6):
                L.line([(cx + dx + 2, cy + 5), (cx + dx - 1, cy + 11)], FULL, 2)
        elif kind == "snow":
            for dx in (-6, 0, 6):
                L.ell(cx + dx, cy + 8, 1.6, 1.6, FULL)
        elif kind == "storm":
            lightning(L, cx, cy + 7, 6, FULL)
    return L.render(glow=4, strength=1.4)


# ------------------------------------------------------------------ anteprima
def tint(img, rgb):
    t = Image.new("RGBA", img.size, rgb + (0,)); t.putalpha(img.getchannel("A")); return t


def preview(bp, ba, C1, C2, sample):
    WH = (238, 238, 238)
    im = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    im.alpha_composite(tint(bp, C1)); im.alpha_composite(tint(ba, C2))
    L = Layer()
    bat, hr, steps, temp = sample["bat"], sample["hr"], sample["steps"], sample["temp"]
    cx, cy, r = BAT
    L.arc(cx, cy, r + 5, A0, A0 + SPAN * bat / 100, C1 + (255,), 9)
    L.text(cx, cy - 2, f"{bat}%", 27, C1 + (255,))
    cx, cy, r = HR
    L.arc(cx, cy, r + 5, A0, A0 + SPAN * min(hr, 200) / 200, C2 + (255,), 10)
    L.text(cx, cy - 2, f"{hr}", 36, C2 + (255,))
    L.text(STP[0], 121, f"{steps}", 34, WH + (255,))
    hh, mm, ss = sample["time"]
    for dx, s in ((-98, f"{hh:02d}"), (0, f"{mm:02d}"), (98, f"{ss:02d}")):
        L.text(225 + dx, TIME_Y, s, 84, C1 + (255,))
    for dx in (-49, 49):
        L.text(225 + dx, TIME_Y - 4, ":", 70, C1 + (255,))
    dow, day, mon, yr = sample["date"]
    L.text(102, DATE_Y, dow, 21, C2 + (255,))
    L.text(160, DATE_Y, f"{day}", 30, C1 + (255,))
    L.text(216, DATE_Y, mon, 30, WH + (255,))
    L.text(290, DATE_Y, f"{yr}", 30, C2 + (255,))
    kcal = round(steps * 0.04); km = steps * 0.00075; frac = min(1, steps / 10000)
    for (x0, y0, x1, y1), val in ((ROW1, f"{kcal}"), (ROW2, f"{int(km)},{int(km * 10) % 10}")):
        L.text(x1 - 34, y0 + 11, val, 21, C2 + (255,), anchor="rm")
        L.rrect(x0 + 26, y1 - 9, x0 + 26 + (x1 - 10 - x0 - 26) * frac, y1 - 4, 2.5, C2 + (255,))
    x0, y0, x1, y1 = WX
    L.text((x0 + x1) / 2 + 2, y0 + 43, f"{temp}°", 22, WH + (255,))
    # il Layer di anteprima usa colori veri: componiamo RGB+alpha senza sbiancare
    g = L.im.filter(ImageFilter.GaussianBlur(P(8) / 2))
    g.putalpha(g.getchannel("A").point(lambda v: min(255, int(v * 2.0))))
    im.alpha_composite(Image.alpha_composite(g, L.im).resize((W, W), Image.LANCZOS))
    im.alpha_composite(tint(wicon("rain"), C1), (int((x0 + x1) / 2 - WI[0] / 2), y0 + 5))
    m = Image.new("L", (W * 4, W * 4), 0); ImageDraw.Draw(m).ellipse([0, 0, W * 4 - 1, W * 4 - 1], fill=255)
    out = Image.new("RGBA", (W, W), (0, 0, 0, 0)); out.paste(im, (0, 0), m.resize((W, W), Image.LANCZOS))
    return out


bp, ba = backgrounds()
bp.save(f"{OUT}/bg_primary.png"); ba.save(f"{OUT}/bg_accent.png")
for k in ("sun", "moon", "cloud", "rain", "snow", "storm"):
    wicon(k).save(f"{OUT}/w_{k}.png")
SAMPLE = dict(bat=20, hr=168, steps=9000, temp=25, time=(16, 40, 8), date=("VEN", 23, "SET", 2022))
preview(bp, ba, (79, 245, 240), (255, 64, 52), SAMPLE).save(f"{OUT}/preview.png")
preview(bp, ba, (57, 255, 120), (255, 149, 0), SAMPLE).save(f"{OUT}/preview_alt.png")
print("ok")
