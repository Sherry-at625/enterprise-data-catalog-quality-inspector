# -*- coding: utf-8 -*-
"""
生成《人工智能工具应用实践》期末大作业报告（题目A）
作者：马心雨  学号：202364101

做法：以课程发放的《人工智能工具应用实践》期末大作业 Word 模板为底座，
保留封面、评分表与题目行，按模板原有章节顺序（一、总体介绍 → 五、感想及体会）
逐节填入本项目的真实结果；所有数字均从 02_分析/中间结果 的 CSV 读取。
输出（04_报告/）：
  202364101-马心雨-企业数据资产目录与质量巡检助手.docx
  202364101-马心雨-企业数据资产目录与质量巡检助手.pdf
"""
import os
import shutil
import pandas as pd
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn, nsdecls
from docx.oxml import OxmlElement, parse_xml
from PIL import Image as PILImage

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ANA = os.path.join(BASE, '02_分析')
OUT = os.path.join(ANA, '中间结果')
FIG = os.path.join(ANA, '图表')
REP = os.path.join(BASE, '04_报告')
SHOT = os.path.join(BASE, '06_过程', '代码截图')
TPL = os.path.join(REP, '模板', '期末大作业报告模板.docx')
os.makedirs(REP, exist_ok=True)

DOCX_NAME = '202364101-马心雨-企业数据资产目录与质量巡检助手.docx'
PDF_NAME = '202364101-马心雨-企业数据资产目录与质量巡检助手.pdf'

# ---------------- 读取中间结果 ----------------
v1t = pd.read_csv(os.path.join(OUT, 'v1_24_质量分_表.csv'))
v2t = pd.read_csv(os.path.join(OUT, 'v2_24_质量分_表.csv'))
v1d = pd.read_csv(os.path.join(OUT, 'v1_23_质量分_维度.csv'))
v2d = pd.read_csv(os.path.join(OUT, 'v2_23_质量分_维度.csv'))
recs = pd.read_csv(os.path.join(OUT, '27_对账汇总.csv'))
prob = pd.read_csv(os.path.join(OUT, '31_主要问题清单.csv'))
scen = pd.read_csv(os.path.join(OUT, '33_整改情景测算.csv'))
sens = pd.read_csv(os.path.join(OUT, 'v1_25_权重敏感性.csv'))
diff = pd.read_csv(os.path.join(OUT, '29_v1_v2_质量分差异.csv'))
rules = pd.read_csv(os.path.join(ANA, '质量规则清单.csv'))
dic = pd.read_csv(os.path.join(ANA, '数据字典.csv'))
dic2 = pd.read_csv(os.path.join(ANA, '数据字典_v2新增字段.csv'))
cmp_df = pd.read_csv(os.path.join(OUT, '14_清洗前后对比.csv'))
chmap = pd.read_csv(os.path.join(OUT, '15_渠道映射对照.csv'))
datefmt = pd.read_csv(os.path.join(OUT, '06_日期写法.csv'))
miss = pd.read_csv(os.path.join(OUT, '01_缺失率.csv'))
diff_rules = pd.read_csv(os.path.join(OUT, '28_v1_v2_规则命中差异.csv'))
over = pd.read_csv(os.path.join(OUT, '30_被推翻的历史结论.csv'))


def g(df, col, key):
    return df[df[col] == key].iloc[0]


o1, c1, p1 = g(v1t, '表', 'orders'), g(v1t, '表', 'customers'), g(v1t, '表', 'products')
t1 = v1t[v1t['表'].str.contains('合计')].iloc[0]
o2, c2, p2, r2 = g(v2t, '表', 'orders'), g(v2t, '表', 'customers'), g(v2t, '表', 'products'), g(v2t, '表', 'refunds')
t2 = v2t[v2t['表'].str.contains('合计')].iloc[0]


def n(x, d=0):
    return f'{x:,.{d}f}'


# ---------------- 文档样式工具 ----------------
STAT = {'body': 0}


def set_run_font(run, font='宋体', size=12, bold=False, color=None, italic=False):
    run.font.name = 'Times New Roman' if font in ('宋体', '仿宋') else font
    run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'), font)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_rich(p, text, font='宋体', size=12, color=None):
    """支持 **加粗** 的段落写入。"""
    for i, seg in enumerate(str(text).split('**')):
        if seg == '':
            continue
        r = p.add_run(seg)
        set_run_font(r, font=font, size=size, bold=(i % 2 == 1), color=color)


def body(text, indent=True, space_after=2, align=WD_ALIGN_PARAGRAPH.JUSTIFY):
    p = STAT['doc'].add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.first_line_indent = Pt(24) if indent else Pt(0)
    pf.line_spacing = 1.28
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    add_rich(p, text, '宋体', 12)
    return p


def h1(text):
    p = STAT['doc'].add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.line_spacing = 1.25
    pf.space_before = Pt(10)
    pf.space_after = Pt(4)
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, '黑体', 14, bold=True)
    # 加下划线式分隔细线，便于阅读
    pPr = p._p.get_or_add_pPr()
    pbdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single'); bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '2'); bottom.set(qn('w:color'), '1F4E79')
    pbdr.append(bottom); pPr.append(pbdr)
    return p


def h2(text):
    p = STAT['doc'].add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.line_spacing = 1.25
    pf.space_before = Pt(6); pf.space_after = Pt(2); pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, '宋体', 12, bold=True)
    return p


def h3(text):
    p = STAT['doc'].add_paragraph()
    pf = p.paragraph_format
    pf.first_line_indent = Pt(24); pf.line_spacing = 1.25
    pf.space_before = Pt(4); pf.space_after = Pt(1); pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, '宋体', 12, bold=True)
    return p


def caption(text, before=5, after=2):
    p = STAT['doc'].add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.line_spacing = 1.0
    pf.space_before = Pt(before); pf.space_after = Pt(after); pf.keep_with_next = True
    add_rich(p, text, '宋体', 10)
    return p


def note(text, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=5):
    p = STAT['doc'].add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.line_spacing = 1.0
    pf.space_before = Pt(1); pf.space_after = Pt(space_after)
    add_rich(p, text, '宋体', 9, color=(90, 90, 90))
    return p


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(r'<w:shd {} w:val="clear" w:color="auto" w:fill="{}"/>'.format(nsdecls('w'), fill)))


def set_cell_margins(table, top=30, bottom=30, left=70, right=70):
    tblPr = table._tbl.tblPr
    mar = OxmlElement('w:tblCellMar')
    for k, v in [('top', top), ('left', left), ('bottom', bottom), ('right', right)]:
        e = OxmlElement('w:' + k)
        e.set(qn('w:w'), str(v)); e.set(qn('w:type'), 'dxa')
        mar.append(e)
    tblPr.append(mar)


def set_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for tag, sz, color in [('top', 8, '1F4E79'), ('left', 4, 'A6A6A6'), ('bottom', 8, '1F4E79'),
                           ('right', 4, 'A6A6A6'), ('insideH', 4, 'BFBFBF'), ('insideV', 4, 'BFBFBF')]:
        e = OxmlElement('w:' + tag)
        e.set(qn('w:val'), 'single'); e.set(qn('w:sz'), str(sz))
        e.set(qn('w:space'), '0'); e.set(qn('w:color'), color)
        borders.append(e)
    tblPr.append(borders)


def table(data, widths, font=8.6, align_right=None, header=True, total_row=False, cap=None, src=None):
    """data: list[list[str]]，首行为表头。widths: cm 列表。"""
    align_right = align_right or []
    if cap:
        caption(cap)
    t = STAT['doc'].add_table(rows=len(data), cols=len(data[0]))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    t.allow_autofit = False
    tblPr = t._tbl.tblPr
    layout = OxmlElement('w:tblLayout'); layout.set(qn('w:type'), 'fixed'); tblPr.append(layout)
    set_table_borders(t)
    set_cell_margins(t)
    for ri, row in enumerate(data):
        tr = t.rows[ri]
        trPr = tr._tr.get_or_add_trPr()
        cant = OxmlElement('w:cantSplit'); trPr.append(cant)
        if ri == 0 and header:
            th = OxmlElement('w:tblHeader'); trPr.append(th)
        for ci, val in enumerate(row):
            cell = tr.cells[ci]
            cell.width = Cm(widths[ci])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if ri == 0 and header:
                shade(cell, 'DCE6F1')
            elif total_row and ri == len(data) - 1:
                shade(cell, 'F2F2F2')
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.first_line_indent = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (ri == 0 or ci not in align_right) else WD_ALIGN_PARAGRAPH.RIGHT
            if ci in align_right and ri > 0:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            add_rich(p, str(val), '宋体', font)
            if ri == 0 and header:
                for r in p.runs:
                    r.bold = True
    if src:
        note(src)
    else:
        # 表后留一点空白
        sp = STAT['doc'].add_paragraph()
        sp.paragraph_format.space_before = Pt(0); sp.paragraph_format.space_after = Pt(0)
        sp.paragraph_format.line_spacing = 1.0
        for r in sp.runs:
            r.font.size = Pt(4)
    return t


def figure(fname, width_cm, cap='', src=''):
    path = os.path.join(FIG, fname) if not os.path.isabs(fname) else fname
    p = STAT['doc'].add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.line_spacing = 1.0
    pf.space_before = Pt(4); pf.space_after = Pt(1); pf.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    if cap:
        cp = STAT['doc'].add_paragraph()
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cpf = cp.paragraph_format
        cpf.first_line_indent = Pt(0); cpf.line_spacing = 1.05
        cpf.space_before = Pt(0); cpf.space_after = Pt(1)
        add_rich(cp, cap, '宋体', 9.5)
    if src:
        note(src, align=WD_ALIGN_PARAGRAPH.LEFT, space_after=6)
    else:
        sp = STAT['doc'].add_paragraph()
        sp.paragraph_format.space_before = Pt(0); sp.paragraph_format.space_after = Pt(0)
        sp.paragraph_format.line_spacing = 0.6


