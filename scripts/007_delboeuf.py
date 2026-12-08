import subprocess, os, math, wave, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safezone as sz

# デルブーフ錯視（同じ大きさの丸が、まわりの輪で大きく／小さく見える）
# 設計：分かりやすさ×面白さ（4軸）
#  論理性（頭）: 問い「大きいのはAとBどっち？」→予想「Aだよね？」→証明（輪を消して重ねる）→犯人（輪）→理由（すぐ外の輪と比べて大きさを決める）の一本道
#  展開（頭）  : 1回目の裏切り＝ぴったり同じ大きさ。2回目＝輪を入れかえると、今度はBの方が大きく見える（犯人が輪だと“見せて”証明）
#  直感性（目）: A/Bの2択だけ。証明は読ませず、Bの丸がAの上にすべって“ぴったり重なる”のを見せる。黄色＝本当の答え
#  起伏（心）  : 輪が消える瞬間whoosh→ドローンの溜め→0.3秒無音→丸がすべって重なる(whoosh)→ding。輪が入れかわる瞬間にもwhoosh
#  UI         : テロップはすべて safezone.text()。図形は y≤1100、y≥1000では x≤920 に収める
#  分析からの変更：動画別の数字がまだ未集計のためテンポは006の型を維持。005/006で続けた「A/Bどっち？」二択クイズ型を継続
W, H, FPS = 1080, 1920, 30
OUT = os.environ.get("OUT_DIR", os.path.dirname(os.path.abspath(__file__)))
BG = (18, 18, 24)
YEL = (255, 214, 0)
WHITE = (245, 245, 245)
ORANGE = (255, 120, 30)
text = sz.text

def ease(x): x = max(0, min(1, x)); return 1 - (1 - x) ** 3
def pop(t, t0, d=0.35):
    x = (t - t0) / d
    if x <= 0: return 0
    if x >= 1: return 1
    return 1 + 0.25 * math.sin(math.pi * x) * (1 - x) * 2 if x > 0.5 else ease(x * 2) * 1.1


def base():
    return Image.new("RGBA", (W, H), BG + (255,))

def layer_alpha(lay, a):
    lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    return lay

# ---------- geometry ----------
CY = 880                     # vertical centre of both figures
AX, BX = 280, 740            # centres of A and B
DR = 75                      # disc radius (same for both!)
NEAR = 112                   # near ring radius (1.5x)  -> disc looks bigger
FAR = 210                    # far ring radius (2.8x)   -> disc looks smaller
RW = 8

def disc(d, x, col):
    d.ellipse([x - DR, CY - DR, x + DR, CY + DR], fill=col + (255,))

def ring(img, x, r, a=1.0):
    if a <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse([x - r, CY - r, x + r, CY + r], outline=WHITE + (255,), width=RW)
    if a < 1: layer_alpha(lay, a)
    img.alpha_composite(lay)

def labels(img, a_col=WHITE, b_col=WHITE):
    f = sz.font(64); d = ImageDraw.Draw(img)
    for x, s, c in ((AX, "A", a_col), (BX, "B", b_col)):
        w = d.textlength(s, font=f)
        d.text((x - w / 2, CY + FAR + 30), s, font=f, fill=c + (255,), stroke_width=5, stroke_fill=(0, 0, 0, 255))
        sz.register(x - w / 2 - 5, CY + FAR + 40, x + w / 2 + 5, CY + FAR + 30 + 90, s)

def figure(img, a_ring=NEAR, b_ring=FAR, ring_a=1.0, bx=BX, col=WHITE, outline=False):
    d = ImageDraw.Draw(img)
    disc(d, AX, col)
    ring(img, AX, a_ring, ring_a); ring(img, BX, b_ring, ring_a)
    d = ImageDraw.Draw(img)
    if outline:   # B is drawn as an outline on top so the perfect match is visible
        d.ellipse([bx - DR, CY - DR, bx + DR, CY + DR], outline=YEL + (255,), width=8)
    else:
        disc(d, bx, col)

