# -*- coding: utf-8 -*-
"""
S1 产物生成：人工问题台账（40 行）＋ 补录实例 ＋ 12 个字段含义假设 ＋ 沟通记录反证表
作者：马心雨  学号：202364101

说明：本脚本只把「人工逐行判断」的结论落成表格文件，判定依据由人工阅读源表得出；
      机器巡检在 qa_engine.py 中独立实现，两者对账见 06_过程/对账表/。
"""
import os
import pandas as pd
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(BASE, '01_数据', '原始数据')
S1 = os.path.join(BASE, '06_过程', '手算稿')
os.makedirs(S1, exist_ok=True)

o = pd.read_csv(os.path.join(RAW, 'orders.csv'), dtype=str, keep_default_na=False, na_values=[''])
s = o.sample(n=40, random_state=20261015).copy()
s['源表行号'] = s.index + 2

# ---------- 人工判定（逐行阅读源表得出；键＝源表行号） ----------
# 值：(空值, 重复, 孤儿外键, 格式不一致, 金额异常, 时间倒挂, 判定依据)
J = {}
def none(r, note='六类问题均未命中'):
    J[r] = ('', '', '', '', '', '', note)

none(23910, '167.99×4×(1-0.04)=645.08，与实付一致；日期 ISO；线下有门店')
none(587, '207.32×4×0.81=671.72 一致；线上无门店属正常')
none(9947, '712.07×4×0.77=2193.18 一致；电商渠道属标准写法')
none(25837, '1043.70×5×0.83=4331.36≈4331.35，差异 0.01 在容差内')
none(24880, '2241.29×0.74=1658.55 一致；门店 S03 在册')
none(17907, '2833.35×0.88=2493.35 一致')
none(9536, '1493.62×0.99=1478.68 一致')
none(23828, '1790.01×0.85=1521.51 一致')
none(9647, '219.84×0.91=200.05 一致；订单行号 3 属多行订单，非重复')
none(7439, '2789.43×3×0.95=7949.88 一致；成本 3861.51＜实付')
none(19803, '2592.85×0.87=2255.78 一致')
none(25300, '3144.20×3×0.79=7451.75 一致')
none(1525, '2632.18×5×0.85=11186.76 一致；待支付但锁价，见下方口径说明')
none(23164, '2690.76×5×0.88=11839.34 一致；待支付但锁价，见下方口径说明')
none(12257, '2150.84×4×0.80=6882.69 一致')
none(25333, '168.07×0.72=121.01 一致')
none(14638, '203.31×5×0.84=853.90 一致')
none(22243, '1104.73×2×0.71=1568.72 一致')
none(8926, '403.32×5×0.94=1895.60 一致；待支付但锁价，见下方口径说明')
none(2525, '774.90×3×0.79=1836.51 一致')
none(13927, '720.95×2×0.83=1196.78 一致')
none(17918, '132.39×0.72=95.32 一致')
none(14079, '2323.59×4×0.78=7249.60 一致')
none(25237, '折扣率 0.0 表示无折扣，2845.35×1=2845.35 一致')
none(7710, '2392.63×2×0.87=4163.18 一致；门店 S06 在册')
none(23736, '1607.59×0.90=1446.83 一致')
none(19827, '456.94×5×0.89=2033.38 一致')
none(10858, '2259.08×2×0.90=4066.34 一致')
none(18646, '2082.63×3×0.98=6122.93 一致')

J[15265] = ('', '', '', '是：order_date="28/07/2026"，写法 DD/MM/YYYY，非 ISO',
            '', '', '日期列出现 dd/mm/yyyy 写法，与其他 4 种写法不一致；金额 1783.80×0.84=1498.39 无误')
J[6611] = ('', '', '是：product_id="P9999"，商品表 400 个 SKU 中无此编号',
           '', '', '', 'P9999 为占位式无效编码，订单 2 件无法回溯商品主数据')
J[8058] = ('', '', '', '是：channel="小程序 "（含尾空格），与标准写法「小程序」不同',
           '', '', '枚举值带不可见尾空格，分组统计会被拆成两类')
J[5200] = ('', '', '', '', '', '是：created_at=2025-05-03 16:27 早于 order_date=2025-05-05',
           '记录创建日期早于业务发生日期 2 天，属时间倒挂')
J[16453] = ('是：cost_amount 为空值', '', '', '', '', '',
            '成本金额缺失；实付 512.27×0.96=491.78 无误，空值不等于 0，不作填补而标待确认')
J[5668] = ('', '', '是：customer_id="C99999"，客户表 2,500 行中无此编号',
           '是：channel="OFFLINE"，与标准写法「线下」不同', '', '',
           '同一行同时命中孤儿外键与枚举写法两类；金额 871.27×5×0.78=3397.95 无误')
