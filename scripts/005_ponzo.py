import subprocess, os, math, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ポンゾ錯視（線路の上の同じ長さの棒が、上の方が長く見える）
# 設計：分かりやすさ×面白さ
#  論理性（頭）: 問い→予想→証明→犯人→理由 の一本道。1シーン1メッセージ
#  展開（頭）  : 「定規でまっすぐ」で1回目の裏切り→「ズレを消すと戻る/戻すとまた曲がる」で2回目
#  直感性（目）: 文字は2行以内・大きく。証明は読ませず“見せる”（黄色＝真実の色）
#  起伏（心）  : 溜め（ドローンが上がる）→無音0.3秒→ding。タイルが動く瞬間にwhoosh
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




# ---------- ponzo ----------
RAIL_W = 9
RAILS = [((170, 1560), (470, 560)), ((910, 1560), (610, 560))]   # (bottom, top) of each converging line
BAR_L, BAR_R, BAR_TH = 420, 660, 26          # both bars: identical length 240px
TOP_Y, BOT_Y = 760, 1400                     # bar centre y (original positions)
GRAY = (200, 200, 205)

def draw_rails(img, a=1.0):
    if a <= 0.01: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for (b, t) in RAILS:
        d.line([b, t], fill=GRAY + (255,), width=RAIL_W)
    if a < 1: layer_alpha(lay, a)
    img.alpha_composite(lay)

def layer_alpha(lay, a):
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    return lay

