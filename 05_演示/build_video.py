# -*- coding: utf-8 -*-
"""
生成演示视频：把真实运行输出、图表、台账截图与结论合成为 MP4，配中文旁白与字幕。
作者：马心雨  学号：202364101
依赖：Pillow（绘图）、pyttsx3（系统中文语音）、imageio-ffmpeg（自带 ffmpeg 可执行文件）
输出：05_演示/演示视频.mp4、05_演示/旁白稿.md
"""
import os
import re
import wave
import subprocess
from PIL import Image, ImageDraw, ImageFont
import pyttsx3
import imageio_ffmpeg

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, '02_分析', '中间结果')
FIG = os.path.join(BASE, '02_分析', '图表')
PROC = os.path.join(BASE, '06_过程', '代码截图')
DEMO = os.path.join(BASE, '05_演示')
TMP = os.path.join(BASE, '05_演示', '_frames')
os.makedirs(DEMO, exist_ok=True)
os.makedirs(TMP, exist_ok=True)

W, H = 1280, 720
FPS = 10
TAG = '马心雨　202364101'

NAVY = (22, 44, 72)
INK = (34, 40, 48)
GREY = (108, 118, 128)
LINE = (206, 215, 224)
ACCENT = (31, 78, 121)
BG = (255, 255, 255)
SOFT = (244, 247, 250)

F_H1 = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 40)
F_H2 = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 26)
F_BODY = ImageFont.truetype('C:/Windows/Fonts/simsun.ttc', 22)
F_SM = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 16)
F_MONO = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 15)
F_SUB = ImageFont.truetype('C:/Windows/Fonts/simsun.ttc', 21)
F_BIG = ImageFont.truetype('C:/Windows/Fonts/simhei.ttf', 34)


def wrap(text, font, maxw, draw):
    lines, cur = [], ''
    for ch in text:
        if draw.textlength(cur + ch, font=font) <= maxw:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def base_frame(scene_no, total, title):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 78], fill=NAVY)
    d.text((48, 20), title, font=F_H2, fill=(255, 255, 255))
    d.text((W - 48 - d.textlength(TAG, font=F_SM), 30), TAG, font=F_SM, fill=(196, 212, 230))
    d.line([48, H - 136, W - 48, H - 136], fill=LINE)
    d.text((48, H - 130), f'企业数据资产目录与质量巡检　·　题目 A　·　马心雨 202364101', font=F_SM, fill=GREY)
    d.text((W - 48 - 150, H - 130), f'{scene_no:02d} / {total:02d}', font=F_SM, fill=GREY)
    return img, d


def subtitle(d, text):
    """在底部画两行字幕（半透明条）。"""
    box_top = H - 96
    lines = wrap(text, F_SUB, W - 220, d)[:2]
    d.rectangle([70, box_top - 6, W - 70, box_top + 6 + 30 * len(lines)], fill=(250, 251, 252))
    y = box_top
    for ln in lines:
        tw = d.textlength(ln, font=F_SUB)
        d.text(((W - tw) / 2, y), ln, font=F_SUB, fill=(60, 70, 82))
        y += 30


def scene_cover(no, total, sc):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 12], fill=NAVY)
    d.rectangle([0, H - 12, W, H], fill=NAVY)
    t = sc['title']
    d.text(((W - d.textlength(t, font=F_H1)) / 2, 210), t, font=F_H1, fill=INK)
    sub = '零售企业客户 / 商品 / 订单 / 退款数据治理'
    d.text(((W - d.textlength(sub, font=F_H2)) / 2, 275), sub, font=F_H2, fill=ACCENT)
    for i, line in enumerate(['题目 A｜企业数据资产目录与质量巡检助手',
                              '马心雨　202364101',
                              '2026 年 12 月 11 日']):
        d.text(((W - d.textlength(line, font=F_BODY)) / 2, 380 + i * 44), line, font=F_BODY, fill=GREY)
    subtitle(d, sc['narration'])
    return img


