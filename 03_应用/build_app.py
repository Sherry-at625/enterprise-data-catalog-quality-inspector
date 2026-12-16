# -*- coding: utf-8 -*-
"""
生成单文件离线应用：03_应用/数据资产目录与质量巡检助手.html
作者：马心雨  学号：202364101
所有数据来自 02_分析 的产物，页面不连网络、不依赖 CDN，双击即可打开。
"""
import os, json
import pandas as pd

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, '02_分析', '中间结果')
ANA = os.path.join(BASE, '02_分析')
APP = os.path.join(BASE, '03_应用')
os.makedirs(APP, exist_ok=True)


def read(p, **kw):
    return pd.read_csv(p, dtype=str, keep_default_na=False).fillna('')


dic = read(os.path.join(ANA, '数据字典.csv'))
dic2 = read(os.path.join(ANA, '数据字典_v2新增字段.csv'))
rules = read(os.path.join(ANA, '质量规则清单.csv'))
res1 = read(os.path.join(OUT, 'v1_21_巡检结果.csv'))
res2 = read(os.path.join(OUT, 'v2_21_巡检结果.csv'))
sd1 = read(os.path.join(OUT, 'v1_23_质量分_维度.csv'))
sd2 = read(os.path.join(OUT, 'v2_23_质量分_维度.csv'))
t1 = read(os.path.join(OUT, 'v1_24_质量分_表.csv'))
t2 = read(os.path.join(OUT, 'v2_24_质量分_表.csv'))
sens = read(os.path.join(OUT, 'v1_25_权重敏感性.csv'))
sens2 = read(os.path.join(OUT, 'v2_25_权重敏感性.csv'))
rec = read(os.path.join(OUT, '27_对账明细_40行.csv'))
recs = read(os.path.join(OUT, '27_对账汇总.csv'))
diff = read(os.path.join(OUT, '28_v1_v2_规则命中差异.csv'))
diffscore = read(os.path.join(OUT, '29_v1_v2_质量分差异.csv'))
overt = read(os.path.join(OUT, '30_被推翻的历史结论.csv'))
prob = read(os.path.join(OUT, '31_主要问题清单.csv'))

