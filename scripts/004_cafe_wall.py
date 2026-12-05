import subprocess, os, math, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# カフェウォール錯視（平行な横線がナナメに見える）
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



# ---------- cafe wall ----------
TW, TH, MORTAR = 120, 104, 5          # tile width / height, mortar line thickness
ROWS = 8
PITCH = TH + MORTAR
GY0 = 600                             # y of the first mortar line
GREY = (128, 128, 128)
BLACK, WHITEC = (0, 0, 0), (255, 255, 255)
OFFS = [0, 30, 60, 30, 0, 30, 60, 30]  # row shifts (quarter tile steps, back and forth)

def mortar_y(k): return GY0 + k * PITCH + MORTAR / 2      # centre of k-th mortar line (k=0..ROWS)

def draw_wall(img, f=1.0, a=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle([0, GY0, W, GY0 + ROWS * PITCH + MORTAR - 1], fill=GREY)
    for r in range(ROWS):
        y0 = GY0 + MORTAR + r * PITCH
        off = OFFS[r] * f
        x = -2 * TW + off
        i = 0
        while x < W + TW:
            if i % 2 == 0:
                d.rectangle([round(x), y0, round(x + TW) - 1, y0 + TH - 1], fill=BLACK)
            else:
                d.rectangle([round(x), y0, round(x + TW) - 1, y0 + TH - 1], fill=WHITEC)
            x += TW; i += 1
    if a < 1: layer_alpha(lay, a)
    img.alpha_composite(lay)

def layer_alpha(lay, a):
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    return lay

def rulers(img, prog, alpha=1.0):
    if prog <= 0 or alpha <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in range(ROWS + 1):
        p = max(0, min(1, prog * 1.6 - k * 0.07))
        if p > 0:
            y = mortar_y(k)
            d.line([0, y, W * p, y], fill=YEL + (255,), width=5)
    if alpha < 1: layer_alpha(lay, alpha)
    img.alpha_composite(lay)

def badge(img, s, cy, size, fg, bg, scale=1.0):
    """text on a solid pill so it reads on top of the wall"""
    if scale <= 0.01: return
    f = font(max(8, int(size * scale)))
    d = ImageDraw.Draw(img)
    w = d.textlength(s, font=f); h = size * scale * 1.15
    pad = 28 * scale
    d.rounded_rectangle([(W - w) / 2 - pad, cy - h / 2 - pad / 2, (W + w) / 2 + pad, cy + h / 2 + pad / 2],
                        radius=int(24 * scale), fill=bg + (255,))
    d.text(((W - w) / 2, cy - h / 2 - size * scale * 0.1), s, font=f, fill=fg + (255,))

# ---------- scene 1: hook (5s) ----------
def s1(t):
    img = base()
    draw_wall(img, 1.0, ease(t / 0.25))
    text(img, "このグレーの横線", 300, 100, scale=pop(t, 0.0))
    text(img, "ナナメに見える？", 450, 125, YEL, scale=pop(t, 0.4))
    if t > 2.6:
        text(img, "かたむいてる…よね？", 1660, 95, scale=pop(t, 2.6))
    return img

# ---------- scene 2: proof with rulers (6.5s) ----------
def s2(t):
    img = base()
    draw_wall(img, 1.0)
    text(img, "まっすぐな線を\n重ねてみると…", 360, 92)
    rulers(img, ease((t - 0.9) / 1.6))
    if t > 3.0:                                   # 0.3s of silence in audio before this
        text(img, "全部まっすぐ平行！", 1660, 110, YEL, scale=pop(t, 3.0))
    return img

# ---------- scene 3: twist – remove / restore the shift (8s) ----------
def s3(t):
    img = base()
    f = 1 - ease((t - 1.2) / 0.9) + ease((t - 4.6) / 0.9)
    f = max(0.0, min(1.0, f))
    draw_wall(img, f)
    text(img, "犯人は タイルのズレ", 330, 100, scale=pop(t, 0.0))
    if 2.2 < t < 4.6:
        text(img, "ズレを消すと → まっすぐ", 1660, 82, WHITE, scale=pop(t, 2.2))
    if t >= 4.6:
        text(img, "ズラすと → また曲がる！", 1660, 82, ORANGE, scale=pop(t, 5.4))
    return img

# ---------- scene 4: reason + outro (6.5s) ----------
def s4(t):
    img = base()
    draw_wall(img, 1.0)
    text(img, "白と黒にはさまれた細い線を", 300, 70, scale=pop(t, 0.0))
    text(img, "目が「くさび形」と", 440, 110, YEL, scale=pop(t, 0.5))
    if t > 1.5:
        text(img, "見まちがえる", 1620, 110, YEL, scale=pop(t, 1.5))
    if t > 3.4:
        text(img, "フォローで毎日ひとつ脳バグ", 1790, 60, YEL, alpha=ease((t - 3.4) / 0.3))
    return img

SCENES = [("s1", s1, 5.0), ("s2", s2, 6.5), ("s3", s3, 8.0), ("s4", s4, 6.5)]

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
        for name, fn, at in [("p1", s1, 0.3), ("p1b", s1, 4.0), ("p2", s2, 1.8), ("p2b", s2, 5.0),
                             ("p3", s3, 3.5), ("p3b", s3, 7.0), ("p4", s4, 5.5)]:
            fn(at).convert("RGB").resize((540, 960)).save(os.path.join(OUT, name + ".png"))
        sys.exit()
    for name, fn, dur in SCENES: render(name, fn, dur)
    o1, o2, o3 = 5.0, 11.5, 19.5
    ev = [(0.0, "pop"), (0.4, "pop"), (2.6, "pop"),
          (o1 + 3.0, "ding"),
          (o2, "pop"), (o2 + 1.1, "whoosh"), (o2 + 2.2, "pop"), (o2 + 4.5, "whoosh"), (o2 + 5.4, "ding"),
          (o3, "pop"), (o3 + 0.5, "pop"), (o3 + 1.5, "pop")]
    audio(26.0, ev, silences=[(o1 + 2.65, o1 + 3.0)], drones=[(o1 + 0.9, o1 + 2.7)])
    with open(os.path.join(OUT, "list.txt"), "w") as f:
        for name, _, _ in SCENES: f.write(f"file '{name}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"),
                    "-c", "copy", os.path.join(OUT, "v.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "v.mp4"), "-i", os.path.join(OUT, "audio.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    os.path.join(OUT, "nou_bug_short.mp4")], check=True)
