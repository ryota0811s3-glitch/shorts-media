import subprocess, os, math, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ジャストロー錯視（同じ形なのに下が大きく見える）
W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"
OUT = os.environ.get("OUT_DIR", os.path.dirname(os.path.abspath(__file__)))
_fc = {}
def font(s):
    if s not in _fc: _fc[s] = ImageFont.truetype(FONT, s, index=0)
    return _fc[s]

BG = (18, 18, 24)
YEL = (255, 214, 0)
WHITE = (245, 245, 245)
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

def base():
    return Image.new("RGBA", (W, H), BG + (255,))


# ---------- Jastrow shape: annular sector (rainbow shape) ----------
R_OUT, R_IN = 600, 360
HALF = math.radians(30)            # half opening angle from vertical
CX, CY = 540, 1290                 # circle centre of the TOP shape
D = 330                            # vertical offset of the bottom shape
TOP_Y = CY - R_OUT                 # 690

def shape_pts(cx, cy, s=1.0, n=60):
    pts = []
    for i in range(n + 1):
        a = -math.pi / 2 - HALF + 2 * HALF * i / n
        pts.append((cx + R_OUT * s * math.cos(a), cy + R_OUT * s * math.sin(a)))
    for i in range(n, -1, -1):
        a = -math.pi / 2 - HALF + 2 * HALF * i / n
        pts.append((cx + R_IN * s * math.cos(a), cy + R_IN * s * math.sin(a)))
    return pts

def arc_pts(cx, cy, r, n=60):
    return [(cx + r * math.cos(-math.pi / 2 - HALF + 2 * HALF * i / n),
             cy + r * math.sin(-math.pi / 2 - HALF + 2 * HALF * i / n)) for i in range(n + 1)]

def draw_shape(img, cx, cy, col, s=1.0, alpha=1.0, outline=None):
    if s <= 0.03 or alpha <= 0.01: return
    # scale around the visual centre of the shape, not the circle centre
    vy = cy - (R_OUT + R_IN * math.cos(HALF)) / 2
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    pts = [(cx + (x - cx) * s, vy + (y - vy) * s) for x, y in shape_pts(cx, cy)]
    d.polygon(pts, fill=col + (255,))
    if outline: d.line(pts + [pts[0]], fill=outline + (255,), width=6)
    if alpha < 1: layer_alpha(lay, alpha)
    img.alpha_composite(lay)

def layer_alpha(lay, a):
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    return lay

# ---------- scene 1: question (6s) ----------
def s1(t):
    img = base()
    draw_shape(img, CX, CY, ORANGE, pop(t, 0.2))
    draw_shape(img, CX, CY + D, BLUE, pop(t, 0.35))
    text(img, "この2つの形", 330, 110, scale=pop(t, 0.0))
    text(img, "どっちが大きい？", 480, 125, YEL, scale=pop(t, 0.5))
    if t > 3.0:
        text(img, "下の青…だよね？", 1560, 100, scale=pop(t, 3.0))
    return img

# ---------- scene 2: overlap proof (7.5s) ----------
def s2(t):
    img = base()
    m = ease((t - 0.8) / 1.2) - ease((t - 5.6) / 1.0)
    draw_shape(img, CX, CY + D, BLUE)
    draw_shape(img, CX, CY + D * m, ORANGE, alpha=0.72 if m > 0.02 else 1.0,
               outline=YEL if m > 0.98 else None)
    text(img, "上の形を\n下にかさねると…", 400, 95)
    if 2.1 < t < 5.6:
        text(img, "ぴったり同じ！", 1560, 120, YEL, scale=pop(t, 2.1))
    if t > 5.6:
        text(img, "大きさはまったく同じ", 1560, 90, YEL, alpha=ease((t - 5.6) / 0.4))
    return img

# ---------- scene 3: swap (6.5s) ----------
def s3(t):
    img = base()
    m = ease((t - 1.0) / 1.3)
    side = math.sin(math.pi * m) * 300
    draw_shape(img, CX - side, CY + D * (1 - m), BLUE)     # blue goes up (via left)
    draw_shape(img, CX + side, CY + D * m, ORANGE)         # orange goes down (via right)
    text(img, "位置を入れかえると…", 330, 100, scale=pop(t, 0.0))
    if t > 2.8:
        text(img, "今度はオレンジが\n大きく見える！", 1590, 100, ORANGE, scale=pop(t, 2.8))
    return img

# ---------- scene 4: reason + outro (6s) ----------
def s4(t):
    img = base()
    draw_shape(img, CX, CY, BLUE)
    draw_shape(img, CX, CY + D, ORANGE)
    d = ImageDraw.Draw(img)
    g = ease((t - 0.6) / 0.6)
    if g > 0:
        w = max(1, int(16 * g))
        d.line(arc_pts(CX, CY, R_IN), fill=YEL, width=w, joint="curve")          # short inner edge (upper)
        d.line(arc_pts(CX, CY + D, R_OUT), fill=YEL, width=w, joint="curve")     # long outer edge (lower)
    text(img, "脳はとなり合う", 330, 90, scale=pop(t, 0.0))
    text(img, "「短い辺」と「長い辺」", 480, 92, YEL, scale=pop(t, 0.5))
    if t > 1.6:
        text(img, "を比べて大きさを\nカン違いしてしまう", 1570, 82, scale=pop(t, 1.6))
    if t > 3.6:
        text(img, "フォローで毎日ひとつ脳バグ", 1790, 60, YEL, alpha=ease((t - 3.6) / 0.3))
    return img

SCENES = [("s1", s1, 6.0), ("s2", s2, 7.5), ("s3", s3, 6.5), ("s4", s4, 6.0)]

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
        for name, fn, at in [("p1", s1, 4.0), ("p2", s2, 1.4), ("p2b", s2, 3.5), ("p2c", s2, 7.0),
                             ("p3", s3, 1.6), ("p3b", s3, 5.0), ("p4", s4, 5.0)]:
            fn(at).convert("RGB").resize((540, 960)).save(os.path.join(OUT, name + ".png"))
        sys.exit()
    for name, fn, dur in SCENES: render(name, fn, dur)
    o1, o2, o3 = 6.0, 13.5, 20.0
    ev = [(0.0, "pop"), (0.5, "pop"), (3.0, "pop"), (o1 + 2.1, "ding"),
          (o2, "pop"), (o2 + 1.0, "pop"), (o2 + 2.8, "ding"),
          (o3, "pop"), (o3 + 0.5, "pop"), (o3 + 1.6, "pop")]
    audio(26.0, ev)
    with open(os.path.join(OUT, "list.txt"), "w") as f:
        for name, _, _ in SCENES: f.write(f"file '{name}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"),
                    "-c", "copy", os.path.join(OUT, "v.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "v.mp4"), "-i", os.path.join(OUT, "audio.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    os.path.join(OUT, "nou_bug_short.mp4")], check=True)