DATA = {
    'meta': {'student': '马心雨', 'sid': '202364101',
             'title': '企业数据资产目录与质量巡检助手',
             'class': '23级大数据（数据管理方向）班', 'base_date': '2026-12-01',
             'seed': '20261015'},
    'dict': dic.to_dict('records'),
    'dict2': dic2.to_dict('records'),
    'rules': rules.to_dict('records'),
    'res1': res1.to_dict('records'),
    'res2': res2.to_dict('records'),
    'sd1': sd1.to_dict('records'),
    'sd2': sd2.to_dict('records'),
    't1': t1.to_dict('records'),
    't2': t2.to_dict('records'),
    'sens': sens.to_dict('records'),
    'sens2': sens2.to_dict('records'),
    'rec': rec.to_dict('records'),
    'recs': recs.to_dict('records'),
    'diff': diff.to_dict('records'),
    'diffscore': diffscore.to_dict('records'),
    'overt': overt.to_dict('records'),
    'prob': prob.to_dict('records'),
}

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>企业数据资产目录与质量巡检助手 | 202364101 马心雨</title>
<style>
  :root{
    --ink:#1f2328; --muted:#667085; --line:#e4e7ec; --bg:#f6f7f9; --card:#ffffff;
    --accent:#2f5597; --accent2:#0f9d8f; --warn:#b54708; --bad:#b42318; --good:#027a48;
    --chip:#eef2f8;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
       font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Microsoft YaHei","PingFang SC",sans-serif;
       font-size:14px;line-height:1.55;}
  header{background:linear-gradient(135deg,#1f3a6e,#2f5597 60%,#3c6fbf);color:#fff;padding:22px 28px 18px;}
  header h1{margin:0 0 6px;font-size:20px;letter-spacing:.5px;}
  header .sub{opacity:.9;font-size:12.5px;}
  header .tag{display:inline-block;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.28);
              border-radius:999px;padding:2px 10px;margin-right:8px;font-size:12px;}
  nav{background:var(--card);border-bottom:1px solid var(--line);padding:0 20px;position:sticky;top:0;z-index:20;
      display:flex;gap:4px;overflow-x:auto;}
  nav button{background:none;border:none;padding:13px 14px;font-size:14px;color:var(--muted);cursor:pointer;
             border-bottom:2px solid transparent;white-space:nowrap;font-family:inherit;}
  nav button:hover{color:var(--accent);}
  nav button.on{color:var(--accent);border-bottom-color:var(--accent);font-weight:600;}
  main{padding:20px 24px 60px;max-width:1440px;margin:0 auto;}
  section{display:none;}
  section.on{display:block;}
  h2{font-size:16px;margin:6px 0 12px;padding-left:10px;border-left:4px solid var(--accent);}
  h3{font-size:14.5px;margin:18px 0 8px;color:#344054;}
  .kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(158px,1fr));gap:12px;margin-bottom:18px;}
  .kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;}
  .kpi .v{font-size:24px;font-weight:700;color:var(--accent);line-height:1.2;}
  .kpi .l{font-size:12px;color:var(--muted);margin-top:4px;}
  .card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px;margin-bottom:16px;}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px;}
  .grid3{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px;}
  table{width:100%;border-collapse:collapse;font-size:12.6px;}
  th,td{padding:7px 9px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top;}
  th{background:#f2f4f7;color:#344054;font-weight:600;position:sticky;top:0;font-size:12px;}
  tbody tr:hover{background:#f8fafc;}
  .scroll{max-height:520px;overflow:auto;border:1px solid var(--line);border-radius:8px;}
  .num{text-align:right;font-variant-numeric:tabular-nums;}
  .muted{color:var(--muted);font-size:12px;}
  .pill{display:inline-block;border-radius:6px;padding:1px 7px;font-size:11.5px;background:var(--chip);color:#344054;}
  .pill.h{background:#fee4e2;color:#912018;}
  .pill.m{background:#fef0c7;color:#7a2e0e;}
  .pill.l{background:#e9f7ef;color:#05603a;}
  .pill.g{background:#eaf2fe;color:#1d4ed8;}
  input[type=search],select{border:1px solid var(--line);border-radius:8px;padding:7px 10px;font-size:13px;
          font-family:inherit;background:#fff;color:var(--ink);}
  .toolbar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-bottom:10px;}
  .toolbar input[type=search]{flex:1;min-width:220px;}
  .bar{height:20px;border-radius:4px;background:var(--accent);display:inline-block;vertical-align:middle;}
  .bar.alt{background:var(--accent2);}
  .barrow{display:flex;align-items:center;gap:8px;margin:3px 0;font-size:12.5px;}
  .barrow .nm{width:96px;color:#475467;flex:none;}
  .barrow .vv{width:56px;text-align:right;font-variant-numeric:tabular-nums;color:#344054;flex:none;}
  .note{background:#f8fafc;border:1px dashed var(--line);border-radius:8px;padding:10px 12px;
        font-size:12.3px;color:#475467;margin-top:10px;}
  .note b{color:var(--ink);}
  .tagline{font-size:12px;color:var(--muted);}
  .split{display:grid;grid-template-columns:1.05fr .95fr;gap:16px;}
  @media(max-width:980px){.grid2,.split{grid-template-columns:1fr;}}
  footer{max-width:1440px;margin:0 auto;padding:0 24px 40px;color:var(--muted);font-size:12px;}
  .hl{background:#fff4e5;border-left:3px solid #f79009;padding:8px 12px;border-radius:6px;font-size:12.5px;margin:8px 0;}
  .ok{color:var(--good);font-weight:600}
  .nk{color:var(--bad);font-weight:600}
</style>
</head>
<body>
<header>
  <h1>企业数据资产目录与质量巡检助手</h1>
  <div class="sub">
    <span class="tag">题目 A · 数据管理方向</span>
    <span class="tag">巡检基准日 2026-12-01</span>
    <span class="tag">随机种子 20261015</span>
    <span class="tag">v2（含变更单 CR-A-01）</span>
  </div>
  <div class="sub" style="margin-top:8px">姓名：马心雨　学号：202364101　班级：23级大数据（数据管理方向）班</div>
</header>
<nav id="nav"></nav>
<main>
  <section id="s0" class="on">
    <h2>一、资产总览</h2>
    <div class="kpis" id="kpis"></div>
    <div class="split">
      <div class="card">
        <h3>三张主表 vs 六类问题行数（v1 原始数据）</h3>
        <div id="chart2"></div>
        <div class="note">纵轴为行数；问题行数为<b>六类口径去重行数</b>（空值/重复/孤儿外键/格式不一致/金额异常/时间倒挂），
          不含一致性与及时性扩展规则，因此不能与质量分直接换算。</div>
      </div>
      <div class="card">
        <h3>按维度的质量分（v2 口径）</h3>
        <div id="chart1"></div>
        <div class="note">维度得分 = 100 × (1 − 该维度行级违规率)；表得分为适用维度按权重加权；
          三表合计按行数加权（订单表占 89.96%）。</div>
      </div>
    </div>
    <div class="card">
      <h3>本次巡检的十条要点</h3>
      <ol id="points" style="margin:0;padding-left:22px;font-size:13px;color:#344054"></ol>
    </div>
  </section>

  <section id="s1">
    <h2>二、数据资产目录</h2>
    <div class="grid3" id="tablecards"></div>
    <div class="card">
      <h3>字段字典（31 个字段 × 9 项属性；v2 另增 2 个字段）</h3>
      <div class="toolbar">
        <input type="search" id="q" placeholder="按字段名、中文业务含义、取值范围检索，例如 store_id / 渠道 / S99">
        <select id="ftab"><option value="">全部表</option></select>
        <select id="fver"><option value="">v1+v2</option><option value="v1">仅 v1</option><option value="v2">仅 v2 新增</option></select>
        <span class="muted" id="cnt"></span>
      </div>
      <div class="scroll"><table id="dictTable"></table></div>
    </div>
  </section>

  <section id="s2">
    <h2>三、质量规则与巡检结果</h2>
    <div class="card">
      <div class="toolbar">
        <input type="search" id="qr" placeholder="按规则编号、规则名称、判定条件检索">
        <select id="qdim"><option value="">全部维度</option></select>
        <select id="qtab"><option value="">全部表</option></select>
      </div>
      <div class="scroll"><table id="ruleTable"></table></div>
      <div class="note">共 23 条 v1 规则 + 7 条 v2 新增规则，覆盖完整性、唯一性、有效性、一致性、参照完整性、及时性六个维度。
        每条规则的命中结果都给出证据行号，可直接回到原始 CSV 复现。</div>
    </div>
  </section>

  <section id="s3">
    <h2>四、机器巡检 × 人工台账对账</h2>
    <div class="kpis" id="reckpi"></div>
    <div class="split">
      <div class="card"><h3>对账汇总（仅六类口径）</h3><table id="recSum"></table>
        <div class="note">对账范围限定在 40 行样本；一致性/及时性扩展规则不计入，避免把口径外命中误判为误报。</div>
      </div>
      <div class="card"><h3>40 行逐行对账</h3><div class="scroll" style="max-height:420px"><table id="recTab"></table></div></div>
    </div>
  </section>

  <section id="s4">
    <h2>五、质量分模型与权重敏感性</h2>
    <div class="card"><h3>三张主表 + 退款表的质量分（v2）</h3><table id="scoreTab"></table>
      <div class="note">维度权重：完整性 0.20、唯一性 0.15、有效性 0.20、一致性 0.20、参照完整性 0.15、及时性 0.10；
        来源为业务影响面 × 修复成本，理由见 06_过程/决策日志.md 决策 6。</div>
    </div>
    <div class="card"><h3>单一维度权重 ±10 个百分点的敏感性（v1 基准 90.22 分）</h3><table id="sensTab"></table>
      <div class="note">其余维度按原比例缩放，保证权重合计为 1；每行都可按公式复算：表得分 = Σ(权重 × 维度得分)。</div>
    </div>
  </section>

  <section id="s5">
    <h2>六、血缘关系（v2）</h2>
    <div class="card">
      <svg viewBox="0 0 900 320" width="100%" style="max-height:360px">
        <defs>
          <marker id="ar" markerWidth="9" markerHeight="9" refX="7" refY="3" orient="auto">
            <path d="M0,0 L0,6 L7,3 z" fill="#667085"/>
          </marker>
        </defs>
        <rect x="30" y="26" width="180" height="62" rx="8" fill="#eaf2fe" stroke="#2f5597"/>
        <text x="120" y="50" text-anchor="middle" font-size="13" font-weight="700" fill="#1f3a6e">products 商品表</text>
        <text x="120" y="70" text-anchor="middle" font-size="11.5" fill="#475467">400 行 · 主键 product_id</text>

        <rect x="30" y="196" width="180" height="62" rx="8" fill="#f4f0ff" stroke="#7c4dff"/>
        <text x="120" y="220" text-anchor="middle" font-size="13" font-weight="700" fill="#4b2ea8">customers 客户表</text>
        <text x="120" y="240" text-anchor="middle" font-size="11.5" fill="#475467">2,500 行 · 主键 customer_id</text>

        <rect x="330" y="110" width="210" height="66" rx="8" fill="#e9f7ef" stroke="#0f9d8f"/>
        <text x="435" y="136" text-anchor="middle" font-size="13" font-weight="700" fill="#05603a">orders 订单表（事实表）</text>
        <text x="435" y="158" text-anchor="middle" font-size="11.5" fill="#475467">25,997 行 · 键 (order_id, line_no)</text>

        <rect x="650" y="60" width="210" height="62" rx="8" fill="#fff4e5" stroke="#f79009"/>
        <text x="755" y="84" text-anchor="middle" font-size="13" font-weight="700" fill="#7a2e0e">refunds 退款表（v2 新增）</text>
        <text x="755" y="104" text-anchor="middle" font-size="11.5" fill="#475467">200 行 · 主键 refund_id</text>

        <rect x="650" y="200" width="210" height="62" rx="8" fill="#f2f4f7" stroke="#98a2b3"/>
        <text x="755" y="224" text-anchor="middle" font-size="13" font-weight="700" fill="#344054">channel_map 渠道映射（v2）</text>
        <text x="755" y="244" text-anchor="middle" font-size="11.5" fill="#475467">7 种旧写法 → 4 个标准值</text>

        <line x1="210" y1="60" x2="328" y2="126" stroke="#667085" marker-end="url(#ar)"/>
        <text x="238" y="88" font-size="11" fill="#475467">1 : N　product_id</text>
        <line x1="210" y1="226" x2="328" y2="162" stroke="#667085" marker-end="url(#ar)"/>
        <text x="232" y="206" font-size="11" fill="#475467">1 : N　customer_id</text>
        <line x1="540" y1="128" x2="648" y2="96" stroke="#667085" marker-end="url(#ar)"/>
        <text x="548" y="112" font-size="11" fill="#475467">1 : N　(order_id, line_no)</text>
        <line x1="540" y1="160" x2="648" y2="222" stroke="#667085" marker-end="url(#ar)"/>
        <text x="556" y="206" font-size="11" fill="#475467">N : 1　channel 归一</text>
      </svg>
      <div class="note"><b>基数关系（实测）：</b>orders → products 为 N:1，515 行商品号在商品表无对应记录（P9999）；
        orders → customers 为 N:1，277 行客户号无法回溯（C99999）；orders → refunds 为 1:N，
        但 200 笔退款中有 15 笔无法落到订单行，因此血缘悬空。<b>v2 新增两条规则</b>守护这条链路：R29（退款孤儿）、R28（超退）。</div>
    </div>
  </section>

  <section id="s6">
    <h2>七、变更响应：v1 → v2 差异</h2>
    <div class="card"><h3>规则命中数变化</h3><div class="scroll"><table id="diffTab"></table></div></div>
    <div class="card"><h3>被推翻的历史结论</h3><table id="overtTab"></table>
      <div class="note">变更单要求「输出 v1 与 v2 的差异，并明确说明哪些历史结论被推翻」。上表每一行都给出 v1 依据、v2 事实与后续动作。</div>
    </div>
  </section>
</main>
<footer>
  本页面为单文件离线应用，数据在页面加载时由内嵌 JSON 渲染，不发起任何网络请求。
  数据来源：01_数据/原始数据（只读）→ 02_分析/计算脚本 → 02_分析/中间结果 → 本页面。
  202364101 马心雨 · 《人工智能工具应用实践》期末大作业 · 题目 A
</footer>
<script>
const D = __DATA__;
const fmt = n => (n===null||n===undefined||n==='')?'-':Number(n).toLocaleString('zh-CN');
const pct = n => (n===null||n==='')?'-':(Number(n).toFixed(2)+'%');

/* ---------- 导航 ---------- */
const TABS=[['s0','资产总览'],['s1','资产目录'],['s2','质量规则'],['s3','对账'],['s4','质量分'],['s5','血缘'],['s6','v1→v2 变更']];
const nav=document.getElementById('nav');
TABS.forEach(([id,t],i)=>{const b=document.createElement('button');b.textContent=t;b.className=i===0?'on':'';
  b.onclick=()=>{document.querySelectorAll('nav button').forEach(x=>x.classList.remove('on'));b.classList.add('on');
  document.querySelectorAll('section').forEach(x=>x.classList.remove('on'));document.getElementById(id).classList.add('on');};
  nav.appendChild(b);});

/* ---------- 概览 ---------- */
const t2map={};D.t2.forEach(r=>t2map[r['表']]=r);
const totalRow=D.t2.find(r=>r['表'].includes('合计'));
const kpis=[
  ['总质量分（三表行数加权）', totalRow?totalRow['表质量分']:'-','分'],
  ['订单表质量分', t2map['orders']?t2map['orders']['表质量分']:'-','分'],
  ['客户表质量分', t2map['customers']?t2map['customers']['表质量分']:'-','分'],
  ['商品表质量分', t2map['products']?t2map['products']['表质量分']:'-','分'],
  ['在册字段', D.dict.length + D.dict2.length, '个'],
  ['质量规则', D.rules.length, '条'],
  ['订单行级问题（六类去重）', '6,852', '行'],
  ['人工台账一致率', '12/12', '条'],
];
document.getElementById('kpis').innerHTML=kpis.map(([l,v,u])=>
  `<div class="kpi"><div class="v">${v}<span style="font-size:12px;color:#667085;font-weight:400"> ${u}</span></div><div class="l">${l}</div></div>`).join('');

const rows2=[['订单表 orders',25997,6852],['客户表 customers',2500,130],['商品表 products',400,34]];
const maxv=Math.max(...rows2.map(r=>r[1]));
document.getElementById('chart2').innerHTML=rows2.map(([n,c,p])=>`
  <div class="barrow"><span class="nm">${n}</span>
    <span class="bar" style="width:${c/maxv*100}%;max-width:100%;background:#4472C4"></span>
    <span class="vv">${fmt(c)}</span><span class="muted">记录 / 问题 ${fmt(p)} 行（${(p/c*100).toFixed(2)}%）</span></div>`).join('');

const dims=['完整性','唯一性','有效性','一致性','参照完整性','及时性'];
const dm={};D.sd2.filter(r=>r['维度']!=='表合计').forEach(r=>{dm[r['维度']+r['表']]=r['维度得分'];});
document.getElementById('chart1').innerHTML=dims.map(d=>{
  const v=D.sd2.find(r=>r['维度']===d&&r['表']==='orders');
  const val=v?v['维度得分']:0;
  return `<div class="barrow"><span class="nm">${d}</span>
    <span class="bar alt" style="width:${val}%;max-width:100%"></span>
    <span class="vv">${val?Number(val).toFixed(1):'-'}</span></div>`;}).join('');

const points=[
 '总质量分 90.22（v1）→ 90.19（v2），总分几乎不变，但结构发生位移：订单表 +1.12，客户表 -11.98。',
 '订单表 25,997 行中六类问题行 6,852 行（26.36%），是最需要治理的对象；客户表与商品表分别只有 5.20% 与 8.50%。',
 '一致性维度得分最低（73.72），主因是 5,673 行「订单日期早于客户注册日期」，属跨表口径冲突而非单字段错误。',
 '250 行真实重复（(order_id,line_no) 与 14 个字段逐一相同），同时存在 6,435 个合法的多行订单，二者必须分开处理。',
 '业务方「一单一条」「渠道只有三种」「成本不会空」三处说法均被数据推翻：多行订单 6,435 个、渠道 7 种写法、成本缺 1,327 行。',
 '孤儿外键集中在两个占位式编码：P9999 515 行、C99999 277 行，均为批量导入产物，可按主数据回刷。',
 'S99 门店 176 行且全部来自线上渠道，说明线上订单被写入了一个不在册的门店码。',
 '人工台账 40 行中 11 行有问题、共 12 个问题条数；机器巡检全部命中、0 漏报、0 误报，检出率 100%。',
 '权重敏感性：一致性权重 ±10pp 造成 ±1.77 分，是影响最大的维度；完整性仅 ±0.20 分，说明当前分数对权重选择并不敏感。',
 '变更后新增 7 条规则，退款表 200 行中 15 行无法关联订单行、10 行负金额、5 行超退，说明退款链路尚未建立可用主键。'
];
document.getElementById('points').innerHTML=points.map(p=>`<li>${p}</li>`).join('');

/* ---------- 资产目录 ---------- */
const tablesMeta=[
 {id:'orders',cn:'订单表',rows:'25,997（清洗后 25,747）',cols:'14',gran:'一行一个订单行',pk:'order_id + line_no',
  rel:'product_id → products；customer_id → customers；(order_id,line_no) ← refunds',src:'交易系统'},
 {id:'customers',cn:'客户表',rows:'2,500（v2 仍 2,500）',cols:'9（v2 增 2 个字段）',gran:'一行一个客户',pk:'customer_id',
  rel:'customer_id ← orders',src:'CRM'},
 {id:'products',cn:'商品表',rows:'400',cols:'8',gran:'一行一个 SKU',pk:'product_id',rel:'product_id ← orders',src:'商品中心'},
 {id:'refunds',cn:'退款表（v2）',rows:'200',cols:'6',gran:'一行一笔退款流水',pk:'refund_id',
  rel:'(order_id, line_no) → orders，15 行悬空',src:'交易系统'}
];
document.getElementById('tablecards').innerHTML=tablesMeta.map(t=>`
 <div class="card"><div style="display:flex;justify-content:space-between;align-items:center">
   <b style="font-size:14px">${t.cn}</b><span class="pill g">${t.src}</span></div>
   <div class="muted" style="margin:6px 0 2px">${t.id}　·　${t.rows} 行　·　${t.cols} 字段</div>
   <div style="margin-top:8px"><span class="pill">粒度：${t.gran}</span> <span class="pill">候选主键：${t.pk}</span></div>
   <div class="note" style="margin-top:10px">血缘：${t.rel}</div></div>`).join('');

const ftab=document.getElementById('ftab');
[['orders','订单表'],['customers','客户表'],['products','商品表']].forEach(([v,t])=>
  ftab.insertAdjacentHTML('beforeend',`<option value="${v}">${t}</option>`));
['orders','customers','products'].forEach(()=>{});

function dictRows(){
  const q=document.getElementById('q').value.trim().toLowerCase();
  const tb=ftab.value, ver=document.getElementById('fver').value;
  let rows=D.dict.map(r=>({...r,__v:'v1'})).concat(D.dict2.map(r=>({...r,__v:'v2'})));
  if(tb) rows=rows.filter(r=>r['表名']===tb);
  if(ver) rows=rows.filter(r=>r.__v===ver);
  if(q) rows=rows.filter(r=>Object.values(r).join(' ').toLowerCase().includes(q));
  document.getElementById('cnt').textContent=`命中 ${rows.length} 个字段`;
  const head=['表','字段','业务含义','类型','必填','取值范围或约束','来源','责任人','更新频率','敏感','判断依据'];
  let h='<thead><tr>'+head.map(x=>`<th>${x}</th>`).join('')+'</tr></thead><tbody>';
  h+=rows.map(r=>{const sc={'高':'h','中':'m','低':'l'}[r['敏感级别']]||'';
    return `<tr><td><span class="pill">${r['表名']}</span>${r.__v==='v2'?'<span class="pill g">v2新增</span>':''}</td>
      <td><b>${r['字段名']}</b></td><td>${r['业务含义']}</td><td>${r['数据类型']}</td><td>${r['是否必填']}</td>
      <td class="muted">${r['取值范围或约束']}</td><td>${r['来源系统']}</td><td class="muted">${r['责任人']}</td>
      <td class="muted">${r['更新频率']}</td><td><span class="pill ${sc}">${r['敏感级别']}</span></td>
      <td class="muted">${r['判断依据']}</td></tr>`;}).join('');
  document.getElementById('dictTable').innerHTML=h+'</tbody>';
}
['q','ftab','fver'].forEach(id=>document.getElementById(id).addEventListener('input',dictRows));
dictRows();

/* ---------- 规则 ---------- */
const qdim=document.getElementById('qdim'), qtab=document.getElementById('qtab');
[...new Set(D.rules.map(r=>r['数据质量维度']))].forEach(d=>qdim.insertAdjacentHTML('beforeend',`<option>${d}</option>`));
[['orders','订单表'],['customers','客户表'],['products','商品表'],['refunds','退款表']].forEach(([v,t])=>
  qtab.insertAdjacentHTML('beforeend',`<option value="${v}">${t}</option>`));
function ruleRows(){
  const q=document.getElementById('qr').value.trim().toLowerCase();
  let rows=D.rules;
  if(qdim.value) rows=rows.filter(r=>r['数据质量维度']===qdim.value);
  if(qtab.value) rows=rows.filter(r=>r['表']===qtab.value);
  if(q) rows=rows.filter(r=>Object.values(r).join(' ').toLowerCase().includes(q));
  let h='<thead><tr><th>编号</th><th>版本</th><th>维度</th><th>表</th><th>规则名称</th><th>判定条件</th><th>类型</th><th>级别</th><th class="num">命中</th><th>证据行号</th></tr></thead><tbody>';
  h+=rows.map(r=>{const sc={'高':'h','中':'m','低':'l'}[r['严重级别']]||'';
    return `<tr><td><b>${r['规则编号']}</b></td><td class="muted">${r['生效版本']}</td>
      <td><span class="pill">${r['数据质量维度']}</span></td><td>${r['表']}</td><td>${r['规则名称']}</td>
      <td class="muted">${r['判定条件']}</td><td>${r['问题类型归属']}</td><td><span class="pill ${sc}">${r['严重级别']}</span></td>
      <td class="num">${fmt(r['命中记录数'])}</td><td class="muted">${r['证据行号(前5)']||'-'}</td></tr>`;}).join('');
  document.getElementById('ruleTable').innerHTML=h+'</tbody>';
}
['qr','qdim','qtab'].forEach(id=>document.getElementById(id).addEventListener('input',ruleRows));
ruleRows();

/* ---------- 对账 ---------- */
const rk={'人工台账问题条数(行×类型)':'人工问题条数','机器命中问题条数(六类口径)':'机器命中条数',
 '双方一致条数(命中)':'一致','机器漏报条数':'漏报','机器误报条数':'误报',
 '检出率%(命中/人工条数)':'检出率','误报率%(误报/机器条数)':'误报率'};
document.getElementById('reckpi').innerHTML=[
 ['检出率','100.0%','人工台账 12 条全部命中'],['误报','0','六类口径无误报'],['漏报','0','无未解释差异'],
 ['一致率','40/40','40 行样本逐行一致']].map(([l,v,s])=>
 `<div class="kpi"><div class="v">${v}</div><div class="l">${l}　<span class="muted">${s}</span></div></div>`).join('');
document.getElementById('recSum').innerHTML='<thead><tr><th>项目</th><th>数值</th></tr></thead><tbody>'+
 D.recs.map(r=>`<tr><td>${r['项目']}</td><td>${r['数值']}</td></tr>`).join('')+'</tbody>';
document.getElementById('recTab').innerHTML='<thead><tr><th>源表行号</th><th>人工判定</th><th>机器判定</th><th>结论</th></tr></thead><tbody>'+
 D.rec.map(r=>{const c=r['对账结论']==='一致'?'<span class="ok">一致</span>':`<span class="nk">${r['对账结论']}</span>`;
  return `<tr><td>${r['源表行号']}</td><td>${r['人工判定']}</td><td>${r['机器判定']}</td><td>${c}</td></tr>`;}).join('')+'</tbody>';

/* ---------- 质量分 ---------- */
let sh='<thead><tr><th>表</th><th>维度</th><th class="num">违规行数(去重)</th><th class="num">表行数</th><th class="num">违规率</th><th class="num">维度得分</th><th class="num">规则数</th></tr></thead><tbody>';
D.sd2.forEach(r=>{const tot=r['维度']==='表合计';
  sh+=`<tr${tot?' style="background:#f2f4f7;font-weight:600"':''}><td>${r['表']}</td><td>${r['维度']}</td>
   <td class="num">${fmt(r['违规行数(去重)'])}</td><td class="num">${fmt(r['表行数'])}</td>
   <td class="num">${r['行级违规率%']?pct(r['行级违规率%']):'-'}</td>
   <td class="num">${Number(r['维度得分']).toFixed(2)}</td><td class="num">${r['规则数']}</td></tr>`;});
sh+='</tbody>';
const tsc=D.t2.map(r=>`<tr><td>${r['表']}</td><td class="num">${fmt(r['表行数'])}</td><td class="num"><b>${Number(r['表质量分']).toFixed(2)}</b></td><td class="num">${r['行数占比']?pct(Number(r['行数占比'])*100):'-'}</td></tr>`).join('');
document.getElementById('scoreTab').innerHTML=
 '<thead><tr><th>表</th><th class="num">表行数</th><th class="num">表质量分</th><th class="num">行数占比</th></tr></thead><tbody>'+tsc+'</tbody>';
document.getElementById('scoreTab').insertAdjacentHTML('afterend','<h3 style="margin-top:18px">按表 × 维度的违规明细</h3><div class="scroll"><table>'+sh+'</table></div>');

let sn='<thead><tr><th>方案</th><th>调整维度</th><th class="num">幅度(pp)</th><th class="num">总分</th><th class="num">变化</th><th class="num">订单表</th><th class="num">客户表</th><th class="num">商品表</th></tr></thead><tbody>';
D.sens.forEach(r=>{const d=Number(r['总分变化']);
  sn+=`<tr><td>${r['方案']}</td><td>${r['调整维度']}</td><td class="num">${r['调整幅度(百分点)']}</td>
   <td class="num">${Number(r['总分']).toFixed(2)}</td>
   <td class="num" style="color:${d>0?'#027a48':(d<0?'#b42318':'#475467')}">${d>0?'+':''}${d.toFixed(2)}</td>
   <td class="num">${Number(r['orders得分']).toFixed(2)}</td><td class="num">${Number(r['customers得分']).toFixed(2)}</td>
   <td class="num">${Number(r['products得分']).toFixed(2)}</td></tr>`;});
document.getElementById('sensTab').innerHTML=sn+'</tbody>';

/* ---------- 变更 ---------- */
let dh='<thead><tr><th>规则</th><th>名称</th><th>维度</th><th class="num">v1 命中</th><th class="num">v2 命中</th><th class="num">变化</th><th>变化原因</th></tr></thead><tbody>';
D.diff.forEach(r=>{
  dh+=`<tr><td><b>${r['规则编号']}</b></td><td>${r['规则名称']}</td><td><span class="pill">${r['维度']}</span></td>
   <td class="num">${fmt(r['v1 命中'])}</td><td class="num">${fmt(r['v2 命中'])}</td>
   <td class="num">${fmt(r['变化'])}</td><td class="muted">${r['变化原因']}</td></tr>`;});
document.getElementById('diffTab').innerHTML=dh+'</tbody>';
document.getElementById('overtTab').innerHTML='<thead><tr><th>原结论（v1）</th><th>v1 依据</th><th>v2 事实</th><th>推翻原因与后续动作</th></tr></thead><tbody>'+
 D.overt.map(r=>`<tr><td><b>${r['原结论']}</b></td><td class="muted">${r['v1 依据']}</td>
   <td class="muted">${r['v2 事实']}</td><td>${r['推翻原因与后续动作']}</td></tr>`).join('')+'</tbody>';
</script>
</body>
</html>
"""

html = HTML.replace('__DATA__', json.dumps(DATA, ensure_ascii=False))
path = os.path.join(APP, '数据资产目录与质量巡检助手.html')
with open(path, 'w', encoding='utf-8') as f:
    f.write(html)
print('written', path, len(html))