def code_shot(fname, width_cm, cap):
    path = os.path.join(SHOT, fname)
    p = STAT['doc'].add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.first_line_indent = Pt(0); pf.line_spacing = 1.0
    pf.space_before = Pt(3); pf.space_after = Pt(1); pf.keep_with_next = True
    p.add_run().add_picture(path, width=Cm(width_cm))
    cp = STAT['doc'].add_paragraph()
    cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cpf = cp.paragraph_format
    cpf.first_line_indent = Pt(0); cpf.line_spacing = 1.0
    cpf.space_before = Pt(0); cpf.space_after = Pt(5)
    add_rich(cp, cap, '宋体', 9, color=(90, 90, 90))


# ---------------- 打开模板 ----------------
doc = Document(TPL)
STAT['doc'] = doc
# 1) 填写封面
cover_map = {
    4: '大作业名称：题目A 企业数据资产目录与质量巡检助手',
    7: '姓    名：马心雨',
    10: '学    号：202364101',
    11: '指导教师：孙智广',
}
for idx, txt in cover_map.items():
    p = doc.paragraphs[idx]
    if p.runs:
        p.runs[0].text = txt
        for r in p.runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        p.add_run(txt)
# 大作业名称一行稍微缩一点字号以适配版心
for r in doc.paragraphs[4].runs:
    r.font.size = Pt(14)

# 2) 保留封面与题目行（index 29），删除其后全部内容
title_el = doc.paragraphs[29]._p
body_el = doc.element.body
removed = False
for child in list(body_el):
    if child is title_el:
        removed = True
        continue
    if removed and child.tag != qn('w:sectPr'):
        body_el.remove(child)

# 2.1) 移除模板自带的失效目录域（TOC 字段引用旧书签，会显示“错误！未定义书签”）
for child in list(body_el):
    if child.tag == qn('w:sdt'):
        body_el.remove(child)
# 2.2) 删除封面注释与正文分页符之间的空白占位段落（保留分页符段落）
cover_note = None
for child in body_el:
    if child.tag == qn('w:p') and '本表与《评分标准》' in ''.join(child.itertext()):
        cover_note = child
        break
break_el = title_el.getprevious()
if break_el is not None and cover_note is not None:
    ch = cover_note.getnext()
    while ch is not None and ch is not break_el:
        nxt = ch.getnext()
        if ch.tag == qn('w:p') and not ''.join(ch.itertext()).strip():
            body_el.remove(ch)
        ch = nxt

# 页眉：正文页眉；封面（首页）不显示
sec = doc.sections[0]
sec.different_first_page_header_footer = True
hp = sec.header.paragraphs[0]
hp.text = ''
hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
hr = hp.add_run('《人工智能工具应用实践》期末大作业　｜　202364101　马心雨')
set_run_font(hr, '宋体', 9, color=(110, 110, 110))
pPr = hp._p.get_or_add_pPr()
pbdr = OxmlElement('w:pBdr')
bottom = OxmlElement('w:bottom')
bottom.set(qn('w:val'), 'single'); bottom.set(qn('w:sz'), '4')
bottom.set(qn('w:space'), '2'); bottom.set(qn('w:color'), 'BFBFBF')
pbdr.append(bottom); pPr.append(pbdr)


def clear_part(part):
    el = part._element
    for child in list(el):
        el.remove(child)


# 首页页眉、页脚清空（封面不显示）
clear_part(sec.first_page_header)
sec.first_page_header.add_paragraph()
clear_part(sec.first_page_footer)
sec.first_page_footer.add_paragraph()

# 清理模板自带页脚（含固定 PAGE 域），重建为单一“第 X 页”
clear_part(sec.footer)
fp = sec.footer.add_paragraph()
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
fp.paragraph_format.space_before = Pt(0)
fp.paragraph_format.space_after = Pt(0)
r1 = fp.add_run('第 '); set_run_font(r1, '宋体', 9, color=(110, 110, 110))
rb = fp.add_run()
fc1 = OxmlElement('w:fldChar'); fc1.set(qn('w:fldCharType'), 'begin'); rb._r.append(fc1)
ri = fp.add_run()
it = OxmlElement('w:instrText'); it.set(qn('xml:space'), 'preserve'); it.text = ' PAGE '
ri._r.append(it)
rs = fp.add_run()
fc2 = OxmlElement('w:fldChar'); fc2.set(qn('w:fldCharType'), 'separate'); rs._r.append(fc2)
rt = fp.add_run('1')
re_ = fp.add_run()
fc3 = OxmlElement('w:fldChar'); fc3.set(qn('w:fldCharType'), 'end'); re_._r.append(fc3)
for rr in (rb, ri, rs, rt, re_):
    set_run_font(rr, '宋体', 9, color=(110, 110, 110))
r3 = fp.add_run(' 页'); set_run_font(r3, '宋体', 9, color=(110, 110, 110))

# 4) 正文开始 ----------------------------------------------------------
h1('一、总体介绍')
h2('（一）本次项目背景及目的')
body('本次项目以一家中型零售企业——云栖生活用品有限公司为对象。公司客户资料由 CRM 系统维护，商品资料由商品中心维护，成交明细由交易系统产生；三个系统由不同团队在不同年份建设，字段命名、日期格式、渠道取值与必填约束都不统一。业务部门每月出报表前要手工“对数”，一次对不上就要来回确认两天；企业既没有现成的数据字典，也没有人说得清每个字段的准确定义。企业决定先不采购 MDM 或商业数据质量平台，而是做一次轻量级的数据资产盘点与质量评估，为后续 BI 建设打底。')
body('本人以数据治理专员角色独立完成本题。目标包括四项：一是把“有哪些表、每张表什么粒度、每个字段什么意思”写成可检索的数据资产目录与数据字典；二是把人工判断规则化，设计不少于 8 条可重复执行的质量规则并完成全量巡检；三是建立 0—100 的质量分模型并做权重敏感性分析，使整改有量化依据；四是响应第三步变更单 CR-A-01（新增退款表、客户表新增两个字段、渠道枚举改名），扩展血缘与规则并输出 v1 与 v2 差异。最终交付单文件离线应用、30 条规则、31+2 字段数据字典、4 张图与治理报告。')
h2('（二）数据介绍')
body('数据来自课程素材包“题目A_企业数据资产目录与质量巡检助手”。初始数据为三张业务表：products.csv（400 行 × 8 字段，一行一个 SKU，商品中心导出）、customers.csv（2,500 行 × 9 字段，一行一个客户，CRM 导出）、orders.csv（25,997 行 × 14 字段，一行一个订单行，交易系统导出；含 18,000 个订单号、6,435 个多行订单）。第三步增量数据为：refunds.csv（200 行 × 6 字段，一行一笔退款）、customers_v2.csv（2,500 行 × 11 字段，新增 is_blacklist 与 prefer_channel）、channel_map.csv（7 行 × 2 字段，渠道旧值到标准值映射）。')
body('orders 主要字段为 order_id（订单号）、line_no（订单行号）、order_date（下单日期）、customer_id（客户编号）、product_id（商品编号）、quantity（数量）、unit_price（成交单价，元）、discount_rate（折扣率，小数）、pay_amount（实付金额，元）、cost_amount（成本金额，元）、channel（销售渠道）、store_id（门店编号）、order_status（订单状态）、created_at（记录创建时间）。products 含 product_id、product_name、category、unit_price、cost_price、status、created_at、updated_at；customers 含 customer_id、customer_name、gender、phone、email、city、register_date、member_level、birthday；refunds 含 refund_id、order_id、line_no、refund_date、refund_amount、refund_reason。数据为模拟脱敏数据，不含真实个人信息；原始文件只读，清洗结果另存于 01_数据/清洗后数据/。巡检基准日统一为 2026-12-01，金额单位为人民币元。')
table([
    ['文件', '行数', '字段数', '粒度', '来源／版本'],
    ['products.csv', '400', '8', '一行一个 SKU', '商品中心，初始'],
    ['customers.csv', '2,500', '9', '一行一个客户', 'CRM，初始'],
    ['orders.csv', '25,997', '14', '一行一个订单行', '交易系统，初始'],
    ['refunds.csv', '200', '6', '一行一笔退款', '交易系统，第三步新增'],
    ['customers_v2.csv', '2,500', '11', '一行一个客户', 'CRM，新增 2 字段'],
    ['channel_map.csv', '7', '2', '一条映射', '交易系统，第三步新增'],
], [3.6, 2.0, 1.6, 3.4, 4.0], font=8.8, align_right=[1, 2],
    cap='表 1　数据文件与规模', src='注：行数为不含表头的数据行；来源为素材包 90_原始数据与第三步增量数据。')
h2('（三）技术说明')
body('核心平台为 WorkBuddy（代码生成、批量文件处理、文档生成），配合 Python 3.13.12 与 pandas 3.0.6、numpy、matplotlib 3.11.2、python-docx、reportlab、Pillow、openpyxl。全部计算由 9 个 Python 脚本顺序执行，脚本之间以 CSV 交接：step1_数据观察.py 读取三张原始表并输出缺失率、枚举取值、孤儿行、日期写法、金额勾稽、时间异常与 40 行抽样；step2_数据清洗.py 去重并标准化日期、渠道、品类，派生成本补算与异常标记；build_s1_docs.py 生成 40 行人工问题台账与 12 字段含义假设；qa_engine.py 支持 --version v1/v2 两轮巡检、对账、质量分与敏感性；build_s2_docs.py 生成数据字典、规则清单与 v1→v2 差异；scenario_impact.py 做整改情景测算；make_charts.py 生成 4 张图；build_app.py 把全部结果内嵌为单文件 HTML；build_report.py 生成报告与一页纸摘要。所有脚本以 __file__ 推导项目根目录，不含硬编码绝对路径，可整体拷贝运行。')
body('离线应用为单文件 HTML/CSS/JS（03_应用/数据资产目录与质量巡检助手.html），数据已内嵌，不加载 CDN、不发网络请求，断网双击即可打开；页面分资产总览、资产目录、质量规则、对账、质量分、血缘、v1→v2 变更七个章节，支持按主题域、表名、字段名与业务含义模糊检索并展示血缘关系。关键口径：巡检基准日 2026-12-01；金额勾稽容差 0.05 元；空值不置 0，按字段语义保留、标记或补算，无法确认的标“待确认”；重复只在 (order_id, line_no) 相同且 14 个字段完全一致时判为真实重复；原始数据不修改、异常值不删除不截断。边界：本工具为单机离线工具与静态报告，不接入真实企业系统，不做权限管理与实时调度；数据仅用于课程分析，不构成投资建议；关键代码均截图并附姓名、学号水印（06_过程/代码截图/）。')

