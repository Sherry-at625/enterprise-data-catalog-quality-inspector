# -*- coding: utf-8 -*-
"""
第一步·数据观察（数据资产目录与质量巡检助手｜题目A）
作者：马心雨  学号：202364101
作用：以只读方式读取 01_数据/原始数据 下三张原始表，输出结构画像、缺失率、
      枚举实际取值、参照完整性、日期格式分布，为人工台账与规则设计提供依据。
注意：本脚本不修改原始文件，所有结果写到 02_分析/中间结果/。
"""
import os, re, json
import pandas as pd
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(BASE, '01_数据', '原始数据')
OUT = os.path.join(BASE, '02_分析', '中间结果')
os.makedirs(OUT, exist_ok=True)
LOG = []

def log(*a):
    s = ' '.join(str(x) for x in a)
    LOG.append(s)

# ---------- 1. 读取（全部按文本读入，保留原始写法，避免自动转日期/数值丢精度） ----------
def load(name):
    p = os.path.join(RAW, name)
    df = pd.read_csv(p, dtype=str, keep_default_na=False, na_values=[''])
    return df

orders = load('orders.csv')
customers = load('customers.csv')
products = load('products.csv')
refunds = load('refunds.csv')
customers_v2 = load('customers_v2.csv')
cmap = load('channel_map.csv')

log('== 读取结果 ==')
for n, d in [('orders', orders), ('customers', customers), ('products', products),
             ('refunds', refunds), ('customers_v2', customers_v2)]:
    log(f'{n}: {len(d)} 行 × {len(d.columns)} 列')
    log('   列名:', ','.join(d.columns))

# ---------- 2. 粒度与候选主键 ----------
log('\n== 粒度 / 候选主键 ==')
log('orders: order_id 唯一数 =', orders['order_id'].nunique(),
    '; order_id+line_no 唯一数 =', orders[['order_id', 'line_no']].drop_duplicates().shape[0],
    '; 全表行数 =', len(orders))
multi = orders.groupby('order_id').size()
log('orders: 多行订单数(order_id 出现>1) =', int((multi > 1).sum()),
    '; 单行订单数 =', int((multi == 1).sum()),
    '; 每单最大行数 =', int(multi.max()))
log('orders: order_id+line_no 完全重复行数 =',
    int(orders.duplicated(subset=['order_id', 'line_no'], keep=False).sum()))
log('orders: 全字段完全重复行数 =', int(orders.duplicated(keep=False).sum()))
log('customers: customer_id 唯一数 =', customers['customer_id'].nunique(), '; 行数 =', len(customers),
    '; 重复行数 =', int(customers.duplicated(subset=['customer_id']).sum()))
log('products: product_id 唯一数 =', products['product_id'].nunique(), '; 行数 =', len(products),
    '; 重复行数 =', int(products.duplicated(subset=['product_id']).sum()))

# ---------- 3. 缺失率 ----------
log('\n== 缺失率（空单元格） ==')
miss_rows = []
for tname, d in [('orders', orders), ('customers', customers), ('products', products), ('refunds', refunds)]:
    for c in d.columns:
        m = int(d[c].isna().sum())
        miss_rows.append({'表': tname, '字段': c, '缺失数': m},
                         )
        miss_rows[-1]['行数'] = len(d)
        miss_rows[-1]['缺失率'] = round(m / len(d) * 100, 2)
pd.DataFrame(miss_rows).to_csv(os.path.join(OUT, '01_缺失率.csv'), index=False, encoding='utf-8-sig')
for r in miss_rows:
    if r['缺失数'] > 0:
        log(f"  {r['表']}.{r['字段']}: {r['缺失数']} / {r['行数']} = {r['缺失率']}%")

