# -*- coding: utf-8 -*-
"""
图表生成（题目A）—— 马心雨 202364101
输出 02_分析/图表/图N_图名.png，dpi=200、宽 2400 px，满足「≥150dpi、≥1200px」要求。
所有数值直接取自 02_分析/中间结果 的巡检结果与质量分表，保证图与表一一对应、可复跑。
"""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
import pandas as pd
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(BASE, '02_分析', '中间结果')
FIG = os.path.join(BASE, '02_分析', '图表')
os.makedirs(FIG, exist_ok=True)

# ---- 中文字体与负号配置（任务书第 3.1 条） ----
for fp in ['C:/Windows/Fonts/simhei.ttf', 'C:/Windows/Fonts/msyh.ttc', 'C:/Windows/Fonts/simsun.ttc']:
    if os.path.exists(fp):
        font_manager.fontManager.addfont(fp)
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'SimSun']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.dpi'] = 200
plt.rcParams['savefig.dpi'] = 200

# 统一配色：同类统一色，避开红绿对比
C_ORD, C_CUS, C_PRO, C_REF = '#2F5597', '#7C4DFF', '#0F9D8F', '#C77700'
DIMS = ['完整性', '唯一性', '有效性', '一致性', '参照完整性', '及时性']

sd = pd.read_csv(os.path.join(OUT, 'v2_23_质量分_维度.csv'))
# 图1 使用 v1 基线维度得分（v1_23）；v2 的结构位移见图4 与报告 4.2
sd1 = pd.read_csv(os.path.join(OUT, 'v1_23_质量分_维度.csv'))
det = pd.read_csv(os.path.join(OUT, 'v1_22_巡检明细.csv'))
SIX = ('空值', '重复', '孤儿外键', '格式不一致', '金额异常', '时间倒挂')
res1 = pd.read_csv(os.path.join(OUT, 'v1_21_巡检结果.csv'))
t1 = pd.read_csv(os.path.join(OUT, 'v1_24_质量分_表.csv'))
t2 = pd.read_csv(os.path.join(OUT, 'v2_24_质量分_表.csv'))

# ---------- 图1：按质量维度的得分对比（三张表 × 六个维度） ----------
pivot = sd1[sd1['维度'] != '表合计'].pivot_table(index='维度', columns='表', values='维度得分')
pivot = pivot.reindex(DIMS)
fig, ax = plt.subplots(figsize=(12, 6.4))
x = np.arange(len(DIMS))
w = 0.26
for i, (tb, color, label) in enumerate([('orders', C_ORD, '订单表 orders（25,997 行）'),
                                       ('customers', C_CUS, '客户表 customers（2,500 行）'),
                                       ('products', C_PRO, '商品表 products（400 行）')]):
    vals = pivot[tb].values if tb in pivot else np.full(len(DIMS), np.nan)
    ax.bar(x + (i - 1) * w, np.nan_to_num(vals), width=w, color=color, label=label,
           edgecolor='white', linewidth=0.6)
    for xi, v in zip(x + (i - 1) * w, vals):
        if np.isnan(v):
            ax.text(xi, 3, '未设规则', ha='center', va='bottom', fontsize=8, rotation=90, color='#888')
        else:
            ax.text(xi, v + 0.8, f'{v:.1f}', ha='center', va='bottom', fontsize=8.5, color='#333')
ax.set_xticks(x)
ax.set_xticklabels(DIMS, fontsize=11)
ax.set_ylabel('维度得分（分，满分 100）', fontsize=11)
ax.set_ylim(0, 108)
ax.axhline(90, color='#B0B0B0', ls='--', lw=0.9)
ax.text(5.45, 90.8, '90 分参考线', fontsize=8.5, color='#666', ha='right')
ax.set_title('图1  按数据质量维度的得分对比（v1 口径；满分：维度得分 = 100×(1-维度行级违规率)）', fontsize=12.5, pad=30)
ax.legend(frameon=False, fontsize=9.5, loc='lower center', bbox_to_anchor=(0.5, 1.005), ncol=3)
ax.grid(axis='y', alpha=0.25)
ax.set_axisbelow(True)
for s in ['top', 'right']:
    ax.spines[s].set_visible(False)
