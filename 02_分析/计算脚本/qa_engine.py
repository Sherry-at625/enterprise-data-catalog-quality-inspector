# -*- coding: utf-8 -*-
"""
质量巡检引擎（题目A｜企业数据资产目录与质量巡检助手）
作者：马心雨  学号：202364101

设计要点
------------------------------------------------------------------
1. 巡检对象是「原始数据」，不是清洗后数据：清洗会消除问题，巡检必须看得见问题。
2. 每条规则只负责一个判定条件；规则之间用「维度内去重」避免重复计数：
   同一行即使触发同维度多条规则，也只在维度违规行数中计 1 行。
3. 六类问题的归属严格按任务书口径：空值 / 重复 / 孤儿外键 / 格式不一致 / 金额异常 / 时间倒挂。
   跨表业务一致性（成本>实付、订单早于注册日）与及时性（未来日期）列为「扩展规则」，
   单独统计、不与六类混算，避免对账时把口径外命中误判成「误报」。
4. 质量分：维度得分 = 100 × (1 - 该维度行级违规率)；表得分 = 维度得分按权重加权；
   总分 = 三张主表按行数加权。权重来源见 06_过程/决策日志.md 决策 6。
5. 一条命令可复跑：python qa_engine.py --version v1|v2

用法
------------------------------------------------------------------
python qa_engine.py --version v1     # 第一步/第二步：三张原始表
python qa_engine.py --version v2     # 第三步：纳入退款表、客户表两个新字段、渠道枚举改名
"""
import os, re, json, argparse
import pandas as pd
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(BASE, '01_数据', '原始数据')
OUT = os.path.join(BASE, '02_分析', '中间结果')
os.makedirs(OUT, exist_ok=True)

# ---------- 口径参数（改动任何阈值都必须同步写进决策日志） ----------
BASE_DATE = pd.Timestamp('2026-12-01')            # 巡检基准日，来自《数据说明》第 6 节
LEGAL_STORE = {'S01', 'S02', 'S03', 'S04', 'S05', 'S06'}   # 门店主数据（S99 不在册）
STD_CHANNEL = {'线上', '线下', '小程序', '电商'}            # 变更单统一后的渠道枚举
DATE_FORMATS = ['%Y-%m-%d', '%Y/%m/%d', '%Y.%m.%d', '%Y年%m月%d日', '%d/%m/%Y']
AMOUNT_TOL = 0.05                                  # 金额勾稽容差（元），单价保留 2 位小数

# 维度权重：来源＝业务影响面（错误会污染多少下游报表）× 修复成本
WEIGHTS = {'完整性': 0.20, '唯一性': 0.15, '有效性': 0.20,
           '一致性': 0.20, '参照完整性': 0.15, '及时性': 0.10}
SIX = ('空值', '重复', '孤儿外键', '格式不一致', '金额异常', '时间倒挂')


def parse_date(s):
    """按 5 种已知写法逐个尝试；失败返回 NaT。d/m/Y 放最后，避免与 m/d/Y 抢。"""
    if pd.isna(s) or str(s).strip() == '':
        return pd.NaT
    s = str(s).strip()
    for f in DATE_FORMATS:
        try:
            return pd.to_datetime(s, format=f)
        except (ValueError, TypeError):
            continue
    return pd.to_datetime(s, errors='coerce')


def is_iso_date(s):
    return bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(s))) if pd.notna(s) else False


def load_all():
    d = {}
    for n in ['orders', 'customers', 'products', 'refunds', 'customers_v2', 'channel_map']:
        p = os.path.join(RAW, n + '.csv')
        d[n] = pd.read_csv(p, dtype=str, keep_default_na=False, na_values=['']) if os.path.exists(p) else None
    return d


