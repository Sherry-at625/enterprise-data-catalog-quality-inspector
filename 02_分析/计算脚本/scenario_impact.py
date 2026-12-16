# -*- coding: utf-8 -*-
"""
整改情景测算：假设某组规则全部整改到位（违规行归零），重算质量分。
作者：马心雨  学号：202364101
口径：
  1. 只从 v1 巡检明细中剔除指定规则编号命中的行，其余规则命中保持不变；
  2. 维度内仍按行去重（同一行命中同维度多条规则只扣一次）；
  3. 维度得分 = 100 × (1 - 维度违规行数 / 表行数)，表得分 = 适用维度按权重加权；
  4. 三表总分 = 按表行数加权；权重与 qa_engine.py 完全一致。
输出：02_分析/中间结果/33_整改情景测算.csv
"""
import os
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(BASE, '02_分析', '中间结果')

WEIGHTS = {'完整性': 0.20, '唯一性': 0.15, '有效性': 0.20,
           '一致性': 0.20, '参照完整性': 0.15, '及时性': 0.10}

det = pd.read_csv(os.path.join(OUT, 'v1_22_巡检明细.csv'), dtype={'源表行号': str})
sd = pd.read_csv(os.path.join(OUT, 'v1_23_质量分_维度.csv'))
sd = sd[(sd['维度'].notna()) & (sd['维度'] != '表合计') & (sd['维度'].isin(WEIGHTS))]
TABLES = ['orders', 'customers', 'products']
ROWS = {t: int(sd[sd['表'] == t]['表行数'].iloc[0]) for t in TABLES}
APPLY = {t: sd[sd['表'] == t]['维度'].unique().tolist() for t in TABLES}

SCEN = [
    ('基准（v1 现状）', []),
    ('情景1 统一注册日期口径，修复订单早于注册', ['R19']),
    ('情景2 治理订单金额链路（数量/折扣/单价/实付/勾稽）', ['R07', 'R08', 'R09', 'R10', 'R17']),
    ('情景3 清理主键与参照（重复行/商品孤儿/客户孤儿）', ['R04', 'R20', 'R21']),
    ('情景4 格式标准化（渠道/日期/品类/手机号/邮箱/门店）',
     ['R11', 'R12', 'R13', 'R14', 'R15', 'R16']),
    ('情景5 上述四项全部完成', ['R19', 'R07', 'R08', 'R09', 'R10', 'R17',
                                'R04', 'R20', 'R21', 'R11', 'R12', 'R13',
                                'R14', 'R15', 'R16']),
    ('情景6 报告建议三项完成（1+2+4）', ['R19', 'R07', 'R08', 'R09', 'R10', 'R17',
                                        'R11', 'R12', 'R13', 'R14', 'R15', 'R16']),
]

rows = []
for name, fix in SCEN:
    d = det[~det['规则编号'].isin(fix)] if fix else det
    scores, detail = {}, []
    for t in TABLES:
        sub = d[d['表'] == t]
        s = 0.0
        wsum = 0.0
        for dm in APPLY[t]:
            bad = sub[sub['维度'] == dm]['源表行号'].nunique()
            ds = 100.0 * (1 - bad / ROWS[t])
            s += WEIGHTS[dm] * ds
            wsum += WEIGHTS[dm]
            detail.append((t, dm, bad, round(ds, 2)))
        scores[t] = s / wsum
    total = sum(scores[t] * ROWS[t] for t in TABLES) / sum(ROWS.values())
    base = rows[0] if rows else None
    rows.append({'方案': name, 'orders得分': round(scores['orders'], 2),
                 'customers得分': round(scores['customers'], 2),
                 'products得分': round(scores['products'], 2),
                 '三表总分': round(total, 2)})

res = pd.DataFrame(rows)
base_total = res.loc[0, '三表总分']
res['总分变化'] = (res['三表总分'] - base_total).round(2)
res.to_csv(os.path.join(OUT, '33_整改情景测算.csv'), index=False, encoding='utf-8-sig')

print(res.to_string(index=False))
print('\n各情景按总分变化排序（不含基准）：')
print(res.iloc[1:].sort_values('总分变化', ascending=False)[['方案', '总分变化']].to_string(index=False))
