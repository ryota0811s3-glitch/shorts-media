import subprocess, os, math, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
OUT = os.path.dirname(os.path.abspath(__file__))
_fc = {}
def font(s):
    if s not in _fc: _fc[s] = ImageFont.truetype(FONT, s, index=0)
    return _fc[s]

BG = (18, 18, 24)
YEL = (255, 214, 0)
GRAY = (128, 128, 128)
ORANGE = (255, 120, 30)
BLUE = (70, 140, 255)

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def pop(t, t0, d=0.35):
    x = (t - t0) / d
    if x <= 0: return 0
    if x >= 1: return 1
    return 1 + 0.25 * math.sin(math.pi * x) * (1 - x) * 2 if x > 0.5 else ease(x * 2) * 1.1

def text(img, s, cy, size, color=(255, 255, 255), scale=1.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01: return
    sz = max(8, int(size * scale))
    f = font(sz)
    lines = s.split("\n")
    lh = int(sz * 1.25)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    y = cy - lh * len(lines) / 2
    for ln in lines:
        w = d.textlength(ln, font=f)
        d.text(((W - w) / 2, y), ln, font=f, fill=color + (255,),
               stroke_width=max(2, sz // 12), stroke_fill=(0, 0, 0, 255))
        y += lh
    if alpha < 1:
        a = layer.getchannel("A").point(lambda v: int(v * alpha))
        layer.putalpha(a)
    img.alpha_composite(layer)

def gradient(y0, y1, mix=0.0):
    """horizontal black->white band, mix 1 = flat gray"""
    xs = np.linspace(0, 1, W)
    v = 10 + xs * 235
    v = v * (1 - mix) + 30 * mix
    band = np.repeat(v[None, :], y1 - y0, 0).astype(np.uint8)
    return Image.fromarray(np.stack([band] * 3 + [np.full_like(band, 255)], -1), "RGBA")

def base():
    return Image.new("RGBA", (W, H), BG + (255,))

# ---------- scene 1: same color illusion (0-6s) ----------
BY0, BY1 = 700, 1300
SQ = 200
LX, RX, CY = 230, 850, 1000
def square(d, cx, s):
    h = SQ * s / 2
    d.rectangle([cx - h, CY - h, cx + h, CY + h], fill=GRAY)

def s1(t):
    img = base()
    img.alpha_composite(gradient(BY0, BY1), (0, BY0))
    d = ImageDraw.Draw(img)
    p = pop(t, 0.2)
    square(d, LX, p); square(d, RX, p)
    text(img, "この2つの四角", 330, 110, scale=pop(t, 0.0))
    text(img, "どっちが明るい？", 480, 120, YEL, scale=pop(t, 0.5))
    if t > 3.0:
        text(img, "左…だよね？", 1520, 100, scale=pop(t, 3.0))
    return img

# ---------- scene 2: reveal (6s) ----------
def s2(t):
    img = base()
    mix = ease((t - 3.6) / 1.2)
    img.alpha_composite(gradient(BY0, BY1, mix), (0, BY0))
    d = ImageDraw.Draw(img)
    g = ease((t - 0.3) / 1.4)
    if g > 0:
        d.rectangle([LX, CY - 40, LX + (RX - LX) * g, CY + 40], fill=GRAY)
    square(d, LX, 1); square(d, RX, 1)
    text(img, "真ん中をつなげると…", 380, 100)
    if t > 2.1:
        text(img, "まったく同じ色", 1480, 135, YEL, scale=pop(t, 2.1))
    if t > 4.6:
        text(img, "周りが暗いと明るく\n周りが明るいと暗く見える", 1700, 62, alpha=ease((t - 4.6) / 0.4))
    return img

# ---------- scene 3: Ebbinghaus (7s) ----------
CR = 75
EL, ER, EY = 290, 790, 1020
def circle(d, x, y, r, c):
    d.ellipse([x - r, y - r, x + r, y + r], fill=c)

def s3(t):
    img = base()
    d = ImageDraw.Draw(img)
    a_sur = 1 - ease((t - 3.8) / 0.6)
    sp = pop(t, 0.15)
    if a_sur > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        for k in range(6):
            an = k * math.pi / 3
            circle(ld, EL + 205 * math.cos(an), EY + 205 * math.sin(an), 95 * sp, BLUE + (255,))
        for k in range(8):
            an = k * math.pi / 4
            circle(ld, ER + 115 * math.cos(an), EY + 115 * math.sin(an), 26 * sp, BLUE + (255,))
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a_sur)))
        img.alpha_composite(lay); d = ImageDraw.Draw(img)
    m = ease((t - 4.5) / 0.9)
    lx = EL + (W / 2 - 110 - EL) * m
    rx = ER + (W / 2 + 110 - ER) * m
    circle(d, lx, EY, CR * sp, ORANGE); circle(d, rx, EY, CR * sp, ORANGE)
    if m > 0.99:
        d.line([W / 2 - 300, EY - CR, W / 2 + 300, EY - CR], fill=YEL, width=6)
        d.line([W / 2 - 300, EY + CR, W / 2 + 300, EY + CR], fill=YEL, width=6)
    text(img, "じゃあこれは？", 300, 100, scale=pop(t, 0.0))
    text(img, "オレンジの円\nどっちが大きい？", 480, 105, ORANGE, scale=pop(t, 0.4))
    if t > 2.4 and t < 4.2:
        text(img, "右…だよね？", 1500, 100, scale=pop(t, 2.4))
    if t > 5.4:
        text(img, "これも同じサイズ", 1500, 125, YEL, scale=pop(t, 5.4))
    return img

