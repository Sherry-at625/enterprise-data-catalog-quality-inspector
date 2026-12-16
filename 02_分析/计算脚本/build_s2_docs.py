# -*- coding: utf-8 -*-
"""
S2/S3 产物：数据字典（31 字段 × 模板 9 项属性）、质量规则清单、v1→v2 差异表与被推翻结论
作者：马心雨  学号：202364101
"""
import os, json
import pandas as pd
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(BASE, '01_数据', '原始数据')
ANA = os.path.join(BASE, '02_分析')
OUT = os.path.join(ANA, '中间结果')
os.makedirs(ANA, exist_ok=True)

o = pd.read_csv(os.path.join(RAW, 'orders.csv'), dtype=str, keep_default_na=False, na_values=[''])
c = pd.read_csv(os.path.join(RAW, 'customers.csv'), dtype=str, keep_default_na=False, na_values=[''])
p = pd.read_csv(os.path.join(RAW, 'products.csv'), dtype=str, keep_default_na=False, na_values=[''])
r = pd.read_csv(os.path.join(RAW, 'refunds.csv'), dtype=str, keep_default_na=False, na_values=[''])
cv = pd.read_csv(os.path.join(RAW, 'customers_v2.csv'), dtype=str, keep_default_na=False, na_values=[''])

SRC = {'products': '商品中心', 'customers': 'CRM', 'orders': '交易系统', 'refunds': '交易系统'}
OWNER = {'products': '商品部-商品运营组', 'customers': '会员中心-客户运营组',
         'orders': '交易系统开发组', 'refunds': '财务部-结算组'}
FREQ = {'products': '每日全量快照', 'customers': '每日增量', 'orders': '准实时（5 分钟）', 'refunds': '每日增量'}


def vals(df, col, top=8):
    vc = df[col].value_counts(dropna=True)
    s = '、'.join(f'{v}({n})' for v, n in vc.head(top).items())
    if len(vc) > top:
        s += f' 等共 {len(vc)} 种'
    return s


def rng(df, col):
    s = pd.to_numeric(df[col], errors='coerce')
    return f'实测 {s.min():.2f} ~ {s.max():.2f}'


