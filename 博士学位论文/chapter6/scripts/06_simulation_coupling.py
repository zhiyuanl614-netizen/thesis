"""06_simulation_coupling.py —— 前序章节仿真结果（Shelby_County.xlsx）与分钟级行为耗电的耦合。

前序章节：水—电耦合（冷却水池水位下降 → 需冷却机组被迫停机），Shelby 系统 18,000 秒逐秒仿真，三种策略：
  PR  被动响应：机组运行至背压保护动作（12,900 s）骤停 319 MW
  SPD 主动策略（预警后按固定计划降出力，12,796 s 计划停机）
  DPD 主动策略（预警后动态调度、尽量用足水池余量，14,363 s 计划停机）
  三者共用预警时刻 11,261 s。表中“未供电功率”= 系统总未满足负荷（MW）。

对接口径（回答 M5 的三个接口问题）：
  1) ΔP 性质：未满足负荷 ≈ 必须切除的负荷 → load_shed（无需再扣备用）
  2) 系统负荷：受影响机组 + 其余机组 + 未供电 ≡ 1,434 MW（全程恒定）→ f(t) = 未供电 / 1,434
  3) 钟点：仿真无钟点 → 以“预警时刻”为锚，在一天中每 15 分钟滑动（工作日 / 周末），给出期望值、最不利与最有利时刻
  极小正值（< 0.001 MW，舍入差，见原表说明）不计为停电。

输出：
  data/processed/simulation_f_minute.csv                    逐分钟停电比例 f（3 策略，300 分钟）
  outputs/simulation_coupling/S1_validation.csv            原表校验（ENS 复算、峰值、持续时长、负荷守恒）
  outputs/simulation_coupling/S2_sweep.csv                 策略 × 日型 × 96 个预警钟点 的全部指标
  outputs/simulation_coupling/S3_summary.csv               期望值（预警钟点均匀分布）/ 最不利 / 最有利，及相对 PR 的削减率
  outputs/simulation_coupling/S4_case_by_activity.csv      代表情景（工作日最不利钟点）分活动指标
  outputs/simulation_coupling/S5_case_groups.csv           代表情景分人群强度（全周口径）
  outputs/simulation_coupling/S6_case_timeseries.csv       代表情景逐分钟结果
  outputs/simulation_coupling/S_fig1–5.png
指标：
  E_loss  损失的行为用电（MWh）           T_loss  被打断的居家用电活动（人·小时）
  H_int   活动被中断的人数（人次，嵌套切负荷假设：先切先恢复的同一批用户，见 interrupted_headcount）
  A_ph    受影响人·小时（全部状态）       K_MWh   每 MWh 未供电对应的被打断活动人·小时（与前序章节 DAH 系数对照）
"""
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
from common import ROOT, RAW, PROC, CATEGORIES, ACTIVE_CATS, setup_matplotlib

HERE = Path(__file__).resolve().parent


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, HERE / fn)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


CP = _load('cp', '05_outage_coupling.py')
AE = _load('ae', '03_activity_energy.py')

XLSX = RAW / 'simulation' / 'Shelby_County.xlsx'
OUT = ROOT / 'outputs' / 'simulation_coupling'
STRATS = ['PR', 'SPD', 'DPD']
SLAB = {'PR': 'PR 被动响应', 'SPD': 'SPD 主动策略（计划停机）', 'DPD': 'DPD 主动策略（动态调度）'}
SCOL = {'PR': '#C44E52', 'SPD': '#E07B39', 'DPD': '#3B6FB6'}
WARN_S = 11261
TINY_MW = 1e-3
M = 1440
CAT_IDS = [c for c, _ in CATEGORIES]
ACT_IX = [CAT_IDS.index(c) for c in ACTIVE_CATS]
SHORT = CP.SHORT


# ====================================================================== 1. 读取与校验
def read_sim():
    d = pd.read_excel(XLSX, sheet_name='逐秒时序')
    info = pd.read_excel(XLSX, sheet_name='说明与校验', header=None)
    ev = {}
    for _, r in info.iterrows():
        if isinstance(r[0], str) and r[0].startswith('Shelby '):
            p = [x.strip() for x in str(r[1]).split('|')]
            ev[r[0].split()[1]] = {'warning_s': int(p[0]), 'action_s': int(p[1]), 'action_type': p[2],
                                   'ENS_table_MWh': float(p[3]), 'ENS_raw_MWh': float(p[4]), 'peak_MW_table': float(p[5])}
    return d, ev


