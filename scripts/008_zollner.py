import subprocess, os, math, wave, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import safezone as sz

# ツェルナー錯視（平行な線が、短いナナメ線のせいでかたむいて見える）
# 設計：分かりやすさ×面白さ（4軸）
#  論理性（頭）: 問い「この縦線、平行？」→予想「ナナメだよね？」→証明（ナナメ線を消す）→犯人（短いナナメ線）→理由（とがった角度を大きく見る）の一本道
#  展開（頭）  : 1回目の裏切り＝ナナメ線を消すと全部まっすぐ平行。2回目＝戻すとまたかたむき、ナナメ線の向きを逆にすると長い線も逆にかたむく（犯人を“動かして”証明）
#  直感性（目）: 問いは「平行？ナナメ？」の2択だけ。証明は読ませず、ナナメ線が消えて縦線が黄色に光る／短い線がくるっと回ると長い線のかたむきが入れかわるのを見せる。黄色＝本当の答え
#  起伏（心）  : ナナメ線が消える瞬間whoosh→ドローンの溜め→0.3秒無音→縦線が黄色に(ding)。戻る瞬間・回る瞬間にもwhoosh
#  UI         : テロップはすべて safezone.text()。図形は y≤1300、x≤880 に収める
#  分析からの変更：動画別の数字（再生・視聴時間）がまだ未集計のため、テンポ（5/7/6.5/7秒・約25秒）と二択クイズ型は007を維持（データ不足のため変更なし）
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
XS = [170, 300, 430, 560, 690, 820]   # six vertical lines (truly parallel)
Y0, Y1 = 590, 1250
LW = 9
HL = 52                                # half length of a hatch
HS = 52                                # hatch spacing
HW = 7
ANG = 62                               # hatch angle from horizontal (deg) ※45°より62°の方が錯視が強かった（比較済み）

def lines(img, col=WHITE):
    d = ImageDraw.Draw(img)
    for x in XS:
        d.line([(x, Y0), (x, Y1)], fill=col + (255,), width=LW)

def hatches(img, a=1.0, ang=ANG):
    """短いナナメ線。隣どうしで向きが逆。ang>0で左の線から +,-,+,..."""
    if a <= 0: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for i, x in enumerate(XS):
        th = math.radians(ang if i % 2 == 0 else -ang)
        dx, dy = HL * math.cos(th), HL * math.sin(th)
        y = Y0 + HS / 2
        while y < Y1 - 10:
            d.line([(x - dx, y + dy), (x + dx, y - dy)], fill=WHITE + (255,), width=HW)
            y += HS
    if a < 1: layer_alpha(lay, a)
    img.alpha_composite(lay)

def figure(img, ha=1.0, ang=ANG, col=WHITE):
    lines(img, col); hatches(img, ha, ang)

# ---------- scene 1: quiz (5s) ----------
def s1(t):
    img = base()
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); figure(lay)
    img.alpha_composite(layer_alpha(lay, ease(t / 0.25)) if t < 0.25 else lay)
    text(img, "この縦の線、\nまっすぐ平行？", 420, 88, YEL, scale=pop(t, 0.0))
    if t > 2.4:
        text(img, "ナナメだよね？", 1400, 96, scale=pop(t, 2.4))
    return img

# ---------- scene 2: remove hatches (7s) ----------
T_REV = 3.75
def s2(t):
    img = base()
    done = t >= T_REV
    figure(img, ha=1 - ease((t - 0.8) / 0.5), col=YEL if done else WHITE)
    text(img, "短いナナメ線を\n消すと…", 420, 88)
    if done:
        text(img, "全部まっすぐ平行！", 1400, 76, YEL, scale=pop(t, T_REV))
    return img

# ---------- scene 3: put back, then flip (6.5s) ----------
T_FLIP = 3.0
def s3(t):
    img = base()
    ang = ANG if t < T_FLIP else ANG - 2 * ANG * ease((t - T_FLIP) / 0.6)
    figure(img, ha=ease(t / 0.5), ang=ang)
    if t < T_FLIP:
        text(img, "戻すと…", 400, 96, scale=pop(t, 0.0))
        if t > 1.1:
            text(img, "またナナメに！", 1400, 96, ORANGE, scale=pop(t, 1.1))
    else:
        text(img, "向きを逆にすると…", 400, 88, scale=pop(t, T_FLIP))
        if t > T_FLIP + 1.0:
            text(img, "かたむきも逆に！", 1400, 84, ORANGE, scale=pop(t, T_FLIP + 1.0))
    return img

# ---------- scene 4: reason + outro (7s) ----------
def s4(t):
    img = base()
    figure(img, ang=-ANG)
    text(img, "犯人は短いナナメ線\n脳は交わる角度を大きく見る", 420, 62, scale=pop(t, 0.0))
    if 1.6 < t < 4.6:
        text(img, "だから長い線が\n逆向きにかたむいて見える", 1380, 58, YEL, scale=pop(t, 1.6))
    if t >= 4.6:
        text(img, "フォローで\n毎日ひとつ脳バグ", 1380, 72, YEL, alpha=ease((t - 4.6) / 0.3))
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
        shots = [("p1", s1, 4.0), ("p2", s2, 2.5), ("p2b", s2, 5.0), ("p3", s3, 2.0), ("p3b", s3, 5.0), ("p4", s4, 3.0), ("p4b", s4, 6.5)]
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
          (o1 + 0.8, "whoosh"), (o1 + T_REV, "ding"),
          (o2, "whoosh"), (o2 + 1.1, "pop"), (o2 + T_FLIP, "whoosh"), (o2 + T_FLIP + 1.0, "pop"),
          (o3, "pop"), (o3 + 1.6, "pop"), (o3 + 4.6, "pop")]
    audio(25.5, ev, silences=[(o1 + 3.4, o1 + T_REV)], drones=[(o1 + 1.5, o1 + 3.45)])
    with open(os.path.join(OUT, "list.txt"), "w") as f:
        for name, _, _ in SCENES: f.write(f"file '{name}.mp4'\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(OUT, "list.txt"),
                    "-c", "copy", os.path.join(OUT, "v.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(OUT, "v.mp4"), "-i", os.path.join(OUT, "audio.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest",
                    os.path.join(OUT, "nou_bug_short.mp4")], check=True)
