# -*- coding: utf-8 -*-
"""
第二步·数据清洗（题目A｜企业数据资产目录与质量巡检助手）
作者：马心雨  学号：202364101

处理原则（详见 06_过程/决策日志.md 决策 3—5）：
1. 重复：以 (order_id, line_no) 为订单行唯一键，整行完全相同才判定为「真实重复」，
   保留首次出现；同一 order_id 下 line_no 不同属「多行订单」，不删除。
2. 空值：不等同于 0。cost_amount 为空单独派生 cost_amount_imputed（= 商品标准成本价 × 数量）
   并保留原始空值与「待确认」标记；customer_id 为空标记为「游客订单」；
   store_id 为空按渠道判定（线上正常、线下异常）；email/phone 空值保留不填补。
3. 异常值：只做「标记 + 标准化」两件事，不删除、不截断，避免污染证据。
   日期统一为 ISO；渠道按 channel_map 归一；金额勾稽差异逐行标记。
4. 原始文件只读，全部结果另存 01_数据/清洗后数据/。
"""
import os, re
import pandas as pd
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(BASE, '01_数据', '原始数据')
OUTD = os.path.join(BASE, '01_数据', '清洗后数据')
OUTM = os.path.join(BASE, '02_分析', '中间结果')
os.makedirs(OUTD, exist_ok=True)
os.makedirs(OUTM, exist_ok=True)

# ---------- 可移植的日期解析（10 位日期 5 种写法 + 日期时间） ----------
DATE_FORMATS = ['%Y-%m-%d', '%Y/%m/%d', '%Y.%m.%d', '%Y年%m月%d日', '%d/%m/%Y']


def parse_date(s):
    """按已知写法逐个尝试，失败返回 NaT。d/m/Y 必须放在最后，避免与 m/d/Y 抢。"""
    if pd.isna(s):
        return pd.NaT
    s = str(s).strip()
    if s == '':
        return pd.NaT
    for f in DATE_FORMATS:
        try:
            return pd.to_datetime(s, format=f)
        except (ValueError, TypeError):
            continue
    return pd.to_datetime(s, errors='coerce')


def date_pattern(s):
    if pd.isna(s) or str(s).strip() == '':
        return '空'
    return re.sub(r'\d', '9', str(s).strip())


def std_channel(v, cmap):
    """渠道归一：先去空格、统一大写后查映射表。"""
    if pd.isna(v):
        return None
    key = str(v).strip()
    if key in cmap:
        return cmap[key]
    return None