def validate(d, ev):
    rows, fsec = [], {}
    for s in STRATS:
        u = d[f'Shelby_{s}_未供电功率_MW']
        g1, g2 = d[f'Shelby_{s}_受影响机组_MW'], d[f'Shelby_{s}_其余机组合计_MW']
        L = (g1 + g2 + u.fillna(0)).iloc[:-1]
        uu = u.iloc[:-1].values.astype(float)                        # 0–17,999 s（终点不计入积分）
        uc = np.where(uu < TINY_MW, 0.0, uu)
        on = np.where(uc > 0)[0]
        fsec[s] = uc / L.values
        lvl = d[f'Shelby_{s}_水位_m']
        rows.append({'strategy': s, 'label': SLAB[s], **ev[s],
                     'ENS_recalc_MWh': round(uu.sum() / 3600, 6), 'ENS_after_tiny_filter_MWh': round(uc.sum() / 3600, 6),
                     'ENS_matches_table': bool(abs(uu.sum() / 3600 - ev[s]['ENS_table_MWh']) < 1e-6),
                     'peak_unserved_MW': round(uc.max(), 3), 'peak_time_s': int(uc.argmax()),
                     'system_load_MW_min': round(L.min(), 4), 'system_load_MW_max': round(L.max(), 4),
                     'peak_f': round(uc.max() / L.max(), 4),
                     'deficit_first_s': int(on[0]) if len(on) else None, 'deficit_last_s': int(on[-1]) if len(on) else None,
                     'deficit_duration_s': int(len(on)),
                     'lead_time_warning_to_deficit_s': int(on[0] - WARN_S) if len(on) else None,
                     'water_level_at_action_m': round(float(lvl.dropna().iloc[-1]), 3)})
    val = pd.DataFrame(rows)
    return val, fsec


def to_minutes(fsec):
    """逐秒 → 逐分钟平均 f（能量守恒；行为曲线在 1 分钟内不变，故与逐秒计算等价）。"""
    n = len(next(iter(fsec.values()))) // 60
    return pd.DataFrame({'time_min': np.arange(n), **{f'f_{s}': fsec[s][:n * 60].reshape(n, 60).mean(1) for s in STRATS}})


# ====================================================================== 2. 指标
def interrupted_headcount(f, mod, dt, eng, w, is_wd, pop, q_grid=400):
    """嵌套切负荷假设：用户按“切除优先级” q∈[0,1] 排序，f(t) > q 时该用户停电（先切先恢复的同一批用户）。
    对每个日记受访者，若其停电时段内任意分钟正在进行第 k 类居家用电活动，则记为该活动被中断。
    返回 {k: 人数} 与 'any'（任一 1–6 类）、'affected'（停电过的人数）。"""
    mk = is_wd if dt == 'weekday' else (~is_wd if dt == 'weekend' else np.ones_like(is_wd))
    ww = w[mk] / w[mk].sum()
    E = eng[mk][:, :, mod]                                           # [P, 8, n]
    fmax = f.max()
    if fmax <= 0:
        return {**{k: 0.0 for k in ACTIVE_CATS}, 'any': 0.0, 'affected': 0.0}
    qs = (np.arange(q_grid) + 0.5) / q_grid * fmax
    off = (f[None, :] > qs[:, None]).astype(np.float32)             # [Q, n]
    dq = fmax / q_grid
    out = {}
    anyhit = np.zeros((q_grid, E.shape[0]), bool)
    for k, c in zip(ACT_IX, ACTIVE_CATS):
        hit = (off @ E[:, k, :].T) > 0                               # [Q, P]
        anyhit |= hit
        out[c] = float((hit @ ww).sum() * dq * pop)
    out['any'] = float((anyhit @ ww).sum() * dq * pop)
    out['affected'] = float(fmax * pop)
    return out