def bar(img, cy, color, a=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle([BAR_L, cy - BAR_TH / 2, BAR_R - 1, cy + BAR_TH / 2], fill=color + (255,))
    if a < 1: layer_alpha(lay, a)
    img.alpha_composite(lay)

def guides(img, prog, y0, y1):
    if prog <= 0: return
    d = ImageDraw.Draw(img)
    ye = y0 + (y1 - y0) * min(1, prog)
    for x in (BAR_L, BAR_R - 1):
        y = y0
        while y < ye:                         # dashed vertical line
            d.line([x, y, x, min(ye, y + 22)], fill=YEL + (255,), width=6)
            y += 36

# ---------- scene 1: hook (5s) ----------
def s1(t):
    img = base()
    a = ease(t / 0.25)
    draw_rails(img, a)
    bar(img, TOP_Y, ORANGE, a); bar(img, BOT_Y, BLUE, a)
    text(img, "どっちの棒が長い？", 330, 96, YEL, scale=pop(t, 0.0))
    if t > 2.3:
        text(img, "上の方が長い…よね？", 1700, 92, scale=pop(t, 2.3))
    return img

# ---------- scene 2: proof (7s) ----------
P2_Y = 880          # where the blue bar is parked, right under the orange one
def s2(t):
    img = base()
    draw_rails(img, 1 - ease((t - 0.8) / 0.7))
    y = BOT_Y + (P2_Y - BOT_Y) * ease((t - 1.8) / 0.9)
    bar(img, TOP_Y, ORANGE); bar(img, y, BLUE)
    text(img, "線路を消して\n並べてみると…", 330, 96)
    guides(img, ease((t - 2.9) / 0.6), TOP_Y - 70, P2_Y + 70)
    if t > 3.9:                                   # 0.3s silence before this
        text(img, "まったく同じ長さ！", 1700, 108, YEL, scale=pop(t, 3.9))
    return img

# ---------- scene 3: put it back (6.5s) ----------
def s3(t):
    img = base()
    y = P2_Y + (BOT_Y - P2_Y) * ease((t - 0.9) / 0.9)
    draw_rails(img, ease((t - 1.6) / 0.7))
    bar(img, TOP_Y, ORANGE); bar(img, y, BLUE)
    text(img, "線路をもどすと…", 330, 100, scale=pop(t, 0.0))
    if t > 3.0:
        text(img, "また上が長く見える！", 1700, 92, ORANGE, scale=pop(t, 3.0))
    return img

# ---------- scene 4: reason + outro (7s) ----------
def s4(t):
    img = base()
    draw_rails(img); bar(img, TOP_Y, ORANGE); bar(img, BOT_Y, BLUE)
    text(img, "脳は2本の線を", 250, 80, scale=pop(t, 0.0))
    text(img, "「奥へ続く道」と読む", 380, 92, YEL, scale=pop(t, 0.5))
    if t > 2.0:
        text(img, "遠くにある＝本当は長い\nと脳が補正しちゃう！", 1650, 74, WHITE, scale=pop(t, 2.0))
    if t > 4.6:
        text(img, "フォローで毎日ひとつ脳バグ", 1800, 60, YEL, alpha=ease((t - 4.6) / 0.3))
    return img

SCENES = [("s1", s1, 5.0), ("s2", s2, 7.0), ("s3", s3, 6.5), ("s4", s4, 7.0)]

# ---------- audio ----------
SR = 44100
def audio(total, events, silences, drones):
    n = int(total * SR); a = np.zeros(n)
    beat = 60 / 112
    for k in range(int(total / beat)):           # soft kick + hat
        s = int(k * beat * SR); L = int(0.18 * SR)
        tt = np.arange(L) / SR
        kick = np.sin(2 * np.pi * (110 * np.exp(-tt * 25) + 45) * tt) * np.exp(-tt * 18) * 0.35
        a[s:s + L] += kick[: n - s]
        h = s + int(beat / 2 * SR); L2 = int(0.05 * SR)
        if h + L2 < n: a[h:h + L2] += np.random.randn(L2) * np.exp(-np.arange(L2) / SR * 80) * 0.06
    for t0, t1 in drones:                        # rising tension tone
        s, e = int(t0 * SR), int(t1 * SR); L = e - s; tt = np.arange(L) / SR
        fr = 180 + 260 * (tt / (L / SR)) ** 2
        ph = 2 * np.pi * np.cumsum(fr) / SR
        a[s:e] += (np.sin(ph) + 0.4 * np.sin(2 * ph)) * (tt / (L / SR)) * 0.16
    for t0, t1 in silences:                      # the breath before the reveal
        s, e = int(t0 * SR), int(t1 * SR); a[s:e] *= np.linspace(1, 0, e - s) ** 4
    for at, kind in events:
        s = int(at * SR)
        if kind == "pop":
            L = int(0.12 * SR); tt = np.arange(L) / SR
            snd = np.sin(2 * np.pi * (600 + 900 * tt / 0.12) * tt) * np.exp(-tt * 30) * 0.3
        elif kind == "whoosh":
            L = int(0.6 * SR); tt = np.arange(L) / SR
            nz = np.random.randn(L); nz = np.convolve(nz, np.ones(12) / 12, "same")
            snd = nz * np.sin(np.pi * tt / 0.6) ** 2 * 0.35
        else:  # ding
            L = int(1.0 * SR); tt = np.arange(L) / SR
            snd = (np.sin(2 * np.pi * 1318 * tt) + 0.5 * np.sin(2 * np.pi * 1975 * tt)) * np.exp(-tt * 4) * 0.4
        e = min(n, s + L); a[s:e] += snd[: e - s]
    a = np.clip(a, -1, 1)
    with wave.open(os.path.join(OUT, "audio.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a * 32000).astype(np.int16).tobytes())

def render(name, fn, dur):
    tmp = os.path.join(OUT, name + ".tmp.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                          "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for i in range(int(round(dur * FPS))):
        p.stdin.write(fn(i / FPS).convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, os.path.join(OUT, name + ".mp4"))

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        for name, fn, at in [("p1", s1, 0.3), ("p1b", s1, 4.0), ("p2", s2, 2.3), ("p2b", s2, 5.5),
                             ("p3", s3, 1.3), ("p3b", s3, 5.0), ("p4", s4, 6.5)]:
            fn(at).convert("RGB").resize((540, 960)).save(os.path.join(OUT, name + ".png"))
        sys.exit()
    for name, fn, dur in SCENES: render(name, fn, dur)
    o1, o2, o3 = 5.0, 12.0, 18.5
    ev = [(0.0, "pop"), (2.3, "pop"),
          (o1 + 0.8, "whoosh"), (o1 + 1.8, "whoosh"), (o1 + 3.9, "ding"),
          (o2, "pop"), (o2 + 0.9, "whoosh"), (o2 + 3.0, "ding"),
          (o3, "pop"), (o3 + 0.5, "pop"), (o3 + 2.0, "pop")]
    audio(25.5, ev, silences=[(o1 + 3.55, o1 + 3.9)], drones=[(o1 + 1.8, o1 + 3.6)])
    with open(os.path.join(OUT, "list.txt"), "w") as f:
        for name, _, _ in SCENES: f.write(f"file '{name}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"),
                    "-c", "copy", os.path.join(OUT, "v.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "v.mp4"), "-i", os.path.join(OUT, "audio.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    os.path.join(OUT, "nou_bug_short.mp4")], check=True)
