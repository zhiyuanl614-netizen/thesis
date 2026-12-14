"""09_historical_events.py —— M7 Shelby 历史停电（EAGLE-I 2014-11 至 2025-12）对居民活动的影响。

步骤
  1) 读 EAGLE-I（UTC → 美国中部当地时间），构造 15 分钟连续序列。原始只记非零值：
     记录间隔 ≤ 6 小时的空档按 0 处理；> 6 小时视为缺测（Shelby 95% 以上时段有非零停电户，长空档几乎必然是缺测）。
  2) 事件识别：停电户比例 f ≥ 0.25% 的连续时段，间隔 < 2 小时的合并，峰值 ≥ 1% 的保留为事件。
  3) 成因分类：事件开始前 6 小时至峰值后 1 小时内生效的 NWS 预警（IEM VTEC 存档），优先级
     发电不足轮停（Elliott 手工标注）> 雷暴/龙卷 > 冬季冰雪/寒潮 > 大风 > 高温 > 暴雨洪水 > 无预警。
  4) 逐事件耦合：15 分钟值按阶梯展开到分钟；按实际日期判定日型（周末 + 联邦假日 = weekend）；
     f 作用于全县 15+ 人口（α = 1，与仿真口径一致）。指标：
       CH  停电户·小时（传统指标）           E_loss / T_loss / A_ph 同 M5（行为用电、被打断活动人·时、受影响人·时）
       H_int 活动被中断人数（嵌套切负荷假设；用事件开始日的日型）
     主口径为事件前 24 小时（"照常作息"假设在此范围内较可信），另给全程值。
  5) 核心分析：CH 与 T_loss / H_int 的排序差异；每停电户·时对应被打断活动人·时随开始钟点的变化；
     与前序仿真三种策略（换算为停电户·时）放在同一坐标。
输出：outputs/historical_events/H1–H6 表、H_fig1–5 图
"""
import json
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from common import ROOT, RAW, PROC, CATEGORIES, ACTIVE_CATS, setup_matplotlib

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('sc', HERE / '06_simulation_coupling.py')
SC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(SC)
CP, AE = SC.CP, SC.AE
OUT = ROOT / 'outputs' / 'historical_events'
CUST = 422904
CAT_IDS = [c for c, _ in CATEGORIES]
ACT_IX = [CAT_IDS.index(c) for c in ACTIVE_CATS]
GAP_MISSING_H = 6
LOW, PEAK, MERGE_H = 0.0025, 0.01, 2
W24 = 24 * 60
CAUSE_COL = {'发电不足轮停': '#C44E52', '雷暴/龙卷': '#3B6FB6', '冬季冰雪/寒潮': '#59A5D8', '大风': '#8C6BB1',
             '高温': '#E07B39', '暴雨洪水': '#2CA58D', '无预警': '#999999'}


# ====================================================================== 1. 数据
def load_eaglei():
    fr = []
    for p in sorted((RAW / 'eaglei').glob('eaglei_shelby_20*.csv')):
        d = pd.read_csv(p)
        d = d.rename(columns={'sum': 'out', 'customers_out': 'out'})[['run_start_time', 'out']]
        fr.append(d)
    d = pd.concat(fr)
    d['t'] = pd.to_datetime(d.run_start_time).dt.tz_localize('UTC')
    d = d.groupby('t').out.sum().sort_index()
    idx = pd.date_range(d.index.min(), pd.Timestamp('2026-01-01 05:45', tz='UTC'), freq='15min')
    s = d.reindex(idx)
    rec = s.notna()
    # 缺测：相邻记录间隔 > 6 小时的空档
    pos = np.where(rec.values)[0]
    miss = np.zeros(len(s), bool)
    for a, b in zip(pos[:-1], pos[1:]):
        if (b - a) * 0.25 > GAP_MISSING_H:
            miss[a + 1:b] = True
    s = s.fillna(0)
    s[miss] = np.nan
    s.index = s.index.tz_convert('America/Chicago')
    return s