def metrics(beh, f, t0, dt, eng, w, is_wd, ens_mwh):
    n = len(f)
    mod = (t0 + np.arange(n)) % M
    dts = np.array([dt] * n)
    a, pop, lost, people = CP.couple(beh, f, mod, dts)
    band = beh.band[dt]
    p05, p95 = band.w_total_p05.values[mod], band.w_total_p95.values[mod]
    e05, e95 = band.engaged_home_awake_p05.values[mod], band.engaged_home_awake_p95.values[mod]
    t9 = beh.t9[dt][mod]
    T = people[ACT_IX].sum() / 60
    res = {'E_loss_MWh': lost[:6].sum() / 60, 'E_loss_p05': (a * pop * p05).sum() / 60e6, 'E_loss_p95': (a * pop * p95).sum() / 60e6,
           'E_loss_table9_MWh': (a * pop * t9).sum() / 60e6,
           'T_loss_ph': T, 'T_loss_p05': (a * pop * e05).sum() / 60, 'T_loss_p95': (a * pop * e95).sum() / 60,
           'asleep_ph': people[6].sum() / 60, 'away_ph': people[7].sum() / 60, 'A_ph': (a * pop).sum() / 60,
           'peak_affected_pop': (a * pop).max(), 'peak_disrupted_people': people[ACT_IX].sum(0).max(),
           'K_ph_per_MWh': T / ens_mwh if ens_mwh > 0 else np.nan}
    for k, c in zip(ACT_IX, ACTIVE_CATS):
        res[f'E_{c}'] = lost[k].sum() / 60
        res[f'T_{c}'] = people[k].sum() / 60
    h = interrupted_headcount(f, mod, dt, eng, w, is_wd, pop)
    res['H_int_any'] = h['any']
    for c in ACTIVE_CATS:
        res[f'H_{c}'] = h[c]
    return res