D = [
    # 表, 字段, 业务含义, 数据类型, 是否必填, 取值范围或约束, 敏感级别, 判断依据
    ('products', 'product_id', '商品编号，商品中心分配的 SKU 唯一标识', '文本', '是',
     'P0001—P0400 形式，共 400 个、无重复；不含 P9999（订单表出现的无效编码）', '低',
     '唯一性检验：400 行 400 个唯一值；订单表出现 P9999 515 行，在商品表无对应记录'),
    ('products', 'product_name', '商品名称，面向顾客的展示名', '文本', '是', '非空，中英文混合自由文本', '低',
     '空值检验 0 行；抽样见「静音落地扇」等'),
    ('products', 'category', '商品所属品类，商品中心口径未做标准化', '文本', '是',
     '标准 8 类：家用电器、家居纺织、个护清洁、运动户外、文具办公、食品饮料、数码配件、厨房用品；'
     '原始 22 种写法中含尾空格 6 种、英文别名 8 种', '低',
     '枚举取值清单：原始 22 种 → 去空格并合并英文别名后 8 种；R14 命中 34 行'),
    ('products', 'unit_price', '商品标准售价（元/件，不含税），用于价格带分析', '数值', '是',
     '元，实测 9.90 ~ 3999.00；与订单成交单价的对照基准', '低',
     '数值分布与非正检查：0 行非正；订单表 25,480 行成交价与标准价不同，说明促销普遍'),
    ('products', 'cost_price', '商品标准成本价（元/件），用于毛利测算', '数值', '是',
     '元，实测 5.20 ~ 2400.00；用于补齐订单表缺失成本', '中',
     '数值分布；空值 0 行。订单表 cost_amount 缺失 1,327 行时按本字段 × 数量估算，已标注为估算值'),
    ('products', 'status', '商品销售状态', '文本', '是', '在售(322)、停售(44)、缺货(34)', '低',
     '枚举取值清单，3 种取值无非法写法'),
    ('products', 'created_at', '商品建档日期', '日期', '是', 'YYYY-MM-DD，实测 2023-01-05 ~ 2024-11-30', '低',
     '日期写法检验：400 行全部为 ISO 写法'),
    ('products', 'updated_at', '商品资料最近更新日期', '日期', '是', 'YYYY-MM-DD，应 ≥ created_at', '低',
     '日期写法检验全部 ISO；与 created_at 比较无不合理倒挂'),
    ('customers', 'customer_id', '客户编号，CRM 分配的唯一标识', '文本', '是', 'C00001—C02500 形式，2,500 个无重复', '中',
     '唯一性检验 0 重复；订单表存在 C99999（277 行）在客户表无对应记录'),
    ('customers', 'customer_name', '客户姓名，虚构脱敏值', '文本', '是', '中文姓名，非空', '高',
     '空值检验 0 行；本字段为个人信息，分析中不做外显'),
    ('customers', 'gender', '性别', '文本', '否', '男(1214)、女(1244)、未知(42)', '中',
     '枚举取值清单，3 种取值；「未知」为合法缺省，不作异常'),
    ('customers', 'phone', '手机号', '文本', '否', '11 位数字；实测 2,309 行 11 位、77 行仅 10 位', '高',
     '位数检验 R15 命中 77 行；缺失 114 行（4.56%），空值不做填补'),
    ('customers', 'email', '电子邮箱', '文本', '否', '基本邮箱形态（需含 @）；缺失 716 行（28.64%），另有 55 行缺 @', '高',
     '格式检验 R16 命中 55 行；缺失率高，报表中不可作为触达率分母'),
    ('customers', 'city', '常驻城市', '文本', '否', '10 个城市：上海、杭州、南京、苏州、宁波、无锡、常州、嘉兴、合肥、温州；缺失 61 行', '中',
     '枚举取值清单；缺失 2.44%'),
    ('customers', 'register_date', '会员注册日期，CRM 未统一格式', '日期', '是',
     '5 种写法（YYYY-MM-DD / YYYY/M/D / YYYY.M.D / YYYY年M月D日 / DD/MM/YYYY）；实测 2023-01-02 ~ 2026-10-31', '中',
     '日期写法分布（1,817 + 297 + 210 + 105 + 71 行）；与订单日期比较发现 5,673 行订单早于注册日'),
    ('customers', 'member_level', '会员等级', '文本', '否', '普通(624)、银卡(605)、金卡(639)、铂金(632)', '中',
     '枚举取值清单，4 种取值'),
    ('customers', 'birthday', '客户生日，用于生日营销', '日期', '否',
     '5 种写法，实测 1940-01-01 ~ 2007-12-31；缺失 109 行', '高',
     '日期写法分布；缺失 4.36%。生日属个人信息，分析中仅按年代分组'),
    ('orders', 'order_id', '订单号，业务上一次下单的唯一标识；同一号码可对应多行明细', '文本', '是',
     'O + 年份 + 序号；18,000 个唯一订单号，单号最多 4 行', '低',
     '唯一性检验：25,997 行仅 18,000 个 order_id，6,435 个多行订单；业务方「一单一条」说法被推翻'),
    ('orders', 'line_no', '订单行号，订单内明细序号，从 1 开始', '整数', '是', '1—3；与 order_id 组合定位 25,747 行', '低',
     '唯一性检验：(order_id,line_no) 唯一值 25,747，比行数少 250 行 → 250 行真实重复'),
    ('orders', 'order_date', '下单业务日期（客户成交日），不含时分秒', '日期', '是',
     '5 种写法，实测 2025-01-01 ~ 2027-06-28（含 192 行晚于巡检基准日）', '低',
     '日期写法分布 R13 命中 792 行；未来日期 192 行需业务确认'),
    ('orders', 'customer_id', '下单客户编号，关联 CRM 客户主数据', '文本', '否',
     'C00001—C02500；缺失 1,020 行（3.92%）视为游客订单', '中',
     '缺失率统计；孤儿检验 R21 命中 277 行（全部为 C99999）'),
    ('orders', 'product_id', '下单商品编号，关联商品主数据', '文本', '是',
     'P0001—P0400；非法值 P9999 共 515 行', '低',
     '孤儿检验 R20 命中 515 行，全部为 P9999'),
    ('orders', 'quantity', '购买件数（件），正整数', '整数', '是', '正常 1—5；异常 -1(255 行) 与 0(267 行)', '低',
     '取值分布 R07 命中 522 行；负数与 0 不能参与金额计算'),
    ('orders', 'unit_price', '该订单行的成交单价（元/件），含运费、不含税；受促销影响', '数值', '是',
     '实测 -3272.56 ~ 3292.37；非正 265 行', '低',
     '数值分布 R10 命中 265 行；与商品标准价对照，25,480 行不同属促销而非错误'),
    ('orders', 'discount_rate', '折扣率（小数），0.10 表示打九折，客户支付原价的 90%', '数值', '是',
     '合法 [0,1]；实测 0 ~ 1.5，越界 410 行（全部为 1.5）', '低',
     '取值分布 R08 命中 410 行；0 表示无折扣，属合法取值'),
    ('orders', 'pay_amount', '客户实付金额（元）= 成交单价 × 数量 × (1 - 折扣率)，运费已含、税未含', '数值', '是',
     '实测 -13458.50 ~ 16232.10；非正 1,176 行；勾稽不符 395 行', '中',
     '金额勾稽 R17 命中 395 行；负金额 1,176 行在各状态均匀分布，判定为录入缺陷而非退款冲抵'),
    ('orders', 'cost_amount', '该订单行商品成本金额（元）= 商品成本价 × 数量，系统自动带出', '数值', '否',
     '实测 -5996.00 ~ 12060.72；缺失 1,327 行（5.10%）；非正 494 行；大于实付 1,129 行', '中',
     '缺失率与勾稽检验；业务方称「不会空」的说法被数据推翻；缺失值按商品标准成本价补算并标注'),
    ('orders', 'channel', '销售渠道，交易系统记录的来源口径', '文本', '是',
     '标准 4 值：线上、线下、小程序、电商；原始 7 种写法（含「线上商城」「OFFLINE」「小程序 」尾空格）', '低',
     '枚举取值清单：原始 7 种、去空格 6 种、按变更单映射后 4 种；R12 命中 1,587 行'),
    ('orders', 'store_id', '线下成交门店编号；线上渠道无门店故为空', '文本', '否',
     'S01—S06；非法值 S99 共 176 行；缺失 18,153 行（69.83%，线上订单正常为空）', '低',
     '门店×渠道交叉表：线下/OFFLINE 100% 有门店，线上类渠道出现 176 行 S99 → 判定非法门店号'),
    ('orders', 'order_status', '订单状态', '文本', '是',
     '已完成(21,266)、已退款(2,030)、待支付(1,375)、已取消(1,326)', '低',
     '枚举取值清单 4 种；四种状态均存在实付>0 的记录 → 系统在下单即锁定金额，报表须按业务规则过滤'),
    ('orders', 'created_at', '记录创建时间戳（精确到秒），应不早于下单日期', '日期时间', '是',
     'YYYY-MM-DD HH:MM:SS，实测 2024-12-30 ~ 2027-06-28', '低',
     '时间倒挂 R23 命中 282 行；晚于基准日 195 行'),
]

