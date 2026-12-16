# -*- coding: utf-8 -*-
"""
把 40 行人工台账导出为带格式的 xlsx，并渲染成一张表格图（含列标 A/B/C 与行号，便于现场对照）。
作者：马心雨  学号：202364101
输出：06_过程/手算稿/人工问题台账_40行.xlsx
      06_过程/代码截图/截图7_人工台账_40行.png
"""
import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = os.path.join(BASE, '06_过程', '手算稿', '人工问题台账_40行.csv')
XL = os.path.join(BASE, '06_过程', '手算稿', '人工问题台账_40行.xlsx')
IMG = os.path.join(BASE, '06_过程', '代码截图', '截图7_人工台账_40行.png')

led = pd.read_csv(SRC)
COLS = ['源表行号', 'order_id', 'line_no', 'order_date', 'customer_id', 'product_id',
        'quantity', 'unit_price', 'discount_rate', 'pay_amount', 'channel', 'order_status',
        '空值', '重复', '孤儿外键', '格式不一致', '金额异常', '时间倒挂', '判定结果', '判定依据']
led = led[[c for c in COLS if c in led.columns]]

# ---------------- xlsx ----------------
wb = Workbook()
ws = wb.active
ws.title = '人工问题台账'
thin = Side(style='thin', color='C9D3DD')
bd = Border(left=thin, right=thin, top=thin, bottom=thin)

ws.append(list(led.columns))
for r in led.itertuples(index=False):
    ws.append([('' if pd.isna(v) else v) for v in r])

for c in range(1, len(led.columns) + 1):
    cell = ws.cell(row=1, column=c)
    cell.font = Font(name='微软雅黑', size=9, bold=True, color='1F4E79')
    cell.fill = PatternFill('solid', fgColor='E8EEF5')
    cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    cell.border = bd

bad_fill = PatternFill('solid', fgColor='FDECEA')
for row in range(2, ws.max_row + 1):
    is_bad = str(ws.cell(row=row, column=list(led.columns).index('判定结果') + 1).value).startswith('有问题')
    for col in range(1, len(led.columns) + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = Font(name='微软雅黑', size=9)
        cell.alignment = Alignment(vertical='center', wrap_text=False)
        cell.border = bd
        if is_bad:
            cell.fill = bad_fill
    ws.row_dimensions[row].height = 15

widths = {'源表行号': 9, 'order_id': 13, 'line_no': 6, 'order_date': 11, 'customer_id': 11,
          'product_id': 10, 'quantity': 7, 'unit_price': 9, 'discount_rate': 9,
          'pay_amount': 10, 'channel': 8, 'order_status': 8,
          '空值': 7, '重复': 7, '孤儿外键': 18, '格式不一致': 16, '金额异常': 8, '时间倒挂': 16,
          '判定结果': 9, '判定依据': 60}
for i, name in enumerate(led.columns, 1):
    ws.column_dimensions[get_column_letter(i)].width = widths.get(name, 10)
ws.freeze_panes = 'A2'
wb.save(XL)
print('xlsx saved', XL, ws.max_row - 1, 'rows')

# ---------------- 渲染表格图 ----------------
MONO = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 12)
CJK = ImageFont.truetype('C:/Windows/Fonts/simsun.ttc', 12, index=0)
BOLD = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 12)
TITLE = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 18)
SMALL = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 13)

SHOW_ROWS = 18
show_cols = ['源表行号', 'order_id', 'line_no', 'order_date', 'customer_id', 'product_id',
             'quantity', 'unit_price', 'discount_rate', 'pay_amount', 'channel',
             '孤儿外键', '格式不一致', '金额异常', '时间倒挂', '判定结果']
# 只保留有内容的问题列，避免整列为空
sub = led[show_cols].head(SHOW_ROWS).copy()

CELL_W = {'源表行号': 74, 'order_id': 104, 'line_no': 68, 'order_date': 96, 'customer_id': 100,
          'product_id': 98, 'quantity': 74, 'unit_price': 86, 'discount_rate': 100,
          'pay_amount': 84, 'channel': 76, '孤儿外键': 156, '格式不一致': 158,
          '金额异常': 126, '时间倒挂': 176, '判定结果': 84}
ROW_H, HEAD_H = 26, 40
ROWNO_W = 46


def clip(txt, w, font):
    s = str(txt)
    if font.getlength(s) <= w - 10:
        return s
    while s and font.getlength(s + '…') > w - 10:
        s = s[:-1]
    return s + '…'


total_w = ROWNO_W + sum(CELL_W[c] for c in sub.columns) + 2
head_h = 84
total_h = head_h + HEAD_H + ROW_H * len(sub) + 34
img = Image.new('RGB', (total_w, total_h), (255, 255, 255))
d = ImageDraw.Draw(img)

d.rectangle([0, 0, total_w, 56], fill=(232, 238, 245))
d.text((14, 10), '人工问题台账（40 行抽样 · 6 类问题逐行标注）', font=TITLE, fill=(20, 40, 66))
d.text((14, 34), '马心雨　202364101　｜　抽样 random_state=20261015　｜　红色底色 = 判定为「有问题」', font=SMALL, fill=(70, 82, 96))

y0 = head_h
# 列标 A/B/C...
x = ROWNO_W
d.rectangle([0, y0 - 22, ROWNO_W, y0], fill=(214, 222, 231))
for c in sub.columns:
    w = CELL_W[c]
    d.rectangle([x, y0 - 22, x + w, y0], fill=(214, 222, 231), outline=(201, 211, 221))
    d.text((x + 4, y0 - 19), get_column_letter(list(sub.columns).index(c) + 1), font=SMALL, fill=(60, 70, 80))
    x += w

# 表头
x = ROWNO_W
d.rectangle([0, y0, ROWNO_W, y0 + HEAD_H], fill=(232, 238, 245))
for c in sub.columns:
    w = CELL_W[c]
    d.rectangle([x, y0, x + w, y0 + HEAD_H], fill=(232, 238, 245), outline=(201, 211, 221))
    d.text((x + 5, y0 + 6), clip(c, w - 6, BOLD), font=BOLD, fill=(31, 78, 121))
    x += w

# 数据行
y = y0 + HEAD_H
for i, r in sub.iterrows():
    bad = str(r['判定结果']).startswith('有问题')
    d.rectangle([0, y, ROWNO_W, y + ROW_H], fill=(232, 238, 245))
    d.text((8, y + 6), str(i + 2), font=MONO, fill=(110, 120, 130))
    x = ROWNO_W
    for c in sub.columns:
        w = CELL_W[c]
        d.rectangle([x, y, x + w, y + ROW_H], fill=(253, 236, 234) if bad else (255, 255, 255),
                    outline=(216, 223, 230))
        v = '' if pd.isna(r[c]) else str(r[c])
        f = MONO if all(ord(ch) < 128 for ch in v) else CJK
        d.text((x + 5, y + 6), clip(v, w, f), font=f, fill=(150, 40, 40) if bad else (32, 38, 46))
        x += w
    y += ROW_H

d.line([14, total_h - 30, total_w - 14, total_h - 30], fill=(216, 223, 230))
d.text((14, total_h - 24), '说明：本图为台账前 18 行；完整 40 行见同目录下 人工问题台账_40行.xlsx 与 .csv。',
       font=SMALL, fill=(110, 120, 130))
img.save(IMG, dpi=(200, 200))
print('image saved', IMG, img.size)