fig.text(0.5, 0.005,
         '图注：柱高为该表在该维度的得分，越高越好；「未设规则」表示该维度对该表不适用（商品表无外键与时间字段）。\n'
         '局限：得分以行级违规率等权折算，未按金额加权，大额订单与小额订单的违规影响被视为等同。',
         ha='center', fontsize=8.5, color='#555')
fig.tight_layout(rect=(0, 0.062, 1, 0.945))
fig.savefig(os.path.join(FIG, '图1_按质量维度的得分对比.png'), dpi=200)
plt.close(fig)

# ---------- 图2：按表的记录数与问题数对比 ----------
six = det[det['问题类型'].isin(SIX)]
rows = []
for tb, n in [('orders', 25997), ('customers', 2500), ('products', 400)]:
    rows.append({'表': tb, '记录数': n,
                 '六类问题行数(去重)': int(six[six['表'] == tb]['源表行号'].nunique())})
r2 = pd.DataFrame(rows)
fig, ax = plt.subplots(figsize=(12, 6.2))
x = np.arange(len(r2))
w = 0.34
b1 = ax.bar(x - w / 2, r2['记录数'], width=w, color='#4472C4', label='记录数（行）')
b2 = ax.bar(x + w / 2, r2['六类问题行数(去重)'], width=w, color='#ED7D31', label='六类问题行数（行，去重）')
ax.set_yscale('log')
for b, v in list(zip(b1, r2['记录数'])) + list(zip(b2, r2['六类问题行数(去重)'])):
    ax.text(b.get_x() + b.get_width() / 2, max(v * 1.12, 55), f'{v:,}', ha='center', va='bottom', fontsize=9.5)
ax.set_xticks(x)
ax.set_xticklabels([f'订单表 orders\n问题占比 {r2.loc[0, "六类问题行数(去重)"] / r2.loc[0, "记录数"] * 100:.2f}%',
                    f'客户表 customers\n问题占比 {r2.loc[1, "六类问题行数(去重)"] / r2.loc[1, "记录数"] * 100:.2f}%',
                    f'商品表 products\n问题占比 {r2.loc[2, "六类问题行数(去重)"] / r2.loc[2, "记录数"] * 100:.2f}%'], fontsize=10.5)
ax.set_ylabel('行数（行，纵轴为对数刻度）', fontsize=11)
ax.set_ylim(30, 70000)
ax.set_title('图2  三张表的记录数与六类问题行数对比（v1 原始数据，巡检基准日 2026-12-01）', fontsize=12.5, pad=30)
ax.legend(frameon=False, fontsize=9.5, loc='lower center', bbox_to_anchor=(0.5, 1.005), ncol=2)
ax.grid(axis='y', alpha=0.25)
ax.set_axisbelow(True)
for s in ['top', 'right']:
    ax.spines[s].set_visible(False)
fig.text(0.5, 0.005,
         '图注：三表行数相差两个数量级，故纵轴取对数；订单表六类问题行占比 26.36%，远高于客户表 5.20% 与商品表 8.50%，'
         '说明治理重点在交易明细而非主数据。\n局限：问题行数为六类口径去重行数，不含一致性/及时性扩展规则，占比不能与质检总分直接换算。',
         ha='center', fontsize=8.5, color='#555')
fig.tight_layout(rect=(0, 0.062, 1, 0.945))
fig.savefig(os.path.join(FIG, '图2_按表的记录数与问题数对比.png'), dpi=200)
plt.close(fig)

# ---------- 图3：按维度的问题行数构成（三表堆叠） ----------
d3 = det[det['问题类型'].isin(SIX)].groupby(['维度', '表'])['源表行号'].nunique().unstack(fill_value=0)
d3 = d3.reindex(DIMS).fillna(0)
fig, ax = plt.subplots(figsize=(12, 6.0))
bottom = np.zeros(len(DIMS))
for tb, color in [('orders', C_ORD), ('customers', C_CUS), ('products', C_PRO)]:
    v = d3[tb].values if tb in d3 else np.zeros(len(DIMS))
    ax.bar(DIMS, v, bottom=bottom, color=color, label={'orders': '订单表', 'customers': '客户表', 'products': '商品表'}[tb],
           edgecolor='white', linewidth=0.6)
    bottom += v
for i, tot in enumerate(bottom):
    ax.text(i, tot + max(bottom) * 0.012, f'{int(tot):,}', ha='center', fontsize=9.5)
