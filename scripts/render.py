"""Vintage documentary renderer: four looks mixed in one film, driven by shots.json.

  A  postcard  - framed sepia photos on parchment, typewriter labels, cream quote text
  B  title / plates - dark grunge paper, glass plates with tape, gold serif titles, 3D fly-through
  C  year      - full-screen image, year arriving digit by digit, info box, light leaks, grid-shatter flash
  D  desk / living - desk of photos with push-in, 2.5D living photos with smoke, end card

Usage:
  python3 render.py PROJECT/shots.json preview 1.0,4.5,8.2      -> PROJECT/preview.jpg
  python3 render.py PROJECT/shots.json video PROJECT/video.mp4    (START=/END= env for a slice)
See references/shot-schema.md for the format.
"""
import os, sys, json, math, shutil, subprocess
import multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1920, 1080, 30
SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FD = os.path.join(SK, "assets", "fonts") + "/"
HANDF = FD + "PinyonScript.ttf"

def ffmpeg_bin():
    f = shutil.which("ffmpeg")
    if f: return f
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

# ================================================================ helpers
def font(name, size, wght=None):
    f = ImageFont.truetype(FD + name, size)
    if wght: f.set_variation_by_axes([wght])
    return f

def cl(x): return min(max(x, 0.0), 1.0)
def ease(x): x = cl(x); return x * x * (3 - 2 * x)
def eout(x): x = cl(x); return 1 - (1 - x) ** 3
def ein(x): x = cl(x); return x ** 3
def lerp(a, b, t): return a + (b - a) * t

