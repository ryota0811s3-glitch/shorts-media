"""YouTubeショートのUIと被らない「安全エリア」（1080x1920基準）

12/6 村山さんの実機スクショ（005）から実測：
  - 上：検索・メニューのアイコン … y≈150〜260（右側 x≥820）
  - 右：高評価・コメント・保存・共有・リミックス … x≥940、y≥1050〜下端
  - 下：チャンネル名・タイトル・「公開・回視聴」・共有バー … y≥1600〜下端
→ テロップは下の枠の中だけに置く（少し余白を足してある）。

使い方（新しい動画スクリプト）：
    import safezone as sz
    sz.text(img, "どっちが長い？", 400, 96, YEL)   # 位置チェック付きのtext()
    ...
    sz.overlay(img)        # previewのときだけ：UIの位置を赤く重ねる
    sz.assert_ok()         # 本レンダー前：はみ出しがあれば止まる
"""
import math
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc"

# テロップを置いてよい範囲
TOP = 300          # 文字の上端はここより下（上のアイコン回避）
BOTTOM = 1480      # 文字の下端はここより上（チャンネル名・タイトル回避）
LEFT = 60          # 左右の最低余白
RIGHT = 1020
RIGHT_LOW = 900    # y>=RIGHT_LOW_Y では右端はここまで（右の縦ボタン回避）
RIGHT_LOW_Y = 1000
# 錯視の図形など“見せたいもの”も原則 y<=1500・x<=920（y>=1000）に収める

_boxes = []
_fc = {}


def font(s):
    if s not in _fc:
        _fc[s] = ImageFont.truetype(FONT, s, index=0)
    return _fc[s]


def check_box(x0, y0, x1, y1, label=""):
    bad = []
    if y0 < TOP: bad.append(f"上が{TOP - y0:.0f}px UIに被る")
    if y1 > BOTTOM: bad.append(f"下が{y1 - BOTTOM:.0f}px UIに被る")
    if x0 < LEFT: bad.append(f"左が{LEFT - x0:.0f}px はみ出し")
    lim = RIGHT_LOW if y1 > RIGHT_LOW_Y else RIGHT
    if x1 > lim: bad.append(f"右が{x1 - lim:.0f}px {'右ボタンに被る' if lim == RIGHT_LOW else 'はみ出し'}")
    return [f"「{label}」: " + "、".join(bad)] if bad else []


def register(x0, y0, x1, y1, label=""):
    _boxes.append((x0, y0, x1, y1, label))


def violations():
    out = []
    seen = set()
    for b in _boxes:
        key = (round(b[0]), round(b[1]), round(b[2]), round(b[3]), b[4])
        if key in seen: continue
        seen.add(key)
        out += check_box(*b)
    return out


def assert_ok():
    v = violations()
    if v:
        raise SystemExit("テロップがショートのUIエリアに入っています:\n  " + "\n  ".join(v))
    print("safezone OK:", len(_boxes), "boxes")


def max_size(s, max_w):
    """1行の文字が max_w に収まる最大のフォントサイズ"""
    for sz in range(140, 20, -2):
        f = font(sz)
        w = max(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(ln, font=f) for ln in s.split("\n"))
        if w + 2 * max(2, sz // 12) <= max_w:
            return sz
    return 20


def text(img, s, cy, size, color=(255, 255, 255), scale=1.0, alpha=1.0, record=True):
    """001〜005と同じ見た目の中央揃えテロップ。最終サイズ（scale=1）の枠を記録してチェックする"""
    lines = s.split("\n")
    if record:
        f = font(size); lh = int(size * 1.25); st = max(2, size // 12)
        d = ImageDraw.Draw(img)
        w = max(d.textlength(ln, font=f) for ln in lines)
        top = cy - lh * len(lines) / 2
        register((W - w) / 2 - st, top - st, (W + w) / 2 + st, top + lh * len(lines) + st, s.replace("\n", " "))
    if scale <= 0.01 or alpha <= 0.01: return
    sz = max(8, int(size * scale))
    f = font(sz)
    lh = int(sz * 1.25)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    y = cy - lh * len(lines) / 2
    for ln in lines:
        w = d.textlength(ln, font=f)
        d.text(((W - w) / 2, y), ln, font=f, fill=tuple(color) + (255,),
               stroke_width=max(2, sz // 12), stroke_fill=(0, 0, 0, 255))
        y += lh
    if alpha < 1:
        layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    img.alpha_composite(layer)


def overlay(img):
    """previewの静止画に、ショートのUIが来る場所を赤く重ねる（目視チェック用）"""
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    red = (255, 0, 0, 70)
    d.rectangle([0, 0, W, TOP], fill=red)
    d.rectangle([0, BOTTOM, W, H], fill=red)
    d.rectangle([RIGHT_LOW, RIGHT_LOW_Y, W, BOTTOM], fill=red)
    d.rectangle([RIGHT, TOP, W, RIGHT_LOW_Y], fill=red)
    d.rectangle([0, TOP, LEFT, BOTTOM], fill=red)
    img.alpha_composite(lay)
    return img
