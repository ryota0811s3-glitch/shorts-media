import subprocess, os, math, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ミュラー・リヤー錯視（＋ブレンターノ型）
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

LW = 14
FIN = 115
ANG = math.radians(38)

def seg(d, p, q, c, w=LW):
    d.line([p, q], fill=c, width=w)
    r = w / 2
    for (x, y) in (p, q): d.ellipse([x - r, y - r, x + r, y + r], fill=c)

def fins(d, x, y, direction, c, s=1.0):
    """V-shaped fins with vertex at (x,y). direction=+1 -> fins go right ('<'), -1 -> go left ('>')."""
    L = FIN * s
    for sg in (-1, 1):
        seg(d, (x, y), (x + direction * L * math.cos(ANG), y + sg * L * math.sin(ANG)), c)

def layer_alpha(lay, a):
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    return lay

# ---------- layout for scene 1-2 ----------
X0, X1 = 260, 820          # shaft endpoints (same for both lines, length 560)
YT, YB = 860, 1200

def draw_pair(img, s=1.0, fin_a=1.0):
    d = ImageDraw.Draw(img)
    cx = (X0 + X1) / 2
    hx = (X1 - X0) / 2 * s
    a, b = cx - hx, cx + hx
    seg(d, (a, YT), (b, YT), WHITE)
    seg(d, (a, YB), (b, YB), WHITE)
    if fin_a > 0 and s > 0.05:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        fins(ld, a, YT, +1, WHITE, s); fins(ld, b, YT, -1, WHITE, s)   # top: arrowheads  <――>
        fins(ld, a, YB, -1, WHITE, s); fins(ld, b, YB, +1, WHITE, s)   # bottom: tails   >――<
        img.alpha_composite(layer_alpha(lay, fin_a))

def dashed_v(d, x, y0, y1, c, prog=1.0, dash=28, gap=18, w=7):
    yend = y0 + (y1 - y0) * prog
    y = y0
    while y < yend:
        d.line([x, y, x, min(y + dash, yend)], fill=c, width=w)
        y += dash + gap

# ---------- scene 1: question (6s) ----------
def s1(t):
    img = base()
    draw_pair(img, pop(t, 0.2))
    text(img, "この2本の線", 330, 110, scale=pop(t, 0.0))
    text(img, "どっちが長い？", 480, 125, YEL, scale=pop(t, 0.5))
    if t > 3.0:
        text(img, "下…だよね？", 1540, 105, scale=pop(t, 3.0))
    return img

# ---------- scene 2: reveal (7.5s) ----------
def s2(t):
    img = base()
    fa = 1 - ease((t - 2.9) / 0.5) + ease((t - 4.6) / 0.5)
    draw_pair(img, 1.0, max(0, min(1, fa)))
    d = ImageDraw.Draw(img)
    g = ease((t - 0.3) / 1.2)
    if g > 0:
        dashed_v(d, X0, 700, 1360, YEL, g)
        dashed_v(d, X1, 700, 1360, YEL, g)
    text(img, "線の端から\nまっすぐ下ろすと…", 400, 95)
    if t > 1.8:
        text(img, "まったく同じ長さ", 1530, 115, YEL, scale=pop(t, 1.8))
    if t > 5.1:
        text(img, "矢羽の向きだけで\n長さがちがって見える", 1740, 62, alpha=ease((t - 5.1) / 0.4))
    return img

# ---------- scene 3: Brentano version (8s) ----------
BA, BM, BB, BY = 150, 540, 930, 1000   # left end, middle, right end (each half = 390)
def s3(t):
    img = base()
    d = ImageDraw.Draw(img)
    s = pop(t, 0.15)
    if s > 0.05:
        seg(d, (BM - (BM - BA) * s, BY), (BM + (BB - BM) * s, BY), WHITE)
        fins(d, BM - (BM - BA) * s, BY, +1, WHITE, s)   # '<' at left end
        fins(d, BM, BY, -1, WHITE, s)                   # '>' at middle
        fins(d, BM + (BB - BM) * s, BY, +1, WHITE, s)   # '<' at right end
    text(img, "じゃあこれは？", 300, 100, scale=pop(t, 0.0))
    text(img, "真ん中で区切った\n左と右 どっちが長い？", 490, 92, ORANGE, scale=pop(t, 0.4))
    if 2.4 < t < 4.4:
        text(img, "右…だよね？", 1500, 100, scale=pop(t, 2.4))
    # proof bars: orange = left half, blue = right half; blue slides under orange
    r1, r2, bh = 1180, 1250, 18
    gl = ease((t - 4.4) / 0.5)
    if gl > 0:
        d.rectangle([BA, r1 - bh, BA + (BM - 4 - BA) * gl, r1 + bh], fill=ORANGE)
        if t <= 5.0:
            d.rectangle([BB - (BB - BM - 4) * gl, r1 - bh, BB, r1 + bh], fill=BLUE)
    if t > 5.0:
        mv = ease((t - 5.0) / 0.8)
        x0 = (BM + 4) + (BA - (BM + 4)) * mv
        y = r1 + (r2 - r1) * mv
        d.rectangle([x0, y - bh, x0 + (BB - BM - 4), y + bh], fill=BLUE)
        if mv > 0.99:
            for x in (BA, BM - 4):
                d.line([x, r1 - 50, x, r2 + 50], fill=YEL, width=6)
    if t > 6.0:
        text(img, "左右ぴったり同じ", 1500, 120, YEL, scale=pop(t, 6.0))
    return img

# ---------- scene 4: outro (5.5s) ----------
def s4(t):
    img = base()
    text(img, "有力な説：脳は矢羽を", 560, 72, scale=pop(t, 0.0))
    text(img, "「奥行きのヒント」", 730, 120, YEL, scale=pop(t, 0.6))
    text(img, "とカン違いして\n長さを補正してしまう", 930, 80, scale=pop(t, 1.1))
    if t > 2.6:
        text(img, "わかってても\n長さが変わって見える", 1290, 88, scale=pop(t, 2.6))
    if t > 3.8:
        text(img, "フォローで毎日ひとつ脳バグ", 1700, 60, YEL, alpha=ease((t - 3.8) / 0.3))
    return img

SCENES = [("s1", s1, 6.0), ("s2", s2, 7.5), ("s3", s3, 8.0), ("s4", s4, 5.5)]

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
        for name, fn, at in [("p1", s1, 4.0), ("p2", s2, 2.5), ("p2b", s2, 6.5), ("p2c", s2, 3.8), ("p3", s3, 3.0), ("p3c", s3, 5.4),
                             ("p3b", s3, 7.5), ("p4", s4, 5.0)]:
            fn(at).convert("RGB").resize((540, 960)).save(os.path.join(OUT, name + ".png"))
        sys.exit()
    for name, fn, dur in SCENES: render(name, fn, dur)
    o1, o2, o3 = 6.0, 13.5, 21.5
    ev = [(0.0, "pop"), (0.5, "pop"), (3.0, "pop"), (o1 + 1.8, "ding"),
          (o2, "pop"), (o2 + 0.4, "pop"), (o2 + 2.4, "pop"), (o2 + 4.4, "pop"), (o2 + 6.0, "ding"),
          (o3, "pop"), (o3 + 0.6, "pop"), (o3 + 2.6, "pop")]
    audio(27.0, ev)
    with open(os.path.join(OUT, "list.txt"), "w") as f:
        for name, _, _ in SCENES: f.write(f"file '{name}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"),
                    "-c", "copy", os.path.join(OUT, "v.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "v.mp4"), "-i", os.path.join(OUT, "audio.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    os.path.join(OUT, "nou_bug_short.mp4")], check=True)