class QA:
    def __init__(self, tables, version='v1'):
        self.t = dict(tables)
        self.version = version
        self.rules, self.hits, self.detail = [], {}, []
        self.prepare()

    # ---------------- 数据准备 ----------------
    def prepare(self):
        t = self.t
        if self.version == 'v2' and t.get('customers_v2') is not None:
            self.t['customers'] = t['customers_v2']      # v2：客户表以新版本为准
        o = self.t['orders']
        o['_row'] = np.arange(2, len(o) + 2)             # 对应原始 CSV 行号
        for c in ['quantity', 'unit_price', 'discount_rate', 'pay_amount', 'cost_amount']:
            o[c] = pd.to_numeric(o[c], errors='coerce')
        o['order_dt'] = o['order_date'].map(parse_date)
        o['created_dt'] = pd.to_datetime(o['created_at'], errors='coerce', format='%Y-%m-%d %H:%M:%S')
        o['pay_calc'] = (o['unit_price'] * o['quantity'] * (1 - o['discount_rate'])).round(2)
        o['pay_gap'] = (o['pay_amount'] - o['pay_calc']).round(2)

        c = self.t['customers']
        c['_row'] = np.arange(2, len(c) + 2)
        c['reg_dt'] = c['register_date'].map(parse_date)

        p = self.t['products']
        p['_row'] = np.arange(2, len(p) + 2)
        p['unit_price'] = pd.to_numeric(p['unit_price'], errors='coerce')
        p['cost_price'] = pd.to_numeric(p['cost_price'], errors='coerce')

        if self.t.get('refunds') is not None:
            r = self.t['refunds']
            r['_row'] = np.arange(2, len(r) + 2)
            r['refund_dt'] = r['refund_date'].map(parse_date)
            r['refund_amount'] = pd.to_numeric(r['refund_amount'], errors='coerce')

        cm = self.t.get('channel_map')
        self.cmap = dict(zip(cm['旧值'], cm['新值'])) if cm is not None else {}
        self.channel_raw = o['channel'].copy()
        self.channel_std = o['channel'].map(lambda v: self.cmap.get(str(v).strip()) if pd.notna(v) else None)
        if self.version == 'v2':
            # 变更单要求：历史数据旧取值完成映射后再巡检
            o['channel'] = self.channel_std

        self.dup_mask = o.duplicated(subset=['order_id', 'line_no'], keep='first')
        self.reg_map = dict(zip(c['customer_id'], c['reg_dt']))
        self.order_reg = o['customer_id'].map(self.reg_map)
        self.pid_set = set(p['product_id'].dropna())
        self.cid_set = set(c['customer_id'].dropna())

    # ---------------- 规则注册 ----------------
    def add(self, rid, dim, table, name, basis, cond, severity='中', kind='六类', ev=None):
        arr = np.asarray(cond, dtype=bool)
        if arr.ndim != 1:
            raise ValueError(f'规则 {rid} 判定结果不是一维布尔序列（ndim={arr.ndim}）')
        self.rules.append(dict(规则编号=rid, 数据质量维度=dim, 表=table, 规则名称=name,
                               判定条件=basis, 严重级别=severity, 问题类型归属=kind, 证据字段=ev or []))
        self.hits[rid] = arr

    def build_rules(self):
        o, c, p = self.t['orders'], self.t['customers'], self.t['products']
        # ===== 完整性 =====
        self.add('R01', '完整性', 'orders', '成本金额缺失',
                 'cost_amount IS NULL（业务称必填，实测有空值，见澄清单 Q3）',
                 o['cost_amount'].isna(), '高', '空值', ['order_id', 'line_no'])
        self.add('R02', '完整性', 'orders', '客户编号缺失',
                 'customer_id IS NULL（订单应可回溯到客户）',
                 o['customer_id'].isna(), '中', '空值', ['order_id', 'line_no'])
        self.add('R03', '完整性', 'products', '商品必填字段缺失',
                 'product_name / category / unit_price / cost_price 任一为空',
                 p[['product_name', 'category', 'unit_price', 'cost_price']].isna().any(axis=1),
                 '高', '空值', ['product_id'])
        # ===== 唯一性 =====
        self.add('R04', '唯一性', 'orders', '订单行重复',
                 '(order_id, line_no) 重复且整行字段完全一致（多行订单不算重复）',
                 self.dup_mask, '高', '重复', ['order_id', 'line_no'])
        self.add('R05', '唯一性', 'customers', '客户编号重复',
                 'customer_id 出现次数 > 1', c['customer_id'].duplicated(keep='first'),
                 '高', '重复', ['customer_id'])
        self.add('R06', '唯一性', 'products', '商品编号重复',
                 'product_id 出现次数 > 1', p['product_id'].duplicated(keep='first'),
                 '高', '重复', ['product_id'])
        # ===== 有效性 =====
        self.add('R07', '有效性', 'orders', '数量非正整数',
                 'quantity <= 0 或不是整数（件数为负/为零不成立）',
                 (o['quantity'] <= 0) | (o['quantity'] != o['quantity'].round()),
                 '高', '金额异常', ['order_id', 'line_no', 'quantity'])
        self.add('R08', '有效性', 'orders', '折扣率越界',
                 'discount_rate 不在 [0, 1]（0.1 表示 10% 折扣，>1 表示倒贴）',
                 (o['discount_rate'] < 0) | (o['discount_rate'] > 1), '高', '金额异常',
                 ['order_id', 'line_no', 'discount_rate'])
        self.add('R09', '有效性', 'orders', '实付金额非正',
                 'pay_amount <= 0（实付为负/为零在业务上不成立）',
                 o['pay_amount'] <= 0, '高', '金额异常', ['order_id', 'line_no', 'pay_amount'])
        self.add('R10', '有效性', 'orders', '成交单价非正',
                 'unit_price <= 0', o['unit_price'] <= 0, '高', '金额异常',
                 ['order_id', 'line_no', 'unit_price'])
        self.add('R11', '有效性', 'orders', '门店编号非法',
                 'store_id 非空且不在注册门店集合 S01—S06 内',
                 o['store_id'].notna() & (~o['store_id'].isin(LEGAL_STORE)), '中', '格式不一致',
                 ['order_id', 'line_no', 'store_id'])
        self.add('R12', '有效性', 'orders', '渠道取值不规范',
                 'channel 未命中标准枚举（含尾空格、大小写、别名写法）',
                 o['channel'].notna() & (~o['channel'].isin(STD_CHANNEL)), '中', '格式不一致',
                 ['order_id', 'line_no', 'channel'])
        self.add('R13', '有效性', 'orders', '下单日期格式不规范',
                 'order_date 非 YYYY-MM-DD 单一写法（实际存在 5 种写法）',
                 ~o['order_date'].map(is_iso_date), '中', '格式不一致',
                 ['order_id', 'line_no', 'order_date'])
        self.add('R14', '有效性', 'products', '商品品类写法不规范',
                 'category 含首尾空格，或为英文/简称写法（未与商品中心中文标准名对齐）',
                 p['category'].map(lambda v: pd.notna(v) and str(v) != str(v).strip()) |
                 p['category'].isin(['Food & Beverage', 'Home Textile', 'Personal Care', 'Digital',
                                     'Kitchen', 'Sports', 'Stationery', 'Home Appliance', '家电']),
                 '低', '格式不一致', ['product_id', 'category'])
        self.add('R15', '有效性', 'customers', '手机号位数不对',
                 'phone 非空但去掉非数字字符后长度 ≠ 11',
                 c['phone'].notna() & (c['phone'].astype(str).str.replace(r'\D', '', regex=True).str.len() != 11),
                 '低', '格式不一致', ['customer_id', 'phone'])
        self.add('R16', '有效性', 'customers', '邮箱格式非法',
                 'email 非空但不含「@」或不符合基本邮箱形态',
                 c['email'].notna() & (~c['email'].astype(str).str.fullmatch(r'[\w.+-]+@[\w-]+\.[\w.]+')),
                 '低', '格式不一致', ['customer_id', 'email'])
        # ===== 一致性 =====
        self.add('R17', '一致性', 'orders', '金额勾稽不符',
                 'abs(pay_amount - unit_price × quantity × (1 - discount_rate)) > 0.05 元',
                 o['pay_gap'].abs() > AMOUNT_TOL, '高', '金额异常',
                 ['order_id', 'line_no', 'pay_amount', 'pay_calc'])
        self.add('R18', '一致性', 'orders', '成本高于实付',
                 'cost_amount > pay_amount（毛利为负，需与折扣/成本同步核对）',
                 o['cost_amount'].notna() & (o['cost_amount'] > o['pay_amount']), '中', '扩展',
                 ['order_id', 'line_no'])
        self.add('R19', '一致性', 'orders', '订单日期早于客户注册日期',
                 'order_date < customers.register_date（下单不可能早于注册）',
                 o['order_dt'].notna() & self.order_reg.notna() & (o['order_dt'] < self.order_reg),
                 '中', '扩展', ['order_id', 'customer_id'])
        # ===== 参照完整性 =====
        self.add('R20', '参照完整性', 'orders', '商品外键孤儿',
                 'product_id 非空但 products 表无对应记录',
                 o['product_id'].notna() & (~o['product_id'].isin(self.pid_set)),
                 '高', '孤儿外键', ['order_id', 'line_no', 'product_id'])
        self.add('R21', '参照完整性', 'orders', '客户外键孤儿',
                 'customer_id 非空但 customers 表无对应记录',
                 o['customer_id'].notna() & (~o['customer_id'].isin(self.cid_set)),
                 '中', '孤儿外键', ['order_id', 'line_no', 'customer_id'])
        # ===== 及时性 =====
        self.add('R22', '及时性', 'orders', '记录创建时间晚于基准日',
                 'created_at > 2026-12-01 23:59:59（巡检基准日之后）',
                 o['created_dt'] > BASE_DATE + pd.Timedelta(hours=23, minutes=59, seconds=59),
                 '中', '扩展', ['order_id', 'created_at'])
        self.add('R23', '及时性', 'orders', '时间倒挂',
                 'created_at 的日期部分早于 order_date（记录先于业务发生）',
                 o['created_dt'].notna() & o['order_dt'].notna() &
                 (o['created_dt'].dt.normalize() < o['order_dt']),
                 '高', '时间倒挂', ['order_id', 'line_no', 'order_date', 'created_at'])
        if self.version == 'v2':
            self.build_v2_rules()

    def build_v2_rules(self):
        """变更单 CR-A-01：新增退款表、客户表两个新字段、渠道枚举改名。"""
        r, o, c = self.t['refunds'], self.t['orders'], self.t['customers']
        line_keys = set(zip(o['order_id'], o['line_no'].astype(str)))
        paid = dict(zip(zip(o['order_id'], o['line_no'].astype(str)), o['pay_amount']))
        refund_sum = r.groupby([r['order_id'], r['line_no'].astype(str)])['refund_amount'].sum()
        over = []
        for _, row in r.iterrows():
            k = (row['order_id'], str(row['line_no']))
            over.append(k in paid and refund_sum.get(k, 0) > abs(paid[k]) + AMOUNT_TOL)

        self.add('R24', '完整性', 'customers', '偏好渠道缺失',
                 'prefer_channel IS NULL（新增字段，参与偏好营销时应尽量填充）',
                 c['prefer_channel'].isna(), '低', '空值', ['customer_id', 'prefer_channel'])
        self.add('R25', '有效性', 'customers', '偏好渠道取值非法',
                 'prefer_channel 非空且不在 {线上,线下,小程序,电商} 内',
                 c['prefer_channel'].notna() & (~c['prefer_channel'].isin(STD_CHANNEL)),
                 '中', '扩展', ['customer_id', 'prefer_channel'])
        self.add('R26', '有效性', 'customers', '黑名单标记取值非法',
                 'is_blacklist 不在 {是,否} 内（含空值）',
                 ~c['is_blacklist'].isin(['是', '否']), '中', '扩展', ['customer_id', 'is_blacklist'])
        self.add('R27', '有效性', 'refunds', '退款金额非正',
                 'refund_amount <= 0（退款金额为负表示反向收款，不成立）',
                 r['refund_amount'] <= 0, '高', '金额异常', ['refund_id', 'order_id', 'refund_amount'])
        self.add('R28', '一致性', 'refunds', '退款金额超过原订单行实付',
                 '同一订单行 refund_amount 合计 > |orders.pay_amount|',
                 pd.Series(over, index=r.index), '高', '扩展',
                 ['refund_id', 'order_id', 'line_no', 'refund_amount'])
        self.add('R29', '参照完整性', 'refunds', '退款单无法关联订单行',
                 'refund 的 (order_id, line_no) 在 orders 中不存在',
                 pd.Series([(row['order_id'], str(row['line_no'])) not in line_keys
                            for _, row in r.iterrows()], index=r.index),
                 '高', '孤儿外键', ['refund_id', 'order_id', 'line_no'])
        self.add('R30', '及时性', 'refunds', '退款日期早于下单日期',
                 'refund_date < 关联订单行 order_date（退款不可能早于下单）',
                 pd.Series([(row['refund_date'] is not None and str(row['order_id']) in set(o['order_id']) and
                             pd.notna(parse_date(row['refund_date'])) and
                             pd.notna(parse_date(o.loc[o['order_id'] == row['order_id'], 'order_date'].iloc[0])) and
                             parse_date(row['refund_date']) <
                             parse_date(o.loc[o['order_id'] == row['order_id'], 'order_date'].iloc[0]))
                            for _, row in r.iterrows()], index=r.index),
                 '中', '扩展', ['refund_id', 'order_id', 'refund_date'])

    # ---------------- 执行 ----------------
    def tables(self):
        tb = {'orders': self.t['orders'], 'customers': self.t['customers'], 'products': self.t['products']}
        if self.version == 'v2':
            tb['refunds'] = self.t['refunds']
        return tb

    def run(self):
        tables = self.tables()
        rows = []
        for meta in self.rules:
            rid = meta['规则编号']
            mask, tb = self.hits[rid], meta['表']
            df = tables[tb]
            hit_rows = df.loc[mask, '_row'].tolist() if len(df) == len(mask) else []
            n = int(mask.sum())
            ev = df.loc[mask, meta['证据字段']].head(5) if n else pd.DataFrame()
            ev_txt = '；'.join(' '.join(str(x) for x in r) for r in ev.values.tolist())
            rows.append({**{k: v for k, v in meta.items() if k != '证据字段'},
                         '命中记录数': n, '校验基数': len(df),
                         '命中率%': round(n / len(df) * 100, 3) if len(df) else 0,
                         '证据行号(前5)': ', '.join(str(x) for x in hit_rows[:5]),
                         '证据摘要': ev_txt})
            for hr in hit_rows:
                self.detail.append({'表': tb, '源表行号': hr, '规则编号': rid,
                                    '维度': meta['数据质量维度'], '问题类型': meta['问题类型归属'],
                                    '严重级别': meta['严重级别']})
        res = pd.DataFrame(rows)
        res.to_csv(os.path.join(OUT, f'{self.version}_21_巡检结果.csv'), index=False, encoding='utf-8-sig')
        det = pd.DataFrame(self.detail)
        det.to_csv(os.path.join(OUT, f'{self.version}_22_巡检明细.csv'), index=False, encoding='utf-8-sig')
        return res, det

    # ---------------- 质量分 ----------------
    def score(self, res, det):
        """维度适用性由「规则清单」决定（即使某维度 0 命中也要参与评分，代表该维度已检查且合格），
           违规行数来自巡检明细，维度内去重。"""
        tables = self.tables()
        order_tables = ['orders', 'customers', 'products'] + (['refunds'] if self.version == 'v2' else [])
        dims = list(WEIGHTS.keys())
        recs, table_scores = [], {}
        for tb in order_tables:
            n = len(tables[tb])
            sub = det[det['表'] == tb]
            tb_rules = res[res['表'] == tb]
            s_dim, applicable = {}, []
            for d in dims:
                if d not in set(tb_rules['数据质量维度']):
                    continue
                s = sub[sub['维度'] == d]
                vio = int(s['源表行号'].nunique()) if not s.empty else 0
                rate = vio / n
                s_dim[d] = max(0.0, 100 * (1 - rate))
                applicable.append(d)
                recs.append({'表': tb, '维度': d, '违规行数(去重)': vio, '表行数': n,
                             '行级违规率%': round(rate * 100, 3), '维度得分': round(s_dim[d], 2),
                             '规则数': int(tb_rules[tb_rules['数据质量维度'] == d]['规则编号'].nunique())})
            wsum = sum(WEIGHTS[d] for d in applicable)
            tscore = sum(WEIGHTS[d] / wsum * s_dim[d] for d in applicable) if applicable else 100.0
            table_scores[tb] = round(tscore, 2)
            recs.append({'表': tb, '维度': '表合计', '违规行数(去重)': None, '表行数': n,
                         '行级违规率%': None, '维度得分': round(tscore, 2), '规则数': len(applicable)})
        score_df = pd.DataFrame(recs)
        score_df.to_csv(os.path.join(OUT, f'{self.version}_23_质量分_维度.csv'), index=False, encoding='utf-8-sig')
        ts = pd.DataFrame([{'表': k, '表行数': len(tables[k]), '表质量分': v,
                            '行数占比': round(len(tables[k]) / sum(len(tables[x]) for x in order_tables), 4)}
                           for k, v in table_scores.items()])
        main = ['orders', 'customers', 'products']
        total = sum(len(tables[k]) * table_scores[k] for k in main) / sum(len(tables[k]) for k in main)
        ts.loc[len(ts)] = ['三张主表合计(行数加权)', sum(len(tables[k]) for k in main), round(total, 2), 1.0]
        ts.to_csv(os.path.join(OUT, f'{self.version}_24_质量分_表.csv'), index=False, encoding='utf-8-sig')
        return score_df, ts, table_scores, round(total, 2)

    def sensitivity(self, det, res):
        tables = self.tables()
        main = ['orders', 'customers', 'products']
        base_w = dict(WEIGHTS)

        def total_with(w):
            per = {}
            for tb in main:
                n = len(tables[tb])
                sub = det[det['表'] == tb]
                tb_rules = res[res['表'] == tb]
                s_dim, ap = {}, []
                for d in w:
                    if d not in set(tb_rules['数据质量维度']):
                        continue
                    s = sub[sub['维度'] == d]
                    vio = int(s['源表行号'].nunique()) if not s.empty else 0
                    s_dim[d] = 100 * (1 - vio / n)
                    ap.append(d)
                if not ap:
                    per[tb] = 100.0
                    continue
                ws = sum(w[d] for d in ap)
                per[tb] = sum(w[d] / ws * s_dim[d] for d in ap)
            tot = sum(len(tables[k]) * per[k] for k in main) / sum(len(tables[k]) for k in main)
            return tot, per

        base_total, base_per = total_with(base_w)
        out = [{'方案': '基准权重', '调整维度': '-', '调整幅度(百分点)': 0,
                '改后权重': json.dumps({k: round(v, 3) for k, v in base_w.items()}, ensure_ascii=False),
                '总分': round(base_total, 2), '总分变化': 0.0,
                'orders得分': round(base_per['orders'], 2),
                'customers得分': round(base_per['customers'], 2),
                'products得分': round(base_per['products'], 2)}]
        for d in WEIGHTS:
            for delta in (10, -10):
                w = dict(base_w)
                new = round(w[d] + delta / 100, 4)
                if new < 0:
                    continue
                w[d] = new
                others = {k: v for k, v in base_w.items() if k != d}
                scale = (1 - new) / sum(others.values())
                for k in others:
                    w[k] = round(others[k] * scale, 4)
                tot, per = total_with(w)
                out.append({'方案': f'{d}{"+" if delta > 0 else "-"}10pp', '调整维度': d,
                            '调整幅度(百分点)': delta,
                            '改后权重': json.dumps({k: round(v, 3) for k, v in w.items()}, ensure_ascii=False),
                            '总分': round(tot, 2), '总分变化': round(tot - base_total, 2),
                            'orders得分': round(per['orders'], 2),
                            'customers得分': round(per['customers'], 2),
                            'products得分': round(per['products'], 2)})
        df = pd.DataFrame(out)
        df.to_csv(os.path.join(OUT, f'{self.version}_25_权重敏感性.csv'), index=False, encoding='utf-8-sig')
        return df


