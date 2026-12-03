# -*- coding: utf-8 -*-
"""
藏戏温巴面具 Web AR 海报 · A4 竖版 300dpi
严格沿用 唐卡AR海报_A4_300dpi.png (V4) 的版面坐标 / 字体体系 / 色彩规范，
并对齐 V11 的 AR 实测能力：
  · 第一层 视觉动态化 —— 真 A-Frame 3D：面具透明贴图 + 金色光晕 + 曼陀罗旋转 + 描金轮廓
  · 第二层 工艺拆解   —— 五步工序轮播字幕
  · 第三层 知识拓展   —— 四处金点，点开即见实拍特写 + 解说

V11 相对 V10 的改动：
  ① 海报上的印刷金点整体收细（外圈 13→10 / 内白圈 8→6 / 发光 24→18 / 序号 16→12）
     —— 原尺寸的金点会盖住面具的纹样细节（额心金月宝瓶、眉眼轮廓），
        收细后纹样清晰可见。
  ② AR 端金点同步收细（环半径 0.036→0.016、实心点 0.022→0.008、拾取面 0.062→0.040），
     与海报印刷点视觉一致，扫描时不会错位。
  ③ AR 端标签收紧：宽度 0.17→0.135，位置重排，使标签左缘距金点右缘仅约 5px
     （原为 30~33px 空白）。
  ④ 页脚 V10 → V11。

⚠ 金点位于识别图裁切区内，故本版海报变更后必须同步：
    ① 重新裁切 target-mask.jpg（CROP → 1000×1314）
    ② 用 MindAR OfflineCompiler 重新编译 targets.mind
    否则 AR 端的锚点特征与新海报对不上，识别会失败。
输出: 01_海报成品/藏戏面具AR海报_300dpi_20261106.png  (2480 x 3508 px, 300dpi)
独立运行: 在 03_生成脚本/ 下执行 python3 make-mask-poster.py 即可复现海报
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 2480, 3508
M = 150                      # 页边距
CW = W - M * 2               # 内容宽 2180

INK      = (10, 10, 10)
INK_SOFT = (22, 22, 22)
PAPER    = (250, 248, 244)
DIM      = (150, 146, 138)
GOLD     = (196, 154, 74)
GOLD_HI  = (226, 190, 120)
GOLD_DIM = (128, 100, 48)
LINE     = (52, 46, 38)
STAGE    = (20, 17, 14)

HERE  = os.path.dirname(os.path.abspath(__file__))
ROOT  = os.path.dirname(HERE)
MASK_PNG = os.path.join(ROOT, "04_原始素材", "藏戏面具_去背.png")
PART_DIR = os.path.join(ROOT, "02_AR网页包")
QR_REAL  = os.path.join(HERE, "assets", "qr-mask-ar.png")
QR_PLACE = os.path.join(HERE, "assets", "qr-mask-placeholder.png")

F_SERIF = "C:/Windows/Fonts/NotoSerifSC-VF.ttf"
F_SANS  = "C:/Windows/Fonts/NotoSansSC-VF.ttf"
F_KAI   = "C:/Windows/Fonts/STKAITI.TTF"
F_SONG  = "C:/Windows/Fonts/STSONG.TTF"

_fc = {}
def F(path, size, weight=None):
    key = (path, size, weight)
    if key not in _fc:
        f = ImageFont.truetype(path, size)
        if weight is not None:
            try:
                f.set_variation_by_axes([weight])
            except Exception:
                pass
        _fc[key] = f
    return _fc[key]

def serif(s, w=700): return F(F_SERIF, s, w)
def sans(s,  w=400): return F(F_SANS,  s, w)
def kai(s):          return F(F_KAI,   s)
def song(s):         return F(F_SONG,  s)

def tw(d, text, font, tracking=0):
    if not text: return 0
    if tracking == 0:
        return d.textlength(text, font=font)
    return sum(d.textlength(ch, font=font) for ch in text) + tracking * (len(text) - 1)

def draw_tr(d, xy, text, font, fill, tracking=0, anchor="la"):
    x, y = xy
    if tracking == 0:
        d.text((x, y), text, font=font, fill=fill, anchor=anchor); return
    total = tw(d, text, font, tracking)
    if anchor[0] == "m": x -= total / 2
    elif anchor[0] == "r": x -= total
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill, anchor="l" + anchor[1])
        x += d.textlength(ch, font=font) + tracking

def wrap(d, text, font, maxw, tracking=0):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        if tw(d, cur + ch, font, tracking) > maxw and cur:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur: lines.append(cur)
    return lines

def para(d, xy, text, font, fill, maxw, lh, tracking=0, align="l"):
    x, y = xy
    lines = wrap(d, text, font, maxw, tracking)
    last = len(lines) - 1
    for i, ln in enumerate(lines):
        if align == "l" or i == last:
            draw_tr(d, (x, y), ln, font, fill, tracking)
        elif align == "j":
            need = maxw - tw(d, ln, font, tracking)
            n = len(ln) - 1
            extra = need / n if n > 0 else 0
            cx = x
            for ch in ln:
                d.text((cx, y), ch, font=font, fill=fill)
                cx += d.textlength(ch, font=font) + tracking + extra
        y += lh
    return y

def rule(d, x1, y, x2, color=LINE, w=2):
    d.line([(x1, y), (x2, y)], fill=color, width=w)

# ---------------- 画布 ----------------
img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img)

rule(d, M, 74, W - M, GOLD_DIM, 3)
rule(d, M, H - 74, W - M, GOLD_DIM, 3)

# ================= 1. 页眉 =================
y = 132
draw_tr(d, (M, y), "藏戏温巴", song(44), GOLD, tracking=14)
draw_tr(d, (W - M, y), "WEB AR · 沉浸式体验", sans(36, 500), DIM, tracking=6, anchor="ra")
y += 78
rule(d, M, y, W - M, LINE, 2)

# ================= 2. 主标题 =================
y += 84
t_main = "温巴面具"
t_sub  = "可“活”起来的青蓝面具"
fs_main = serif(258, 800)
fs_sub = serif(88, 600)
draw_tr(d, (M, y), t_main, fs_main, INK, tracking=-4)
adv = tw(d, t_main, fs_main, -4)
sub_x = M + adv + 62
draw_tr(d, (sub_x, y + 118), t_sub, fs_sub, GOLD_DIM, tracking=8)
y += 353
draw_tr(d, (M, y), "藏 戏 蓝 面 具 派 · 山 野 湖 畔 的 渔 猎 之 魂", kai(50), DIM, tracking=6)
y += 88
rule(d, M, y, W - M, LINE, 2)

# ================= 3. 主视觉：左栏文字 + 金框面具 + 右侧解说 =================
y += 32
LEFT_W = 900
GAP = 60
lx, ly = M, y
s = para(d, (lx, ly), "温巴是藏戏的开场角色，面具呈青蓝之色，藏语称“温巴”，意为终年劳作于山野湖畔的猎人或渔夫。",
         serif(44, 400), INK_SOFT, LEFT_W, 72, align="j")
ly = s + 46
rule(d, lx, ly, lx + 150, GOLD, 4)
ly += 40
draw_tr(d, (lx, ly), "青 蓝 温 巴 面 具", kai(52), INK, tracking=4)
ly += 72
draw_tr(d, (lx, ly), "BLUE WENBA MASK · 蓝面具派 · 木胎敷彩", sans(32, 400), DIM, tracking=2)
ly += 58
ly = para(d, (lx, ly),
          "因常年日晒雨淋、湖水浸染，面孔愈显青蓝；面具以木胎纸面手工敷彩制成，色泽历久而沉。扫描此幅面具，即可进入三层沉浸式 AR 体验。",
          sans(36, 400), DIM, LEFT_W, 58, align="j")

# --- 金框面具 ---
hx = M + LEFT_W + GAP
UNIT, hero_h = 510, 680
hx2, hy2 = hx + UNIT, y + hero_h
mask = Image.open(MASK_PNG).convert("RGBA").resize((UNIT, hero_h), Image.LANCZOS)
glow = Image.new("RGB", (W, H), (0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.rectangle([hx - 16, y - 16, hx2 + 16, hy2 + 16], fill=(58, 44, 18))
glow = glow.filter(ImageFilter.GaussianBlur(26))
img.paste(Image.blend(img, glow, 0.55), (0, 0), glow.convert("L").point(lambda v: min(255, v * 2)))
d.rectangle([hx, y, hx2, hy2], fill=STAGE)
img.paste(mask, (hx, y), mask)
d.rectangle([hx - 8, y - 8, hx2 + 8, hy2 + 8], outline=GOLD, width=6)
d.rectangle([hx - 20, y - 20, hx2 + 20, hy2 + 20], outline=GOLD_DIM, width=2)

# --- 右侧「四处看点」解说栏 ---
RX0, RX1 = 1660, 2300
d.rectangle([RX0, 760, RX0 + 8, 804], fill=GOLD)
draw_tr(d, (RX0 + 28, 758), "四 处 看 点", serif(42, 700), INK, tracking=8)
rule(d, RX0, 830, RX1, LINE, 2)

# (编号, 中文名, 英文名, 解说词, 面具原图上的解剖坐标 x,y, 部位特写图)
HOTSPOTS = [
    ("01", "额心金月宝瓶", "FORHEAD MOTIF", "额心饰金月与宝瓶，是温巴身份与神性的首要标识，象征山野与湖水的庇护。", (322, 372), "part-mask-01.jpg"),
    ("02", "山野眉眼",     "WILD EYES",      "眉眼夸张勾勒，长年狩猎、久涉湖畔，目光如鹰，忠奸善恶一眼可辨。",     (241, 477), "part-mask-02.jpg"),
    ("03", "湖色鼻梁",     "AZURE BRIDGE",   "鼻梁浮雕凸出，日晒雨淋、湖水浸染令面色愈显青蓝，在鼓钹光影中更显威仪。",     (325, 507), "part-mask-03.jpg"),
    ("04", "渔猎口唇",     "HUNTER'S MOUTH", "口唇开合对应不同行当，面具之口即渔歌猎曲的声门，猎户呼唱皆由此出。", (326, 580), "part-mask-04.jpg"),
]
CARD_TOP = [845, 995, 1145, 1295]
CARD_H = 150
PH = 118                                    # 部位照片边长
dots = []
for i, (no, nm, en, ds, (sx, sy), pf) in enumerate(HOTSPOTS):
    top = CARD_TOP[i]
    # ---------- 部位特写照片（贴在解说卡左侧） ----------
    pimg = Image.open(os.path.join(PART_DIR, pf)).convert("RGB").resize((PH, PH), Image.LANCZOS)
    img.paste(pimg, (RX0, top + 10))
    d.rectangle([RX0, top + 10, RX0 + PH, top + 10 + PH], outline=GOLD, width=3)
    # 照片上的编号角标
    d.ellipse([RX0 - 12, top - 2, RX0 + 34, top + 44], fill=GOLD)
    draw_tr(d, (RX0 + 11, top + 21), no, serif(22, 700), INK, anchor="mm")
    # ---------- 文字 ----------
    tx = RX0 + PH + 22
    draw_tr(d, (tx, top + 16), nm, serif(35, 700), INK, tracking=2, anchor="lm")
    draw_tr(d, (tx, top + 56), en, sans(19, 500), GOLD_DIM, tracking=2, anchor="lm")
    para(d, (tx, top + 82), ds, sans(22, 400), DIM, RX1 - tx - 4, 27)
    rule(d, RX0, top + CARD_H - 6, RX1, (188, 180, 168), 1)

    # ---------- 金色光点：落在面具真实的解剖位置 ----------
    sx_p = hx + sx * (UNIT / 675.0)
    sy_p = y + sy * (hero_h / 900.0)
    dots.append((int(sx_p), int(sy_p), no))

# 光点：外发光 + 金环 + 序号 + 连接线
# ★ V11：金点整体收细（外圈 13→10、内白圈 8→6、发光 24→18、序号 16→12）
#   原尺寸的金点会盖住面具的纹样细节（额心金月宝瓶、眉眼轮廓等），
#   收细后既能看清纹样，AR 端的金点也同步收细（环 0.036→0.016），
#   两边视觉一致，扫描时不会错位。
ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
od = ImageDraw.Draw(ov)
for (dx, dy, no) in dots:
    od.ellipse([dx - 18, dy - 18, dx + 18, dy + 18], fill=(226, 190, 120, 95))
ov = ov.filter(ImageFilter.GaussianBlur(12))
img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
d = ImageDraw.Draw(img)
for i, (dx, dy, no) in enumerate(dots):
    ccy = CARD_TOP[i] + 62
    # 折线引导：金点 → 水平到面具右缘 → 竖向对齐解说卡 → 水平进入卡片
    edge_x = hx2 + 34
    mid_x = (edge_x + RX0) / 2
    d.line([(dx + 11, dy), (edge_x, dy)], fill=GOLD_DIM, width=2)
    d.line([(edge_x, dy), (edge_x, ccy)], fill=GOLD_DIM, width=2)
    d.line([(edge_x, ccy), (RX0 - 12, ccy)], fill=GOLD_DIM, width=2)
    d.ellipse([dx - 10, dy - 10, dx + 10, dy + 10], fill=GOLD)
    d.ellipse([dx - 6, dy - 6, dx + 6, dy + 6], outline=(255, 246, 224), width=2)
    d.text((dx, dy - 1), no, font=serif(12, 700), fill=INK, anchor="mm")
print("dots (poster px):", dots)

# 识别图裁切区（供 AR 端 MindAR 定位用）
CROP = (hx - 16, y - 16, hx2 + 16, hy2 + 16)
print("target crop:", CROP, "-> resized 1000x1314")

y = max(ly + 34, hy2 + 34) + 59   # 对齐唐卡 V4: 二维码条起点 1540

# ================= 4. AR 行动区（二维码） =================
AH = 322
d.rectangle([M, y, W - M, y + AH], fill=INK)
QR_S = 232
qx = M + 50
qy = y + (AH - QR_S) // 2
qr_src = QR_REAL if os.path.exists(QR_REAL) else QR_PLACE
qimg = Image.open(qr_src).convert("RGB")
if qimg.size != (QR_S, QR_S):
    qimg = qimg.resize((QR_S, QR_S), Image.NEAREST)   # 最近邻：保持模块边缘锐利，扫描更稳
img.paste(qimg, (qx, qy))
d.rectangle([qx - 10, qy - 10, qx + QR_S + 10, qy + QR_S + 10], outline=GOLD_HI, width=4)
tx = qx + QR_S + 58
ty = y + 44
draw_tr(d, (tx, ty), "扫一扫，温巴面具就“活”起来", kai(70), PAPER, tracking=4)
ty += 102
draw_tr(d, (tx, ty), "SCAN  TO  REVIVE  THE  WENBA  MASK", sans(30, 500), GOLD_HI, tracking=8)
ty += 66
ty = para(d, (tx, ty),
          "手机扫描左侧二维码：面具即刻浮现，可拖动 360° 旋转、双手捏合缩放，松手后视角就地保持；点四处金点即弹出该部位的实拍特写与解说；再将镜头对准海报，面具便锚定到实物之上。",
          sans(33, 400), (176, 170, 160), W - M - tx - 40, 52)
y += AH + 44

# ================= 5. 三层 AR 展示方案 =================
d.rectangle([M, y, M + 8, y + 44], fill=GOLD)
draw_tr(d, (M + 28, y), "AR 展 示 方 案", serif(52, 700), INK, tracking=6)
y += 74
rule(d, M, y, W - M, LINE, 2)
y += 36

LAYERS = [
    ("壹", "视觉动态化", "VISUAL DYNAMICS",
     "面具以真三维贴图浮现于海报之上，身后金色光晕随草原呼吸流转，曼陀罗金环缓缓旋转，描金轮廓在转动时被灯火点亮。横向拖动即可 360° 转动、双手捏合缩放，松手后视角就地保持，可从任意角度端详这张山野湖畔的老面孔。",
     ["面具以真三维立体形态浮现，不再是平面照片", "金色光晕随草原明暗流转，曼陀罗金环持续旋转", "拖动与缩放松手后视角保持，双击可一键复位"]),
    ("贰", "工艺拆解", "CRAFT BREAKDOWN",
     "以慢动画完整演示温巴面具的制作流程，从木胎打磨、铺纸起稿到矿物敷彩与描金，逐帧还原一道面具的十年之功。",
     ["木胎打磨 → 铺纸 → 起稿 → 敷彩 → 描金", "演示蓝面具派特有的青蓝矿物调色", "每一步骤配字幕讲解，节奏舒缓"]),
    ("叁", "知识拓展", "KNOWLEDGE EXPANSION",
     "轻点面具上的四处金点，弹出该部位的实拍特写与解说，并同步播放中文旁白，把“看”变成“读懂”。",
     ["轻触金点即弹出该部位实拍特写", "额心 / 眉眼 / 鼻梁 / 口唇 四部位条目", "点金点时总解说自动让位，两条语音不重叠"]),
]
for no, title, en, desc, bullets in LAYERS:
    d.rectangle([M, y + 6, M + 74, y + 6 + 62], fill=GOLD)
    draw_tr(d, (M + 37, y + 6 + 31), no, serif(40, 700), INK, anchor="mm")
    draw_tr(d, (M + 104, y), title, serif(58, 700), INK, tracking=4)
    adv = tw(d, title, serif(58, 700), 4)
    draw_tr(d, (M + 104 + adv + 30, y + 20), en, sans(28, 500), GOLD_DIM, tracking=5)
    y += 76
    y = para(d, (M + 104, y), desc, sans(40, 400), INK_SOFT, CW - 104, 66, align="j")
    y += 26
    for b in bullets:
        d.ellipse([M + 118, y + 22, M + 130, y + 34], fill=GOLD)
        d.text((M + 152, y + 2), b, font=sans(38, 400), fill=DIM)
        y += 54
    y += 30
    rule(d, M, y, W - M, (188, 180, 168), 2)
    y += 30

# ================= 6. 音乐条 =================
MH = 118
d.rectangle([M, y, W - M, y + MH], outline=GOLD_DIM, width=3)
d.rectangle([M, y, M + 8, y + MH], fill=GOLD)
draw_tr(d, (M + 40, y + 22), "音乐", serif(44, 700), INK, tracking=4)
draw_tr(d, (M + 40, y + 74), "MUSIC", sans(24, 500), DIM, tracking=6)
draw_tr(d, (M + 230, y + 16), "东边草原上", kai(54), INK, tracking=2)
draw_tr(d, (M + 230, y + 78), "《东边草原上》原声无缝循环 · 面具浮现即起唱，解说时自动轻音让位", sans(31, 400), DIM)
y += MH + 44

# ================= 7. 页脚 =================
rule(d, M, y, W - M, LINE, 2)
y += 32
draw_tr(d, (M, y), "沉浸式技术与文化旅游体验 · 藏戏面具 AR 实践", sans(34, 400), DIM, tracking=2)
draw_tr(d, (W - M, y), "WEB AR  ·  MINDAR  ·  A-FRAME", sans(32, 500), DIM, tracking=4, anchor="ra")
print("footer text bottom =", y + 40, " limit =", H - 90)

# OneDrive 目录偶发 Errno 22（同步进程锁文件）：先存本地临时目录，再复制回源目录
import tempfile, shutil
_tmp = os.path.join(tempfile.gettempdir(), "mask-poster-A4.png")
img.save(_tmp, "PNG", dpi=(300, 300))
_dst = os.path.join(os.path.dirname(HERE), "01_海报成品", "藏戏面具AR海报_300dpi_20261106.png")
for _i in range(4):
    try:
        shutil.copyfile(_tmp, _dst); break
    except Exception as e:
        print("copy retry", _i, e); import time; time.sleep(1.2)
print("saved mask-poster-A4.png", img.size)
