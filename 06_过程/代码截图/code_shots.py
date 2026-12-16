# -*- coding: utf-8 -*-
"""
生成代码截图：把关键脚本渲染成带行号、语法着色、姓名学号标识与斜纹水印的 PNG。
作者：马心雨  学号：202364101
说明：图片由源文件直接渲染而来，不是对编辑器的翻拍；渲染时保留原始缩进与行号。
输出：06_过程/代码截图/*.png
"""
import os
import re
import unicodedata
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUTDIR = os.path.join(BASE, '06_过程', '代码截图')
os.makedirs(OUTDIR, exist_ok=True)

TAG = '马心雨　202364101'
MONO = 'C:/Windows/Fonts/consola.ttf'
CJK = 'C:/Windows/Fonts/simsun.ttc'

SIZE = 15
LINE_H = 26
PAD_X, PAD_Y = 26, 18
BAR_H = 62
SHOW = 62          # 每张图显示行数

INK = (32, 38, 46)
KEY = (0, 92, 160)
STR = (14, 118, 72)
CMT = (120, 130, 140)
NUM = (168, 92, 12)
BG = (255, 255, 255)
BAR_BG = (232, 238, 245)
GRID = (226, 232, 238)
LN = (150, 160, 170)

F_MONO = ImageFont.truetype(MONO, SIZE)
F_CJK = ImageFont.truetype(CJK, SIZE, index=0)
F_TITLE = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 19)
F_SMALL = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 14)
F_WM = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 40)

KEYWORDS = set('''def class return if elif else for while in not and or import from as with try
except finally raise pass lambda None True False print is global nonlocal assert yield break
continue del'''.split())


def is_wide(ch):
    return unicodedata.east_asian_width(ch) in ('W', 'F', 'A')


def cell_advance():
    return F_MONO.getlength('M')


CW = cell_advance()


def tokenize(line):
    """极简着色：字符串 > 注释 > 数字 > 关键字 > 普通。返回 [(text, color)]。"""
    out = []
    i = 0
    n = len(line)
    while i < n:
        ch = line[i]
        if ch == '#':
            out.append((line[i:], CMT))
            break
        if ch in '"\'':
            j = i + 1
            while j < n and line[j] != ch:
                if line[j] == '\\':
                    j += 1
                j += 1
            j = min(j + 1, n)
            out.append((line[i:j], STR))
            i = j
            continue
        m = re.match(r'\d+(\.\d+)?', line[i:])
        if m:
            out.append((m.group(0), NUM))
            i += len(m.group(0))
            continue
        m = re.match(r'[A-Za-z_][A-Za-z_0-9]*', line[i:])
        if m:
            w = m.group(0)
            out.append((w, KEY if w in KEYWORDS else INK))
            i += len(w)
            continue
        out.append((ch, INK))
        i += 1
    return out


def draw_code_line(d, x, y, pieces):
    cx = x
    for text, color in pieces:
        for ch in text:
            f = F_CJK if is_wide(ch) else F_MONO
            d.text((cx, y), ch, font=f, fill=color)
            cx += CW * (2 if is_wide(ch) else 1)


def maxcells(lines):
    return max(sum(2 if is_wide(c) else 1 for c in ln) for ln in lines)


def shot(rel_path, out_name, start=1, count=SHOW):
    path = os.path.join(BASE, rel_path)
    with open(path, encoding='utf-8') as f:
        lines = f.read().split('\n')
    seg = lines[start - 1:start - 1 + count]
    width = int(PAD_X * 2 + 62 + maxcells(seg) * CW + 40)
    width = max(width, 1180)
    height = BAR_H + PAD_Y * 2 + len(seg) * LINE_H + 34

    img = Image.new('RGB', (width, height), BG)
    d = ImageDraw.Draw(img)

    # 标题栏
    d.rectangle([0, 0, width, BAR_H], fill=BAR_BG)
    d.line([0, BAR_H, width, BAR_H], fill=(201, 211, 221), width=1)
    d.text((PAD_X, 12), os.path.basename(rel_path), font=F_TITLE, fill=(20, 40, 66))
    d.text((PAD_X, 38), f'作者：{TAG}　｜　显示第 {start}–{start + len(seg) - 1} 行（共 {len(lines)} 行）',
           font=F_SMALL, fill=(70, 82, 96))

    # 行号区竖线
    gutter = PAD_X + 52
    d.line([gutter, BAR_H, gutter, height], fill=GRID, width=1)

    y = BAR_H + PAD_Y
    for k, ln in enumerate(seg):
        no = start + k
        d.text((PAD_X, y), f'{no:>4}', font=F_MONO, fill=LN)
        draw_code_line(d, gutter + 14, y, tokenize(ln))
        y += LINE_H

    # 斜纹水印
    wm = Image.new('RGBA', img.size, (0, 0, 0, 0))
    wd = ImageDraw.Draw(wm)
    text = f'{TAG}'
    tw = wd.textlength(text, font=F_WM)
    tmp = Image.new('RGBA', (int(tw) + 20, 70), (0, 0, 0, 0))
    ImageDraw.Draw(tmp).text((0, 0), text, font=F_WM, fill=(31, 78, 121, 26))
    tmp = tmp.rotate(28, expand=True, resample=Image.BICUBIC)
    step_x, step_y = tmp.width + 60, tmp.height + 90
    for yy in range(-tmp.height, height, step_y):
        for xx in range(-tmp.width, width, step_x):
            wm.alpha_composite(tmp, (xx, yy))
    img = Image.alpha_composite(img.convert('RGBA'), wm).convert('RGB')

    # 页脚
    d = ImageDraw.Draw(img)
    d.line([PAD_X, height - 26, width - PAD_X, height - 26], fill=GRID, width=1)
    d.text((PAD_X, height - 22), f'数据治理作业　题目 A　｜　{TAG}', font=F_SMALL, fill=(110, 120, 130))
    d.text((width - PAD_X - 170, height - 22), '代码截图（源文件渲染）', font=F_SMALL, fill=(110, 120, 130))

    p = os.path.join(OUTDIR, out_name)
    img.save(p, dpi=(200, 200))
    print('saved', out_name, img.size)


JOBS = [
    ('02_分析/计算脚本/qa_engine.py', '截图1_巡检引擎_规则定义.png', 1, 62),
    ('02_分析/计算脚本/qa_engine.py', '截图2_巡检引擎_评分与对账.png', 300, 58),
    ('01_数据/清洗脚本/step2_数据清洗.py', '截图3_清洗脚本_去重与空值.png', 1, 56),
    ('02_分析/计算脚本/build_s1_docs.py', '截图4_人工台账_判定字典.png', 60, 56),
    ('02_分析/计算脚本/scenario_impact.py', '截图5_整改情景测算.png', 1, 58),
    ('03_应用/build_app.py', '截图6_离线应用构建.png', 1, 48),
]

for rel, name, s, c in JOBS:
    shot(rel, name, s, c)
print('all done')