# ---------- 4. 枚举实际取值（保留空格/大小写差异） ----------
log('\n== 枚举实际取值（repr 显示空格） ==')
enum_rows = []
for tname, d, cols in [('orders', orders, ['channel', 'order_status', 'store_id']),
                       ('customers', customers, ['gender', 'member_level', 'city']),
                       ('products', products, ['category', 'status']),
                       ('refunds', refunds, ['refund_reason'])]:
    for c in cols:
        if c not in d.columns:
            continue
        vc = d[c].value_counts(dropna=False)
        for v, n in vc.items():
            enum_rows.append({'表': tname, '字段': c, '取值': repr(v), '条数': int(n),
                              '占比%': round(n / len(d) * 100, 2)})
        log(f'  {tname}.{c} 实际写法数 = {d[c].nunique(dropna=True)}: ' +
            ', '.join(f'{repr(v)}×{n}' for v, n in vc.items() if pd.notna(v)))
pd.DataFrame(enum_rows).to_csv(os.path.join(OUT, '02_枚举取值.csv'), index=False, encoding='utf-8-sig')

# ---------- 5. 参照完整性 ----------
log('\n== 参照完整性 ==')
cid = set(customers['customer_id'].dropna())
pid = set(products['product_id'].dropna())
o_c = orders['customer_id'].dropna()
o_p = orders['product_id'].dropna()
orph_c = orders[(~orders['customer_id'].isin(cid)) & orders['customer_id'].notna()]
orph_p = orders[(~orders['product_id'].isin(pid)) & orders['product_id'].notna()]
log('orders.customer_id 孤儿行数 =', len(orph_c), '; 涉及客户号 =', sorted(orph_c['customer_id'].unique())[:20])
log('orders.product_id 孤儿行数 =', len(orph_p), '; 涉及商品号 =', sorted(orph_p['product_id'].unique())[:20])
r_o = refunds[~refunds['order_id'].isin(set(orders['order_id']))]
log('refunds.order_id 无法关联订单的行数 =', len(r_o), '; 退款单数 =', refunds['refund_id'].nunique())
# 退款单能否精确到行
ok = refunds.merge(orders[['order_id', 'line_no']].drop_duplicates(), on=['order_id', 'line_no'], how='left', indicator=True)
log('refunds 精确到订单行的行数 =', int((ok['_merge'] == 'both').sum()),
    '; 仅订单号存在但行号不匹配 =', int(((ok['_merge'] == 'left_only') & refunds['order_id'].isin(set(orders['order_id']))).sum()))
orph_c[['order_id', 'line_no', 'customer_id']].to_csv(os.path.join(OUT, '03_孤儿客户行.csv'), index=False, encoding='utf-8-sig')
orph_p[['order_id', 'line_no', 'product_id']].to_csv(os.path.join(OUT, '04_孤儿商品行.csv'), index=False, encoding='utf-8-sig')
r_o.to_csv(os.path.join(OUT, '05_孤儿退款.csv'), index=False, encoding='utf-8-sig')

# ---------- 6. 日期格式分布 ----------
def pat(s):
    if pd.isna(s):
        return '空'
    s = str(s).strip()
    s = re.sub(r'\d', '9', s)
    return s

log('\n== 日期写法分布 ==')
date_rows = []
for tname, d, cols in [('orders', orders, ['order_date', 'created_at']),
                       ('customers', customers, ['register_date', 'birthday']),
                       ('products', products, ['created_at', 'updated_at']),
                       ('refunds', refunds, ['refund_date'])]:
    for c in cols:
        if c not in d.columns:
            continue
        s = d[c].map(pat)
        vc = s.value_counts(dropna=False)
        for v, n in vc.items():
            date_rows.append({'表': tname, '字段': c, '写法模式': v, '条数': int(n),
                              '占比%': round(n / len(d) * 100, 2)})
        log(f'  {tname}.{c} 模式数={len(vc)}: ' + ', '.join(f'"{v}"×{n}' for v, n in vc.items()))
pd.DataFrame(date_rows).to_csv(os.path.join(OUT, '06_日期写法.csv'), index=False, encoding='utf-8-sig')