h1('二、数据分析')
h2('（一）数据观察')
h3('1.准备数据分析环境（工具不限）')
body('分析环境为 Windows 11 + Python 3.13.12 + pandas 3.0.6。读入全部 CSV 时采用 dtype=str 与 keep_default_na=False，避免 pandas 自动把日期、编号转成日期时间或数值而丢失文本写法与前导零；编码统一使用 utf-8-sig。三表读入后行数分别为 orders 25,997、customers 2,500、products 400，与《数据说明》完全一致，列名无乱码；同一环境连续运行两次，行数、缺失数、枚举取值数逐项相同。日期列按 5 种写法（YYYY-MM-DD、YYYY/M/D、YYYY.M.D、YYYY年M月D日、DD/MM/YYYY）逐个格式尝试解析，统一转为 ISO 后再比较；关键代码截图见下方代码截图 1。')
code_shot('代码截图1_节选.png', 11.2, '代码截图 1　巡检引擎规则定义与参数（节选，含作者姓名、学号水印；完整 7 张代码截图见 06_过程/代码截图/）')
h3('2.读入三张业务表，盘点每张表的粒度与候选主键')
body('盘点首先回答“一行代表什么”。orders 的 25,997 行只含 18,000 个 order_id，6,435 个订单含 2 行以上明细（2 行 4,916 个、3 行 1,476 个、4 行 43 个），最多 4 行；同一订单的 line_no 实测取值为 1—3。因此订单表的粒度是“订单行”而不是“订单”，候选主键为 (order_id, line_no) 二元组：全表 25,997 行中该二元组有 25,747 个不同值，其余为 250 组重复。若误把 order_id 当主键，会把 7,997 行合法明细判为重复；若直接按 order_id 去重，会删掉 7,997 行合法明细。customers 的 2,500 行对应 2,500 个唯一 customer_id，products 的 400 行对应 400 个唯一 product_id，均无重复；refunds 的 200 行对应 200 个唯一 refund_id。')
table([
    ['表名', '粒度', '候选主键', '关联字段与基数', '判断依据'],
    ['products', '一行一个 SKU', 'product_id', 'orders.product_id → products.product_id（n:1）', '400 行 400 个唯一 product_id，无空值'],
    ['customers', '一行一个客户', 'customer_id', 'orders.customer_id → customers.customer_id（n:1）', '2,500 行 2,500 个唯一 customer_id，无空值'],
    ['orders', '一行一个订单行', '(order_id, line_no)', '通过 customer_id、product_id 挂主表；refunds.(order_id,line_no) → orders（1:n）', '25,997 行仅 18,000 个 order_id，6,435 个多行订单；二元组去重后 25,747 行，250 组重复'],
    ['refunds（v2）', '一行一笔退款', 'refund_id', '(order_id, line_no) → orders（n:1）', '200 行 200 个唯一 refund_id；15 行在 orders 中找不到对应订单行'],
], [1.7, 1.9, 2.1, 4.4, 4.5], font=8.2,
    cap='表 2　三张主表与退款表的粒度、候选主键与关联关系')
body('表间关系理论上是 orders 通过两条外键分别指向 customers 与 products，refunds 通过 (order_id, line_no) 指向 orders 的订单行；但数据验证发现 515 行 P9999 商品、277 行 C99999 客户在维表不存在，15 行退款无法落到订单行，说明上述关系目前只是逻辑假设，尚未被数据库外键强制。第三步变更单因此明确要求退款表按 (order_id, line_no) 而非 order_id 关联——一个订单有多行明细，只按订单号关联会把一笔退款摊到所有明细行上。')
h3('3.检查数据（按随机种子 20261015 抽取 40 行，逐行判断六类问题，形成人工问题台账）')
body('按题目指定命令 orders.sample(n=40, random_state=20261015) 抽取 40 行，并用 numpy.random.RandomState(20261015).choice 交叉验证，两种方式得到的前 10 个索引与完整索引集合完全一致（40/40），保证教师按同一命令生成的 10 行复核清单可复现。行号为源 CSV 数据行号（表头为第 1 行）。40 行中 29 行无问题、11 行有问题，合计 12 个问题条数：孤儿外键 4 条（行 3718、4322、5668、6611），格式不一致 5 条（行 5668、8058、15265、17961、19357），时间倒挂 1 条（行 5200），空值 1 条（行 16453），金额异常 1 条（行 8248）；样本未命中重复（重复密度约 0.96%），按任务要求在全表另定位 3 个重复实例（如行 24373 与行 12054 的 O202500034 第 1 行，14 个字段完全一致）并计入补录台账。行 5668 同时命中孤儿外键与格式不一致两类，故“有问题行数 11”而“问题条数 12”。人工台账 40 行 × 6 类问题全部逐行标注，见 06_过程/手算稿/人工问题台账_40行.csv 与 .xlsx。')
code_shot('截图7_人工台账_40行.png', 14.0, '台账截图　40 行人工问题台账（节选，完整 40 行见 06_过程/手算稿/；含作者姓名、学号标识）')
h3('3.1 统计重复数据与主键唯一性')
body('主键与候选键唯一性统计：orders 的 order_id 有 18,000 个唯一值、非首次出现的多行明细 7,997 行，但这些是多行订单的合法明细，不能判为重复；真正的重复必须同时检查 (order_id, line_no) 与整行 14 个字段。全表 250 组二元组重复，每组恰好 2 行且 14 个字段逐一相同，共 500 行命中重复；按“保留首行、删除其余行”处理后，行数由 25,997 降为 25,747，订单数仍为 18,000。customers.customer_id、products.product_id、refunds.refund_id 均无重复，四个候选键空值均为 0。也就是说，业务方“order_id 就是主键、一个订单一行”的说法被 6,435 个多行订单、7,997 行明细与 250 组真实重复共同推翻。')
table([
    ['表', '候选键', '行数', '唯一键数', '重复组／需删除行', '空键行', '结论'],
    ['orders', '(order_id, line_no)', '25,997', '25,747', '250 组／250 行', '0', '整行完全重复，删 250 行；多行订单合法'],
    ['customers', 'customer_id', '2,500', '2,500', '0／0', '0', '无重复'],
    ['products', 'product_id', '400', '400', '0／0', '0', '无重复'],
    ['refunds', 'refund_id', '200', '200', '0／0', '0', '无重复'],
], [1.6, 2.6, 1.4, 1.6, 2.4, 1.2, 3.8], font=8.2, align_right=[2, 3, 4, 5],
    cap='表 3　候选主键唯一性与重复统计（原始表口径）')
body('重复示例：O202500034 第 1 行同时出现在源表行 24373 与行 12054，O202500041 第 1 行出现在行 10532 与行 10449，O202500076 第 1 行出现在行 25725 与行 14739，三例的 14 个字段逐一相同（完整记录见 06_过程/手算稿/补录_重复实例_全表定位.csv）。相对地，行 23910 与行 587 分属不同订单、line_no 也不同，属合法多行订单，不是重复。')
h3('3.2 统计空值、枚举写法与表间参照完整性')
body(f'空值（原始空单元格）统计：orders.customer_id 1,020 行（3.92%）、orders.cost_amount 1,327 行（5.10%）、orders.store_id 18,153 行（69.83%）、customers.phone 114 行（4.56%）、customers.email 716 行（28.64%）、customers.city 61 行（2.44%）；第三步 customers_v2.prefer_channel 为 898 行（35.92%）；其余字段缺失 0。据此，业务方“cost_amount 不会空、系统自动带出”的说法被 1,327 行空值直接推翻；订单表 1,020 行缺客户编号，也不能直接把订单金额归因到客户。')
table([
    ['表.字段', '空值行数', '缺失率', '说明与处理方向'],
    ['orders.customer_id', '1,020', '3.92%', '保留空值，标记“游客订单（客户号缺失）”，不补造客户号；完整性 R02'],
    ['orders.cost_amount', '1,327', '5.10%', '不置 0；按商品标准成本价 × 数量补算并标“待确认-估算”；完整性 R01'],
    ['orders.store_id', '18,153', '69.83%', '线上/小程序/电商为空属正常，线下为空异常（实测 0 行）；保留空值'],
    ['customers.phone', '114', '4.56%', '保留空值；只对非空值校验 11 位且首位为 1，空值归完整性不混入有效性'],
    ['customers.email', '716', '28.64%', '保留空值；非空值校验 @ 与域名形态，不猜测补全'],
    ['customers.prefer_channel（v2）', '898', '35.92%', '新字段上线即缺失；保留空值并新增完整性规则 R24，不填默认值'],
], [4.2, 1.7, 1.5, 7.2], font=8.4, align_right=[1, 2],
    cap='表 4　关键字段空值统计与处理方向', src='注：完整缺失率见 02_分析/中间结果/01_缺失率.csv；缺失率 = 空值行数 ÷ 表行数。')