# ====================================================================== 3. 主程序
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d, ev = read_sim()
    val, fsec = validate(d, ev)
    val.to_csv(OUT / 'S1_validation.csv', index=False, encoding='utf-8-sig')
    print(val[['strategy', 'ENS_table_MWh', 'ENS_recalc_MWh', 'ENS_matches_table', 'peak_unserved_MW', 'peak_f', 'system_load_MW_min',
               'system_load_MW_max', 'deficit_first_s', 'deficit_last_s', 'deficit_duration_s', 'lead_time_warning_to_deficit_s']].to_string(index=False))
    fm = to_minutes(fsec)
    fm.to_csv(PROC / 'simulation_f_minute.csv', index=False)
    ens = {s: fm[f'f_{s}'].sum() * 1434 / 60 for s in STRATS}
    print('ENS（分钟化后，MWh）', {s: round(v, 4) for s, v in ens.items()})

    beh = CP.Behavior()
    par = AE.load_params()
    resp = pd.read_csv(PROC / 'atus_respondents_weighted.csv')
    ep = pd.read_csv(PROC / 'atus_episodes.csv')
    _, eng = AE.build_person_arrays(resp, ep, par)
    eng = eng > 0
    w = resp.w_shelby.values.astype(float)
    is_wd = (resp.day_type == 'weekday').values

    # ---- 预警钟点滑动：仿真 t=0 对齐整分钟 t0，预警在 t0 + 187.7 min；按预警钟点每 15 分钟一档
    warn_min = WARN_S / 60
    rows = []
    for dt in ['weekday', 'weekend']:
        for W in range(0, M, 15):
            t0 = int(round(W - warn_min)) % M
            for s in STRATS:
                r = metrics(beh, fm[f'f_{s}'].values, t0, dt, eng, w, is_wd, ens[s])
                rows.append({'strategy': s, 'day_type': dt, 'warning_clock': f'{W // 60:02d}:{W % 60:02d}', 'warning_hour': W / 60,
                             'sim_t0_clock': f'{t0 // 60:02d}:{t0 % 60:02d}', 'ENS_MWh': ens[s], **r})
    sw = pd.DataFrame(rows)
    sw.round(4).to_csv(OUT / 'S2_sweep.csv', index=False, encoding='utf-8-sig')

    # ---- 汇总：期望值（均匀分布）/ 最不利 / 最有利；削减率
    keys = ['E_loss_MWh', 'E_loss_table9_MWh', 'T_loss_ph', 'H_int_any', 'A_ph', 'asleep_ph', 'peak_disrupted_people', 'K_ph_per_MWh']
    srows = []
    for (s, dt), g in sw.groupby(['strategy', 'day_type'], sort=False):
        for k in keys:
            srows.append({'strategy': s, 'day_type': dt, 'metric': k, 'expected': g[k].mean(), 'min': g[k].min(),
                          'min_at_warning': g.loc[g[k].idxmin(), 'warning_clock'], 'max': g[k].max(),
                          'max_at_warning': g.loc[g[k].idxmax(), 'warning_clock']})
    summ = pd.DataFrame(srows)
    pr = summ[summ.strategy == 'PR'].set_index(['day_type', 'metric'])
    summ['reduction_vs_PR_expected_pct'] = [100 * (1 - r.expected / pr.loc[(r.day_type, r.metric), 'expected'])
                                            if r.metric not in ('K_ph_per_MWh',) and pr.loc[(r.day_type, r.metric), 'expected'] > 0 else np.nan
                                            for r in summ.itertuples()]
    summ['avoided_vs_PR_expected'] = [pr.loc[(r.day_type, r.metric), 'expected'] - r.expected if r.metric != 'K_ph_per_MWh' else np.nan
                                      for r in summ.itertuples()]
    summ.round(4).to_csv(OUT / 'S3_summary.csv', index=False, encoding='utf-8-sig')
    show = summ[summ.metric.isin(['E_loss_MWh', 'T_loss_ph', 'H_int_any', 'K_ph_per_MWh'])]
    print(show.round(3).to_string(index=False))
    for s in ['SPD', 'DPD']:
        print(f'ENS 削减率 {s}: {100 * (1 - ens[s] / ens["PR"]):.2f}%')

    # ---- 代表情景：工作日、PR 的 T_loss 最不利预警钟点（三个策略共用同一钟点）
    g = sw[(sw.strategy == 'PR') & (sw.day_type == 'weekday')]
    Wc = g.loc[g.T_loss_ph.idxmax()]
    W = int(round(Wc.warning_hour * 60))
    t0 = int(round(W - warn_min)) % M
    print(f'代表情景：工作日，预警 {Wc.warning_clock}（仿真 t=0 = {Wc.sim_t0_clock}）')
    n = len(fm)
    mod = (t0 + np.arange(n)) % M
    dts = np.array(['weekday'] * n)
    act_rows, ts_rows, grp_rows, case_people = [], [], [], {}
    for s in STRATS:
        f = fm[f'f_{s}'].values
        a, pop, lost, people = CP.couple(beh, f, mod, dts)
        case_people[s] = people
        h = interrupted_headcount(f, mod, 'weekday', eng, w, is_wd, pop)
        for k in range(8):
            act_rows.append({'strategy': s, 'activity': CAT_IDS[k], 'label': CATEGORIES[k][1],
                             'E_loss_MWh': lost[k].sum() / 60 if k < 6 else 0.0, 'T_loss_ph': people[k].sum() / 60,
                             'H_interrupted': h.get(CAT_IDS[k], np.nan), 'peak_people': people[k].max()})
        ts_rows.append(pd.DataFrame({'strategy': s, 'time_min': fm.time_min, 'clock': [f'{m // 60:02d}:{m % 60:02d}' for m in mod],
                                     'f': f, 'affected_pop': a * pop, 'lost_MW': lost[:6].sum(0),
                                     **{f'people_{CAT_IDS[k]}': people[k] for k in range(8)}}))
        for gid in beh.groups:
            ag, popg, lg, pg = CP.couple(beh, f, mod, np.array(['all_days'] * n), 1.0, gid)
            aph = (ag * popg).sum() / 60
            grp_rows.append({'strategy': s, 'group_id': gid, 'group_label': beh.label[gid], 'pop_group': popg,
                             'reliability_all_days': beh.meta[(gid, 'all_days')]['reliability'],
                             'A_ph': aph, 'E_loss_MWh': lg[:6].sum() / 60, 'T_loss_ph': pg[ACT_IX].sum() / 60,
                             'disrupted_min_per_affected_hour': 60 * pg[ACT_IX].sum() / 60 / aph if aph > 0 else np.nan,
                             'lost_Wh_per_affected_hour': lg[:6].sum() / 60 * 1e6 / aph if aph > 0 else np.nan})
    act = pd.DataFrame(act_rows)
    act.round(4).to_csv(OUT / 'S4_case_by_activity.csv', index=False, encoding='utf-8-sig')
    grp = pd.DataFrame(grp_rows)
    grp.round(4).to_csv(OUT / 'S5_case_groups.csv', index=False, encoding='utf-8-sig')
    pd.concat(ts_rows).round(4).to_csv(OUT / 'S6_case_timeseries.csv', index=False, encoding='utf-8-sig')
    print(act[act.activity.isin(ACTIVE_CATS)].pivot(index='label', columns='strategy', values=['T_loss_ph', 'H_interrupted']).round(0))
    print(grp[grp.strategy == 'PR'][['group_label', 'reliability_all_days', 'disrupted_min_per_affected_hour', 'lost_Wh_per_affected_hour']].round(1).to_string(index=False))

    figures(d, fm, sw, act, grp, case_people, mod, Wc)