# ---------- 7. 数值字段分布与金额勾稽 ----------
log('\n== 数值字段与金额勾稽 ==')
num = orders.copy()
for c in ['quantity', 'unit_price', 'discount_rate', 'pay_amount', 'cost_amount']:
    num[c] = pd.to_numeric(num[c], errors='coerce')
log('quantity 分布: min=%s max=%s 非正整数=%d 空=%d' % (
    num['quantity'].min(), num['quantity'].max(),
    int(((num['quantity'] <= 0) | (num['quantity'] != num['quantity'].round())).sum()), int(num['quantity'].isna().sum())))
log('discount_rate 分布: min=%s max=%s 越界(<=0或>=1)=%d' % (
    num['discount_rate'].min(), num['discount_rate'].max(),
    int(((num['discount_rate'] <= 0) | (num['discount_rate'] >= 1)).sum())))
log('unit_price: min=%s max=%s 非正=%d' % (num['unit_price'].min(), num['unit_price'].max(), int((num['unit_price'] <= 0).sum())))
log('pay_amount: min=%s max=%s 非正=%d 空=%d' % (num['pay_amount'].min(), num['pay_amount'].max(),
                                                int((num['pay_amount'] <= 0).sum()), int(num['pay_amount'].isna().sum())))
log('cost_amount: 空=%d 非正=%d 大于pay_amount=%d' % (
    int(num['cost_amount'].isna().sum()), int((num['cost_amount'] <= 0).sum()),
    int((num['cost_amount'] > num['pay_amount']).sum())))

calc = (num['unit_price'] * num['quantity'] * (1 - num['discount_rate'])).round(2)
num['calc_amount'] = calc
num['diff'] = (num['pay_amount'] - calc).round(2)
n_diff = int((num['diff'].abs() > 0.05).sum())
log('勾稽: pay_amount 与 unit_price*qty*(1-discount) 差异>0.05 的行数 =', n_diff,
    '; 差异合计 =', round(float(num['diff'][num['diff'].abs() > 0.05].sum()), 2))
# 商品标准价对照
pm = products.copy()
pm['unit_price'] = pd.to_numeric(pm['unit_price'], errors='coerce')
m = num.merge(pm[['product_id', 'unit_price']].rename(columns={'unit_price': 'std_price'}), on='product_id', how='left')
m['price_gap'] = (m['unit_price'] - m['std_price']).round(2)
log('订单成交单价 ≠ 商品标准价 的行数 =', int((m['price_gap'].abs() > 0.01).sum()),
    '; 其中低于标准价 =', int((m['price_gap'] < -0.01).sum()), '; 高于标准价 =', int((m['price_gap'] > 0.01).sum()))
num.to_csv(os.path.join(OUT, '07_金额勾稽.csv'), index=False, encoding='utf-8-sig')
# 勾稽差异明细（前若干条）
bad = num.loc[num['diff'].abs() > 0.05, ['order_id', 'line_no', 'unit_price', 'quantity', 'discount_rate',
                                        'pay_amount', 'calc_amount', 'diff']]
bad.to_csv(os.path.join(OUT, '08_勾稽差异明细.csv'), index=False, encoding='utf-8-sig')
log('勾稽差异 TOP10:\n' + bad.head(10).to_string())

# ---------- 8. 时间倒挂与未来日期 ----------
log('\n== 时间倒挂 / 未来日期（基准日 2026-12-01） ==')
def parse_dt(s):
    return pd.to_datetime(s, errors='coerce', format='mixed')