def scene_bullets(no, total, sc):
    img, d = base_frame(no, total, sc['title'])
    y = 118
    for item in sc['lines']:
        d.ellipse([56, y + 10, 66, y + 20], fill=ACCENT)
        for k, ln in enumerate(wrap(item, F_BODY, W - 200, d)):
            d.text((84, y + k * 34), ln, font=F_BODY, fill=INK)
            if k == 0:
                y += 34
            else:
                y += 34
        y += 20
    subtitle(d, sc['narration'])
    return img


def scene_table(no, total, sc):
    img, d = base_frame(no, total, sc['title'])
    cols, rows, widths = sc['cols'], sc['rows'], sc['widths']
    x0, y0 = 56, 116
    d.rectangle([x0, y0, x0 + sum(widths), y0 + 40], fill=(232, 238, 245))
    x = x0
    for c, w in zip(cols, widths):
        d.text((x + 10, y0 + 9), c, font=F_SM, fill=ACCENT)
        x += w
    y = y0 + 40
    for r in rows:
        x = x0
        for i, (v, w) in enumerate(zip(r, widths)):
            d.text((x + 10, y + 9), str(v), font=F_BODY, fill=INK)
            x += w
        d.line([x0, y + 38, x0 + sum(widths), y + 38], fill=LINE)
        y += 38
    if sc.get('note'):
        d.text((x0, y + 16), sc['note'], font=F_SM, fill=GREY)
    subtitle(d, sc['narration'])
    return img