dic = pd.DataFrame(D, columns=['表名', '字段名', '业务含义', '数据类型', '是否必填',
                               '取值范围或约束', '敏感级别', '判断依据'])
dic.insert(6, '来源系统', dic['表名'].map(SRC))
dic.insert(7, '责任人', dic['表名'].map(OWNER))
dic.insert(8, '更新频率', dic['表名'].map(FREQ))
dic.to_csv(os.path.join(ANA, '数据字典.csv'), index=False, encoding='utf-8-sig')
print('数据字典字段数', len(dic))

# ---------- v2 新增字段（变更单变更二） ----------
new2 = pd.DataFrame([
    ['customers', 'is_blacklist', '是否黑名单客户，用于风控与营销排除', '文本', '是', '是(68)、否(2,432)',
     'CRM', '会员中心-客户运营组', '每日增量', '高', '枚举取值清单 2 种；无空值、无非法写法，R26 命中 0 行'],
    ['customers', 'prefer_channel', '客户偏好渠道，按最近 12 个月成交渠道统计', '文本', '否',
     '线上(400)、线下(405)、小程序(400)、电商(397)；空值 898 行（35.92%）',
     'CRM', '会员中心-客户运营组', '每月重算', '中',
     '枚举取值清单；空值率 35.92%，R24 命中 898 行；新字段上线即大面积缺失，已纳入巡检'],
], columns=dic.columns)
new2.to_csv(os.path.join(ANA, '数据字典_v2新增字段.csv'), index=False, encoding='utf-8-sig')