body('枚举实际写法（未去空格、未统一大小写）：orders.channel 共 7 种——线上 10,351、线下 7,404、小程序 5,427、电商 1,228、线上商城 809、“小程序 ”（尾空格）514、OFFLINE 264；去空格后仍有 6 种。业务方“渠道只有线上、线下、小程序三种”的说法被 7 种实际取值推翻。orders.order_status 4 种：已完成 21,266、已退款 2,030、待支付 1,375、已取消 1,326。products.category 原始 22 种写法（含 6 种尾空格、8 种英文或简称写法，如 Kitchen、Home Textile、Digital、家电），去空格并归并后为 8 个标准品类。store_id 除 S01—S06 外出现 S99 176 行，且 S99 全部落在线上类渠道。customers.gender 3 种（女 1,244、男 1,214、未知 42），member_level 4 种，city 10 个城市，products.status 3 种，refunds.refund_reason 4 种。日期写法：orders.order_date 5 种（ISO 25,205、YYYY/M/D 345、YYYY.M.D 249、YYYY年M月D日 115、DD/MM/YYYY 83），customers.register_date 5 种（1,817/297/210/105/71），birthday 5 种；不统一即无法直接做字符串比较与排序。')
body('表间参照完整性：orders.customer_id 中 C99999 不在 customers 的 2,500 个编号中，命中 277 行（如行 178、313、517、598、681）；orders.product_id 中 P9999 不在 products 的 400 个编号中，命中 515 行（如行 145、225、249、354、401）；refunds.order_id 有 15 行（RF00186—RF00200 连续段，如行 187—191）在 orders 的 18,000 个 order_id 中均不存在，占退款表 7.50%。三处孤儿记录均不删除，保留并打标，分别计入参照完整性维度扣分；同时这 15 行孤儿退款不能参与“超退”判断，否则会被误算成超退（详见 AI 纠错记录第 3 条）。')
h2('（二）数据清洗')
h3('1.重复数据处理（区分多行订单与真实重复记录）')
body('判定规则：仅当 (order_id, line_no) 相同且该二元组下 14 个字段逐字段一致时，判为“真实重复”，保留首行、删除其余行；同一 order_id 下 line_no 不同的记录属于合法多行订单，一律保留。被删除的 250 行完整留存于 02_分析/中间结果/12_删除的重复行.csv，备选方案、选择理由与代价见 06_过程/决策日志.md 决策 4。处理前后对比如表 5：orders 25,997→25,747 行（−250），订单数 18,000 不变，多行订单由 6,435 个变为 6,317 个（其中 118 个订单的“第二行”其实是整行重复，删除后变为单行订单）；实付合计 89,042,174.45→88,155,634.42 元（−886,540.03 元）；成本合计（有效值）59,082,910.28→61,626,431.30 元（增加 2,543,521.02 元，全部来自 1,327 行成本缺失按商品标准成本价补算，属估算值并单独标记）；商品品类写法 22→8 种，订单渠道写法 7→4 种（映射后）。清洗只作用于另存的 01_数据/清洗后数据/，原始数据未改动。')
table([
    ['指标', '清洗前', '清洗后', '变化', '口径说明'],
    ['orders 行数', '25,997', '25,747', '−250', '删除 (order_id, line_no) 且整行完全重复的 250 行'],
    ['orders 订单数（order_id）', '18,000', '18,000', '0', '多行订单结构未被破坏'],
    ['orders 多行订单数', '6,435', '6,317', '−118', '118 个订单的额外行是重复行，删除后变单行订单'],
    ['orders 实付金额合计（元）', '89,042,174.45', '88,155,634.42', '−886,540.03', '减少额等于 250 行重复的实付合计'],
    ['orders 成本金额合计（元）', '59,082,910.28', '61,626,431.30', '+2,543,521.02', '含 1,327 行按商品标准成本价补算的估算值'],
    ['商品品类写法数／订单渠道写法数', '22／7', '8／4', '−14／−3', '去空格、英文别名归并、渠道映射'],
], [4.8, 2.5, 2.5, 2.0, 5.0], font=8.2, align_right=[1, 2, 3],
    cap='表 5　清洗前后关键指标对比（orders 为主）', src='数据来源：02_分析/中间结果/14_清洗前后对比.csv（step2_数据清洗.py 输出，可重跑复算）。')
h3('2.空值处理（空值不等于 0，按字段语义分别处理，无法判断的标“待确认”）')
body('空值处理原则是“先问业务含义，再决定保留、补算或标记”，严禁一律置 0。关键字段处理清单见表 6：orders.customer_id 保留空值并标记“游客订单（客户号缺失）”；cost_amount 保留原始空值，另派生 cost_amount_imputed = 商品标准成本价 × 数量并标记“待确认-按标准成本价估算”，1,327 行补算合计 2,543,521.02 元；store_id 按渠道判断是否正常（线上类为空正常、线下为空异常，实测线下为空 0 行）；客户的 phone、email、city 空值保留不填补，只对非空值校验格式；第三步新增 prefer_channel 898 行空值保留，不填默认值并新增 R24。其余无空值字段中，register_date、birthday 存在 5 种写法，统一转 ISO 日期但不删除、不截断。无法判断业务含义的事项（cost_amount 空值是漏采还是 0、S99 门店含义、unit_price 是否含税、prefer_channel 空值原因等）共 8 条写入 06_过程/澄清单.csv（Q1—Q8），写明已尝试的验证方式与当前状态“待确认”。')
table([
    ['字段', '处理方式', '可能引入的偏差方向'],
    ['orders.cost_amount', '不置 0；按标准成本价 × 数量补算并标记“待确认-估算”，保留原始空值列', '估算偏差可正可负：实际采购成本高于标准价时毛利被高估，反之被低估；估算值不得用于对外披露'],
    ['orders.customer_id', '保留空值，标记“游客订单（客户号缺失）”，不补造客户号', '按客户归因的报表会漏 1,020 行订单；按渠道/商品汇总不受影响，需在报表脚注注明覆盖范围'],
    ['orders.store_id', '保留空值；按渠道判定：线上/小程序/电商为空正常，线下为空异常', '不影响线上订单；若将 S99 误当正常门店，会低估门店维度异常 176 行（名单见澄清单 Q4）'],
    ['customers.phone / email / city', '均保留空值；只对非空值做格式校验（手机号 11 位且首位为 1、邮箱含 @ 与域名）', '触达类、地域类分析覆盖率下降（email 仅 71.36% 非空，city 仅 97.56% 非空），结论需标注样本覆盖偏差'],
    ['customers.prefer_channel（v2）', '898 行空值保留，不填默认值；新增 R24 计入完整性', '若填“未知/线上”会掩盖新字段上线即缺失的事实；不填补可暴露字段治理缺口'],
    ['customers.register_date / birthday', '5 种日期写法统一转 ISO；无空值，不删除', '仅做格式统一，不改变日期值；若原值本身被导入日覆盖，需业务方提供历史凭证（见澄清单）'],
], [4.2, 5.0, 5.4], font=8.2,
    cap='表 6　空值处理清单（按字段）', src='注：空值不等于 0；无法判断的字段在数据字典与澄清单中统一标注“待确认”。')
h3('3.异常值与格式统一（日期多格式、渠道枚举映射、金额勾稽）')
body('日期格式统一：orders.order_date 的 5 种写法、customers.register_date 与 birthday 的 5 种写法逐一尝试解析并转为 ISO 日期（YYYY-MM-DD），created_at 保持 YYYY-MM-DD HH:MM:SS；转换后记录 unusable 数为 0。渠道枚举映射：按第三步 channel_map.csv 的 7 条映射，将线上商城→线上（809 行）、“小程序 ”→小程序（514 行）、OFFLINE→线下（264 行）；其余 线上、线下、小程序、电商 保持不变。映射后 orders.channel 取值为线上 11,160、线下 7,668、小程序 5,941、电商 1,228 共 4 种，未映射值 0 个；映射前后记录数守恒（11,160+7,668+5,941+1,228=25,997）。商品品类去空格并把 9 个英文/简称写法归并为 8 个中文标准名（22 种→8 种），映射关系随 products_clean.csv 留存。')
table([
    ['原始写法', '条数', '归一后', '映射依据'],
    ['线上', '10,351', '线上', '标准值，不变'],
    ['线下', '7,404', '线下', '标准值，不变'],
    ['小程序', '5,427', '小程序', '标准值，不变'],
    ['电商', '1,228', '电商', '标准值，不变'],
    ['线上商城', '809', '线上', '同义别名，channel_map 映射'],
    ['“小程序 ”（尾空格）', '514', '小程序', '去首尾空格后为标准值'],
    ['OFFLINE', '264', '线下', '英文别名，channel_map 映射'],
], [4.0, 2.3, 2.2, 6.1], font=8.4, align_right=[1],
    cap='表 7　订单渠道映射前后对照（v1 → v2）', src='数据来源：02_分析/中间结果/15_渠道映射对照.csv；映射后合计 25,997 行，未映射 0 行。')