def scene_image(no, total, sc):
    img, d = base_frame(no, total, sc['title'])
    path = sc['img']
    im = Image.open(path)
    maxw, maxh = W - 140, 380
    r = min(maxw / im.width, maxh / im.height)
    im = im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)
    img.paste(im, ((W - im.width) // 2, 104))
    if sc.get('caption'):
        d.text((56, 104 + im.height + 12), sc['caption'], font=F_SM, fill=GREY)
    subtitle(d, sc['narration'])
    return img


def scene_term(no, total, sc):
    img, d = base_frame(no, total, sc['title'])
    d.rectangle([48, 100, W - 48, 560], fill=(30, 36, 46))
    d.rectangle([48, 100, W - 48, 130], fill=(44, 52, 64))
    for i, c in enumerate([(232, 96, 92), (232, 180, 88), (110, 190, 120)]):
        d.ellipse([62 + i * 22, 109, 74 + i * 22, 121], fill=c)
    d.text((140, 108), 'PowerShell　qa_engine.py', font=F_SM, fill=(190, 200, 210))
    y = 144
    for ln in sc['lines']:
        color = (140, 200, 150) if ln.startswith('>') else (226, 232, 240)
        if ln.startswith('总质量分') or '检出率' in ln:
            color = (250, 210, 120)
        d.text((66, y), ln, font=F_MONO, fill=color)
        y += 26
    subtitle(d, sc['narration'])
    return img


def scene_end(no, total, sc):
    img = Image.new('RGB', (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 12], fill=NAVY)
    d.rectangle([0, H - 12, W, H], fill=NAVY)
    t = '结论与交付'
    d.text(((W - d.textlength(t, font=F_BIG)) / 2, 150), t, font=F_BIG, fill=INK)
    y = 240
    for ln in sc['lines']:
        for k, seg in enumerate(wrap(ln, F_BODY, W - 260, d)):
            d.text((130, y), seg, font=F_BODY, fill=INK)
            y += 34
        y += 14
    d.text((130, H - 170), '交付：01_数据 / 02_分析 / 03_应用 / 04_报告 / 05_演示 / 06_过程', font=F_SM, fill=GREY)
    subtitle(d, sc['narration'])
    return img


RENDER = {'cover': scene_cover, 'bullets': scene_bullets, 'table': scene_table,
          'image': scene_image, 'term': scene_term, 'end': scene_end}

# ---------------- 场景脚本 ----------------
with open(os.path.join(OUT, 'v1_00_运行输出.txt'), encoding='utf-8') as f:
    runlines = f.read().split('\n')
rule_lines = [ln.rstrip() for ln in runlines[:24] if ln.strip()]
term_lines = ['> python 02_分析/计算脚本/qa_engine.py --version v1',
              '读取原始数据：orders=25997  customers=2500  products=400',
              f'执行规则：{len(rule_lines) - 1} 条（六维度，逐条落 CSV）',
              ''] + rule_lines + ['', '总质量分(三张主表行数加权) = 90.22']

SCENES = [
    dict(kind='cover', title='企业数据资产目录与质量巡检',
         narration='本视频演示题目 A：企业数据资产目录与质量巡检助手。作者马心雨，学号 202364101。'
                   '下面按数据盘点、规则巡检、质量评分、变更响应四步，展示真实运行过程与结论。'),

    dict(kind='bullets', title='一、问题背景：三张表，三套口径',
         lines=['客户在 CRM、商品在商品中心、订单在交易系统，三套系统各自建设，字段命名与取值都不统一。',
                '订单表 25,997 行只有 18,000 个订单号，6,435 个订单含多行明细，把行当订单会多算 44%。',
                '渠道有 7 种写法、日期有 5 种写法，报表每月靠手工对数，一次对不上要两天。'],
         narration='企业有三套系统：客户在 CRM，商品在商品中心，订单在交易系统。三套系统各自建设，字段命名和取值都不统一。'
                   '最典型的坑是订单表：两万五千九百九十七行，只有一万八千个订单号，把它当订单数会多算百分之四十四。'),

    dict(kind='table', title='二、盘点：粒度、候选键与关系',
         cols=['表', '行数', '字段', '候选键', '粒度'],
         widths=[190, 120, 90, 230, 380],
         rows=[['products', '400', '8', 'product_id', '一行一个 SKU'],
               ['customers', '2,500', '9', 'customer_id', '一行一个客户'],
               ['orders', '25,997', '14', 'order_id + line_no', '一行一个订单行'],
               ['refunds', '200', '6', 'refund_id', '一行一笔退款'],
               ['customers_v2', '2,500', '11', 'customer_id', '新增 2 个字段']],
         note='关系：商品、客户 1→n 订单行；订单行 1→n 退款（挂靠键为二元组，不是订单号）',
         narration='第一步定粒度。订单表的主键必须是订单号加行号的二元组，退款表也挂在这个二元组上，'
                   '而不是挂订单号，否则一笔退款摊到整张订单上，超退根本查不出来。'),

    dict(kind='image', title='三、人工基准：40 行逐行标注',
         img=os.path.join(PROC, '截图7_人工台账_40行.png'),
         caption='40 行 × 6 类问题逐行判定，11 行有问题、合计 12 个问题条数；红色为判定「有问题」的行',
         narration='第二步做人工基准。按随机种子 20261015 抽 40 行，在表里逐行逐列判定六类问题。'
                   '结果是 11 行有问题、合计 12 个问题条数，其中第 5668 行同时命中孤儿外键和格式不一致两类。'),

    dict(kind='term', title='四、规则化：30 条规则全量巡检',
         lines=term_lines,
         narration='第三步把判断写成规则。共 30 条规则，覆盖六个维度，逐条输出命中数和证据行号。'
                   '这里显示的是订单表 23 条规则的命中情况，一致性维度的「下单早于注册」命中 5,673 行，是最大的一类。'),

    dict(kind='table', title='五、对账：手算、工具、报告三方对齐',
         cols=['对账项', '数值', '说明'],
         widths=[340, 140, 560],
         rows=[['人工台账问题条数', '12', '40 行 × 6 类，逐行标注'],
               ['机器命中问题条数', '12', '六类口径，落在同一 40 行样本内'],
               ['双方一致条数', '12', '逐条定位到源表行号'],
               ['机器漏报', '0', '无'],
               ['机器误报', '0', '无'],
               ['检出率 / 误报率', '100% / 0%', '仅对该样本成立，不外推全表']],
         note='口径：只比较六类问题；一致性/及时性的扩展规则不计入，避免口径外命中被误判为误报',
         narration='第四步对账。人工 12 条，机器 12 条，完全一致，漏报 0、误报 0。'
                   '这里要说明口径：只比六类问题、只在 40 行样本内比，否则样本外的新发现会被误算成误报。'),

    dict(kind='image', title='六、质量分：六维度加权，三表合计 90.22',
         img=os.path.join(FIG, '图1_按质量维度的得分对比.png'),
         caption='维度得分 = 100 ×（1 − 维度违规行数 ÷ 表行数），维度内按行去重；表分按适用维度加权',
         narration='第五步算分。订单表 89.46、客户表 97.03、商品表 96.91，按行数加权合计 90.22。'
                   '六个维度里一致性最弱，只有 73.72，主因就是刚才那 5,673 行下单早于注册。'),

    dict(kind='table', title='七、敏感性：换权重，结论不变',
         cols=['方案', '三表总分', '变化', '结论'],
         widths=[300, 170, 130, 440],
         rows=[['基准权重', '90.22', '—', '—'],
               ['一致性 +10pp', '88.45', '-1.77', '结论不变'],
               ['一致性 -10pp', '91.98', '+1.77', '结论不变'],
               ['完整性 ±10pp', '90.41 / 90.01', '±0.20', '最不敏感'],
               ['全部 12 种方案', '88.45 ~ 91.98', '极差 3.53', '订单表最差、一致性最弱均不变']],
         note='其余维度按原比例缩放到合计 1；任一行可按「权重 × 维度得分」手工复算',
         narration='权重是主观的，所以做敏感性分析：单一维度上下调 10 个百分点，共 12 种方案。'
                   '总分在 88.45 到 91.98 之间，极差 3.53 分，结论「订单表最差、一致性最弱」在全部方案下都不变。'),

    dict(kind='table', title='八、整改建议：按业务影响排序',
         cols=['建议', '涉及行数', '总分', '责任方'],
         widths=[360, 160, 200, 300],
         rows=[['① 先定性注册日期口径', '5,673', '90.22 → 93.91', '会员中心'],
               ['② 格式与枚举前移到入口', '2,914', '90.22 → 92.16', '交易系统 / 商品 / 客户'],
               ['③ 治理订单金额链路', '2,120', '90.22 → 91.16', '交易系统 / 财务'],
               ['三项合计', '—', '90.22 → 96.93', '—']],
         note='估算口径：该组规则命中行全部归零后重算质量分，不含整改过程新增错误',
         narration='第六步给建议，按业务影响排序。先定性注册日期到底是口径问题还是数据错误，修好可加 3.69 分；'
                   '再把格式校验前移到入口，加 1.94；最后治金额链路。三项做完总分可达 96.93。'),

    dict(kind='table', title='九、变更响应：总分没变，结构变了',
         cols=['表', 'v1', 'v2', '变化', '原因'],
         widths=[170, 110, 110, 120, 560],
         rows=[['orders', '89.46', '90.58', '+1.12', '渠道映射后有效性 86.31 → 91.91'],
               ['customers', '97.03', '85.05', '-11.98', '新增 prefer_channel 35.92% 为空'],
               ['products', '96.91', '96.91', '0.00', '无变化'],
               ['refunds', '—', '95.88', '新增', '15 行孤儿、10 行负金额、5 行超退'],
               ['三表合计', '90.22', '90.19', '-0.03', '两表涨跌相抵，只看总分会漏掉风险']],
         narration='第七步响应变更单。新增退款表、客户表两个字段、渠道改名，重跑后总分几乎不变：90.22 到 90.19。'
                   '但客户表从 97.03 掉到 85.05，因为新字段三成六为空。只看总分会完全错过这次变更的真实风险。'),

    dict(kind='bullets', title='十、资产目录：离线可用、可检索、可追溯',
         lines=['单文件 HTML，双击即开，不联网、不依赖 CDN，断网功能完整。',
                '七个章节：资产总览、资产目录、质量规则、对账、质量分、血缘、v1→v2 变更。',
                '资产目录含 31 个字段 × 9 项属性，可按表名、字段名、业务含义检索；血缘图标注关联键与断点风险。',
                '每个结论都能回到 02_分析/中间结果 的 CSV，按行号复核。'],
         narration='最后是资产目录工具。单文件 HTML，双击即开，断网也能用。七个章节覆盖资产、规则、对账、评分、血缘和变更，'
                   '每个数字都能回到中间结果 CSV 按行号复核。以上为本作业的全部内容。'),

    dict(kind='end', title='结论与交付',
         lines=['订单表是最需要治理的对象，一致性维度最弱，主因是跨表口径冲突而非单字段错误。',
                '把判断写成 30 条规则后，人工与机器在 40 行样本上完全对齐，差异可逐条定位。',
                '变更后总分几乎不变，但客户表下跌 11.98 分——结构比总分更值得盯。'],
         narration='总结三句话：订单表最需要治理；规则化之后人工与机器可以完全对齐；变更后的风险藏在分表结构里，而不是总分里。谢谢观看。'),
]


# ---------------- 语音 ----------------
def tts(text, path):
    eng = pyttsx3.init()
    eng.setProperty('voice', 'HKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Speech\\Voices\\Tokens\\TTS_MS_ZH-CN_HUIHUI_11.0')
    eng.setProperty('rate', 168)
    eng.setProperty('volume', 1.0)
    eng.save_to_file(text, path)
    eng.runAndWait()
    eng.stop()


def wav_dur(path):
    with wave.open(path, 'rb') as w:
        return w.getnframes() / float(w.getframerate())


print('生成旁白...')
audios = []
for i, sc in enumerate(SCENES):
    p = os.path.join(TMP, f'a{i:02d}.wav')
    if not os.path.exists(p):
        tts(sc['narration'], p)
    dur = wav_dur(p)
    sc['dur'] = max(dur + 0.9, 5.0)
    audios.append(p)
    print(f'  场景{i + 1}: {dur:.1f}s -> {sc["dur"]:.1f}s')

# 合并音频
with wave.open(audios[0], 'rb') as w0:
    params = w0.getparams()
out_wav = os.path.join(TMP, 'narration.wav')
with wave.open(out_wav, 'wb') as out:
    out.setparams(params)
    silence = b'\x00' * params.sampwidth
    for i, p in enumerate(audios):
        with wave.open(p, 'rb') as w:
            frames = w.readframes(w.getnframes())
        out.writeframes(frames)
        gap = int(params.framerate * 0.55)
        out.writeframes(silence * gap * params.nchannels)

# ---------------- 视频 ----------------
ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
mp4 = os.path.join(DEMO, '演示视频.mp4')
cmd = [ffmpeg, '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
       '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
       '-i', out_wav,
       '-c:v', 'libx264', '-preset', 'medium', '-crf', '21',
       '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '128k',
       '-shortest', '-movflags', '+faststart', mp4]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL)

print('渲染帧...')
total_dur = 0
for i, sc in enumerate(SCENES):
    frame = RENDER[sc['kind']](i + 1, len(SCENES), sc)
    n = int(round(sc['dur'] * FPS))
    total_dur += n / FPS
    buf = frame.tobytes()
    for _ in range(n):
        proc.stdin.write(buf)
    print(f'  场景{i + 1}  {n} 帧  累计 {total_dur:.1f}s')

proc.stdin.close()
proc.wait()
print('视频完成:', mp4, '时长约', round(total_dur, 1), '秒')

# ---------------- 旁白稿 ----------------
md = ['# 演示视频旁白稿', '', f'- 作者：{TAG}', '- 用途：视频配音逐字稿；若需本人重新配音，直接按本稿朗读即可，'
      '各段之间留 0.5 秒停顿。', '', f'- 总时长约 {round(total_dur / 60, 1)} 分钟', '']
for i, sc in enumerate(SCENES):
    md.append(f'## 场景 {i + 1}｜{sc["title"]}（约 {sc["dur"]:.0f} 秒）')
    md.append('')
    md.append(f'> {sc["narration"]}')
    md.append('')
with open(os.path.join(DEMO, '旁白稿.md'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(md))
print('旁白稿已写入')