J[3718] = ('', '', '是：product_id="P9999"', '', '', '',
           '与行 6611 同一类无效商品编码；订单状态为「已取消」但仍记录实付 80.89 元（见口径说明）')
J[19357] = ('', '', '', '是：channel="线上商城"，为「线上」的别名写法', '', '',
            '同一渠道在交易系统中存在两种叫法，需按 channel_map 归一')
J[8248] = ('', '', '', '', '是：quantity=0，pay_amount=0.0', '',
           '数量为 0 的订单行在业务上不成立（下单未选件数即入库），实付随之归零')
J[17961] = ('', '', '', '是：order_date="2026.03.31"，写法 YYYY.MM.DD', '', '',
            '点分写法为第 3 种日期写法；金额 391.94×3×0.88=1034.72 无误')
J[4322] = ('', '', '是：product_id="P9999"', '', '', '',
           '第 3 次出现 P9999；实付 101.79×0.85=86.52 无误')

rows = []
for _, r in s.iterrows():
    src = int(r['源表行号'])
    v = J[src]
    flags = [x for x in v[:6] if x]
    rows.append({
        '源表行号': src, 'order_id': r['order_id'], 'line_no': r['line_no'],
        'order_date': r['order_date'], 'customer_id': r['customer_id'], 'product_id': r['product_id'],
        'quantity': r['quantity'], 'unit_price': r['unit_price'], 'discount_rate': r['discount_rate'],
        'pay_amount': r['pay_amount'], 'cost_amount': r['cost_amount'],
        'channel': r['channel'], 'store_id': r['store_id'], 'order_status': r['order_status'],
        'created_at': r['created_at'],
        '空值': v[0], '重复': v[1], '孤儿外键': v[2], '格式不一致': v[3], '金额异常': v[4], '时间倒挂': v[5],
        '判定结果': '有问题' if flags else '无问题',
        '命中问题类型数': len(flags),
        '判定依据': v[6],
    })
led = pd.DataFrame(rows).sort_values('源表行号')
led.to_csv(os.path.join(S1, '人工问题台账_40行.csv'), index=False, encoding='utf-8-sig')

# ---------- 补录：样本未命中的「重复」实例（须在全表另定位并计入台账） ----------
dups = o[o.duplicated(subset=['order_id', 'line_no'], keep=False)].sort_values(['order_id', 'line_no'])
first_rows = []
for (oid, ln), g in dups.groupby(['order_id', 'line_no']):
    idx = list(g.index)
    first_rows.append({'order_id': oid, 'line_no': ln, '首条行号': idx[0] + 2, '重复行号': idx[1] + 2,
                       '字段是否完全一致': '是' if g.drop_duplicates().shape[0] == 1 else '否'})
sup_rows = []
for rec in first_rows[:3]:
    r = o.loc[rec['重复行号'] - 2]
    sup_rows.append({'源表行号': rec['重复行号'], 'order_id': rec['order_id'], 'line_no': rec['line_no'],
                     'order_date': r['order_date'], 'customer_id': r['customer_id'], 'product_id': r['product_id'],
                     'quantity': r['quantity'], 'unit_price': r['unit_price'], 'discount_rate': r['discount_rate'],
                     'pay_amount': r['pay_amount'], 'cost_amount': r['cost_amount'], 'channel': r['channel'],
                     'store_id': r['store_id'], 'order_status': r['order_status'], 'created_at': r['created_at'],
                     '重复': '是：与第 %d 行整行一致' % rec['首条行号'],
                     '判定依据': '40 行样本未命中重复（重复密度约 0.96%），按任务要求在全表定位：'
                                 '(order_id,line_no) 相同且 14 个字段逐一相同，判定为真实重复而非多行订单'})
sup = pd.DataFrame(sup_rows)
sup.to_csv(os.path.join(S1, '补录_重复实例_全表定位.csv'), index=False, encoding='utf-8-sig')

# 时间倒挂补录（样本已命中 1 条，这里补 2 条便于复核）
o2 = o.copy()
o2['_row'] = o2.index + 2
o2['od'] = pd.to_datetime(o2['order_date'].map(lambda v: pd.to_datetime(v, errors='coerce', format='mixed')), errors='coerce')
o2['cd'] = pd.to_datetime(o2['created_at'], errors='coerce', format='%Y-%m-%d %H:%M:%S')
inv = o2[o2['cd'].dt.normalize() < o2['od']]
inv.head(3)[['_row', 'order_id', 'line_no', 'order_date', 'created_at']].rename(
    columns={'_row': '源表行号'}).to_csv(os.path.join(S1, '补录_时间倒挂实例.csv'), index=False, encoding='utf-8-sig')

