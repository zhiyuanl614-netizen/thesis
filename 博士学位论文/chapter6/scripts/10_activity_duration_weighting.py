"""10_activity_duration_weighting.py —— 活动权重与中断时长依赖的稳健性检验（论文 3.5 / 4.7 节，附表 A6 / A8）。

目的：检验"早期预警收益"结论对两项关键假设的稳健性，不改变主口径（T_loss、H_int 不加权）。
  (1) 时长依赖（去货币化）：借用 ICE Calculator 2（Larsen et al., 2026）居民函数的"时长形状"——
      每次中断有固定扰动成分、随时长凹增长——并以 2 小时中断 = 1 归一化，得到无量纲的
      "中断强度"φ(d)。只用形状、不报告金额；归一化常数在削减率中约去，故削减率与按金额计算完全相同。
      该函数不含时段与提前预警变量，故不用于识别活动权重。
  (2) 活动权重：四种权重方案对 T_loss 加权，检验 SPD/DPD 削减率与时段排序是否改变；
      其中 W3 为"照明依赖按日照修正"（其他照明类活动只在天黑时依赖电力）。

输入
  outputs/simulation_coupling/S6_case_timeseries.csv  三策略逐分钟缺电比例 f(t)
  outputs/clock_scenarios/C2_curve_5min.csv           288 个预警钟点 × 3 策略的分活动 T
  outputs/clock_scenarios/C3_clock_comparison.csv     各策略停电窗口相对预警钟点的偏移
输出（outputs/valuation/）
  V1_duration_weighting.csv   各策略：停电户数 CI、户·分钟 CMI、平均时长、四种时长形状下的中断强度指数
                              （单位：2 小时中断当量）、每户平均强度及削减率
  V2_activity_weighting.csv   各权重方案：期望加权 T、削减率、最差/最好钟点及比值、钟点排序相关
  V3_weights.csv              权重方案取值表
"""
from pathlib import Path
import numpy as np
import pandas as pd
from common import ROOT, darkness_profile

OUT = ROOT / 'outputs' / 'weighting'
OUT.mkdir(parents=True, exist_ok=True)
STRATS = ['PR', 'SPD', 'DPD']
N_RES_CUST = 385_014          # MLGW 居民用户数（2026 bill comparisons）
ALPHA = 1.0
NQ = 20_000                   # 嵌套切负荷优先级网格

# ---------------------------------------------------------------- (1) 中断时长依赖（只用形状）
# ICE Calculator 2 Phase 1+2 (CDF v2.2) 居民模型化结果两个锚点（ES Table 3）；Phase 1 (v2.0) 为备选形状。
# 金额只用于确定形状（瞬时/2 h 之比），结果统一除以各自 2 h 值 → 无量纲
ICE = {'v2.2': {'mom': 1.83, 'h2': 10.91}, 'v2.0': {'mom': 1.80, 'h2': 10.49}}


def cost_loglog(d, mom, h2, d_mom=5.0):
    """瞬时（≤5 min）与 2 h 两点之间对数-对数插值；短于锚点取瞬时值。"""
    d = np.asarray(d, float)
    b = np.log(h2 / mom) / np.log(120.0 / d_mom)
    return np.where(d <= 0, 0.0, np.where(d <= d_mom, mom, mom * (d / d_mom) ** b))


def cost_affine(d, mom, h2, d_mom=5.0):
    """固定成本 + 线性：过 (5 min, 瞬时值) 与 (120 min, 2 h 值)。"""
    d = np.asarray(d, float)
    c1 = (h2 - mom) / (120.0 - d_mom); c0 = mom - c1 * d_mom
    return np.where(d <= 0, 0.0, c0 + c1 * d)


CURVES = {     # φ(d) = C(d) / C(120 min)
    'loglog_v2.2 (central)': lambda d: cost_loglog(d, **ICE['v2.2']) / ICE['v2.2']['h2'],
    'loglog_v2.2_anchor2.5min': lambda d: cost_loglog(d, **ICE['v2.2'], d_mom=2.5) / ICE['v2.2']['h2'],
    'loglog_v2.0_shape': lambda d: cost_loglog(d, **ICE['v2.0']) / ICE['v2.0']['h2'],
    'fixed_plus_linear_v2.2': lambda d: cost_affine(d, **ICE['v2.2']) / ICE['v2.2']['h2'],
}

s6 = pd.read_csv(ROOT / 'outputs' / 'simulation_coupling' / 'S6_case_timeseries.csv')
q = (np.arange(NQ) + 0.5) / NQ
rows = []
for s in STRATS:
    a = ALPHA * s6.loc[s6.strategy == s, 'f'].to_numpy()
    dur = (a[None, :] > q[:, None]).sum(axis=1).astype(float)      # 每个优先级的停电分钟（缺电单调回落 → 连续一段）
    r = dict(strategy=s, CI=(dur > 0).mean() * N_RES_CUST, CMI=dur.mean() * N_RES_CUST,
             max_min=dur.max())
    r['mean_min_per_CI'] = r['CMI'] / r['CI']
    for k, fn in CURVES.items():
        r[f'idx_{k}'] = fn(dur).mean() * N_RES_CUST                 # 2 小时中断当量
        r[f'idx_per_CI_{k}'] = r[f'idx_{k}'] / r['CI']
    rows.append(r)