def noise(h, w, scale, seed):
    r = np.random.default_rng(seed).random((max(2, h // scale + 2), max(2, w // scale + 2))).astype(np.float32)
    return np.asarray(Image.fromarray((r * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255

def fbm(h, w, seed, scales=(500, 200, 70, 20, 5), amps=(0.35, 0.25, 0.18, 0.12, 0.1)):
    return sum(a * noise(h, w, s, seed + i) for i, (s, a) in enumerate(zip(scales, amps))) / sum(amps)

def to_img(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
def arr(im): return np.asarray(im, np.float32) / 255
def with_alpha(im, k):
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * k))); return im

SH = np.array([0x3E, 0x2A, 0x18]) / 255; MD = np.array([0xB0, 0x86, 0x50]) / 255; HI = np.array([0xE8, 0xCD, 0xA0]) / 255
def grade(img, mode="sepia", contrast=1.05, fade=0.0):
    a = arr(img.convert("L"))
    lo, hi = np.percentile(a, 1), np.percentile(a, 99.3)
    a = np.clip((a - lo) / (hi - lo + 1e-6), 0, 1)
    a = np.clip((a - 0.5) * contrast + 0.5, 0, 1)
    a = fade * 0.5 + (1 - fade) * a
    t = a[..., None]
    if mode == "bw":
        c = 0.05 + 0.88 * np.concatenate([t * 1.0, t * 0.985, t * 0.96], -1)
    else:
        c = np.where(t < 0.5, SH + (MD - SH) * (t / 0.5), MD + (HI - MD) * ((t - 0.5) / 0.5))
    return to_img(c)

def shadowed(card, off=(14, 18), blur=16, op=0.55):
    pad = blur * 3
    out = Image.new("RGBA", (card.width + 2 * pad + abs(off[0]), card.height + 2 * pad + abs(off[1])), (0, 0, 0, 0))
    sh = Image.new("RGBA", card.size, (0, 0, 0, 0)); sh.putalpha(card.getchannel("A").point(lambda v: int(v * op)))
    out.alpha_composite(sh, (pad + off[0], pad + off[1]))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(card, (pad, pad))
    return out

def framed(img, w, border=0.045, color=(232, 218, 188), radius=16, seed=1, worn=True):
    h = int(img.height * w / img.width); ph = img.resize((w, h), Image.LANCZOS)
    b = int(w * border); W2, H2 = w + 2 * b, h + 2 * b
    n = fbm(H2, W2, seed, (90, 25, 6), (0.5, 0.3, 0.2))
    card = to_img(np.ones((H2, W2, 3), np.float32) * (np.array(color) / 255) * (0.84 + 0.2 * n)[..., None]).convert("RGBA")
    pa = arr(ph.convert("RGB"))
    yy, xx = np.mgrid[0:h, 0:w]; e = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]).astype(np.float32)
    pa *= (0.86 + 0.14 * np.clip(e / 25, 0, 1))[..., None]
    card.paste(to_img(pa), (b, b))
    mask = Image.new("L", (W2, H2), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, W2 - 1, H2 - 1], radius, fill=255)
    if worn:
        m = arr(mask); yy, xx = np.mgrid[0:H2, 0:W2]
        d = np.minimum.reduce([xx, yy, W2 - 1 - xx, H2 - 1 - yy]).astype(np.float32)
        m = np.where(d < 5, m * (noise(H2, W2, 4, seed + 9) > (0.55 - d * 0.1)), m)
        mask = to_img(m)
    card.putalpha(mask)
    return shadowed(card), (W2, H2)

def cam(img, cx, cy, z, ang=0.0, size=(W, H)):
    c, s = math.cos(ang), math.sin(ang)
    a, bb, d, e = c / z, -s / z, s / z, c / z
    return img.transform(size, Image.AFFINE, (a, bb, cx - size[0] / 2 * a - size[1] / 2 * bb, d, e, cy - size[0] / 2 * d - size[1] / 2 * e),
                         resample=Image.BICUBIC)

def put(canvas, layer, cx, cy, scale=1.0, ang=0.0, alpha=1.0):
    l = layer
    if scale != 1: l = l.resize((max(1, int(l.width * scale)), max(1, int(l.height * scale))), Image.BICUBIC)
    if ang: l = l.rotate(ang, Image.BICUBIC, expand=True)
    if alpha < 1: l = with_alpha(l, alpha)
    canvas.paste(l, (int(cx - l.width / 2), int(cy - l.height / 2)), l)

def over(base_rgb, layer_rgba):
    base_rgb.paste(layer_rgba, (0, 0), layer_rgba); return base_rgb

def text_layer(lines, fnt, fill, spacing=1.35, shadow=True):
    asc, desc = fnt.getmetrics(); lh = int((asc + desc) * spacing)
    wmax = int(max(fnt.getlength(l) for l in lines)) + 20
    im = Image.new("RGBA", (wmax + 20, lh * len(lines) + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        if shadow: d.text((12, 12 + i * lh), l, font=fnt, fill=(20, 12, 5, 110))
        d.text((10, 10 + i * lh), l, font=fnt, fill=fill)
    return im

def label(text, size=46, rot=0.0):
    f = font("SpecialElite.ttf", size)
    tw = int(f.getlength(text)); asc, desc = f.getmetrics()
    pw, ph = tw + 44, asc + desc + 22
    strip = np.ones((ph, pw, 3), np.float32) * np.array([110, 74, 44]) / 255 * (0.85 + 0.25 * fbm(ph, pw, 3, (40, 10, 3), (0.5, 0.3, 0.2)))[..., None]
    im = to_img(strip).convert("RGBA"); im.putalpha(225)
    ImageDraw.Draw(im).text((22, 10), text, font=f, fill=(242, 228, 202, 255))
    im = shadowed(im, off=(5, 7), blur=6, op=0.5)
    return im.rotate(rot, Image.BICUBIC, expand=True) if rot else im

HAND = ["My dearest, the summer has been long and the city is quiet now,", "we wait each evening for news that does not come,",
        "the fields are planted and mother asks of you daily,", "I keep your letters folded in the drawer by the window,",
        "they say it will all be over soon, but no one knows when,", "write to me when you can, even a single line,",
        "the tree by the gate did not flower this year,", "father has gone to the station again to ask for word,"]

def handwriting(canvas, color, alpha, seed, size=50, step=80, rot=-3):
    rng = np.random.default_rng(seed); f = ImageFont.truetype(HANDF, size)
    lay = Image.new("RGBA", canvas.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i in range(canvas.height // step + 1):
        d.text((40 + rng.integers(-30, 30), 30 + i * step), HAND[(i + seed) % 8] + " " + HAND[(i + seed + 3) % 8], font=f, fill=color + (int(255 * alpha),))
    canvas.alpha_composite(lay.rotate(rot, Image.BICUBIC))

def make_letters(text, size):
    tf = font("Cinzel.ttf", size, 700); letters = []; x = 0
    for ch in text:
        wch = tf.getlength(ch)
        if ch != " ":
            asc, desc = tf.getmetrics(); im = Image.new("RGBA", (int(wch) + 30, asc + desc + 30), (0, 0, 0, 0))
            m = Image.new("L", im.size, 0); ImageDraw.Draw(m).text((15, 15), ch, font=tf, fill=255)
            gy = np.linspace(0, 1, im.height)[:, None]
            col = np.array([0xC8, 0x90, 0x2E]) / 255 * (1 - gy[..., None]) + np.array([0xF2, 0xC1, 0x4E]) / 255 * gy[..., None]
            gold = to_img(np.broadcast_to(col, (im.height, im.width, 3))).convert("RGBA"); gold.putalpha(m)
            letters.append((ch, x, shadowed(gold, off=(4, 6), blur=6, op=0.75)))
        x += wch
    return letters, x

def fit_size(text, size, maxw):
    while size > 40 and font("Cinzel.ttf", size, 700).getlength(text) > maxw: size -= 4
    return size

def make_digits(year):
    yf = font("Montserrat.ttf", 200, 900); out = []; xx = 0
    for ch in year:
        wch = yf.getlength(ch); asc, desc = yf.getmetrics()
        im = Image.new("RGBA", (int(wch) + 20, asc + desc + 20), (0, 0, 0, 0)); ImageDraw.Draw(im).text((10, 10), ch, font=yf, fill=(242, 234, 223, 255))
        out.append((xx, shadowed(im, off=(4, 6), blur=8, op=0.45))); xx += wch
    return out

def glass_plate(img, pw, tape=True):
    phh = int(img.height * pw / img.width); ph = img.resize((pw, phh), Image.LANCZOS).convert("RGBA")
    g = Image.new("RGBA", (pw + 70, phh + 70), (255, 255, 255, 22)); dd = ImageDraw.Draw(g)
    dd.rectangle([0, 0, g.width - 1, g.height - 1], outline=(240, 235, 225, 140), width=3)
    g.alpha_composite(ph, (35, 35))
    if tape:
        for (tx, ty, ta) in ((0, 0, 40), (g.width - 140, g.height - 60, 40)):
            t2 = Image.new("RGBA", (170, 48), (235, 228, 210, 70)).rotate(ta, expand=True)
            g.alpha_composite(t2, (max(0, min(g.width - t2.width, tx - 20)), max(0, min(g.height - t2.height, ty - 30))))
    return shadowed(g, off=(20, 26), blur=18, op=0.7)

def b_card(head, lines, w=1240):
    bf = font("Montserrat.ttf", 34, 500); h = 104 + 50 * len(lines) + 34
    n = fbm(h, w, 21, (60, 15, 4), (0.5, 0.3, 0.2)); a = np.clip(0.62 + 0.25 * (n - 0.5), 0, 1)
    yy, xx = np.mgrid[0:h, 0:w]; edge = np.minimum.reduce([xx, yy, w - 1 - xx, h - 1 - yy]).astype(np.float32)
    a *= (noise(h, w, 6, 22) * 14 < edge)
    im = Image.fromarray((np.dstack([np.full((h, w), 0.06), np.full((h, w), 0.045), np.full((h, w), 0.03), a]) * 255).astype(np.uint8))
    for ch, x, li in make_letters(head, fit_size(head, 54, w - 60))[0]: im.alpha_composite(li, (int(28 + x) - 9, 6))
    d = ImageDraw.Draw(im)
    for i, l in enumerate(lines): d.text((36, 104 + i * 50), l, font=bf, fill=(240, 238, 232, 240))
    return im

def gold_leaf(w, h, seed=31):
    n = fbm(h, w, seed, (220, 80, 25, 6), (0.4, 0.3, 0.2, 0.1)); v = noise(h, w, 3, seed + 5)
    return to_img(np.array([0.62, 0.45, 0.18])[None, None] + np.array([0.35, 0.30, 0.18])[None, None] * n[..., None] + 0.08 * v[..., None])

# ================================================================ backgrounds
def parchment(w, h, seed=3, stamp=("", "")):
    n = fbm(h, w, seed); yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    base = np.array([0.74, 0.53, 0.29])[None, None] * (0.70 + 0.42 * n)[..., None] * np.clip(1.08 - 0.42 * r ** 1.6, 0, 1.1)[..., None]
    rng = np.random.default_rng(seed); st = np.zeros((h, w), np.float32)
    for _ in range(9):
        cx, cy, rr = rng.integers(0, w), rng.integers(0, h), rng.integers(60, 260)
        st += 0.12 * np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * rr ** 2)))
    im = to_img(base * (1 - st)[..., None]).convert("RGBA")
    handwriting(im, (58, 34, 14), 0.42, seed)
    lay = Image.new("RGBA", (900, 220), (0, 0, 0, 0)); ImageDraw.Draw(lay).text((0, 0), "Carte Postale", font=ImageFont.truetype(HANDF, 150), fill=(70, 42, 20, 60))
    im.alpha_composite(lay.rotate(90, expand=True), (40, h - 1000))
    pm = Image.new("RGBA", (260, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(pm)
    d.ellipse([8, 8, 252, 252], outline=(70, 42, 20, 75), width=5); d.ellipse([30, 30, 230, 230], outline=(70, 42, 20, 55), width=3)
    f = font("SpecialElite.ttf", 40)
    d.text((130, 105), stamp[0][:9], font=f, fill=(70, 42, 20, 80), anchor="mm"); d.text((130, 160), stamp[1][:9], font=f, fill=(70, 42, 20, 80), anchor="mm")
    im.alpha_composite(pm.rotate(-12, expand=True), (w - 520, 60))
    return im.convert("RGB")

def grunge(w, h, seed=5):
    n = fbm(h, w, seed); n2 = noise(h, w, 3, seed + 20)
    im = to_img(np.array([0.105, 0.072, 0.048])[None, None] * (0.6 + 0.9 * n)[..., None] * (0.92 + 0.12 * n2)[..., None]).convert("RGBA")
    d = ImageDraw.Draw(im); rng = np.random.default_rng(seed)
    for _ in range(40):
        x, y = rng.integers(0, w), rng.integers(0, h); pts = [(x, y)]
        for _ in range(12): x += rng.integers(-40, 40); y += rng.integers(-40, 40); pts.append((x, y))
        d.line(pts, fill=(5, 3, 2, 120), width=2)
    handwriting(im, (150, 105, 65), 0.30, seed, size=52, step=84)
    return im.convert("RGB")

def desk_wood(w, h, seed=9):
    r = np.random.default_rng(seed)
    g = np.asarray(Image.fromarray((r.random((h // 3, 18)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255
    g2 = noise(h, w, 2, seed + 1); yy = np.mgrid[0:h, 0:w][0]
    seam = 1 - 0.55 * np.exp(-((yy % 340) - 2) ** 2 / 8.0)
    v = (0.55 + 0.45 * np.sin(g * 18 + yy / 40.0) * 0.5 + 0.25 * g) * (0.9 + 0.1 * g2) * seam
    return to_img((np.array([0.24, 0.15, 0.09])[None, None] + np.array([0.20, 0.13, 0.08])[None, None] * v[..., None]) * 0.85)

def glasses():
    im = Image.new("RGBA", (420, 180), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for cx in (100, 310):
        d.ellipse([cx - 80, 30, cx + 80, 160], outline=(176, 140, 80, 255), width=8)
        d.ellipse([cx - 70, 40, cx + 30, 100], fill=(255, 255, 255, 18))
    d.arc([170, 60, 240, 120], 200, 340, fill=(176, 140, 80, 255), width=8)
    return shadowed(im, off=(16, 20), blur=10, op=0.6).rotate(18, Image.BICUBIC, expand=True)

def smoke_sprite(seed, s=300):
    n = fbm(s, s, seed, (90, 40, 15, 6), (0.4, 0.3, 0.2, 0.1))
    yy, xx = np.mgrid[0:s, 0:s]; r = np.sqrt((xx - s / 2) ** 2 + (yy - s / 2) ** 2) / (s / 2)
    a = np.clip((n - 0.35) * 2.2, 0, 1) * np.clip(1 - r, 0, 1) ** 1.5
    return Image.fromarray((np.dstack([np.full((s, s), 0.80), np.full((s, s), 0.78), np.full((s, s), 0.75), np.clip(a * 0.95, 0, 1)]) * 255).astype(np.uint8))

# ================================================================ global assets
G = {}; CFG = {}; SHOTS = []; PROJ = ""

def load_img(key):
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        p = os.path.join(PROJ, "img", key + ext)
        if os.path.exists(p): return Image.open(p).convert("RGB")
    raise SystemExit(f"missing image img/{key}.jpg")

def build_globals():
    st = CFG.get("stamp", ["", ""])
    G["parch"] = parchment(2400, 1350, stamp=st); G["grunge"] = grunge(2400, 1350); G["gold"] = gold_leaf(W, H)
    G["smoke"] = [smoke_sprite(s) for s in (11, 12, 13)]
    yy, xx = np.mgrid[0:H, 0:W]; r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    G["vig"] = np.clip(r - 0.35, 0, 1) ** 1.6
    G["ring_rng"] = np.random.default_rng(4).normal(0, 1, 200)
    rp = np.random.default_rng(12)
    G["particles"] = [(rp.uniform(0, W), rp.uniform(0, H), rp.integers(0, 3), rp.uniform(-25, 25), rp.uniform(-18, -4)) for _ in range(34)]
    G["qf"] = font("Quicksand.ttf", 54, 600)
    G["info_font"] = font("Montserrat.ttf", 30, 600)

# ================================================================ effects
def leaks(fr, t, k=0.35):
    a = arr(fr); yy, xx = np.mgrid[0:H:4, 0:W:4]; out = np.zeros((H // 4, W // 4, 3), np.float32)
    for col, cx, cy, rr, ph in (((0.56, 0.16, 0.42), 1650, 120, 520, 0.0), ((0.88, 0.48, 0.18), 180, 980, 600, 1.7)):
        x = cx + 140 * math.sin(t * 0.5 + ph); y = cy + 90 * math.cos(t * 0.4 + ph)
        out += np.array(col) * np.exp(-(((xx - x) ** 2 + (yy - y) ** 2) / (2 * rr ** 2)))[..., None] * (0.7 + 0.3 * math.sin(t * 1.3 + ph))
    out = np.asarray(to_img(out).resize((W, H), Image.BILINEAR), np.float32) / 255 * k
    return to_img(1 - (1 - a) * (1 - out))

def smoke_layer(base, t, sources):
    for i, (sx, sy, sc) in enumerate(sources):
        for j in range(7):
            ph = (t * 0.22 + j / 7 + i * 0.13) % 1.0
            put(base, G["smoke"][(i + j) % 3], sx + 60 * ph + 15 * math.sin(j + t), sy - 520 * sc * ph, scale=sc * (0.5 + 1.4 * ph),
                ang=j * 40 + t * 8, alpha=math.sin(math.pi * ph) * 0.9)

def particles(fr, t):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for (x, y, k, vx, vy) in G["particles"]:
        px, py = (x + vx * t) % W, (y + vy * t) % H; c = (255, 255, 255, 150)
        if k == 0: d.line([(px - 7, py), (px + 7, py)], fill=c, width=2); d.line([(px, py - 7), (px, py + 7)], fill=c, width=2)
        elif k == 1: d.polygon([(px, py - 6), (px + 6, py + 5), (px - 6, py + 5)], fill=c)
        else: d.ellipse([px - 6, py - 6, px + 6, py + 6], outline=c, width=2)
    return over(fr, lay)

def finish(fr, t, vig=0.5, grain=0.045):
    a = arr(fr); rng = np.random.default_rng(int(t * FPS) * 7)
    g = rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32)
    g = np.asarray(Image.fromarray(((g * 0.25 + 0.5).clip(0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255 - 0.5
    a = a * (1 - vig * G["vig"])[..., None]
    a = a + g[..., None] * grain * 4 * (0.4 + 0.6 * a)
    a *= 1 + 0.012 * math.sin(t * 37.0)
    im = to_img(a); d = ImageDraw.Draw(im)
    for _ in range(rng.integers(3, 9)):
        x, y, r = rng.integers(0, W), rng.integers(0, H), rng.integers(1, 4); c = int(rng.choice([25, 225]))
        d.ellipse([x, y, x + r, y + r], fill=(c, c - 8, c - 16))
    if rng.random() < 0.35:
        x = int(rng.integers(0, W)); d.line([(x, 0), (x + int(rng.integers(-6, 6)), H)], fill=(210, 200, 180), width=1)
    d.rectangle([0, 0, W, 54], fill=(0, 0, 0)); d.rectangle([0, H - 54, W, H], fill=(0, 0, 0))
    return im

def mblur_h(im, amt):
    if amt < 1: return im
    acc = None
    for i in range(5):
        o = Image.new("RGBA", (im.width + int(amt) + 2, im.height), (0, 0, 0, 0)); o.paste(im, (int(amt * i / 4), 0))
        a = np.asarray(o, np.float32); acc = a if acc is None else acc + a
    return Image.fromarray((acc / 5).astype(np.uint8))

def scrim(k, side="left"):
    xx = np.linspace(0, 1, W)[None, :] * np.ones((H, 1))
    if side == "right": xx = 1 - xx
    z = np.zeros((H, W, 4), np.uint8); z[..., 3] = (np.clip(1 - xx / 0.62, 0, 1) ** 1.5 * 0.62 * k * 255).astype(np.uint8)
    return Image.fromarray(z)

def ring(lay, cx, cy, rx, ry, frac, ang=-8):
    pts = []; rnd = G["ring_rng"]
    for i in range(int(120 * frac)):
        a = i / 120 * 2 * math.pi * 1.08 + 0.3; rr = 1 + 0.02 * rnd[i % 200]
        x, y = rx * rr * math.cos(a), ry * rr * math.sin(a); ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    if len(pts) > 1:
        d = ImageDraw.Draw(lay); d.line(pts, fill=(240, 236, 228, 190), width=3); d.line([(x + 3, y + 2) for x, y in pts], fill=(240, 236, 228, 90), width=2)

def converge(lay, letters, t, at, x0, y0, seed=8):
    rng = np.random.default_rng(seed)
    for ch, x, im in letters:
        dly = rng.random() * 0.35; ox, oy = rng.uniform(-380, 380), rng.uniform(-240, 220); sc0 = rng.uniform(1.8, 2.8)
        p = eout((t - at - dly) / 0.5)
        if p > 0: put(lay, im, x0 + x + im.width / 2 + ox * (1 - p), y0 + oy * (1 - p), scale=lerp(sc0, 1.0, p), alpha=cl(p * 1.6))

def year_overlay(fr, t, y, x0, y0, end):
    t0 = y["at"]; fade = 1 - ease((t - (end - 0.4)) / 0.25) if y.get("fade_out", True) else 1
    if t < t0 or fade <= 0: return fr
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    lay.alpha_composite(scrim(ease((t - t0) / 0.4), y.get("side", "left")))
    tb = t - (t0 + 0.2)
    if tb > 0 and y.get("info"):
        max_bw = min(800, W - x0 - 100)
        bw = int(max_bw * eout(tb / 0.35)); lay.alpha_composite(Image.new("RGBA", (max(1, bw), 146), (0, 0, 0, 125)), (x0 + 60, y0 + 218))
        rng = np.random.default_rng(3); f = G["info_font"]; d = ImageDraw.Draw(lay)
        for li, line in enumerate(y["info"][:2]):
            line = line.upper(); order = rng.permutation(len(line)); shown = set(order[: int(len(line) * cl((tb - 0.1 - li * 0.08) / 0.32))])
            xx = x0 + 90
            for i, ch in enumerate(line):
                if i in shown: d.text((xx, y0 + 246 + li * 48), ch, font=f, fill=(255, 255, 255, 235))
                xx += f.getlength(ch) + 3
    digits = y["_digits"]; n = len(digits)
    for k in range(n):
        idx = n - 1 - k; ts = t - (t0 + k * 0.15)
        if ts <= 0: continue
        dx, im = digits[idx]; p = eout(ts / 0.3)
        put(lay, mblur_h(im, 70 * (1 - p)), x0 + dx + im.width / 2 + 90 * (1 - p), y0 + im.height / 2, alpha=cl(ts / 0.18))
    if fade < 1: lay = with_alpha(lay, fade)
    return over(fr, lay)

def place_label(canvas, lbl_img, t, at, x=150, y=H - 150):
    if t > at:
        c = canvas.convert("RGBA"); put(c, lbl_img, x + lbl_img.width / 2, y, alpha=ease((t - at) / 0.4)); return c.convert("RGB")
    return canvas

# ================================================================ shot types
# Each builder prepares assets on the shot dict (keys starting with "_"); each renderer returns a finished frame.
DESK_SLOTS = [(620, 600, 600, -9), (2460, 430, 430, 8), (1720, 360, 640, 4), (2660, 930, 380, 11), (880, 1310, 760, 6), (2330, 1290, 700, -6)]

def b_desk(s):
    dw = desk_wood(3000, 1700).convert("RGBA")
    for i, k in enumerate(s.get("prints", [])[:6]):
        x, y, w, r = DESK_SLOTS[i]; c, _ = framed(grade(load_img(k), "bw" if i % 2 == 0 else "sepia", 1.0, fade=0.12), w, border=0.035, color=(238, 232, 218), radius=6, seed=i, worn=False)
        put(dw, c, x, y, ang=r)
    put(dw, glasses(), 640, 1020, scale=1.25)
    tgt = grade(load_img(s["target"]), "bw", 0.78, fade=0.12)
    c, _ = framed(tgt, 980, border=0.035, color=(238, 232, 218), radius=6, seed=7, worn=False); put(dw, c, 1550, 900, ang=-2)
    s["_desk"] = dw.convert("RGB")
    if s.get("year"): s["year"]["_digits"] = make_digits(s["year"]["text"])

def r_desk(s, t):
    lt = t - s["start"]; dur = s["end"] - s["start"]; hold = dur - 0.8
    p = ein((lt - hold) / 0.8)
    cx = lerp(lerp(1480, 1520, lt / hold), 1550, p); cy = lerp(lerp(840, 870, lt / hold), 900, p)
    z0 = lerp(0.66, 0.74, ease(lt / hold)); z = math.exp(lerp(math.log(z0), math.log(1.99), p))
    fr = cam(s["_desk"], cx, cy, z, math.radians(-2) * -p)
    if s.get("year"): fr = year_overlay(fr, t, s["year"], 110, 300, s["end"] - 0.0)
    fr = leaks(fr, t, 0.32 * (1 - p))
    if s["start"] == 0 and lt < 0.5: fr = Image.blend(Image.new("RGB", (W, H)), fr, ease(lt / 0.5))
    return finish(fr, t, vig=0.6)

def b_living(s):
    img = grade(load_img(s["image"]), s.get("mode", "bw"), 0.82, fade=0.1)
    s["_base"] = img.resize((2112, int(img.height * 2112 / img.width)), Image.BICUBIC).convert("RGBA")
    if s["_base"].height < 1188: s["_base"] = img.resize((int(img.width * 1188 / img.height), 1188), Image.BICUBIC).convert("RGBA")
    if s.get("label"): s["_label"] = label(s["label"])
    if s.get("title"): s["_letters"] = make_letters(s["title"]["text"], fit_size(s["title"]["text"], 104, 1650))[0]
    yy = np.linspace(0, 1, H)[:, None]; s["_mask"] = to_img(np.clip((yy - 0.30) / 0.35, 0, 1) * np.ones((1, W))).convert("L")

def r_living(s, t):
    lt = t - s["start"]; dur = s["end"] - s["start"]; q = lt / dur; base = s["_base"]; z1 = s.get("zoom", 1.08); dx = s.get("pan", 40)
    zb = W / base.width
    far = cam(base, base.width / 2 + dx * q * 0.4, base.height / 2, zb * lerp(1.0, 1 + (z1 - 1) * 0.35, ease(q)))
    near = cam(base, base.width / 2 + dx * q, base.height / 2, zb * lerp(1.0, z1, ease(q)))
    near.putalpha(s["_mask"]); fr = far.convert("RGB"); fr.paste(near, (0, 0), near)
    fr = fr.convert("RGBA"); smoke_layer(fr, lt, s.get("smoke", [])); fr = fr.convert("RGB")
    fr = Image.blend(fr, Image.new("RGB", (W, H)), s.get("dark", 0.04))
    if s.get("darken_at"): fr = Image.blend(fr, Image.new("RGB", (W, H)), 0.5 * ease((t - s["darken_at"]) / 1.1))
    if s.get("_label"): fr = place_label(fr, s["_label"], t, s.get("label_at", s["start"] + 0.4))
    if s.get("title"):
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); converge(lay, s["_letters"], t, s["title"]["at"], 120, 700, seed=9)
        if s.get("darken_at"): lay = with_alpha(lay, 1 - ease((t - s["darken_at"] - 0.7) / 0.5))
        fr = over(fr, lay)
    return finish(fr, t, vig=0.64)

POSTCARD_LAYOUTS = {
    # photo slots (x, y, w, rot) in a 2400x1350 world, text position, camera start/end
    "hero_left":     {"slots": [(830, 620, 960, 2), (1560, 825, 580, -3)], "text": (1390, 290), "cam": [(1130, 680, 0.96), (1180, 675, 1.02)], "fg": 980},
    "wide_portrait": {"slots": [(790, 610, 1100, 2), (1710, 540, 410, -4)], "text": (1310, 960), "cam": [(1150, 680, 0.94), (1190, 690, 1.00)], "fg": 1000},
    "hero_center":   {"slots": [(900, 660, 1120, -1.5), (1740, 460, 400, -5)], "text": (1460, 840), "cam": [(1200, 680, 0.95), (1165, 675, 1.01)], "fg": 40},
}

def b_postcard(s):
    L = POSTCARD_LAYOUTS[s.get("layout", "hero_left")]; lay = Image.new("RGBA", (2400, 1350), (0, 0, 0, 0))
    for i, ph in enumerate(s["photos"][:2]):
        x, y, w, r = L["slots"][i]; img = grade(load_img(ph["img"]), "sepia", 1.1)
        maxh = 700 if i == 0 else 600
        w = min(w, int(maxh * img.width / img.height))
        card, (fw, fh) = framed(img, w, seed=2 + i); put(lay, card, x, y, ang=r)
        if ph.get("label"):
            lb = label(ph["label"], size=46 if i == 0 else 40, rot=r)
            lx = x - fw / 2 + lb.width / 2 + 10 if i == 0 else x; put(lay, lb, lx, y + fh / 2 - 10)
    s["_photos"] = lay; s["_L"] = L
    s["_lines"] = [(text_layer(ln["text"] if isinstance(ln["text"], list) else [ln["text"]], G["qf"], (238, 222, 192, 215)), ln["at"]) for ln in s.get("lines", [])]
    fg = Image.new("RGBA", (3200, 600), (0, 0, 0, 0))
    if s.get("fg_text"): ImageDraw.Draw(fg).text((0, 0), s["fg_text"], font=font("Quicksand.ttf", 150, 300), fill=(240, 225, 195, 42))
    s["_fg"] = fg

def r_postcard(s, t):
    L = s["_L"]; lt = t - s["start"]; q = lt / 4.0; (a0, b0, z0), (a1, b1, z1) = L["cam"]
    cx, cy, z = lerp(a0, a1, ease(q)), lerp(b0, b1, ease(q)), lerp(z0, z1, ease(q))
    fr = over(cam(G["parch"], 1200 + (cx - 1200) * 0.6, 675 + (cy - 675) * 0.6, z * 0.97), cam(s["_photos"], cx, cy, z))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); tx, ty = s.get("text_xy", L["text"]); yoff = 0
    for im, at in s["_lines"]:
        if t > at: put(lay, im, (tx - cx) * z + W / 2 + im.width / 2 * z, (ty + yoff - cy) * z + H / 2, scale=z, alpha=ease((t - at) / 0.45))
        yoff += im.height + 10
    fr = over(fr, lay)
    fl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fl.paste(s["_fg"], (int(200 - 260 * q - s["start"] * 20) % 400 - 200, L["fg"]), s["_fg"])
    return finish(over(fr, fl), t, vig=0.42, grain=0.035)

def b_title(s):
    s["_letters"], s["_tw"] = make_letters(s["title"], fit_size(s["title"], 96, 1280 if s.get("plate") else 1650))
    if s.get("sub"): s["_sub"] = text_layer([s["sub"]], font("Montserrat.ttf", 54, 500), (245, 242, 235, 255))
    if s.get("plate"): s["_plate"] = glass_plate(grade(load_img(s["plate"]), "sepia", 1.25), 600)

def bfly(world, t, start, cx0, bgx=1200):
    lt = t - start
    bg = cam(G["grunge"], bgx + 30 * lt, 675, 0.82 + 0.02 * lt)
    z = math.exp(lerp(math.log(2.1), 0.0, eout(lt / 0.55)))
    if z > 1.001: world = cam(world, lerp(cx0, W / 2, eout(lt / 0.55)), H / 2, z).filter(ImageFilter.GaussianBlur(10 * (z - 1)))
    return finish(over(bg, world), t, vig=0.68, grain=0.05)

def r_title(s, t):
    lt = t - s["start"]; lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); at = s.get("at", s["start"] + 0.05)
    if s.get("_plate"):
        put(lay, s["_plate"], 1590 + 20 * lt, 520, scale=0.78, ang=6 - 1.5 * lt)
        ring(lay, 1595 + 20 * lt, 505, 340, 400, ease((t - at - 0.5) / 0.5))
        x0 = 110
    else:
        x0 = int(W / 2 - s["_tw"] / 2)
    converge(lay, s["_letters"], t, at, x0, 560)
    if s.get("_sub"):
        wp = ease((t - s.get("sub_at", at + 0.8)) / 0.4)
        if wp > 0: sb = s["_sub"].crop((0, 0, max(1, int(s["_sub"].width * wp)), s["_sub"].height)); lay.paste(sb, (x0 + 6, 626), sb)
    return bfly(lay, t, s["start"], 1300 if s.get("_plate") else W / 2)

def b_plates(s):
    ps = s["plates"][:2]; s["_plates"] = []
    defaults = [(560, 330, 560, 7), (1370, 520, None, -5)] if len(ps) == 2 else [(1370, 520, None, -5)]
    for p, (x, y, w, r) in zip(ps, defaults):
        img = grade(load_img(p["img"]), "sepia", 1.2)
        if w is None: w = 470 if img.height > img.width else 640
        s["_plates"].append((glass_plate(img, p.get("w", w)), p.get("x", x), p.get("y", y), p.get("rot", r), p.get("ring_at")))
    if s.get("card"): s["_card"] = b_card(s["card"]["head"], s["card"].get("lines", []))

def r_plates(s, t):
    lt = t - s["start"]; lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for i, (im, x, y, r, ring_at) in enumerate(s["_plates"]):
        sx = (-15 if i == 0 and len(s["_plates"]) == 2 else 18) * lt
        put(lay, im, x + sx, y, ang=r + (-1 if r > 0 else 1.2) * lt)
        if ring_at: ring(lay, x + sx, y - 20, im.width * 0.5, im.height * 0.47, ease((t - ring_at) / 0.5), ang=6)
    if s.get("_card"):
        cq = eout((t - s["card"].get("at", s["start"] + 0.3)) / 0.5)
        if cq > 0: put(lay, s["_card"], 700, 840 + 40 * (1 - cq), alpha=cq)
    return bfly(lay, t, s["start"], 1300, bgx=1100)

def b_year(s):
    img = grade(load_img(s["image"]), "sepia", 1.0, fade=0.06); bw_ = 2112
    s["_base"] = img.resize((bw_, max(1188, int(img.height * bw_ / img.width))), Image.BICUBIC).convert("RGBA")
    s["year"]["_digits"] = make_digits(s["year"]["text"]); s["year"]["fade_out"] = False
    yy = np.linspace(0, 1, H)[:, None]; s["_mask"] = to_img(np.clip((yy - 0.35) / 0.3, 0, 1) * np.ones((1, W))).convert("L")
    fm = np.clip(1 - np.linspace(0, 1, W)[None, :] / 0.16, 0, 1) * np.ones((H, 1)); s["_fmask"] = to_img(fm).convert("L")
    if s.get("foot"): s["_foot"] = text_layer([s["foot"]], font("Montserrat.ttf", 22, 400), (240, 235, 225, 190), shadow=False)

def r_year(s, t):
    lt = t - s["start"]; q = cl(lt / max(1.0, s["end"] - s["start"])); base = s["_base"]; bw_ = base.width; zb = W / bw_
    far = cam(base, bw_ / 2 + 30 * q, base.height * 0.47, zb * lerp(1.02, 1.06, ease(q)))
    near = cam(base, bw_ / 2 + 80 * q, base.height * 0.47, zb * lerp(1.04, 1.13, ease(q)))
    near.putalpha(s["_mask"]); fr = far.convert("RGB"); fr.paste(near, (0, 0), near)
    fg = cam(base, bw_ * 0.08, base.height * 0.6, zb * 2.2).filter(ImageFilter.GaussianBlur(28)); fg.putalpha(s["_fmask"]); fr.paste(fg, (int(-40 * q), 0), fg)
    side = s["year"].get("side", "right"); x0 = 1010 if side == "right" else 110
    fr = year_overlay(fr, t, s["year"], x0, 230, s["end"])
    if s.get("_foot") and t > s["year"]["at"] + 0.5:
        c = fr.convert("RGBA"); c.alpha_composite(with_alpha(s["_foot"], ease((t - s["year"]["at"] - 0.5) / 0.5)), (110, H - 130)); fr = c.convert("RGB")
    return finish(particles(leaks(fr, t, 0.38), t), t, vig=0.5, grain=0.04)

def b_endcard(s):
    em = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(em)
    ttl = s.get("title", ""); sz = 128
    while sz > 50 and font("Cinzel.ttf", sz, 600).getlength(ttl) > 1700: sz -= 6
    d.text((W / 2, H / 2 - 20), ttl, font=font("Cinzel.ttf", sz, 600), fill=(250, 248, 242, 255), anchor="mm")
    if s.get("sub"): d.text((W / 2, H / 2 + 85), "  ".join(s["sub"].upper().split(" ")), font=font("Montserrat.ttf", 30, 600), fill=(225, 220, 210, 200), anchor="mm")
    s["_em"] = (em, em.filter(ImageFilter.GaussianBlur(18)))

def r_endcard(s, t):
    em, glow = s["_em"]; k = ease((t - s["start"] - 0.15) / 0.6) * (1 - ease((t - (s["end"] - 0.45)) / 0.45))
    fr = Image.new("RGB", (W, H), (10, 9, 8)).convert("RGBA")
    for l, a in ((glow, 0.9), (glow, 0.6), (em, 1.0)): fr.alpha_composite(with_alpha(l, a * k))
    return finish(fr.convert("RGB"), t, vig=0.7, grain=0.04)

TYPES = {"desk": (b_desk, r_desk), "living": (b_living, r_living), "postcard": (b_postcard, r_postcard), "title": (b_title, r_title),
         "plates": (b_plates, r_plates), "year": (b_year, r_year), "endcard": (b_endcard, r_endcard)}

# ================================================================ transitions
def blurwash(out_fr, in_fr, p):
    cream = Image.new("RGB", (W, H), (214, 186, 140))
    if p < 0.42: q = p / 0.42; return Image.blend(out_fr.filter(ImageFilter.GaussianBlur(26 * q)), cream, 0.85 * ease(q))
    if p < 0.55: return cream
    q = (p - 0.55) / 0.45
    return Image.blend(cream, cam(in_fr, W / 2, H / 2, lerp(1.08, 1.0, eout(q))).filter(ImageFilter.GaussianBlur(26 * (1 - eout(q)))), ease(q * 1.4))

def b_exit(out_fr, q):
    bg = Image.blend(cam(G["grunge"], 1200, 675, 0.82), Image.new("RGB", (W, H)), 0.35)
    o = out_fr.convert("RGBA").resize((int(W * lerp(1, 0.78, q)), int(H * lerp(1, 0.78, q))), Image.BICUBIC).rotate(-6 * q, Image.BICUBIC, expand=True)
    o = with_alpha(o, 1 - q); bg.paste(o, (int(W / 2 - o.width / 2), int(H / 2 - o.height / 2)), o)
    return bg

def gridshatter(out_fr, in_fr, p, seed=5):
    cols, rows = 5, 3; cw, ch = W / cols, H / rows
    rng = np.random.default_rng(seed); dl = rng.uniform(0, 0.12, cols * rows); fl = rng.random(cols * rows) < 0.5
    def lines(img, k):
        d = ImageDraw.Draw(img)
        for i in range(1, cols): x = int(i * cw); d.line([(x, 0), (x, int(H * k))], fill=(222, 178, 96), width=3)
        for j in range(1, rows): y = int(j * ch); d.line([(0, y), (int(W * k), y)], fill=(222, 178, 96), width=3)
        return img
    def flash_col(q):
        st = [(1.0, 0.98, 0.92), (1.0, 0.86, 0.45), (0.95, 0.55, 0.25), (0.85, 0.35, 0.5)]; i = min(int(q * 3), 2); f = q * 3 - i
        return tuple(int(255 * lerp(st[i][k], st[i + 1][k], f)) for k in range(3))
    def smear(img, amt): return img if amt < 1.5 else img.resize((max(8, int(W / amt)), H), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    if p < 0.2: return lines(out_fr.copy(), ease(p / 0.2))
    if p < 0.45:
        q = (p - 0.2) / 0.25; canvas = G["gold"].copy()
        for j in range(rows):
            for i in range(cols):
                k = j * cols + i; qi = ease((q - dl[k]) / 0.75)
                box = (int(i * cw), int(j * ch), int((i + 1) * cw), int((j + 1) * ch)); tile = out_fr.crop(box)
                sc = 1 + 0.14 * qi; tw = abs(math.cos(math.pi * qi * (0.5 if fl[k] else 0.2))) * sc
                face = tile if (not fl[k] or qi < 0.5) else G["gold"].crop(box)
                t2 = face.resize((max(2, int(tile.width * tw)), max(2, int(tile.height * sc))), Image.BICUBIC)
                canvas.paste(t2, (int((box[0] + box[2]) / 2 - t2.width / 2), int((box[1] + box[3]) / 2 - t2.height / 2)))
        return lines(canvas, 1)
    if p < 0.7:
        q = (p - 0.45) / 0.25
        return Image.blend(smear(gridshatter(out_fr, in_fr, 0.449, seed), 1 + 60 * ein(q)), Image.new("RGB", (W, H), flash_col(q * 0.5)), ein(q))
    q = (p - 0.7) / 0.3
    f = Image.blend(Image.new("RGB", (W, H), flash_col(0.5 + q * 0.5)), smear(in_fr, 1 + 40 * (1 - eout(q))), eout(q))
    return lines(f.copy(), 1 - q / 0.8) if q < 0.8 else f

def tvoff(src, p):
    out = Image.new("RGB", (W, H))
    if p < 0.6:
        q = ein(p / 0.6); h = max(3, int(H * (1 - q)))
        f = Image.blend(src.resize((W, h), Image.BICUBIC), Image.new("RGB", (W, h), (255, 250, 240)), 0.7 * q); out.paste(f, (0, H // 2 - h // 2))
        return out
    q = ease((p - 0.6) / 0.4); w = max(2, int(W * (1 - q)))
    ImageDraw.Draw(out).rectangle([W / 2 - w / 2, H / 2 - 2, W / 2 + w / 2, H / 2 + 2], fill=(255, 250, 240))
    return Image.blend(out, out.filter(ImageFilter.GaussianBlur(8)), 0.5)

# windows relative to the incoming shot's start s:  (before, after)
WIN = {"blurwash": (0.3, 0.35), "grid": (1.12, 0.48), "bfly": (0.45, 0.0), "tvoff": (0.45, 0.0), "cut": (0, 0), "fade": (0, 0)}

def R(i, t):
    s = SHOTS[i]; t = min(max(t, s["start"]), s["end"] - 1e-3); return TYPES[s["type"]][1](s, t)

def frame(t):
    for i in range(1, len(SHOTS)):
        s = SHOTS[i]["start"]; kind = SHOTS[i].get("in", "cut"); bef, aft = WIN.get(kind, (0, 0))
        if bef + aft == 0 or not (s - bef <= t < s + aft): continue
        p = (t - (s - bef)) / (bef + aft)
        if kind == "blurwash": return finish(blurwash(R(i - 1, min(t, s - 0.05)), R(i, max(t, s + 0.05)), p), t, vig=0.45)
        if kind == "grid": return finish(gridshatter(R(i - 1, min(t, s - 0.01)), R(i, max(t, s + 0.1)), p), t, vig=0.4, grain=0.035)
        if kind == "bfly": return finish(b_exit(R(i - 1, t), ease(p / 0.8)), t, vig=0.68)
        if kind == "tvoff": return finish(tvoff(R(i - 1, s - bef), p), t, vig=0.3, grain=0.03)
    for i, s in enumerate(SHOTS):
        if s["start"] <= t < s["end"] or i == len(SHOTS) - 1:
            fr = R(i, t)
            if i == len(SHOTS) - 1 and s["type"] != "endcard" and t > CFG["duration"] - 0.5:
                fr = Image.blend(fr, Image.new("RGB", (W, H)), ease((t - CFG["duration"] + 0.5) / 0.45))
            return fr

def load(path, win=None):
    global CFG, SHOTS, PROJ
    PROJ = os.path.dirname(os.path.abspath(path)); CFG = json.load(open(path)); SHOTS = CFG["shots"]
    for i, s in enumerate(SHOTS):
        if i + 1 < len(SHOTS): s["end"] = SHOTS[i + 1]["start"]
        else: s["end"] = CFG["duration"]
    build_globals()
    for s in SHOTS:
        if win is None or (s["end"] >= win[0] - 2.0 and s["start"] <= win[1] + 2.0):
            TYPES[s["type"]][0](s)

def worker(fi): return frame(fi / FPS).tobytes()
START = 0.0

if __name__ == "__main__":
    mode = sys.argv[2]
    if mode == "preview":
        ts = [float(x) for x in sys.argv[3].split(",")]
        load(sys.argv[1], win=(min(ts), max(ts)))
        cols = 4; rows = (len(ts) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * 640, rows * 360)); d = ImageDraw.Draw(sheet)
        for i, t in enumerate(ts):
            sheet.paste(frame(t).resize((640, 360)), ((i % cols) * 640, (i // cols) * 360))
            d.text(((i % cols) * 640 + 8, (i // cols) * 360 + 60), f"{t:.2f}", fill=(255, 255, 0), font=font("Montserrat.ttf", 28, 700))
        out = os.path.join(PROJ, "preview.jpg"); sheet.save(out, quality=88); print(out)
    else:
        cfg_peek = json.load(open(sys.argv[1]))
        dur_all = float(cfg_peek["duration"])
        out = sys.argv[3]
        if "CHUNK" in os.environ and "CHUNKS" in os.environ:
            ck, cks = int(os.environ["CHUNK"]), int(os.environ["CHUNKS"])
            total_f = int(round(dur_all * FPS))
            f0 = (total_f * ck) // cks
            f1 = (total_f * (ck + 1)) // cks
            START, END = f0 / FPS, f1 / FPS
            fis = list(range(f0, f1))
        else:
            START = float(os.environ.get("START", 0)); END = float(os.environ.get("END", dur_all))
            f0 = int(round(START * FPS)); f1 = int(round(END * FPS))
            fis = list(range(f0, f1))
        print(f"rendering frames {fis[0]}..{fis[-1]} ({len(fis)} frames, {START:.3f}s..{END:.3f}s)", flush=True)
        load(sys.argv[1], win=(START, END))
        n = len(fis)
        crf = os.environ.get("CRF", "20")
        preset = os.environ.get("PRESET", "medium")
        ff = subprocess.Popen([ffmpeg_bin(), "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                               "-c:v", "libx264", "-preset", preset, "-crf", crf, "-pix_fmt", "yuv420p",
                               "-g", str(FPS), "-bf", "2", "-video_track_timescale", "30000", out], stdin=subprocess.PIPE)
        ctx = mp.get_context("fork") if hasattr(os, "fork") else mp.get_context()
        workers = int(os.environ.get("WORKERS", max(1, os.cpu_count() or 2)))
        with ctx.Pool(workers) as pool:
            for i, b in enumerate(pool.imap(worker, fis, chunksize=4)):
                ff.stdin.write(b)
                if i % 60 == 0: print(f"frame {i}/{n}", flush=True)
        ff.stdin.close()
        rc = ff.wait()
        if rc != 0: raise SystemExit(f"ffmpeg exited with {rc}")
        print("done", out, flush=True)