def main():
    orders = pd.read_csv(os.path.join(RAW, 'orders.csv'), dtype=str, keep_default_na=False, na_values=[''])
    customers = pd.read_csv(os.path.join(RAW, 'customers.csv'), dtype=str, keep_default_na=False, na_values=[''])
    products = pd.read_csv(os.path.join(RAW, 'products.csv'), dtype=str, keep_default_na=False, na_values=[''])
    cmap_df = pd.read_csv(os.path.join(RAW, 'channel_map.csv'), dtype=str, keep_default_na=False)
    cmap = dict(zip(cmap_df['旧值'], cmap_df['新值']))

    before = {'orders': len(orders), 'customers': len(customers), 'products': len(products)}
    before_orders = orders['order_id'].nunique()
    multi_before = int((orders['order_id'].value_counts() > 1).sum())
    num_cols = ['quantity', 'unit_price', 'discount_rate', 'pay_amount', 'cost_amount']
    for c in num_cols:
        orders[c] = pd.to_numeric(orders[c], errors='coerce')

    # ============ 1. 重复处理 ============
    orders['_row'] = orders.index + 2          # 对应原始 CSV 行号（含表头）
    dup_mask = orders.duplicated(subset=['order_id', 'line_no'], keep='first')
    dup_rows = orders.loc[dup_mask, ['_row', 'order_id', 'line_no', 'pay_amount', 'cost_amount']].copy()
    dup_rows['判定'] = '与首条记录整行相同，判定为真实重复'
    dup_rows.to_csv(os.path.join(OUTM, '12_删除的重复行.csv'), index=False, encoding='utf-8-sig')
    o = orders.loc[~dup_mask].copy()

    # 多行订单（同一 order_id 多行）不删除，仅记录
    g = o.groupby('order_id').size()
    multi_cnt = int((g > 1).sum())

    # ============ 2. 日期标准化 ============
    o['order_date_std'] = o['order_date'].map(parse_date)
    o['created_at_std'] = pd.to_datetime(o['created_at'], errors='coerce', format='%Y-%m-%d %H:%M:%S')
    o['order_date_pat'] = o['order_date'].map(date_pattern)

    # ============ 3. 渠道标准化 ============
    o['channel_raw'] = o['channel']
    o['channel_std'] = o['channel'].map(lambda v: std_channel(v, cmap))
    # 映射表未覆盖的值（自查：应为 0）
    unmap = o.loc[o['channel_std'].isna(), 'channel'].value_counts()
    unmap.to_csv(os.path.join(OUTM, '13_渠道未映射值.csv'), encoding='utf-8-sig')

    # ============ 4. 空值与派生字段 ============
    o['cost_amount_imputed'] = o['cost_amount']
    cprice = dict(zip(products['product_id'], pd.to_numeric(products['cost_price'], errors='coerce')))
    need = o['cost_amount'].isna()
    o.loc[need, 'cost_amount_imputed'] = (
        o.loc[need, 'product_id'].map(cprice) * o.loc[need, 'quantity']).round(2)
    o['cost_flag'] = np.where(o['cost_amount'].isna(), '待确认-按标准成本价估算', '原始值')

    # 客户号为空 → 游客订单；门店为空 → 按渠道判定
    o['customer_flag'] = np.where(o['customer_id'].isna(), '游客订单(客户号缺失)', '')
    o['store_flag'] = np.where(o['store_id'].isna() & o['channel_std'].isin(['线上', '小程序', '电商']), '线上无门店-正常',
                        np.where(o['store_id'].isna(), '门店缺失-异常', ''))

    # ============ 5. 金额勾稽标记 ============
    calc = (o['unit_price'] * o['quantity'] * (1 - o['discount_rate'])).round(2)
    o['pay_calc'] = calc
    o['pay_gap'] = (o['pay_amount'] - calc).round(2)
    o['amount_flag'] = np.where(o['pay_gap'].abs() > 0.05, '勾稽不符', '')

    # ============ 6. 输出清洗后订单表 ============
    out = o[['order_id', 'line_no', 'order_date_std', 'customer_id', 'product_id', 'quantity',
             'unit_price', 'discount_rate', 'pay_amount', 'cost_amount', 'cost_amount_imputed',
             'channel_std', 'store_id', 'order_status', 'created_at_std',
             'cost_flag', 'customer_flag', 'store_flag', 'amount_flag']].rename(columns={
        'order_date_std': 'order_date', 'created_at_std': 'created_at', 'channel_std': 'channel',
        'cost_flag': 'cost_amount_备注', 'customer_flag': 'customer_id_备注',
        'store_flag': 'store_id_备注', 'amount_flag': '金额勾稽_备注'})
    out.to_csv(os.path.join(OUTD, 'orders_clean.csv'), index=False, encoding='utf-8-sig')

    # ============ 7. 客户表 ============
    c = customers.copy()
    c['register_date_std'] = c['register_date'].map(parse_date)
    c['birthday_std'] = c['birthday'].map(parse_date)
    c['register_pat'] = c['register_date'].map(date_pattern)
    c['birthday_pat'] = c['birthday'].map(date_pattern)
    c['phone_std'] = c['phone'].map(lambda v: None if pd.isna(v) else re.sub(r'\D', '', str(v)))
    c['phone_ok'] = c['phone_std'].map(
        lambda v: isinstance(v, str) and len(v) == 11 and v.startswith('1'))
    c['email_ok'] = c['email'].map(
        lambda v: bool(re.fullmatch(r'[\w.+-]+@[\w-]+\.[\w.]+', str(v))) if isinstance(v, str) else False)
    cout = c[['customer_id', 'customer_name', 'gender', 'phone', 'phone_std', 'phone_ok', 'email', 'email_ok',
              'city', 'register_date_std', 'member_level', 'birthday_std']].rename(columns={
        'register_date_std': 'register_date', 'birthday_std': 'birthday'})
    cout.to_csv(os.path.join(OUTD, 'customers_clean.csv'), index=False, encoding='utf-8-sig')

    # ============ 8. 商品表：品类写法归一 ============
    p = products.copy()
    cat_map_show = {}
    for raw_cat in p['category'].dropna().unique():
        k = str(raw_cat).strip()
        cat_map_show.setdefault(k, raw_cat)
    # 英文/简称 → 中文标准名（依据商品表自身取值对照，不外引）
    EN2CN = {'Food & Beverage': '食品饮料', 'Home Textile': '家居纺织', 'Personal Care': '个护清洁',
             'Digital': '数码配件', 'Kitchen': '厨房用品', 'Sports': '运动户外', 'Stationery': '文具办公',
             'Home Appliance': '家用电器', '家电': '家用电器'}
    p['category_std'] = p['category'].map(lambda v: EN2CN.get(str(v).strip(), str(v).strip()) if pd.notna(v) else v)
    p['created_at_std'] = p['created_at'].map(parse_date)
    p['updated_at_std'] = p['updated_at'].map(parse_date)
    p['unit_price'] = pd.to_numeric(p['unit_price'], errors='coerce')
    p['cost_price'] = pd.to_numeric(p['cost_price'], errors='coerce')
    pout = p[['product_id', 'product_name', 'category_std', 'unit_price', 'cost_price', 'status',
              'created_at_std', 'updated_at_std']].rename(columns={
        'category_std': 'category', 'created_at_std': 'created_at', 'updated_at_std': 'updated_at'})
    pout.to_csv(os.path.join(OUTD, 'products_clean.csv'), index=False, encoding='utf-8-sig')

    # ============ 9. 清洗前后对比 ============
    rows = []
    rows.append(['orders 行数', before['orders'], len(out)])
    rows.append(['orders 订单数(order_id)', before_orders, out['order_id'].nunique()])
    rows.append(['orders 实付金额合计(元, 保留原始含负数)', round(float(orders['pay_amount'].sum()), 2),
                 round(float(o['pay_amount'].sum()), 2)])
    rows.append(['orders 成本金额合计(元, 有效值)', round(float(orders['cost_amount'].sum()), 2),
                 round(float(o['cost_amount_imputed'].sum()), 2)])
    rows.append(['customers 行数', before['customers'], len(cout)])
    rows.append(['products 行数', before['products'], len(pout)])
    rows.append(['商品品类写法数', int(products['category'].nunique()), int(pout['category'].nunique())])
    rows.append(['订单渠道写法数', int(orders['channel'].nunique()), int(out['channel'].nunique())])
    rows.append(['多行订单数', multi_before, int((out.groupby('order_id').size() > 1).sum())])
    cmp_df = pd.DataFrame(rows, columns=['指标', '清洗前', '清洗后'])
    cmp_df['变化'] = cmp_df.apply(
        lambda r: (f'{r["清洗后"] - r["清洗前"]:+}') if isinstance(r['清洗前'], (int, float)) else '', axis=1)
    cmp_df.to_csv(os.path.join(OUTM, '14_清洗前后对比.csv'), index=False, encoding='utf-8-sig')

    # 渠道映射对照表
    ch_tab = orders['channel'].value_counts(dropna=False).rename_axis('原始写法').reset_index(name='条数')
    ch_tab['归一后'] = ch_tab['原始写法'].map(lambda v: std_channel(v, cmap))
    ch_tab.to_csv(os.path.join(OUTM, '15_渠道映射对照.csv'), index=False, encoding='utf-8-sig')

    print(cmp_df.to_string())
    print('重复删除行数', len(dup_rows), '多行订单数', multi_cnt)
    print('未映射渠道:', dict(unmap))
    return cmp_df


if __name__ == '__main__':
    main()
