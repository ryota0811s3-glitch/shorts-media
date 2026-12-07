import subprocess, os, math, wave, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safezone as sz

# ポッゲンドルフ錯視（棒の向こうで、ななめの線がズレて見える）
# 設計：分かりやすさ×面白さ（4軸）
#  論理性（頭）: 問い「どっちにつながる？」→予想「Aだよね？」→証明（棒をどける）→犯人（棒）→理由（角度の見積もり）の一本道
#  展開（頭）  : 1回目の裏切り＝正解はB。2回目＝棒を戻すと、答えを知っていてもまたAに見える
#  直感性（目）: クイズはA/Bの2択だけ。証明は読ませず、棒が消えて線が一直線に“つながる”のを見せる。黄色＝本当の線
#  起伏（心）  : 棒が消える瞬間whoosh→ドローンの溜め→0.3秒無音→ding。棒が戻る瞬間にもwhoosh
#  UI         : テロップはすべて safezone.text()（ショートのUIと被らない範囲）。図形も y≤1200・右端x≤960(上部のみ)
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
BX0, BX1, BY0, BY1 = 400, 660, 540, 1200      # the grey bar (occluder)
SLOPE = -0.6                                   # rises to the right
LW = 11
P0 = (100, 1100)                               # start of the left segment
def ly(x): return P0[1] + SLOPE * (x - P0[0])  # the one true straight line
XR = 900                                       # right end of the right segments
DECOY = 46                                     # A is B shifted up by this many px
A_SEG = [(BX1, ly(BX1) - DECOY), (XR, ly(XR) - DECOY)]
B_SEG = [(BX1, ly(BX1)), (XR, ly(XR))]        # B = the real continuation
L_SEG = [P0, (BX0, ly(BX0))]
GREY = (125, 125, 138)

def figure(img, bar_a=1.0, true_col=WHITE, hidden=0.0, labels=True):
    d = ImageDraw.Draw(img)
    d.line(L_SEG, fill=true_col + (255,), width=LW)
    d.line(A_SEG, fill=WHITE + (255,), width=LW)
    d.line(B_SEG, fill=true_col + (255,), width=LW)
    if hidden > 0:                              # the part behind the bar, drawn left->right
        xe = BX0 + (BX1 - BX0) * min(1, hidden)
        d.line([(BX0, ly(BX0)), (xe, ly(xe))], fill=YEL + (255,), width=LW)
    if bar_a > 0:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(lay).rectangle([BX0, BY0, BX1, BY1], fill=GREY + (255,))
        if bar_a < 1: layer_alpha(lay, bar_a)
        img.alpha_composite(lay)
    if labels:
        f = sz.font(64)
        d = ImageDraw.Draw(img)
        d.text((XR + 22, A_SEG[1][1] - 78), "A", font=f, fill=WHITE + (255,), stroke_width=5, stroke_fill=(0, 0, 0, 255))
        d.text((XR + 22, B_SEG[1][1] - 8), "B", font=f, fill=(true_col if true_col != WHITE else WHITE) + (255,), stroke_width=5, stroke_fill=(0, 0, 0, 255))
        sz.register(XR + 17, A_SEG[1][1] - 78, XR + 75, A_SEG[1][1] - 6, "A")
        sz.register(XR + 17, B_SEG[1][1] - 8, XR + 75, B_SEG[1][1] + 64, "B")

# ---------- scene 1: quiz (5s) ----------
def s1(t):
    img = base()
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); figure(lay)
    img.alpha_composite(layer_alpha(lay, ease(t / 0.25)) if t < 0.25 else lay)
    text(img, "左の線、つながるのは\nAとBどっち？", 420, 84, YEL, scale=pop(t, 0.0))
    if t > 2.4:
        text(img, "Aだよね？", 1390, 96, scale=pop(t, 2.4))
    return img

# ---------- scene 2: remove the bar (7s) ----------
def s2(t):
    img = base()
    figure(img, bar_a=1 - ease((t - 1.0) / 0.6), hidden=ease((t - 3.75) / 0.5))
    text(img, "棒をどけると…", 420, 92)
    if t > 3.75:                                  # 0.3s silence in audio just before
        text(img, "正解はB！", 1390, 110, YEL, scale=pop(t, 3.75))
    return img

# ---------- scene 3: put the bar back (7s) ----------
def s3(t):
    img = base()
    figure(img, bar_a=ease((t - 1.0) / 0.6), true_col=YEL)
    text(img, "棒をもどすと…", 420, 92, scale=pop(t, 0.0))
    if t > 2.8:
        text(img, "またAに\n見える！", 1360, 88, ORANGE, scale=pop(t, 2.8))
    return img

# ---------- scene 4: reason + outro (7s) ----------
def s4(t):
    img = base()
    figure(img, true_col=YEL)
    text(img, "脳は線と棒がつくる\n鋭い角を大きく見積もるクセ", 400, 66, scale=pop(t, 0.0))
    if 1.6 < t < 4.6:
        text(img, "だから線の先が\nズレて見える", 1360, 80, YEL, scale=pop(t, 1.6))
    if t >= 4.6:
        text(img, "フォローで\n毎日ひとつ脳バグ", 1360, 66, YEL, alpha=ease((t - 4.6) / 0.3))
    return img

SCENES = [("s1", s1, 5.0), ("s2", s2, 7.0), ("s3", s3, 7.0), ("s4", s4, 7.0)]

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
        shots = [("p1", s1, 4.0), ("p2", s2, 2.2), ("p2b", s2, 5.0), ("p3", s3, 5.0), ("p4", s4, 3.0), ("p4b", s4, 6.5)]
        for name, fn, at in shots:
            fn(at).convert("RGB").resize((540, 960)).save(os.path.join(OUT, name + ".png"))
            sz.overlay(fn(at)).convert("RGB").resize((540, 960)).save(os.path.join(OUT, name + "_ui.png"))
        for name, fn, dur in SCENES: fn(dur - 0.01)
        sz.assert_ok(); sys.exit()
    for name, fn, dur in SCENES: fn(dur - 0.01)
    sz.assert_ok()
    for name, fn, dur in SCENES: render(name, fn, dur)
    o1, o2, o3 = 5.0, 12.0, 19.0
    ev = [(0.0, "pop"), (2.4, "pop"),
          (o1 + 1.0, "whoosh"), (o1 + 3.75, "ding"),
          (o2, "pop"), (o2 + 1.0, "whoosh"), (o2 + 2.8, "pop"),
          (o3, "pop"), (o3 + 1.6, "pop"), (o3 + 4.6, "pop")]
    audio(26.0, ev, silences=[(o1 + 3.4, o1 + 3.75)], drones=[(o1 + 1.7, o1 + 3.45)])
    with open(os.path.join(OUT, "list.txt"), "w") as f:
        for name, _, _ in SCENES: f.write(f"file '{name}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"),
                    "-c", "copy", os.path.join(OUT, "v.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "v.mp4"), "-i", os.path.join(OUT, "audio.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    os.path.join(OUT, "nou_bug_short.mp4")], check=True)