# ---------- scene 1: quiz (5s) ----------
def s1(t):
    img = base()
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); figure(lay); labels(lay)
    img.alpha_composite(layer_alpha(lay, ease(t / 0.25)) if t < 0.25 else lay)
    text(img, "まん中の丸、大きいのは\nAとBどっち？", 420, 80, YEL, scale=pop(t, 0.0))
    if t > 2.4:
        text(img, "Aだよね？", 1380, 96, scale=pop(t, 2.4))
    return img

# ---------- scene 2: remove rings, slide B onto A (7s) ----------
T_SLIDE = 3.75
def s2(t):
    img = base()
    k = ease((t - T_SLIDE) / 0.4)
    bx = BX + (AX - BX) * k
    done = t >= T_SLIDE + 0.4
    figure(img, ring_a=1 - ease((t - 0.8) / 0.5), bx=bx, outline=done)
    if not done:
        labels(img)
    text(img, "輪を消して\n重ねると…", 420, 88)
    if done:
        text(img, "ぴったり同じ！", 1380, 100, YEL, scale=pop(t, T_SLIDE + 0.4))
    return img

# ---------- scene 3: swap the rings (6.5s) ----------
def s3(t):
    img = base()
    bx = AX + (BX - AX) * ease(t / 0.5)
    sw = ease((t - 1.0) / 0.6)
    figure(img, a_ring=FAR, b_ring=NEAR, ring_a=sw, bx=bx)
    labels(img)
    text(img, "輪を入れかえると…", 420, 88, scale=pop(t, 0.0))
    if t > 2.8:
        text(img, "今度はBが\n大きく見える！", 1340, 84, ORANGE, scale=pop(t, 2.8))
    return img

# ---------- scene 4: reason + outro (7s) ----------
def s4(t):
    img = base()
    figure(img, a_ring=FAR, b_ring=NEAR)
    labels(img)
    text(img, "脳は丸の大きさを\nすぐ外の輪とくらべて決める", 410, 66, scale=pop(t, 0.0))
    if 1.6 < t < 4.6:
        text(img, "近い輪は大きく\n遠い輪は小さく見せる", 1340, 68, YEL, scale=pop(t, 1.6))
    if t >= 4.6:
        text(img, "フォローで\n毎日ひとつ脳バグ", 1340, 66, YEL, alpha=ease((t - 4.6) / 0.3))
    return img

SCENES = [("s1", s1, 5.0), ("s2", s2, 7.0), ("s3", s3, 6.5), ("s4", s4, 7.0)]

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
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        shots = [("p1", s1, 4.0), ("p2", s2, 2.5), ("p2b", s2, 5.0), ("p3", s3, 4.5), ("p4", s4, 3.0), ("p4b", s4, 6.5)]
        for name, fn, at in shots:
            fn(at).convert("RGB").resize((540, 960)).save(os.path.join(OUT, name + ".png"))
            sz.overlay(fn(at)).convert("RGB").resize((540, 960)).save(os.path.join(OUT, name + "_ui.png"))
        for name, fn, dur in SCENES: fn(dur - 0.01)
        sz.assert_ok(); sys.exit()
    for name, fn, dur in SCENES: fn(dur - 0.01)
    sz.assert_ok()
    for name, fn, dur in SCENES: render(name, fn, dur)
    o1, o2, o3 = 5.0, 12.0, 18.5
    ev = [(0.0, "pop"), (2.4, "pop"),
          (o1 + 0.8, "whoosh"), (o1 + T_SLIDE, "whoosh"), (o1 + T_SLIDE + 0.4, "ding"),
          (o2, "whoosh"), (o2 + 1.0, "whoosh"), (o2 + 2.8, "pop"),
          (o3, "pop"), (o3 + 1.6, "pop"), (o3 + 4.6, "pop")]
    audio(25.5, ev, silences=[(o1 + 3.4, o1 + T_SLIDE)], drones=[(o1 + 1.5, o1 + 3.45)])
    with open(os.path.join(OUT, "list.txt"), "w") as f:
        for name, _, _ in SCENES: f.write(f"file '{name}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"),
                    "-c", "copy", os.path.join(OUT, "v.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "v.mp4"), "-i", os.path.join(OUT, "audio.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    os.path.join(OUT, "nou_bug_short.mp4")], check=True)