od = num[['order_id', 'line_no']].copy()
od['order_date'] = parse_dt(orders['order_date'])
od['created_at'] = parse_dt(orders['created_at'])
inv = od[od['created_at'] < od['order_date']]
log('orders 时间倒挂(created_at < order_date 的日期部分) 行数 =', len(inv))
future_o = od[od['created_at'] > pd.Timestamp('2026-12-01 23:59:59')]
future_d = od[od['order_date'] > pd.Timestamp('2026-12-01')]
log('orders created_at 晚于基准日 行数 =', len(future_o), '; order_date 晚于基准日 行数 =', len(future_d))
log('order_date 范围 =', od['order_date'].min(), '~', od['order_date'].max())
log('created_at 范围 =', od['created_at'].min(), '~', od['created_at'].max())
inv.to_csv(os.path.join(OUT, '09_时间倒挂行.csv'), index=False, encoding='utf-8-sig')
pd.concat([future_o.assign(类型='created_at超基准日'), future_d.assign(类型='order_date超基准日')]).to_csv(
    os.path.join(OUT, '10_未来日期行.csv'), index=False, encoding='utf-8-sig')

# 客户表日期
cd = customers[['customer_id']].copy()
cd['register_date'] = parse_dt(customers['register_date'])
cd['birthday'] = parse_dt(customers['birthday'])
log('customers register_date 空=%d 无法解析=%d 范围=%s~%s' % (
    int(cd['register_date'].isna().sum()),
    int(((customers['register_date'].notna()) & (cd['register_date'].isna())).sum()),
    cd['register_date'].min(), cd['register_date'].max()))
log('customers birthday 空=%d 无法解析=%d' % (
    int(cd['birthday'].isna().sum()), int(((customers['birthday'].notna()) & (cd['birthday'].isna())).sum())))
# 注册日期晚于首单日期
first_order = od.groupby('order_id').agg(first_date=('order_date', 'min'))
oo = orders.merge(first_order, on='order_id').copy()
oo['order_date'] = parse_dt(oo['order_date'])
reg = dict(zip(cd['customer_id'], cd['register_date']))
oo['reg'] = oo['customer_id'].map(reg)
late = oo[(oo['order_date'] < oo['reg']) & oo['reg'].notna()]
log('订单日期早于客户注册日期的行数 =', len(late))

# ---------- 9. 抽样 40 行（随机种子 20261015） ----------
log('\n== 抽样 40 行（pandas sample n=40, random_state=20261015） ==')
s1 = orders.sample(n=40, random_state=20261015)
log('pandas 版本 =', pd.__version__, '；抽样行索引前10 =', sorted(s1.index.tolist())[:10])
# 兼容性对照：pandas 1.x/2.x 用 np.random.RandomState(seed).choice
rs = np.random.RandomState(20261015)
idx_rs = sorted(rs.choice(len(orders), 40, replace=False).tolist())
log('RandomState(20261015).choice 前10 =', idx_rs[:10])
log('两种实现交集大小 =', len(set(idx_rs) & set(s1.index.tolist())))
s1.reset_index().rename(columns={'index': '源表行号'}).to_csv(
    os.path.join(OUT, '11_抽样40行_原始.csv'), index=False, encoding='utf-8-sig')

# ---------- 10. 通信记录反证所需数字 ----------
log('\n== 反证数字 ==')
log('channel 实际写法数（去重，不含空） =', orders['channel'].nunique())
log('channel 去空格统一大小写后的写法数 =', orders['channel'].str.strip().str.normalize('NFKC').str.upper().nunique())
log('cash: store_id 空值行数 =', int(orders['store_id'].isna().sum()))
log('线上/电商类渠道但 store_id 有值的行数（待验证口径） =', int(
    (orders['channel'].str.contains('线上|电商|小程序', na=False) & orders['store_id'].notna()).sum()))
log('线下渠道但 store_id 为空的记录数 =', int(
    (orders['channel'].str.contains('线下|OFFLINE', case=False, na=False) & orders['store_id'].isna()).sum()))
log('cost_amount 空值行数占比 = %.2f%%' % (num['cost_amount'].isna().mean() * 100))
log('customer_id 空值行数 =', int(orders['customer_id'].isna().sum()))
log('孤儿客户行数 =', len(orph_c), '占非空 customer_id 比例 = %.2f%%' % (len(orph_c) / len(o_c) * 100))

with open(os.path.join(BASE, '02_分析', '中间结果', '00_数据观察_日志.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(LOG))
print('done')