# ---------- scene 4: outro (5s) ----------
def s4(t):
    img = base()
    text(img, "脳は「そのもの」じゃなく", 650, 80, scale=pop(t, 0.0))
    text(img, "「周りとの差」", 830, 130, YEL, scale=pop(t, 0.6))
    text(img, "で見ている", 1000, 80, scale=pop(t, 1.1))
    if t > 2.4:
        text(img, "知ってても\nもう一回だまされる", 1350, 90, scale=pop(t, 2.4))
    if t > 3.6:
        text(img, "フォローで毎日ひとつ脳バグ", 1700, 60, YEL, alpha=ease((t - 3.6) / 0.3))
    return img

SCENES = [("s1", s1, 6.0), ("s2", s2, 6.5), ("s3", s3, 7.5), ("s4", s4, 5.0)]

def render(name, fn, dur):
    tmp = os.path.join(OUT, name + ".tmp.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(int(round(dur * FPS))):
        p.stdin.write(fn(i / FPS).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, os.path.join(OUT, name + ".mp4"))

# ---------- audio ----------
SR = 44100
def audio(total, events):
    n = int(total * SR); a = np.zeros(n)
    t = np.arange(n) / SR
    beat = 60 / 112
    for k in range(int(total / beat)):           # soft kick + hat
        s = int(k * beat * SR); L = int(0.18 * SR)
        tt = np.arange(L) / SR
        kick = np.sin(2 * np.pi * (110 * np.exp(-tt * 25) + 45) * tt) * np.exp(-tt * 18) * 0.35
        a[s:s + L] += kick[: n - s]
        h = s + int(beat / 2 * SR); L2 = int(0.05 * SR)
        if h + L2 < n: a[h:h + L2] += np.random.randn(L2) * np.exp(-np.arange(L2) / SR * 80) * 0.06
    for at, kind in events:
        s = int(at * SR)
        if kind == "pop":
            L = int(0.12 * SR); tt = np.arange(L) / SR
            snd = np.sin(2 * np.pi * (600 + 900 * tt / 0.12) * tt) * np.exp(-tt * 30) * 0.3
        else:  # ding
            L = int(1.0 * SR); tt = np.arange(L) / SR
            snd = (np.sin(2 * np.pi * 1318 * tt) + 0.5 * np.sin(2 * np.pi * 1975 * tt)) * np.exp(-tt * 4) * 0.35
        e = min(n, s + L); a[s:e] += snd[: e - s]
    a = np.clip(a, -1, 1)
    with wave.open(os.path.join(OUT, "audio.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a * 32000).astype(np.int16).tobytes())

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for name, fn, at in [("p1", s1, 4.0), ("p2", s2, 5.5), ("p3", s3, 3.0), ("p3b", s3, 7.0), ("p4", s4, 4.5)]:
            fn(at).convert("RGB").resize((540, 960)).save(os.path.join(OUT, name + ".png"))
        sys.exit()
    for name, fn, dur in SCENES: render(name, fn, dur)
    o1, o2, o3 = 6.0, 12.5, 20.0
    ev = [(0.0, "pop"), (0.5, "pop"), (3.0, "pop"), (o1 + 2.1, "ding"),
          (o2, "pop"), (o2 + 0.4, "pop"), (o2 + 2.4, "pop"), (o2 + 5.4, "ding"),
          (o3, "pop"), (o3 + 0.6, "pop"), (o3 + 2.4, "pop")]
    audio(25.0, ev)
    with open(os.path.join(OUT, "list.txt"), "w") as f:
        for name, _, _ in SCENES: f.write(f"file '{name}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"),
                    "-c", "copy", os.path.join(OUT, "v.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "v.mp4"), "-i", os.path.join(OUT, "audio.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    os.path.join(OUT, "nou_bug_short.mp4")], check=True)