body('金额勾稽：按 pay_amount = round(unit_price × quantity × (1 - discount_rate), 2) 复算，容差取 0.05 元（金额保留两位小数，单行涉及四项乘法，正常浮点与舍入误差不超过 0.005 元，留 10 倍余量）。全表命中 395 行差异，差异（实付 − 理论）合计 −3,253.87 元；例如 O202503109 第 2 行：536.92 × 5 × (1 - 0.07) = 2,496.68，实付 2,078.87，差 −417.81；O202510778 第 1 行：1,872.66 × 4 × 0.90 = 6,741.58，实付 7,783.08，差 +1,041.50（完整 395 行见 08_勾稽差异明细.csv）。另有 R18“成本高于实付”1,129 行，说明部分订单行成本大于实付、毛利为负；有效性维度还有数量 ≤ 0 共 522 行（-1 共 255 行、0 共 267 行）、折扣率 > 1 共 410 行、实付 ≤ 0 共 1,176 行（负 784、零 392）、成交单价 ≤ 0 共 265 行（负 139、零 126）。以上异常均只做标记与标准化，不删除、不截断，保留原值供复核。')
h2('（三）数据分析')
h3('1.设计并实现不少于 8 条质量规则，覆盖完整性、唯一性、有效性、一致性、参照完整性与及时性')
body(f'共设计并实现 {len(rules)} 条质量规则：v1 交付 23 条（R01—R23），第三步变更新增 7 条（R24—R30）。覆盖完整性、唯一性、有效性、一致性、参照完整性、及时性六个维度；按严重级别分高 15 条、中 11 条、低 4 条；按问题类型分六类核心口径（空值、重复、孤儿外键、格式不一致、金额异常、时间倒挂）与扩展口径（R18 成本高于实付、R19 下单早于注册、R22 记录晚于基准日、R25/R26 新字段枚举、R28 超退、R30 退款早于下单等），扩展口径单独标注、不混入对账统计，避免口径外命中被误算成误报。每条规则包含唯一编号、生效版本、维度、表、规则名称、判定条件、问题类型归属、严重级别、命中记录数、校验基数、命中率、证据行号（前 5 条）与证据摘要；完整 30 条见附录 B 与 02_分析/质量规则清单.csv。')
table([
    ['维度', '规则编号', '条数', '命中记录数', '代表规则（判定条件 → 证据行号示例）'],
    ['完整性', 'R01—R03、R24', '4', '3,245', 'R01 cost_amount IS NULL → 1,327 行（行 37、45、89、90、163）；R24 prefer_channel 为空 → 898 行（v2）'],
    ['唯一性', 'R04—R06', '3', '250', 'R04 (order_id, line_no) 重复且 14 字段一致 → 250 行（行 1443、1842、2064、2179、2887）'],
    ['有效性', 'R07—R16、R25—R27', '13', '5,104', 'R12 渠道未命中标准枚举 → 1,587 行（v2 映射后 0 行）；R09 实付 ≤ 0 → 1,176 行（行 4、36、38、46、110）'],
    ['一致性', 'R17—R19、R28', '4', '7,202', 'R19 order_date 早于 register_date → 5,673 行（行 2、6、13、20、22）；R17 金额勾稽不符 → 395 行'],
    ['参照完整性', 'R20、R21、R29', '3', '807', 'R20 商品 P9999 孤儿 → 515 行（行 145、225、249）；R29 退款无法关联订单行 → 15 行（行 187—191）'],
    ['及时性', 'R22、R23、R30', '3', '478', 'R23 created_at 日期早于 order_date → 282 行（行 280、471、528、779、900）；R22 晚于基准日 → 195 行'],
    ['合计', '—', '30', '17,086', '命中数为规则清单口径：R01—R23 为 v1 命中，R24—R30 为 v2 新增规则命中'],
], [1.7, 2.4, 1.0, 1.6, 7.9], font=7.9, align_right=[2, 3],
    cap='表 8　质量规则覆盖与命中汇总（六个维度、30 条规则）', src='注：分维度命中数用于展示规则覆盖规模，不用于质量分复算；质量分按“违规行去重”计算，详见后文。')
body('阈值与分级依据：第一，金额勾稽容差 0.05 元，既覆盖两位小数与乘法的舍入误差，又不会放过百元级以上差异；第二，巡检基准日取 2026-12-01，数据已发生业务集中在 2025-01 至 2026-11，取 12 月 1 日既完整覆盖已发生业务，又能把 195 行 2027 年的“未来记录”明确暴露；第三，日期比较一律先统一为 ISO，否则 5 种写法混用会把格式差异误判为时间倒挂；第四，严重级别按“是否直接导致金额错误或关联失败”划分：高 = 直接算错钱或找不到主数据（如 R01、R09、R17、R20、R29），中 = 影响汇总口径或跨表一致性（如 R12、R19、R23），低 = 格式/表达问题（如 R14、R15、R16、R24）。')
h3('2.机器巡检结果与人工台账逐条对账，建立 0—100 质量分模型并做权重敏感性分析')
body('对账口径必须与数字一起看：比对范围限定在 40 行样本内，只比较空值、重复、孤儿外键、格式不一致、金额异常、时间倒挂六类问题；一致性、及时性扩展规则不计入对账，避免口径外命中被误判为误报。对账结果如表 9：人工台账问题条数 12、机器命中 12、双方一致 12，漏报 0、误报 0，检出率 100.0%、误报率 0.0%；逐行明细见 27_对账明细_40行.csv，差异 0 条。需要说明的是，100% 检出率只对这个 40 行样本与六类口径成立，不能外推为全表零漏报：全表口径下 v1 共命中 16,157 条规则记录，去重后六类问题行 orders 6,852 行（26.36%）、customers 130 行（5.20%）、products 34 行（8.50%），这些是工具扫描结果，仍依赖规则本身的正确性。')
table([
    ['对账项目', '数值', '口径说明'],
    ['人工台账问题条数（40 行 × 6 类）', '12', '11 行有问题，行 5668 同时命中 2 类'],
    ['机器命中问题条数（六类口径）', '12', '机器在 40 行样本内、六类口径下的命中条数'],
    ['双方一致条数', '12', '逐行逐类比对一致，明细见 27_对账明细_40行.csv'],
    ['机器漏报条数', '0', '人工有、机器无的记录数'],
    ['机器误报条数', '0', '样本内、六类口径下机器有而人工无的记录数'],
    ['检出率 / 误报率', '100.0% / 0.0%', '检出率 = 一致条数 ÷ 人工条数；误报率 = 误报 ÷ 机器条数'],
], [6.6, 2.5, 5.4], font=8.4, align_right=[1],
    cap='表 9　40 行样本人工台账与机器巡检对账汇总（v1）', src='数据来源：02_分析/中间结果/27_对账汇总.csv、27_对账明细_40行.csv。')
body('质量分模型分三层，每层都能手算复核。第一层，维度得分 = 100 ×（1 − 该维度违规行数 ÷ 该表行数），违规行数按行去重——同一行命中同一维度多条规则只扣一次，避免一条烂记录被罚多次；例如订单表一致性维度违规 6,831 行、表行数 25,997，行级违规率 26.276%，得分 73.72。第二层，表得分 = Σ（权重 × 维度得分）÷ Σ（该表适用维度权重），适用维度取自规则清单中该表出现过的维度，命中 0 也以 100 分参与；不能只算“有命中的维度”，否则少建规则的表反而得高分。第三层，三表总分按表行数加权（orders 25,997、customers 2,500、products 400 行），v1 为（89.46 × 25,997 + 97.03 × 2,500 + 96.91 × 400）÷ 28,897 = 90.22。权重按业务影响定：完整性 0.20、有效性 0.20、一致性 0.20、唯一性 0.15、参照完整性 0.15、及时性 0.10（金额算错、记录缺失、关联不上最致命；表达不统一；到达慢最末）。')
table([
    ['维度', '权重', '定权理由', '典型表现'],
    ['完整性', '0.20', '空值导致记录无法使用或金额被低估', '缺成本 1,327、缺客户号 1,020'],
    ['有效性', '0.20', '取值越界直接产出错误金额', '负数量、折扣率 >1、实付为负'],
    ['一致性', '0.20', '跨字段/跨表口径冲突，报表对不上', '金额勾稽不符、下单早于注册'],
    ['唯一性', '0.15', '重复导致汇总翻倍', '订单行整行重复 250 行'],
    ['参照完整性', '0.15', '关联不上导致无法下钻', 'P9999 商品 515、C99999 客户 277'],
    ['及时性', '0.10', '时间越界影响可用性判断', '晚于基准日 195、时间倒挂 282'],
], [1.9, 1.1, 6.2, 5.3], font=8.4, align_right=[1],
    cap='表 10　六个质量维度的权重与定权理由', src='注：权重为主观业务判断，因此必须配套权重敏感性分析（见表 13）。')
table([
    ['维度', '违规行数（去重）', '行级违规率', 'v1 维度得分', 'v2 变化与说明'],
    ['完整性', '2,301', '8.851%', '91.15', '不变（R01 1,327 + R02 1,020）'],
    ['唯一性', '250', '0.962%', '99.04', '不变（R04 250）'],
    ['有效性', '3,560', '13.694%', '86.31', 'v2 升至 91.91（R12 渠道映射后 1,587→0）'],
    ['一致性', '6,831', '26.276%', '73.72', '不变（R19 5,673 + R18 1,129 + R17 395）'],
    ['参照完整性', '782', '3.008%', '96.99', '不变（R20 515 + R21 277）'],
    ['及时性', '475', '1.827%', '98.17', '不变（R23 282 + R22 195）'],
    ['订单表加权得分', '—', '—', '89.46', 'v2 为 90.58（+1.12）'],
], [3.2, 2.7, 2.4, 2.2, 4.0], font=8.4, align_right=[1, 2, 3],
    cap='表 11　订单表各质量维度得分（v1）及 v2 变化', src='数据来源：02_分析/中间结果/v1_23_质量分_维度.csv、v2_23_质量分_维度.csv。')
table([
    ['表', 'v1 表质量分', 'v2 表质量分', '变化', '变化原因（可定位到规则）'],
    ['orders', '89.46', '90.58', '+1.12', '渠道映射后 R12 1,587→0，有效性 86.31→91.91'],
    ['customers', '97.03', '85.05', '−11.98', '新增 prefer_channel 898 行缺失（35.92%），完整性 64.08'],
    ['products', '96.91', '96.91', '0.00', 'R14 34 行未变'],
    ['refunds（v2 新增）', '—', '95.88', '新增', '4 条规则：有效性 95.00、一致性 97.50、参照完整性 92.50、及时性 99.50'],
    ['三表合计（行数加权）', '90.22', '90.19', '−0.03', '订单表 +1.12 与客户表 −11.98 基本相抵'],
], [2.7, 1.9, 1.9, 1.4, 6.2], font=8.3, align_right=[1, 2, 3],
    cap='表 12　v1 与 v2 表级质量分对照', src='数据来源：02_分析/中间结果/v1_24_质量分_表.csv、v2_24_质量分_表.csv、29_v1_v2_质量分差异.csv。')