ax.set_ylabel('问题行数（行，维度内去重）', fontsize=11)
ax.set_title('图3  六类问题在六个质量维度上的分布（v1 原始数据，按表堆叠）', fontsize=12.5, pad=12)
ax.legend(frameon=False, fontsize=9.5)
ax.grid(axis='y', alpha=0.25)
ax.set_axisbelow(True)
for s in ['top', 'right']:
    ax.spines[s].set_visible(False)
ax.set_ylim(0, max(bottom) * 1.14)
fig.text(0.5, 0.005,
         '图注：一致性与有效性是问题最集中的两个维度，一致性 100% 来自订单表；客户表与商品表的问题几乎全部落在有效性（枚举/格式）。\n'
         '局限：同一行可能同时违反同维度多条规则，此处按行去重，故合计行数小于规则命中数之和。',
         ha='center', fontsize=8.5, color='#555')
fig.tight_layout(rect=(0, 0.062, 1, 0.945))
fig.savefig(os.path.join(FIG, '图3_按维度的问题行数分布.png'), dpi=200)
plt.close(fig)

# ---------- 图4：v1 与 v2 表质量分对比（变更响应） ----------
cmp = t1[['表', '表质量分']].rename(columns={'表质量分': 'v1'}).merge(
    t2[['表', '表质量分']].rename(columns={'表质量分': 'v2'}), on='表', how='outer')
cmp = cmp[cmp['表'].isin(['orders', 'customers', 'products', '三张主表合计(行数加权)'])]
cmp['序'] = cmp['表'].map({'orders': 1, 'customers': 2, 'products': 3, '三张主表合计(行数加权)': 4})
cmp = cmp.sort_values('序')
labels = {'orders': '订单表', 'customers': '客户表', 'products': '商品表', '三张主表合计(行数加权)': '三表合计'}
fig, ax = plt.subplots(figsize=(11, 5.8))
x = np.arange(len(cmp))
w = 0.32
ax.bar(x - w / 2, cmp['v1'], width=w, color='#8FAADC', label='v1（变更前）')
ax.bar(x + w / 2, cmp['v2'], width=w, color='#2F5597', label='v2（变更后）')
for i, (a, b) in enumerate(zip(cmp['v1'], cmp['v2'])):
    ax.text(i - w / 2, a + 0.5, f'{a:.2f}', ha='center', fontsize=9)
    ax.text(i + w / 2, b + 0.5, f'{b:.2f}', ha='center', fontsize=9)
    ax.text(i, 61.5, f'{b - a:+.2f}', ha='center', fontsize=10, color='#C00000',
            bbox=dict(boxstyle='round,pad=0.18', fc='white', ec='none', alpha=0.85))
ax.set_xticks(x)
ax.set_xticklabels([labels[i] for i in cmp['表']], fontsize=11)
ax.set_ylabel('表质量分（分，满分 100）', fontsize=11)
ax.set_ylim(58, 104)
ax.set_title('图4  变更单 CR-A-01 前后各表质量分对比（口径：行级违规率折算，三表合计按行数加权）', fontsize=12, pad=12)
ax.legend(frameon=False, fontsize=9.5, loc='upper right', ncol=2)
ax.grid(axis='y', alpha=0.25)
ax.set_axisbelow(True)
for s in ['top', 'right']:
    ax.spines[s].set_visible(False)
fig.text(0.5, 0.005,
         '图注：订单表 +1.12 分来自渠道枚举映射后 R12 命中清零；客户表 -11.98 分来自新增字段 prefer_channel 35.92% 缺失。\n'
         '局限：v2 的客户表已换为新版本文件，两期客户表字段集不同，分数差异同时包含「数据变化」与「口径扩容」两种原因。',
         ha='center', fontsize=8.5, color='#555')
fig.tight_layout(rect=(0, 0.062, 1, 0.945))
fig.savefig(os.path.join(FIG, '图4_v1与v2质量分对比.png'), dpi=200)
plt.close(fig)

# 供报告与页面引用的数字
summary = {
    'six_rows': rows,
    'dims_v2': pivot.to_dict(),
    'diff': cmp.to_dict('records'),
}
pd.DataFrame(rows).to_csv(os.path.join(OUT, '32_图表数据源_表级问题数.csv'), index=False, encoding='utf-8-sig')
print('charts done')