def load_vtec():
    ev = []
    for u in ['TNC157', 'TNZ088']:
        j = json.load(open(RAW / 'nws' / f'vtec_{u}.json'))
        ev += j['events'] if isinstance(j, dict) else j
    v = pd.DataFrame(ev)
    v['issue'] = pd.to_datetime(v.issue, utc=True).dt.tz_convert('America/Chicago')
    v['expire'] = pd.to_datetime(v.expire, utc=True).dt.tz_convert('America/Chicago')
    v['code'] = v.phenomena + '.' + v.significance
    return v


RULES = [('雷暴/龙卷', {'SV.W', 'TO.W', 'SV.A', 'TO.A'}),
         ('冬季冰雪/寒潮', {'WS.W', 'IS.W', 'WW.Y', 'ZR.Y', 'WS.A', 'WC.W', 'WC.Y', 'WC.A', 'EC.W'}),
         ('大风', {'HW.W', 'WI.Y', 'HW.A'}),
         ('高温', {'EH.W', 'XH.W', 'HT.Y', 'EH.A', 'XH.A'}),
         ('暴雨洪水', {'FF.W', 'FA.W', 'FL.W', 'FA.Y', 'FF.A', 'FA.A'})]


def classify(start, peak, v):
    if pd.Timestamp('2022-12-22', tz='America/Chicago') <= start <= pd.Timestamp('2022-12-25', tz='America/Chicago'):
        return '发电不足轮停', 'TVA Step 50 / MLGW 轮停（手工标注）'
    act = v[(v.issue <= peak + pd.Timedelta(hours=1)) & (v.expire >= start - pd.Timedelta(hours=6))]
    codes = set(act.code)
    for lab, cs in RULES:
        if codes & cs:
            return lab, ','.join(sorted(codes & cs))
    return '无预警', ''


def find_events(s):
    f = (s / CUST).fillna(0)
    on = (f >= LOW).values
    runs, i, n = [], 0, len(on)
    while i < n:
        if on[i]:
            j = i
            while j + 1 < n and on[j + 1]:
                j += 1
            runs.append([i, j])
            i = j + 1
        else:
            i += 1
    merged = []
    for r in runs:
        if merged and (r[0] - merged[-1][1]) * 0.25 < MERGE_H:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    return [(a, b) for a, b in merged if f.values[a:b + 1].max() >= PEAK]