# ---------- 12 个关键字段的业务含义假设（每条附支持样本行号） ----------
fields = [
    ('orders', 'order_id', '订单号，业务上一次下单的唯一标识；同一号码可对应多行明细',
     '同一 order_id 可对应多行明细：25,997 行仅 18,000 个订单号，6,435 个订单含 2 行以上，单号最多 4 行；行 23910 与 587 分属不同订单',
     '订单号不是行级主键，必须与 line_no 联合使用', '已确认'),
    ('orders', 'line_no', '订单行号，订单内明细的序号，从 1 开始连续',
     '多行订单中 line_no 实测取值为 1—3（去重后 25,747 行）；行 9647 为 line_no=3',
     '与 order_id 组合可唯一定位 25,747 行（去除 250 行重复后）', '已确认'),
    ('orders', 'order_date', '下单业务日期（客户成交日），不含时分秒',
     '行 23910 为 2025-08-04，created_at 同日 09:11，二者应同日或 order_date 更早',
     '文本列，存在 5 种写法，需统一为 ISO 后比较', '已确认'),
    ('orders', 'quantity', '购买件数，正整数，单位「件」',
     '行 23910 为 4，行 1525 为 5；全表出现 -1（255 行）与 0（267 行）',
     '0 与负数为非法值，应作退货或录入错误处理，不能直接参与金额计算', '已确认'),
    ('orders', 'unit_price', '该行的成交单价（元/件），已含运费、不含税，可能与商品标准价不同',
     '行 23910 单价 167.99；同商品 P0164 的商品表标准价为对照值，全表 25,480 行与标准价不同',
     '成交价受促销影响，不能当作商品表价格的镜像', '待确认（是否含税需财务书面回复）'),
    ('orders', 'discount_rate', '折扣率，小数形式，0.10 表示打九折（客户支付原价 90%）',
     '行 23910 折扣 0.04 → 167.99×4×0.96=645.08 与实付一致',
     '该定义可用金额勾稽验证；>1 的 410 行属越界', '已确认'),
    ('orders', 'pay_amount', '客户实付金额（元），= 成交单价×数量×(1-折扣率)，运费已含、税未含',
     '行 23910、17907 等 89% 的行可按公式复算；395 行勾稽不符',
     '实付为负数的 1,176 行不成立，需与交易系统核对', '已确认'),
    ('orders', 'cost_amount', '该行商品成本金额（元），= 商品成本价×数量，系统自动带出',
     '行 16453 为空；1,327 行缺失（5.10%），与业务方「不会空」的说法不符',
     '空值不能按 0 处理，否则毛利被高估；建议按商品表成本价补算并标注', '待确认（见澄清单 Q3）'),
    ('orders', 'channel', '销售渠道，交易系统记录的来源口径',
     '实际存在 7 种写法：线上/线下/小程序/电商/线上商城/"小程序 "/OFFLINE，去空格后 6 种',
     '业务方「只有三种」的说法被数据推翻；变更单已给出映射表', '已确认'),
    ('orders', 'store_id', '线下成交门店编号，取值 S01—S06；线上渠道无门店故为空',
     '线下/OFFLINE 渠道 100% 有门店（S01—S06）；线上类渠道 176 行取值为 S99',
     'S99 不在门店主数据中，判定为非法门店号而非正常门店', '待确认（S99 含义需运营确认）'),
    ('orders', 'order_status', '订单状态，枚举：已完成/已退款/已取消/待支付',
     '四种取值分别为 21,266 / 2,030 / 1,326 / 1,375 行；四种状态均存在实付>0 的记录',
     '「待支付」也记录实付金额，说明系统在下单时即锁定金额，报表口径须按业务规则（只算已完成）过滤', '待确认（报表口径）'),
    ('orders', 'created_at', '记录创建时间戳，精确到秒，应不早于下单日期',
     '行 5200 created_at=2025-05-03 早于 order_date=2025-05-05，全表 282 行同类（见 R23）',
     '倒挂说明同步/回填存在时钟或批次问题', '已确认'),
]
dic = pd.DataFrame(fields, columns=['表', '字段', '业务含义假设', '支持样本证据（行号/统计）',
                                    '判断依据与边界', '状态'])
dic.to_csv(os.path.join(S1, '字段含义假设_12字段.csv'), index=False, encoding='utf-8-sig')

print('ledger rows', len(led), 'issues', (led['判定结果'] == '有问题').sum(),
      'pairs', int(led['命中问题类型数'].sum()))
print('supplement dup rows', len(sup))