# ---------- 质量规则清单 ----------
r1 = pd.read_csv(os.path.join(OUT, 'v1_21_巡检结果.csv'))
r2 = pd.read_csv(os.path.join(OUT, 'v2_21_巡检结果.csv'))
rules = pd.concat([r1.assign(生效版本='v1（S2）'), r2[r2['规则编号'].isin(
    set(r2['规则编号']) - set(r1['规则编号']))].assign(生效版本='v2（S3 变更新增）')])
cols = ['规则编号', '生效版本', '数据质量维度', '表', '规则名称', '判定条件', '问题类型归属',
        '严重级别', '命中记录数', '校验基数', '命中率%', '证据行号(前5)', '证据摘要']
rules[cols].to_csv(os.path.join(ANA, '质量规则清单.csv'), index=False, encoding='utf-8-sig')
print('规则数', len(rules), '维度', rules['数据质量维度'].nunique())

# ---------- v1 → v2 差异表 ----------
m1 = dict(zip(r1['规则编号'], r1['命中记录数']))
m2 = dict(zip(r2['规则编号'], r2['命中记录数']))
allids = list(r1['规则编号']) + [x for x in r2['规则编号'] if x not in set(r1['规则编号'])]
names = dict(zip(pd.concat([r1, r2])['规则编号'], pd.concat([r1, r2])['规则名称']))
dims = dict(zip(pd.concat([r1, r2])['规则编号'], pd.concat([r1, r2])['数据质量维度']))
reason = {
    'R12': '变更三：渠道旧写法按 channel_map 映射后再巡检，命中由 1,587 降为 0；属口径统一，不代表源系统已无旧值',
    'R24': '变更二：客户表新增 prefer_channel，35.92% 为空，新增缺失类问题',
    'R25': '变更二：新增字段枚举校验，首轮无非法取值',
    'R26': '变更二：新增 is_blacklist 枚举校验，无非法取值',
    'R27': '变更一：新增退款表，出现 10 行负金额退款',
    'R28': '变更一：新增退款金额与订单行实付勾稽，5 行超退',
    'R29': '变更一：新增退款表参照完整性，15 行无法落到订单行',
    'R30': '变更一：新增退款日期与下单日期时序约束，1 行倒挂',
}
rows = []
for rid in allids:
    a, b = m1.get(rid, None), m2.get(rid, None)
    if a is None:
        note = reason.get(rid, 'v2 新增规则')
    elif b is None:
        note = 'v2 未执行'
    elif a != b:
        note = reason.get(rid, f'命中数由 {a} 变为 {b}')
    else:
        note = '无变化'
    rows.append({'规则编号': rid, '规则名称': names.get(rid), '维度': dims.get(rid),
                 'v1 命中': a, 'v2 命中': b,
                 '变化': (b - a) if (a is not None and b is not None) else None,
                 '变化原因': note})
diff = pd.DataFrame(rows)
diff.to_csv(os.path.join(OUT, '28_v1_v2_规则命中差异.csv'), index=False, encoding='utf-8-sig')