def reconcile(det, tables):
    """机器巡检 vs 人工台账：只在 40 行样本范围内、按「行 × 问题类型」逐条对账。"""
    path = os.path.join(BASE, '06_过程', '手算稿', '人工问题台账_40行.csv')
    if not os.path.exists(path):
        return None
    led = pd.read_csv(path, dtype=str, keep_default_na=False)
    sample_rows = set(int(x) for x in led['源表行号'])
    pairs_manual = set()
    for _, r in led.iterrows():
        if r['判定结果'] == '无问题':
            continue
        for t in SIX:
            if r.get(t, '') not in ('', '否', 'nan'):
                pairs_manual.add((int(r['源表行号']), t))
    pairs_machine = set()
    for _, r in det.iterrows():
        if r['表'] == 'orders' and int(r['源表行号']) in sample_rows and r['问题类型'] in SIX:
            pairs_machine.add((int(r['源表行号']), r['问题类型']))
    inter, miss, false_p = pairs_manual & pairs_machine, pairs_manual - pairs_machine, pairs_machine - pairs_manual
    rows_out = []
    for row in sorted(sample_rows):
        m = sorted(t for (rr, t) in pairs_manual if rr == row)
        k = sorted(set(t for (rr, t) in pairs_machine if rr == row))
        if m == k:
            concl = '一致'
        elif set(m) - set(k):
            concl = '机器漏报'
        else:
            concl = '机器误报'
        rows_out.append({'源表行号': row, '人工判定': '、'.join(m) if m else '无问题',
                         '机器判定': '、'.join(k) if k else '无问题', '对账结论': concl})
    rec = pd.DataFrame(rows_out)
    rec.to_csv(os.path.join(OUT, '27_对账明细_40行.csv'), index=False, encoding='utf-8-sig')
    summ = pd.DataFrame([
        ['人工台账问题条数(行×类型)', len(pairs_manual)],
        ['机器命中问题条数(六类口径)', len(pairs_machine)],
        ['双方一致条数(命中)', len(inter)],
        ['机器漏报条数', len(miss)],
        ['机器误报条数', len(false_p)],
        ['检出率%(命中/人工条数)', round(len(inter) / len(pairs_manual) * 100, 2) if pairs_manual else 0],
        ['误报率%(误报/机器条数)', round(len(false_p) / len(pairs_machine) * 100, 2) if pairs_machine else 0],
        ['漏报明细', '；'.join(f'行{r}/{t}' for r, t in sorted(miss)) or '无'],
        ['误报明细', '；'.join(f'行{r}/{t}' for r, t in sorted(false_p)) or '无'],
        ['对账口径', '仅比较六类问题；一致性/及时性扩展规则不计入本表，避免口径外命中被误判为误报'],
    ], columns=['项目', '数值'])
    summ.to_csv(os.path.join(OUT, '27_对账汇总.csv'), index=False, encoding='utf-8-sig')
    return rec, summ


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--version', default='v1', choices=['v1', 'v2'])
    a = ap.parse_args()
    qa = QA(load_all(), a.version)
    qa.build_rules()
    res, det = qa.run()
    score_df, ts, table_scores, total = qa.score(res, det)
    sens = qa.sensitivity(det, res)
    lines = [res[['规则编号', '数据质量维度', '表', '规则名称', '命中记录数', '命中率%']].to_string(),
             '', ts.to_string(), f'总质量分(三张主表行数加权) = {total}',
             '', '敏感性:', sens[['方案', '总分', '总分变化']].to_string()]
    if a.version == 'v1':
        r = reconcile(det, qa.tables())
        if r:
            lines += ['', '对账:', r[1].to_string()]
    txt = '\n'.join(lines)
    with open(os.path.join(OUT, f'{a.version}_00_运行输出.txt'), 'w', encoding='utf-8') as f:
        f.write(txt)
    return qa, res, det, score_df, ts, table_scores, total, sens


if __name__ == '__main__':
    main()