body('从结果看，订单表是拉低总分的主因：一致性维度只有 73.72 分，其中 R19“订单日期早于客户注册日期”5,673 行占该维度违规行的 83%；有效性 86.31 分，缺口来自 R09 实付非正 1,176 行、R07 数量非正 522 行、R08 折扣率越界 410 行、R10 成交单价非正 265 行等；完整性 91.15 分，缺口为 R01 成本缺失 1,327 行与 R02 客户号缺失 1,020 行；参照完整性 96.99 分，缺口为 P9999 515 行与 C99999 277 行。客户表 v1 的 97.03 分只来自唯一性与有效性两个维度（唯一性 100、有效性 94.80），检查面窄本身是局限；v2 把 prefer_channel 纳入完整性后，客户表跌至 85.05，完整性维度仅 64.08（898/2,500 行缺失），这也说明“只看总分”会错过结构风险：三表总分 90.22→90.19 几乎不变，但订单表 +1.12、客户表 −11.98、退款表新增 95.88。')
body('权重敏感性：对六个维度逐一做 ±10 个百分点调整，其余维度按原比例缩放到合计 1，共 12 种方案（含基准）。三表总分变动区间为 88.45—91.98，最大变动 1.77 分（一致性 ±10pp），最小变动 0.20 分（完整性 ±10pp）；其中及时性权重从 0.10 降到 0 时总分为 89.35（−0.87），因为订单表及时性得分 98.17 高于该表均分，剔除后其余低分维度权重变大，总分反而下降。全部 12 种方案下“订单表最差、一致性维度最弱”的结论均不变，说明结论对权重不敏感、模型可用。v2 新增规则对既有规则无污染：R24—R30 只影响退款表与新字段，R12 因渠道映射由 1,587 降为 0，其余 22 条规则命中数完全不变。')
table([
    ['调整维度', '+10pp 时总分', '−10pp 时总分', '最大绝对变动', '结论是否变化'],
    ['完整性（基准 0.10—0.30）', '90.41', '90.01', '0.20', '不变'],
    ['唯一性（基准 0.05—0.25）', '91.31', '89.08', '1.13', '不变'],
    ['有效性（基准 0.10—0.30）', '89.79', '90.68', '0.46', '不变'],
    ['一致性（基准 0.10—0.30）', '88.45', '91.98', '1.77', '不变'],
    ['参照完整性（基准 0.05—0.25）', '91.01', '89.42', '0.80', '不变'],
    ['及时性（基准 0.00—0.20）', '91.09', '89.35', '0.87', '不变'],
], [5.2, 2.3, 2.3, 2.3, 2.0], font=8.4, align_right=[1, 2, 3],
    cap='表 13　权重敏感性分析（±10 个百分点，v1 基准总分 90.22）', src='数据来源：02_分析/中间结果/v1_25_权重敏感性.csv；完整 12 行含基准与各调整权重。')

h1('三、数据可视化')
h2('（一）配置可视化环境（工具不限）')
body('可视化采用 matplotlib 3.11.2，后台使用 Agg；通过注册 SimHei 字体并设置 plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "SimSun"]、plt.rcParams["axes.unicode_minus"] = False，保证中文标题、坐标轴标签、百分号与负号正常显示、不出现方块乱码。4 张图由 02_分析/计算脚本/make_charts.py 统一从中间结果 CSV 生成：导出 PNG、dpi=200，宽度 2,400 px（图4 为 2,200 px），均满足“不低于 150 dpi、宽度不小于 1,200 px”；文件按“图N_图名.png”命名，重跑脚本可得到一致结果。')
h2('（二）绘图设置')
body('按任务要求的 13 条逐项落实：① 图表内容：共 4 张图，包含图1“按质量维度的得分对比”与图2“按表的记录数与问题数对比”，补充图3“按维度的问题行数分布”与图4“v1 与 v2 质量分对比”；② 对比维度：图1 在同一张图中并列三张表 × 六个维度，图2、图3、图4 并列多张表；③ 坐标轴与单位：纵轴分别为“维度得分（分，满分 100）”“行数（行，纵轴为对数刻度）”“表质量分（分，满分 100）”，横轴为维度或表名，刻度与单位完整标注；④ 标题与口径：每张图有标题，注明 v1/v2、巡检基准日 2026-12-01、统计口径；⑤ 数据一致性：图数据直接读取自 v1_23_质量分_维度.csv、v1_22_巡检明细.csv、v1/v2_24_质量分_表.csv，与正文表 11、表 12 和 32_图表数据源_表级问题数.csv 一致，任取一个柱值可回到 CSV 明细；⑥ 中文与符号：中文标签与负号均正常显示；⑦ 图形规格：PNG、200 dpi、宽 2,400 px（图4 2,200 px）；⑧ 配色与可读性：订单表统一蓝色、客户表紫色、商品表青色，避免红绿混淆，关键柱顶标注数值、图4 标注变化值；⑨ 文件命名：图1_按质量维度的得分对比.png、图2_按表的记录数与问题数对比.png、图3_按维度的问题行数分布.png、图4_v1与v2质量分对比.png；⑩ 可复现：由 make_charts.py 一次生成，不改图、不手动修数；⑪ 图注：每图配 1—2 句图注说明支持的结论；⑫ 局限标注：每张图注末尾注明口径或样本量局限；⑬ 实现：全部由脚本生成，不使用他人成品图，每个元素均可说明数据来源。')
figure('图1_按质量维度的得分对比.png', 13.4,
       '图 1　按质量维度的得分对比（v1 口径，三张表 × 六个维度）',
       '图注：订单表一致性 73.72 分最低、有效性 86.31 分次低；客户表与商品表的空白柱为 v1 未设规则的维度。局限：得分按行级违规率等权折算，未按金额加权，不同表适用维度数不同，分数不可直接横向比较。数据来源：v1_23_质量分_维度.csv。')
figure('图2_按表的记录数与问题数对比.png', 13.4,
       '图 2　按表的记录数与六类问题行数对比（v1，巡检基准日 2026-12-01）',
       '图注：订单表六类问题行 6,852 行，占 25,997 行的 26.36%，高于客户表 5.20% 与商品表 8.50%，治理重点在交易明细。局限：问题行按六类口径去重，不含一致性与及时性扩展规则，占比不能与质量分直接换算；三表行数相差两个数量级，纵轴取对数。数据来源：32_图表数据源_表级问题数.csv。')
figure('图3_按维度的问题行数分布.png', 13.4,
       '图 3　六类问题在六个质量维度上的分布（v1，按表堆叠）',
       '图注：一致性 100% 来自订单表，客户表与商品表的问题几乎全部落在有效性维度（枚举与格式）。局限：同一行可能违反同维度多条规则，此处按行去重，合计行数小于规则命中数之和。数据来源：v1_22_巡检明细.csv（六类口径去重）。')
figure('图4_v1与v2质量分对比.png', 13.0,
       '图 4　变更单 CR-A-01 前后各表质量分对比（v1 与 v2）',
       '图注：订单表 +1.12 分来自渠道映射后 R12 清零，客户表 −11.98 分来自 prefer_channel 35.92% 缺失，商品表持平，退款表新增 95.88 分，三表合计仅 −0.03 分。局限：v2 客户表字段集扩容，分数差异同时包含数据变化与口径扩容两种原因。数据来源：v1_24_质量分_表.csv、v2_24_质量分_表.csv。')

h1('四、运行结果及总结分析')
body(f'治理结果：三张主表 v1 总体质量分 {n(t1["表质量分"], 2)} 分，其中 orders {n(o1["表质量分"], 2)}、customers {n(c1["表质量分"], 2)}、products {n(p1["表质量分"], 2)}；v2 三表总分 {n(t2["表质量分"], 2)} 分，其中 orders {n(o2["表质量分"], 2)}、customers {n(c2["表质量分"], 2)}、products {n(p2["表质量分"], 2)}，新增 refunds {n(r2["表质量分"], 2)} 分。按维度看，订单表 v1 从低到高为一致性 73.72、有效性 86.31、完整性 91.15、参照完整性 96.99、及时性 98.17、唯一性 99.04；v2 有效性升至 91.91，其余维度不变。客户表与商品表分数较高，但分别只检查了 2 个与 3 个维度，检查面窄本身是局限；客户表在 v2 加入 prefer_channel 完整性规则后由 97.03 降至 85.05。')
table([
    ['规则', '问题', '表', '命中行数', '占该表', '级别', '证据行号（前 5）'],
    ['R19', '订单日期早于客户注册日期', 'orders', '5,673', '21.82%', '中', '2、6、13、20、22'],
    ['R12', '渠道取值不规范（v1）', 'orders', '1,587', '6.10%', '中', '7、8、42、86、93'],
    ['R01', '成本金额缺失', 'orders', '1,327', '5.10%', '高', '37、45、89、90、163'],
    ['R09', '实付金额非正', 'orders', '1,176', '4.52%', '高', '4、36、38、46、110'],
    ['R18', '成本高于实付', 'orders', '1,129', '4.34%', '中', '3、4、38、46、69'],
    ['R02', '客户编号缺失', 'orders', '1,020', '3.92%', '中', '51、60、73、74、76'],
    ['R24', '偏好渠道缺失（v2）', 'customers', '898', '35.92%', '低', '2、4、5、7、9'],
    ['R13', '下单日期格式不规范', 'orders', '792', '3.05%', '中', '23、54、69、105、116'],
], [1.1, 4.1, 1.8, 1.7, 1.5, 0.9, 3.4], font=8.2, align_right=[3, 4],
    cap='表 14　主要问题清单（按命中行数排序的前 8 项，含证据行号示例）', src='注：完整 30 条规则与全部证据行号见附录 B；命中行数为 v1 口径，R24 为 v2 新增。')