# ====================================================================== 2. 指标
def event_metrics(beh, s, a, b, eng, w, is_wd, groups=False):
    f15 = (s.iloc[a:b + 1] / CUST).fillna(0).values
    f = np.repeat(f15, 15)
    start = s.index[a]
    ts, mod, dts, _ = CP.time_axis(len(f), start=start.tz_localize(None).strftime('%Y-%m-%d %H:%M'))
    al, pop, lost, people = CP.couple(beh, f, mod, dts)
    k = min(W24, len(f))
    r = {'CH_full': f.sum() / 60 * CUST, 'CH_24': f[:k].sum() / 60 * CUST,
         'A_ph_full': (al * pop).sum() / 60, 'A_ph_24': (al[:k] * pop).sum() / 60,
         'E_loss_full': lost[:6].sum() / 60, 'E_loss_24': lost[:6, :k].sum() / 60,
         'T_loss_full': people[ACT_IX].sum() / 60, 'T_loss_24': people[ACT_IX][:, :k].sum() / 60,
         'asleep_ph_24': people[6, :k].sum() / 60, 'away_ph_24': people[7, :k].sum() / 60}
    for kk, c in zip(ACT_IX, ACTIVE_CATS):
        r[f'T24_{c}'] = people[kk, :k].sum() / 60
    h = SC.interrupted_headcount(f[:k], mod[:k], dts[0], eng, w, is_wd, pop)
    r['H_int_24'] = h['any']
    for c in ACTIVE_CATS:
        r[f'H24_{c}'] = h[c]
    g = []
    if groups:
        for gid in beh.groups:
            ag, pg_, lg, pg = CP.couple(beh, f[:k], mod[:k], dts[:k], 1.0, gid)
            g.append({'group_id': gid, 'group_label': beh.label[gid], 'A_ph_24': (ag * pg_).sum() / 60,
                      'T_loss_24': pg[ACT_IX].sum() / 60, 'reliability': beh.meta[(gid, 'all_days')]['reliability']})
    return r, dts[0], g


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s = load_eaglei()
    v = load_vtec()
    # ---- 数据质量
    q = pd.DataFrame({'year': s.index.year, 'missing': s.isna(), 'f': s / CUST})
    dq = q.groupby('year').agg(intervals=('missing', 'size'), missing_share=('missing', 'mean'), max_f=('f', 'max'),
                               median_f=('f', 'median')).reset_index()
    dq.round(5).to_csv(OUT / 'H1_data_quality.csv', index=False, encoding='utf-8-sig')
    print(dq.round(4).to_string(index=False))

    beh = CP.Behavior()
    par = AE.load_params()
    resp = pd.read_csv(PROC / 'atus_respondents_weighted.csv')
    ep = pd.read_csv(PROC / 'atus_episodes.csv')
    _, eng = AE.build_person_arrays(resp, ep, par)
    eng = eng > 0
    w = resp.w_shelby.values.astype(float)
    is_wd = (resp.day_type == 'weekday').values

    evs = find_events(s)
    rows, grows = [], []
    for i, (a, b) in enumerate(evs):
        start, end = s.index[a], s.index[b] + pd.Timedelta(minutes=15)
        f15 = (s.iloc[a:b + 1] / CUST)
        peak_t = f15.idxmax()
        cause, codes = classify(start, peak_t, v)
        r, dt0, g = event_metrics(beh, s, a, b, eng, w, is_wd, groups=True)
        eid = f'E{i + 1:03d}'
        rows.append({'event_id': eid, 'start_local': start.strftime('%Y-%m-%d %H:%M'), 'end_local': end.strftime('%Y-%m-%d %H:%M'),
                     'year': start.year, 'month': start.month, 'start_hour': start.hour + start.minute / 60, 'day_type': dt0,
                     'duration_h': (b - a + 1) * 0.25, 'peak_local': peak_t.strftime('%Y-%m-%d %H:%M'), 'peak_f': f15.max(), 'peak_customers': f15.max() * CUST,
                     'missing_intervals': int(f15.isna().sum()), 'cause': cause, 'nws_codes': codes, **r})
        for x in g:
            grows.append({'event_id': eid, 'cause': cause, **x})
    E = pd.DataFrame(rows)
    E['T_per_CH_24'] = E.T_loss_24 / E.CH_24
    E['H_per_peakcust'] = E.H_int_24 / E.peak_customers
    E['dur_class'] = pd.cut(E.duration_h, [0, 3, 6, 24, 1e6], labels=['<3h', '3–6h', '6–24h', '>24h'], right=False)
    for k in ['CH_24', 'T_loss_24', 'H_int_24', 'E_loss_24']:
        E[f'rank_{k}'] = E[k].rank(ascending=False, method='min').astype(int)
    E.round(5).to_csv(OUT / 'H2_events.csv', index=False, encoding='utf-8-sig')
    G = pd.DataFrame(grows)
    G.round(4).to_csv(OUT / 'H6_event_groups.csv', index=False, encoding='utf-8-sig')
    print(f'\n事件数 {len(E)}；按成因：', E.cause.value_counts().to_dict())

    # ---- 成因汇总
    cs = E.groupby('cause').agg(n=('event_id', 'size'), median_duration_h=('duration_h', 'median'), max_peak_f=('peak_f', 'max'),
                                CH_24=('CH_24', 'sum'), CH_full=('CH_full', 'sum'), T_loss_24=('T_loss_24', 'sum'),
                                T_loss_full=('T_loss_full', 'sum'), H_int_24=('H_int_24', 'sum'), E_loss_24=('E_loss_24', 'sum'))
    cs['T_per_CH_24'] = cs.T_loss_24 / cs.CH_24
    cs['share_CH_full'] = cs.CH_full / cs.CH_full.sum()
    cs['share_T_full'] = cs.T_loss_full / cs.T_loss_full.sum()
    gg = G.groupby(['cause', 'group_label']).agg(A=('A_ph_24', 'sum'), T=('T_loss_24', 'sum')).reset_index()
    gg['min_per_affected_hour'] = 60 * gg['T'] / gg['A']
    gp = gg.pivot(index='cause', columns='group_label', values='min_per_affected_hour')
    cs = cs.join(gp.add_prefix('grp_'))
    cs.sort_values('n', ascending=False).round(4).to_csv(OUT / 'H3_by_cause.csv', encoding='utf-8-sig')
    print(cs[['n', 'median_duration_h', 'max_peak_f', 'CH_full', 'T_loss_full', 'T_per_CH_24', 'share_CH_full', 'share_T_full']].round(3).to_string())

    # ---- 排序差异
    rk = []
    for k in ['T_loss_24', 'H_int_24', 'E_loss_24']:
        rho = spearmanr(E.CH_24, E[k]).correlation
        top_ch = set(E.nlargest(10, 'CH_24').event_id)
        top_k = set(E.nlargest(10, k).event_id)
        top20_ch = set(E.nlargest(20, 'CH_24').event_id)
        top20_k = set(E.nlargest(20, k).event_id)
        mv = (E[f'rank_{k}'] - E.rank_CH_24).abs()
        rk.append({'metric': k, 'spearman_vs_CH_24': rho, 'top10_overlap': len(top_ch & top_k), 'top20_overlap': len(top20_ch & top20_k),
                   'median_abs_rank_shift': mv.median(), 'share_rank_shift_ge10': (mv >= 10).mean(), 'max_rank_shift': mv.max()})
        for dc, sub in E.groupby('dur_class', observed=True):
            if len(sub) >= 5:
                rk.append({'metric': f'{k} | {dc}', 'spearman_vs_CH_24': spearmanr(sub.CH_24, sub[k]).correlation, 'n': len(sub)})
    R = pd.DataFrame(rk)
    R.round(4).to_csv(OUT / 'H4_rank_comparison.csv', index=False, encoding='utf-8-sig')
    print(R.round(3).to_string(index=False))
    tp = E.T_per_CH_24
    print(f'每停电户·时对应被打断活动人·时：中位 {tp.median():.3f}，P10–P90 {tp.quantile(.1):.3f}–{tp.quantile(.9):.3f}，'
          f'最小 {tp.min():.3f}，最大 {tp.max():.3f}')
    for dc, sub in E.groupby('dur_class', observed=True):
        print(f'  {dc}: n={len(sub)}，T/CH P10–P90 {sub.T_per_CH_24.quantile(.1):.3f}–{sub.T_per_CH_24.quantile(.9):.3f}，max/min {sub.T_per_CH_24.max() / sub.T_per_CH_24.min():.1f}')

    # ---- 与仿真衔接
    cv = pd.read_csv(ROOT / 'outputs' / 'clock_scenarios' / 'C2_curve_5min.csv')
    sims = []
    for st, g in cv.groupby('strategy'):
        ch = g.ENS_MWh.iloc[0] / 1434 * CUST
        sims.append({'strategy': st, 'CH': ch, 'T_mean': g.T_loss_ph.mean(), 'T_min': g.T_loss_ph.min(), 'T_max': g.T_loss_ph.max(),
                     'H_mean': g.H_int_any.mean(), 'H_min': g.H_int_any.min(), 'H_max': g.H_int_any.max(),
                     'T_per_CH_mean': g.T_loss_ph.mean() / ch, 'CH_rank_among_hist': int((E.CH_24 > ch).sum() + 1),
                     'T_rank_among_hist_mean': int((E.T_loss_24 > g.T_loss_ph.mean()).sum() + 1),
                     'H_rank_among_hist_mean': int((E.H_int_24 > g.H_int_any.mean()).sum() + 1)})
    S = pd.DataFrame(sims).set_index('strategy').loc[['PR', 'SPD', 'DPD']].reset_index()
    S.round(4).to_csv(OUT / 'H5_simulation_bridge.csv', index=False, encoding='utf-8-sig')
    print(S.round(2).to_string(index=False))
    figures(s, E, G, S, cs, beh)