t1 = pd.read_csv(os.path.join(OUT, 'v1_24_质量分_表.csv'))
t2 = pd.read_csv(os.path.join(OUT, 'v2_24_质量分_表.csv'))
sd = t1[['表', '表行数', '表质量分']].rename(columns={'表质量分': 'v1 表质量分'}).merge(
    t2[['表', '表质量分']].rename(columns={'表质量分': 'v2 表质量分'}), on='表', how='outer')
sd['变化'] = (sd['v2 表质量分'] - sd['v1 表质量分']).round(2)
sd.to_csv(os.path.join(OUT, '29_v1_v2_质量分差异.csv'), index=False, encoding='utf-8-sig')

# ---------- 被推翻的历史结论 ----------
# 分数一律从质量分表实时读取，避免脚本里硬编码与最终结果脱节
c_v1 = float(t1.loc[t1['表'] == 'customers', '表质量分'].iloc[0])
c_v2 = float(t2.loc[t2['表'] == 'customers', '表质量分'].iloc[0])
sd1 = pd.read_csv(os.path.join(OUT, 'v1_23_质量分_维度.csv'))
sd2 = pd.read_csv(os.path.join(OUT, 'v2_23_质量分_维度.csv'))


def dimscore(df, tb, dm):
    s = df[(df['表'] == tb) & (df['维度'] == dm)]
    return float(s['维度得分'].iloc[0]) if len(s) else float('nan')


e1 = dimscore(sd1, 'orders', '有效性')
e2 = dimscore(sd2, 'orders', '有效性')

over_turned = pd.DataFrame([
    ['客户表字段完整、无需治理', f'客户表 {c_v1:.2f} 分，仅少量格式问题',
     f'v2 客户表降至 {c_v2:.2f} 分：新增 prefer_channel 35.92% 为空',
     'v1 只看了原有 9 个字段，未把新字段纳入完整性口径；新字段上线即带大面积缺失，结论被推翻并新增 R24'],
    ['渠道问题 = 1,587 行不规范写法', '有效性维度命中 1,587 行',
     f'v2 同规则命中 0 行，但订单表有效性维度得分仅由 {e1:.2f} 升至 {e2:.2f}',
     '赋值前把「映射完成」误读为「问题消失」；映射只统一了表达，源系统仍持续产出旧写法，需在入口做校验'],
    ['订单表问题集中在字段级，跨表一致性可后置处理', 'v1 已发现 R19 命中 5,673 行但未纳入整改优先级',
     'v2 增加退款表后，退款无法关联订单行 15 行、超退 5 行，说明跨表一致性同样是主线',
     '退款表接入后暴露订单行键不稳定（P9999/C99999/重复行），跨表血缘必须先于结算类应用建设'],
    ['退款是订单状态的附属信息，不需要单独建表治理', 'v1 仅有 order_status=已退款 2,030 行',
     'v2 退款明细 200 行中 15 行无法关联、10 行负金额、5 行超退，与订单状态口径不一致',
     '订单状态与实际退款流水不是一一对应，必须建独立退款表并做双向核对'],
], columns=['原结论', 'v1 依据', 'v2 事实', '推翻原因与后续动作'])
over_turned.to_csv(os.path.join(OUT, '30_被推翻的历史结论.csv'), index=False, encoding='utf-8-sig')

# ---------- 主要问题清单（按表，可直接定位行号） ----------
prob = []
for _, rr in rules.iterrows():
    if rr['命中记录数'] > 0:
        prob.append({'表': rr['表'], '规则编号': rr['规则编号'], '问题': rr['规则名称'],
                     '维度': rr['数据质量维度'], '命中行数': rr['命中记录数'],
                     '占该表%': round(rr['命中记录数'] / rr['校验基数'] * 100, 2),
                     '证据行号示例': rr['证据行号(前5)'], '严重级别': rr['严重级别'],
                     '可定位字段': rr['判定条件']})
pr = pd.DataFrame(prob).sort_values(['表', '命中行数'], ascending=[True, False])
pr.to_csv(os.path.join(OUT, '31_主要问题清单.csv'), index=False, encoding='utf-8-sig')
print('问题条目', len(pr))