body('为让“先修什么”可量化比较，把每条整改建议做成情景：假设该组规则命中的行全部整改归零，其余规则命中不变，按质量分模型重算三表总分；情景之间不叠加，同一行可能同时命中多组规则。测算结果见表 15。按质量分影响幅度排序，提出三条整改建议：')
table([
    ['情景', 'orders', 'customers', 'products', '三表总分', '总分变化'],
    ['基准（v1 现状）', '89.46', '97.03', '96.91', '90.22', '0.00'],
    ['情景1 统一注册日期口径，修复 R19', '93.56', '97.03', '96.91', '93.91', '+3.69'],
    ['情景2 治理订单金额链路（R07—R10、R17）', '90.51', '97.03', '96.91', '91.16', '+0.94'],
    ['情景3 清理主键与参照（R04、R20、R21）', '90.05', '97.03', '96.91', '90.75', '+0.53'],
    ['情景4 格式标准化（R11—R16，v2 含渠道映射）', '91.29', '100.00', '100.00', '92.16', '+1.94'],
    ['情景5 上述四项全部完成', '97.18', '100.00', '100.00', '97.46', '+7.24'],
    ['情景6 报告三条建议完成（情景1+2+4）', '96.58', '100.00', '100.00', '96.93', '+6.71'],
], [6.3, 1.6, 1.9, 1.7, 1.8, 1.3], font=8.1, align_right=[1, 2, 3, 4, 5], total_row=True,
    cap='表 15　整改情景测算（v1 基准 90.22 分）', src='数据来源：02_分析/中间结果/33_整改情景测算.csv（scenario_impact.py 输出）；估算口径：只重算质量分，不重算业务损失，不叠加。')
body(f'**建议一（按分数影响最大）：先定性“订单日期早于注册日期”，再统一时间口径。**修复 R19 的 5,673 行，订单表由 89.46 升至 93.56（+4.10），三表总分由 90.22 升至 93.91（+3.69），是四个单项中分数影响最大的一项。该规则占订单表一致性维度违规行的 83%，21.82% 的命中率太高，不像逐条录入错误，更可能是 CRM 迁移时 register_date 被统一覆盖成导入日。建议动作：由会员中心提供客户注册日期历史版本或开户凭证，抽样 50 个客户核对；若确认被覆盖，回填 register_date 并加来源标记；若属“线下先成交后补录”，则把规则改为允许 ≤7 天宽限并下调严重级别。责任方：会员中心（主责）、交易系统（配合）；预计工作量约 1.5 人日；验证方式为重跑 qa_engine.py，R19 命中降至 0 或仅剩宽限内记录。')
body(f'**建议二（按分数影响第二）：统一格式与枚举，并把校验前移到入口。**修复 R11—R16 共 2,914 行（去重后），三表总分由 90.22 升至 92.16（+1.94），客户表与商品表可达 100 分；其中渠道 7 种写法、日期 5 种写法、品类 22 种写法、手机号 77 行、邮箱 55 行均属“规则明确、修复机械”的问题，风险低、见效快。建议动作：交易系统在写入前做渠道枚举校验，非法值直接拒收；下单日期统一为 ISO 8601 并在前后端双重校验；商品中心把品类收敛到 8 个标准中文名并随主数据发布旧值映射；CRM 对手机号做 11 位且首位为 1、邮箱做 @ 存在性校验。责任方：交易系统开发组（主责）、商品运营组、客户运营组；预计工作量约 2.5 人日。需要特别说明：渠道映射后 R12 从 1,587 降到 0 是“我方口径统一”，不是“源系统已治理”，若不做入口校验，下个月旧写法仍会重新出现。')
body(f'**建议三（业务止血价值最高）：治理订单金额链路，先保金额再保明细。**修复 R07—R10、R17 共 2,120 行（去重后），订单表由 89.46 升至 90.51（+1.05），三表总分由 90.22 升至 91.16（+0.94）。分数影响虽小，但业务影响最大：1,176 行实付非正、522 行数量非正、410 行折扣率越界、395 行勾稽不符会直接进入收入与毛利口径；原始实付合计 89,042,174.45 元中含负值与零值行，删除 250 行重复后为 88,155,634.42 元，差额 886,540.03 元。建议动作：交易系统在支付回调校验 pay_amount = unit_price × quantity × (1 - discount_rate)，超出 0.05 元容差挂起并告警；对负数量与零数量行明确业务含义并分别处理，不一律删除；折扣率限制在 [0, 1]；报表层增加“金额异常行”开关，默认剔除并在页脚注明剔除行数。责任方：交易系统开发组（主责）、财务部（口径）；预计工作量约 3 人日；若以“先止血”为原则，该项应与建议二同批上线。')
body(f'三项建议（情景1+2+4）全部完成时，三表总分由 90.22 升至 96.93（+6.71）；若再清理 250 行重复、515 行商品孤儿与 277 行客户孤儿（情景3，+0.53），总分上限为 97.46（+7.24）。该数字是上限估计，实际会因新增数据与口径调整而低于该值，建议以“97 分以下、连续两月不反弹”作为验收目标。变更单 CR-A-01 推翻了 4 条 v1 历史结论：① 客户表字段完整、97.03 分无需治理 → v2 prefer_channel 35.92% 缺失，客户表降至 85.05；② 渠道问题 1,587 行映射后归零 → 只是口径统一，源系统仍产旧值，需入口校验；③ 订单表问题集中在字段级、跨表一致性可后置 → 退款表 15 行孤儿、5 行超退、10 行负金额、1 行退款早于下单，跨表血缘必须先建；④ 退款是订单状态附属信息、不需独立表 → 200 行退款流水与订单状态不是一一对应，必须建独立退款表并做双向核对（清单见 30_被推翻的历史结论.csv）。')
body('局限与后续：第一，规则只覆盖结构化字段级与两表/三表关系，未覆盖地址标准化、姓名重复识别、商品图片缺失等非结构化检查；客户表 v1 只检查 2 个维度、商品表 3 个维度，分数偏高不代表质量全好。第二，及时性只做静态日期越界判断，未接入调度，无法回答“数据是否按时到达”。第三，1,327 行成本补算合计 2,543,521.02 元为估算值，不能用于对外披露的毛利口径；unit_price 是否含税尚未取得书面确认，报告金额结论均按“不含税”表述。第四，40 行人工台账的 100% 检出率只对该样本与六类口径成立，全表 6,852 行订单问题依赖规则扫描而非人工逐条核对。后续建议：把字段级规则下沉到入口校验与调度告警；为质量分建立月度基线，如下降超过 2 分即告警；把血缘从表级细化到字段级（尤其是退款金额与订单实付的字段级映射），为结算类应用打底。')

h1('五、感想及体会')
body('这次大作业让我最深的体会是：数据治理首先不是写代码，而是把口径说清楚。同一张订单表，业务方一句“一个订单一行”就足以让 7,997 行合法明细被当成重复删掉；一句“成本不会空”也会让 1,327 行空值被当成 0，直接把毛利抬高。只有回到样本行号、用可复算的规则去反证，才能把“听起来对”变成“查得到”。')
body('其次，AI 是高效的初稿工具，但不是结论来源。把机器结果与 40 行人工台账对账时，AI 初版把样本外命中当成 7,645 条误报；质量分初版只算有命中的维度，让少建规则的表反而得高分。这两次纠错让我养成了习惯：每个关键数字都回到 CSV 复算，每个权重都做敏感性分析，每个结论都写出证据位置。')
body('最后，变更单让我理解了“治理是持续过程”。渠道映射后 R12 从 1,587 降到 0，只是口径统一，不是源系统已治理；新字段上线即可带来 35.92% 的缺失。数据质量分不是一次考试，而是需要基线、责任人和入口校验的长期机制。这次作业也让我学会在有限工时里先抓影响最大的问题，用数据把整改优先级讲清楚。')

# ================= 附录 =================
doc.add_page_break()
h1('附录 A　数据字典（节选）')
body('完整数据字典见 02_分析/数据字典.csv（31 字段 × 9 项属性：业务含义、数据类型、是否必填、取值范围或约束、来源系统、责任人、更新频率、敏感级别、判断依据）与 数据字典_v2新增字段.csv（2 字段）。下表节选 8 个字段展示属性填写方式，完整 33 字段逐项可查。', indent=False)
samp = dic[dic['字段名'].isin(['order_id', 'line_no', 'quantity', 'channel', 'cost_amount',
                              'store_id', 'register_date', 'category'])].copy()
order_cols = {'order_id': 1, 'line_no': 2, 'quantity': 3, 'channel': 4, 'cost_amount': 5,
              'store_id': 6, 'register_date': 7, 'category': 8}
samp['_o'] = samp['字段名'].map(order_cols)
samp = samp.sort_values('_o')
rows = [['表名', '字段名', '业务含义', '取值范围或约束', '必填', '判断依据']]
for _, r in samp.iterrows():
    rows.append([r['表名'], r['字段名'], str(r['业务含义']), str(r['取值范围或约束']), str(r['是否必填']), str(r['判断依据'])])
table(rows, [1.4, 1.9, 3.1, 3.7, 0.8, 3.9], font=7.4, align_right=[4],
      cap='表 A1　数据字典节选（8 个字段）', src='注：完整字段含义与证据见 02_分析/数据字典.csv；带争议字段的待确认状态见 06_过程/澄清单.csv。')

h1('附录 B　质量规则全表（30 条）')
rows = [['编号', '维度', '表', '规则名称', '判定条件', '命中', '级别', '证据行号（前 3）']]
for _, r in rules.iterrows():
    ev = '' if pd.isna(r['证据行号(前5)']) else ', '.join(str(r['证据行号(前5)']).split(', ')[:3])
    rows.append([str(r['规则编号']), str(r['数据质量维度']), str(r['表']), str(r['规则名称']),
                 str(r['判定条件']), str(int(r['命中记录数'])), str(r['严重级别']), ev])
table(rows, [0.9, 1.4, 1.3, 2.5, 4.8, 0.9, 0.9, 1.9], font=7.2, align_right=[5],
      cap='表 B1　质量规则清单（v1 23 条 + v2 新增 7 条）', src='数据来源：02_分析/质量规则清单.csv；命中记录数为规则清单口径（R01—R23 取 v1，R24—R30 取 v2 新增命中）。')