# ====================================================================== 4. 图
def figures(d, fm, sw, act, grp, case_people, mod, Wc):
    plt = setup_matplotlib()
    t = d['时间_s'].values / 3600

    # 图 1：仿真概览（逐秒）
    fig, axes = plt.subplots(3, 1, figsize=(13, 10), sharex=True)
    for s in STRATS:
        axes[0].plot(t, d[f'Shelby_{s}_水位_m'], color=SCOL[s], label=SLAB[s])
        axes[1].plot(t, d[f'Shelby_{s}_受影响机组_MW'], color=SCOL[s], label=SLAB[s])
        axes[2].plot(t, d[f'Shelby_{s}_未供电功率_MW'].where(d[f'Shelby_{s}_未供电功率_MW'] >= TINY_MW, 0), color=SCOL[s], label=SLAB[s])
    for ax in axes:
        ax.axvline(WARN_S / 3600, color='k', ls=':', lw=1)
        ax.grid(alpha=0.3); ax.legend(frameon=False, fontsize=9, loc='upper left' if ax is not axes[2] else 'upper right')
    axes[0].text(WARN_S / 3600 + 0.02, axes[0].get_ylim()[1] * 0.95, '预警 11,261 s', fontsize=9, va='top')
    axes[0].set_ylabel('冷却水池水位（m）'); axes[1].set_ylabel('受影响机组出力（MW）'); axes[2].set_ylabel('未供电功率（MW）')
    axes[2].set_xlabel('仿真时间（小时）')
    ax_in = axes[2].inset_axes([0.07, 0.3, 0.45, 0.62])
    for s in STRATS:
        ax_in.plot(t, d[f'Shelby_{s}_未供电功率_MW'].where(d[f'Shelby_{s}_未供电功率_MW'] >= TINY_MW, 0), color=SCOL[s])
    ax_in.set_xlim(3.5, 4.1); ax_in.set_yscale('symlog', linthresh=1); ax_in.set_ylim(0, 600); ax_in.set_title('3.5–4.1 h 放大（对数）', fontsize=8); ax_in.grid(alpha=0.3)
    fig.suptitle('前序章节仿真（Shelby_County.xlsx）：冷却水短缺下三种策略的系统响应（系统负荷恒为 1,434 MW）', fontsize=13)
    fig.tight_layout(); fig.savefig(OUT / 'S_fig1_仿真概览.png', dpi=140); plt.close(fig)

    # 图 2：预警钟点滑动
    fig, axes = plt.subplots(3, 2, figsize=(15, 11), sharex=True)
    for col, dt in enumerate(['weekday', 'weekend']):
        for row, (k, lab) in enumerate([('E_loss_MWh', 'E_loss 损失行为用电（MWh）'), ('T_loss_ph', 'T_loss 被打断活动（人·小时）'),
                                        ('H_int_any', 'H_int 活动被中断人数（人）')]):
            ax = axes[row, col]
            for s in STRATS:
                g = sw[(sw.strategy == s) & (sw.day_type == dt)]
                ax.plot(g.warning_hour, g[k], color=SCOL[s], label=SLAB[s])
                if s == 'PR' and k in ('E_loss_MWh', 'T_loss_ph'):
                    lo, hi = ('E_loss_p05', 'E_loss_p95') if k == 'E_loss_MWh' else ('T_loss_p05', 'T_loss_p95')
                    ax.fill_between(g.warning_hour, g[lo], g[hi], color=SCOL[s], alpha=0.15)
            ax.set_yscale('log'); ax.grid(alpha=0.3, which='both')
            ax.set_title(f"{'工作日' if dt == 'weekday' else '周末/节假日'}：{lab}", fontsize=11)
            if row == 2:
                ax.set_xlabel('预警时刻（时）；PR 停机约在预警后 27 分钟，DPD 约 52 分钟')
            ax.set_xlim(0, 24); ax.set_xticks(range(0, 25, 2))
        axes[0, col].legend(frameon=False, fontsize=9, loc='lower right')
    fig.suptitle('同一仿真事件发生在一天中不同时刻的人类活动影响（对数坐标；PR 阴影 = M4 自助法 90% 区间）', fontsize=13)
    fig.tight_layout(); fig.savefig(OUT / 'S_fig2_预警钟点敏感性.png', dpi=140); plt.close(fig)

    # 图 3：代表情景逐分钟受扰人数
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8), sharey=False)
    sl = slice(205, 250)
    x = np.arange(len(mod))[sl]
    clocks = [f'{m // 60:02d}:{m % 60:02d}' for m in mod[sl]]
    for ax, s in zip(axes, STRATS):
        P = case_people[s]
        ax.stackplot(x, [P[k][sl] / 1e3 for k in ACT_IX], colors=CP.COLORS[:6], labels=[SHORT[c] for c in ACTIVE_CATS], alpha=0.9)
        ax.plot(x, P[6][sl] / 1e3, color='#555555', lw=1.2, label='居家睡眠中')
        ax.set_title(f"{SLAB[s]}（T_loss {P[ACT_IX].sum() / 60:,.0f} 人·时）", fontsize=11)
        ticks = list(range(0, len(x), 10))
        ax.set_xticks(x[ticks]); ax.set_xticklabels([clocks[i] for i in ticks])
        ax.grid(alpha=0.3); ax.set_xlabel('时刻')
    axes[0].set_ylabel('受扰人数（千人）'); axes[0].legend(fontsize=8, frameon=False, loc='upper right')
    fig.suptitle(f'代表情景：工作日，预警 {Wc.warning_clock}（PR 最不利钟点）——逐分钟被打断的居家用电活动人数（注意纵轴不同）', fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / 'S_fig3_代表情景逐分钟.png', dpi=140); plt.close(fig)

    # 图 4：早期预警避免的影响（分活动）
    a = act[act.activity.isin(ACTIVE_CATS)]
    fig, axes = plt.subplots(1, 2, figsize=(15, 5))
    labs = [SHORT[c] for c in ACTIVE_CATS]
    y = np.arange(len(labs))
    for i, s in enumerate(STRATS):
        v = a[a.strategy == s].set_index('activity').reindex(ACTIVE_CATS)
        axes[0].barh(y + (i - 1) * 0.27, v.T_loss_ph, height=0.27, color=SCOL[s], label=SLAB[s])
        axes[1].barh(y + (i - 1) * 0.27, v.H_interrupted, height=0.27, color=SCOL[s], label=SLAB[s])
    for ax, lab in zip(axes, ['T_loss（人·小时，对数）', '活动被中断人数（人，对数）']):
        ax.set_xscale('log'); ax.set_yticks(y); ax.set_yticklabels(labs); ax.invert_yaxis(); ax.grid(axis='x', alpha=0.3, which='both')
        ax.set_xlabel(lab)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc='upper center', ncol=3, frameon=False, fontsize=10, bbox_to_anchor=(0.5, 0.93))
    fig.suptitle(f'代表情景（工作日，预警 {Wc.warning_clock}）：三种策略分活动影响', fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(OUT / 'S_fig4_分活动策略对比.png', dpi=140); plt.close(fig)

    # 图 5：分人群（PR）
    g = grp[grp.strategy == 'PR'].sort_values('disrupted_min_per_affected_hour')
    fig, ax = plt.subplots(figsize=(10, 5))
    lab = [f"{r.group_label}{'（样本少）' if r.reliability_all_days != 'ok' else ''}" for r in g.itertuples()]
    ax.barh(lab, g.disrupted_min_per_affected_hour, color='#C44E52', alpha=0.85)
    for i, v in enumerate(g.disrupted_min_per_affected_hour):
        ax.text(v + 0.3, i, f'{v:.1f}', va='center', fontsize=9)
    ax.set_xlabel('每停电 1 小时，每个受影响者被打断的居家用电活动（分钟）'); ax.grid(axis='x', alpha=0.3)
    ax.set_title(f'代表情景 PR（工作日，预警 {Wc.warning_clock}）：分人群受扰强度（全周口径）', fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / 'S_fig5_分人群强度.png', dpi=140); plt.close(fig)


if __name__ == '__main__':
    main()