# ====================================================================== 3. 图
def figures(s, E, G, S, cs, beh):
    plt = setup_matplotlib()
    # 图 1：时间线
    fig, ax = plt.subplots(figsize=(15, 5))
    f = s / CUST * 100
    ax.plot(f.index, f.values, lw=0.4, color='#777777')
    miss = s.isna()
    if miss.any():
        ax.fill_between(f.index, 0, 1, where=miss.values, transform=ax.get_xaxis_transform(), color='#F2D7D5', alpha=0.6, lw=0, label='缺测')
    for c, sub in E.groupby('cause'):
        ax.scatter(pd.to_datetime(sub.start_local), sub.peak_f * 100, s=np.clip(sub.duration_h, 1, 200) * 1.2 + 8, color=CAUSE_COL[c],
                   alpha=0.8, label=f'{c}（{len(sub)}）', edgecolor='white', lw=0.5, zorder=3)
    for _, r in E.nlargest(8, 'CH_full').iterrows():
        ax.annotate(r.start_local[:10], (pd.Timestamp(r.start_local), r.peak_f * 100), fontsize=7, xytext=(3, 3), textcoords='offset points')
    ax.set_ylabel('停电户比例（%）'); ax.grid(alpha=0.3); ax.legend(frameon=False, fontsize=8, ncol=2, loc='upper left', bbox_to_anchor=(0.28, 0.97))
    ax.set_title(f'Shelby County 2014-11 至 2025-12 停电事件（EAGLE-I，峰值 ≥1% 户，共 {len(E)} 次；点大小 ∝ 持续时间）', fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / 'H_fig1_事件时间线.png', dpi=140); plt.close(fig)

    # 图 2：停电户·时 vs 被打断活动 + 仿真
    fig, axes = plt.subplots(1, 2, figsize=(16, 6.5))
    for ax, (k, lab, sk) in zip(axes, [('T_loss_24', '被打断活动 T_loss（人·时，前 24 h）', 'T'), ('H_int_24', '活动被中断人数 H_int（人，前 24 h）', 'H')]):
        for c, sub in E.groupby('cause'):
            ax.scatter(sub.CH_24, sub[k], s=22, color=CAUSE_COL[c], alpha=0.75, label=c, edgecolor='white', lw=0.4)
        for _, r in S.iterrows():
            col = {'PR': '#7A0010', 'SPD': '#B35900', 'DPD': '#0B2E66'}[r.strategy]
            ax.errorbar(r.CH, r[f'{sk}_mean'], yerr=[[r[f'{sk}_mean'] - r[f'{sk}_min']], [r[f'{sk}_max'] - r[f'{sk}_mean']]],
                        fmt='*', ms=14, color=col, capsize=4, zorder=5)
            ax.annotate(f'仿真 {r.strategy}', (r.CH, r[f'{sk}_mean']), fontsize=9, xytext=(6, -12), textcoords='offset points', color=col)
        if k == 'T_loss_24':
            x = np.logspace(1, 7, 10)
            for m, ls in [(0.1, ':'), (1.0, '--')]:
                ax.plot(x, x * m, color='k', lw=0.7, ls=ls)
                ax.text(x[3], x[3] * m * 1.3, f'{m} 人·时 / 户·时', fontsize=7, rotation=33)
        ax.set_xscale('log'); ax.set_yscale('log'); ax.grid(alpha=0.3, which='both')
        ax.set_xlabel('停电户·小时（前 24 h，对数）'); ax.set_ylabel(lab)
    axes[0].legend(frameon=False, fontsize=8, loc='upper left')
    fig.suptitle('传统指标"停电户·小时"与活动影响：历史事件（圆点）与前序仿真三种策略（星号，误差棒 = 不同开始钟点的范围）', fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / 'H_fig2_停电户时与活动影响.png', dpi=140); plt.close(fig)

    # 图 3：T/CH 随开始钟点
    fig, ax = plt.subplots(figsize=(13, 5.5))
    mk = {'<3h': 'o', '3–6h': 's', '6–24h': '^', '>24h': 'D'}
    for dc, sub in E.groupby('dur_class', observed=True):
        ax.scatter(sub.start_hour, sub.T_per_CH_24, marker=mk[str(dc)], s=26, alpha=0.75, label=f'持续 {dc}（{len(sub)}）')
    eng = beh.E[('overall', 'all_days')][ACT_IX].sum(0)
    ax2 = ax.twinx()
    ax2.plot(np.arange(1440) / 60, eng * 100, color='#C44E52', lw=1.5, alpha=0.6)
    ax2.set_ylabel('全周平均：正在居家用电活动的人口比例（%）', color='#C44E52')
    ax.set_xlabel('事件开始钟点'); ax.set_ylabel('每停电户·时对应被打断活动（人·时）'); ax.set_xticks(range(0, 25, 2)); ax.set_xlim(0, 24)
    ax.grid(alpha=0.3); ax.legend(frameon=False, fontsize=9, loc='upper left')
    ax.set_title('同样的停电户·小时，影响取决于钟点：短时停电的换算系数随居民作息剧烈变化，长时停电趋于平均', fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / 'H_fig3_换算系数与钟点.png', dpi=140); plt.close(fig)

    # 图 4：排序对比（停电户·时前 20）
    top = E.nsmallest(20, 'rank_CH_24').sort_values('rank_CH_24')
    fig, ax = plt.subplots(figsize=(9, 8))
    for _, r in top.iterrows():
        col = CAUSE_COL[r.cause]
        ax.plot([0, 1, 2], [r.rank_CH_24, r.rank_T_loss_24, r.rank_H_int_24], '-o', color=col, alpha=0.8, lw=1.4, ms=5)
        ax.text(-0.05, r.rank_CH_24, f"{r.start_local[:13]}h  {r.duration_h:.1f}h", ha='right', va='center', fontsize=7.5, color=col)
        ax.text(2.05, r.rank_H_int_24, f"#{r.rank_H_int_24}", ha='left', va='center', fontsize=7.5, color=col)
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(['停电户·时排名', '被打断活动排名', '被中断人数排名'])
    ax.invert_yaxis(); ax.set_xlim(-0.9, 2.3); ax.set_ylabel('排名（1 = 最严重）'); ax.grid(axis='y', alpha=0.3)
    ax.set_title('停电户·时前 20 名事件在活动指标下的排名变化（前 24 h）', fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / 'H_fig4_排名变化.png', dpi=140); plt.close(fig)

    # 图 5：成因 × 人群
    labs = [beh.label[g] for g in beh.groups]
    cols = [c for c in [f'grp_{l}' for l in labs] if c in cs.columns]
    order = cs.sort_values('n', ascending=False).index
    M = cs.loc[order, cols].values
    fig, ax = plt.subplots(figsize=(13, 4.8))
    vmin = np.floor(np.nanmin(M) / 5) * 5
    im = ax.imshow(M, aspect='auto', cmap='OrRd', vmin=vmin, vmax=np.nanmax(M))
    rel = beh.meta
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels([c[4:] + ('（样本少）' if beh.meta[(g, 'all_days')]['reliability'] != 'ok' else '') for c, g in zip(cols, beh.groups)],
                       rotation=20, fontsize=8, ha='right')
    ax.set_yticks(range(len(order))); ax.set_yticklabels([f'{c}（{int(cs.loc[c, "n"])} 次）' for c in order], fontsize=9)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f'{M[i, j]:.0f}', ha='center', va='center', fontsize=7.5, color='white' if M[i, j] > vmin + 0.65 * (np.nanmax(M) - vmin) else 'black')
    fig.colorbar(im, ax=ax, label='分钟 / 受影响小时')
    ax.set_title('不同成因停电下各人群每停电 1 小时被打断的居家用电活动（分钟，前 24 h 合计）', fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / 'H_fig5_成因人群.png', dpi=140); plt.close(fig)


if __name__ == '__main__':
    main()