v1 = pd.DataFrame(rows).set_index('strategy')
for col in ['CI', 'CMI'] + [c for c in v1.columns if c.startswith('idx_') and not c.startswith('idx_per_CI')]:
    for s in ['SPD', 'DPD']:
        v1.loc[s, f'R_{col}_pct'] = 100 * (1 - v1.loc[s, col] / v1.loc['PR', col])
    v1.loc['DPD', f'R_{col}_vs_SPD_pct'] = 100 * (1 - v1.loc['DPD', col] / v1.loc['SPD', col])
v1.round(4).to_csv(OUT / 'V1_duration_weighting.csv', encoding='utf-8-sig')

# ---------------------------------------------------------------- (2) 活动权重方案
K = ['personal_care', 'cooking', 'housework_appliances', 'leisure_elec', 'work_study', 'other_light_elec']
# 时间价值 v（相对工资）× 用电依赖度 d；W3 的 other_light 权重按停电窗口内天黑比例逐钟点给定
V = dict(personal_care=0.5, cooking=0.7, housework_appliances=0.7, leisure_elec=0.5, work_study=1.0, other_light_elec=0.5)
D = dict(personal_care=0.5, cooking=0.7, housework_appliances=0.4, leisure_elec=0.9, work_study=0.8, other_light_elec=0.3)
SCHEMES = {
    'W0 Equal weights (main)': {k: 1.0 for k in K},
    'W1 Time value x electricity dependence': {k: V[k] * D[k] for k in K},
    'W2 Basic-needs priority': dict(personal_care=1.0, cooking=1.0, housework_appliances=0.3, leisure_elec=0.4,
                                    work_study=1.0, other_light_elec=0.3),
    'W3 Daylight-conditioned lighting': {**{k: 1.0 for k in K}, 'other_light_elec': 'dark'},
    'W4 Screen and work only': dict(personal_care=0.0, cooking=0.0, housework_appliances=0.0, leisure_elec=1.0,
                                    work_study=1.0, other_light_elec=0.0),
}
pd.DataFrame(SCHEMES).T.to_csv(OUT / 'V3_weights.csv', encoding='utf-8-sig')

c2 = pd.read_csv(ROOT / 'outputs' / 'clock_scenarios' / 'C2_curve_5min.csv')
c3 = pd.read_csv(ROOT / 'outputs' / 'clock_scenarios' / 'C3_clock_comparison.csv')


def hm(x):
    h, m = map(int, x.split(':')); return 60 * h + m


off = {}
for s in STRATS:
    r0 = c3[(c3.start_clock == '00:00') & (c3.strategy == s)].iloc[0]
    off[s] = (hm(r0.outage_start), hm(r0.outage_end))      # 相对预警钟点 00:00 的停电窗口（分钟）
dark = darkness_profile()
c2['m0'] = c2.start_clock.map(hm)


def dark_share(row):
    a, b = off[row.strategy]
    idx = (row.m0 + np.arange(a, max(b, a + 1))) % 1440
    return dark[idx].mean()


c2['dark'] = c2.apply(dark_share, axis=1)
PERIODS = [('Night', 0, 300), ('Morning', 300, 540), ('Day', 540, 1020), ('Evening', 1020, 1320), ('Late evening', 1320, 1440)]
rows = []
base_rank = None
for name, w in SCHEMES.items():
    tw = 0.0
    for k in K:
        wk = c2['dark'] if w[k] == 'dark' else w[k]
        tw = tw + wk * c2[f'T_{k}_home']
    c2['Tw'] = tw
    p = c2.pivot(index='start_clock', columns='strategy', values='Tw')
    e = p.mean()
    r = dict(scheme=name, Tw_PR=e.PR, Tw_SPD=e.SPD, Tw_DPD=e.DPD,
             R_SPD_pct=100 * (1 - e.SPD / e.PR), R_DPD_pct=100 * (1 - e.DPD / e.PR),
             R_DPD_vs_SPD_pct=100 * (1 - e.DPD / e.SPD),
             PR_worst_clock=p.PR.idxmax(), PR_best_clock=p.PR.idxmin(), PR_worst_best_ratio=p.PR.max() / p.PR.min(),
             PR_share_of_W0=np.nan)
    rk = p.PR.rank()
    if base_rank is None:
        base_rank, base_T = rk, e.PR
    r['spearman_PR_clock_rank_vs_W0'] = base_rank.corr(rk)
    r['PR_share_of_W0'] = e.PR / base_T
    m0 = p.index.map(hm)
    per = []
    for _, a, b in PERIODS:
        sel = (m0 >= a) & (m0 < b)
        per.append(100 * (1 - p.SPD[sel].mean() / p.PR[sel].mean()))
    r['R_SPD_by_period_min_pct'], r['R_SPD_by_period_max_pct'] = min(per), max(per)
    rows.append(r)
v2 = pd.DataFrame(rows)
v2.round(4).to_csv(OUT / 'V2_activity_weighting.csv', index=False, encoding='utf-8-sig')

pd.set_option('display.width', 220, 'display.max_columns', 30)
print(v1.T.round(2))
print(v2.round(3).to_string(index=False))