h1('附录 C　复现步骤、自检与 AI 使用摘要')
body('一键复现（在项目根目录按顺序执行，全程约 20 秒；脚本均以 __file__ 推导根目录，无绝对路径）：', indent=False)
for line in ['python 01_数据/清洗脚本/step1_数据观察.py',
             'python 01_数据/清洗脚本/step2_数据清洗.py',
             'python 02_分析/计算脚本/build_s1_docs.py',
             'python 02_分析/计算脚本/qa_engine.py --version v1',
             'python 02_分析/计算脚本/qa_engine.py --version v2',
             'python 02_分析/计算脚本/build_s2_docs.py',
             'python 02_分析/计算脚本/scenario_impact.py',
             'python 02_分析/计算脚本/make_charts.py',
             'python 03_应用/build_app.py',
             'python 02_分析/计算脚本/build_report.py']:
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(24); p.paragraph_format.space_before = Pt(0); p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    add_rich(p, line, '宋体', 9)
body('交付前复现自检 9 项：原始数据未被修改（清洗前后行数、字段数一致，14_清洗前后对比.csv）；抽样可复现（sample 与 RandomState 索引交集 40/40，11_抽样40行_原始.csv）；人工台账完整（40 行全部标注，无空判定）；对账三方一致（手算 12 = 工具 12 = 报告 12）；质量分可复算（Σ 表分×行数 ÷ 28,897 = 90.22）；敏感性可复算（12 种方案）；v2 可复现（R24—R30 与差异表一致）；页面离线可用（断网双击，7 个章节均有数据）；脚本无绝对路径。详细命令与证据位置见 README.md 与 06_过程/对账表/说明.md。', indent=False)
body('AI 使用与纠错摘要：AI 用于代码初稿、规则设计建议与文本润色；所有结论性数字均回到 CSV 复算，7 处 AI 输出与数据不符之处被修正并记录（详见 06_过程/AI纠错记录.md）：① 对账误把样本外命中当误报（误报 7,645→0）；② 质量分只算有命中维度导致虚高（客户表 94.80→97.03、商品表 91.50→96.91）；③ 超退判断混入 15 行孤儿退款（超退 20→5，孤儿单列 15）；④ 误判渠道只有三种写法且映射后“问题消失”；⑤ 敏感性跳过权重为 0 的方案（11 行→12 行）；⑥ 离线应用根目录少算一层；⑦ 手机号校验遇空值崩溃（空值与格式错分开统计）。', indent=False)

h1('附录 D　v1 → v2 规则差异与被推翻结论')
changed = diff_rules[(diff_rules['v1 命中'].fillna(0) != diff_rules['v2 命中'].fillna(0)) | (diff_rules['v1 命中'].isna())]
rows = [['规则', '规则名称', '维度', 'v1 命中', 'v2 命中', '变化原因']]
for _, r in changed.iterrows():
    rows.append([str(r['规则编号']), str(r['规则名称']), str(r['维度']),
                 '—' if pd.isna(r['v1 命中']) else str(int(r['v1 命中'])),
                 '—' if pd.isna(r['v2 命中']) else str(int(r['v2 命中'])),
                 str(r['变化原因'])])
table(rows, [0.9, 2.8, 1.5, 1.1, 1.1, 7.2], font=7.8, align_right=[3, 4],
      cap='表 D1　v1 → v2 规则命中差异（其余 22 条规则命中数不变）', src='数据来源：02_分析/中间结果/28_v1_v2_规则命中差异.csv。')
rows = [['原结论（v1）', 'v2 事实', '推翻原因与后续动作']]
for _, r in over.iterrows():
    rows.append([str(r['原结论']), str(r['v2 事实']), str(r['推翻原因与后续动作'])])
table(rows, [3.3, 5.3, 6.0], font=7.6, cap='表 D2　被推翻的 4 条历史结论',
      src='数据来源：02_分析/中间结果/30_被推翻的历史结论.csv；变更响应全过程见 06_过程/变更响应.md。')

# ============ 目录页（手工目录，替换模板中失效的 TOC 域） ============
from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER

TOC_ITEMS = [
    ('一、总体介绍', '一、总体介绍'),
    ('二、数据分析', '二、数据分析'),
    ('三、数据可视化', '三、数据可视化'),
    ('四、运行结果及总结分析', '四、运行结果及总结分析'),
    ('五、感想及体会', '五、感想及体会'),
    ('附录 A　数据字典（节选）', '数据字典（节选）'),
    ('附录 B　质量规则全表（30 条）', '质量规则全表'),
    ('附录 C　复现步骤、自检与 AI 使用摘要', '复现步骤、自检'),
    ('附录 D　v1 → v2 规则差异与被推翻结论', '规则差异与被推翻结论'),
]

# 目录标题
tp = doc.add_paragraph()
break_el.addprevious(tp._p)
tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
tp.paragraph_format.first_line_indent = Pt(0)
tp.paragraph_format.space_before = Pt(18)
tp.paragraph_format.space_after = Pt(16)
tp.paragraph_format.line_spacing = 1.0
tr = tp.add_run('目　　录')
set_run_font(tr, '黑体', 18, bold=True)

toc_runs = []
for label, pat in TOC_ITEMS:
    ep = doc.add_paragraph()
    break_el.addprevious(ep._p)
    ep.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = ep.paragraph_format
    pf.first_line_indent = Pt(0)
    pf.space_before = Pt(6)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.0
    pf.tab_stops.add_tab_stop(Cm(14.6), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    rlab = ep.add_run(label)
    set_run_font(rlab, '宋体', 12)
    rtab = ep.add_run('\t')
    set_run_font(rtab, '宋体', 12)
    rnum = ep.add_run('1')
    set_run_font(rnum, '宋体', 12)
    toc_runs.append((pat, rnum))

# 保存 docx
out_docx = os.path.join(REP, DOCX_NAME)
out_pdf = os.path.join(REP, PDF_NAME)
doc.save(out_docx)
print('docx saved', out_docx, os.path.getsize(out_docx))


def _handle_word_dialogs():
    """点击 Word 模态提示框：默认程序提示点“否”，上次异常打开提示点“是”。"""
    import ctypes, time
    import ctypes.wintypes as wt
    user32 = ctypes.windll.user32
    user32.SendMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
    user32.SendMessageW.restype = wt.LPARAM
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def text(h):
        b = ctypes.create_unicode_buffer(512)
        user32.GetWindowTextW(h, b, 512)
        return b.value

    def cls(h):
        b = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(h, b, 256)
        return b.value

    dialogs = []

    def cb(h, lp):
        if user32.IsWindowVisible(h) and cls(h) == "#32770" and "Word" in text(h):
            dialogs.append(h)
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    for h in dialogs:
        kids = []

        def cb2(c, lp):
            kids.append(c)
            return True

        user32.EnumChildWindows(h, EnumProc(cb2), 0)
        texts = [text(c) for c in kids]
        alltxt = text(h) + " " + " ".join(texts)
        if "上次打开" in alltxt:
            for c in kids:
                if text(c).replace(" ", "").startswith("是"):
                    user32.SendMessageW(c, 0x00F5, 0, 0)
                    _dbg('dialog: clicked 是')
                    time.sleep(0.3)
                    return True
        if "默认程序" in alltxt:
            for c in kids:
                if "不再显示" in text(c):
                    user32.SendMessageW(c, 0x00F5, 0, 0)
            time.sleep(0.2)
            for c in kids:
                if text(c).replace(" ", "").startswith("否"):
                    user32.SendMessageW(c, 0x00F5, 0, 0)
                    _dbg('dialog: clicked 否')
                    return True
    return False


def _dbg(s):
    with open(os.path.join(REP, '_word_export.log'), 'a', encoding='utf-8') as f:
        f.write(str(s) + '\n')


def _export_once():
    import time
    import threading
    import win32com.client
    _dbg('before dispatch')
    word = win32com.client.gencache.EnsureDispatch("Word.Application")
    _dbg('after dispatch')
    stop = threading.Event()

    def worker():
        while not stop.is_set():
            try:
                _handle_word_dialogs()
            except Exception:
                pass
            time.sleep(0.4)

    t = threading.Thread(target=worker, daemon=True)
    try:
        word.Visible = True
        t.start()
        time.sleep(2.5)
        word.DisplayAlerts = 0
        d = word.Documents.Open(out_docx, ReadOnly=False)
        _dbg('opened %r' % getattr(d, 'Name', None))
        d.ExportAsFixedFormat(out_pdf, 17)  # 17 = wdExportFormatPDF
        _dbg('exported')
        d.Close(False)
    finally:
        stop.set()
        t.join(timeout=2)
        _dbg('quitting')
        try:
            word.Quit()
        except Exception as e:
            _dbg('quit warn %s' % e)
        _dbg('quit')
        # 等待 Word 进程完全退出，避免第二遍 EnsureDispatch 绑到正在退出的实例
        try:
            import subprocess
            for _ in range(40):
                out = subprocess.check_output(['tasklist'], stderr=subprocess.DEVNULL).decode('gbk', 'ignore')
                if 'WINWORD.EXE' not in out:
                    break
                time.sleep(0.5)
        except Exception:
            time.sleep(2)


def export_pdf():
    """用 Word 导出 PDF；Word 启动偶发进入异常状态时自动重试。"""
    import time, subprocess
    last = None
    for attempt in range(1, 5):
        try:
            _export_once()
            return
        except Exception as e:
            last = e
            _dbg('attempt %d failed: %s' % (attempt, e))
            subprocess.call(['taskkill', '/F', '/IM', 'WINWORD.EXE'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
    raise last


export_pdf()
print('pdf (pass1) saved', out_pdf)

# ---- 两遍法：从第一遍 PDF 定位各章节所在页，回填目录页码后重导出 ----
import fitz
pdf = fitz.open(out_pdf)
page_map = {}
for idx in range(2, pdf.page_count):  # 跳过封面(0)与目录(1)
    txt = pdf[idx].get_text().replace(' ', '').replace('\n', '')
    for pat, _ in toc_runs:
        if pat not in page_map and pat.replace(' ', '') in txt:
            page_map[pat] = idx - 1  # 正文页码从 1 重新起算（PDF 索引 2 对应正文第 1 页）
pdf.close()
for pat, rnum in toc_runs:
    if pat in page_map:
        rnum.text = str(page_map[pat])
    else:
        print('WARN toc pat not found:', pat)
doc.save(out_docx)
export_pdf()
print('pdf saved', out_pdf, os.path.getsize(out_pdf))
print('toc pages', page_map)
