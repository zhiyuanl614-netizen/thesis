"""07_clock_scenarios.py —— 前序仿真事件"指定钟点开始"的情景分析与不同时刻对比（不分季节、不分日型）。

口径
  * 行为曲线：全周平均（all_days，工作日与周末/节假日按 Shelby 校准权重合并），不区分季节。
  * 时间锚点：用户给定"几点开始"。--anchor 决定这个钟点对应仿真中的哪个时刻：
        warning（默认）预警时刻 11,261 s，三种策略共用，便于在同一决策起点比较策略
        t0             仿真起点 0 s
        outage         PR 开始缺电的时刻 12,900 s（"停电几点开始"）
    三种策略始终共享同一条仿真时间轴，只是整体平移到给定钟点。
  * 指标与 06 相同：E_loss（MWh）、T_loss（人·小时）、H_int（活动被中断的人数，嵌套切负荷假设）、
    最多同时受影响人数、K = T_loss / ENS。

用法
  python3 07_clock_scenarios.py                                    # 默认：24 个整点 + 详细情景 19:00
  python3 07_clock_scenarios.py --clocks 07:00,12:00,19:00,23:00 --case_clock 07:00 --anchor outage

输出（outputs/clock_scenarios/）
  C1_timeline.csv           每个指定钟点下：仿真起点、预警、各策略停电开始/结束的钟点
  C2_curve_5min.csv         一天中每 5 分钟一个起始钟点 × 3 策略的全部指标（连续曲线）
  C3_clock_comparison.csv   指定钟点 × 3 策略：指标、分活动 T/H、相对 PR 的削减、各钟点排名
  C4_clock_groups.csv       指定钟点 × 3 策略 × 人群：每受影响小时被打断的活动分钟数
  C5_case_by_activity.csv / C6_case_timeseries.csv   详细情景（--case_clock）的分活动与逐分钟结果
  C7_alpha_sensitivity.csv  （手工汇总）α = 0.8 / 1 / 1.25 的敏感性：结果与 α 严格成正比，削减率不变
  C_fig1–5.png
已确认（2026-12-01）：1,434 MW = Shelby 全县负荷；无分母线数据 → 全县同比例切负荷（α = 1）为主口径，--alpha 做敏感性。
"""
import argparse
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
from common import ROOT, PROC, CATEGORIES, ACTIVE_CATS, setup_matplotlib

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('sc', HERE / '06_simulation_coupling.py')
SC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(SC)
CP, AE = SC.CP, SC.AE
STRATS, SLAB, SCOL, M = SC.STRATS, SC.SLAB, SC.SCOL, 1440
CAT_IDS = [c for c, _ in CATEGORIES]
ACT_IX = [CAT_IDS.index(c) for c in ACTIVE_CATS]
SHORT = CP.SHORT
DT = 'all_days'
OUT = ROOT / 'outputs' / 'clock_scenarios'
ANCHORS = {'warning': ('预警时刻', SC.WARN_S), 't0': ('仿真起点', 0), 'outage': ('PR 开始停电', 12900)}


def hm(x):
    """分钟（可为小数、可越界）→ HH:MM。"""
    x = int(round(x)) % M
    return f'{x // 60:02d}:{x % 60:02d}'


def parse_clock(s):
    h, m = s.strip().split(':')
    return int(h) * 60 + int(m)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--clocks', default=','.join(f'{h:02d}:00' for h in range(24)), help='逗号分隔的开始钟点，默认 24 个整点')
    ap.add_argument('--case_clock', default='19:00', help='做详细情景（分活动、逐分钟）的钟点')
    ap.add_argument('--anchor', default='warning', choices=list(ANCHORS))
    ap.add_argument('--step', type=int, default=5, help='连续曲线的钟点步长（分钟）')
    ap.add_argument('--out', help='输出目录（默认 outputs/clock_scenarios）')
    ap.add_argument('--alpha', type=float, default=1.0,
                    help='居民被切比例相对系统平均的倍数（默认 1 = 全县同比例；如关键负荷豁免、居民多承担则 >1）')
    args = ap.parse_args()
    global OUT
    if args.out:
        OUT = Path(args.out)
    OUT.mkdir(parents=True, exist_ok=True)
    anchor_lab, anchor_s = ANCHORS[args.anchor]
    clocks = [parse_clock(c) for c in args.clocks.split(',')]
    case = parse_clock(args.case_clock)
    if case not in clocks:
        clocks.append(case)
    clocks = sorted(set(clocks))

    # ---------------- 数据
    d, ev = SC.read_sim()
    val, fsec = SC.validate(d, ev)
    fm = SC.to_minutes(fsec)
    ens = {s: fm[f'f_{s}'].sum() * 1434 / 60 for s in STRATS}      # 系统 ENS 不随 alpha 变
    for s in STRATS:
        fm[f'f_{s}'] = np.clip(fm[f'f_{s}'] * args.alpha, 0, 1)   # 居民被停电比例 = alpha × f
    win = {r.strategy: (r.deficit_first_s, r.deficit_last_s + 1) for r in val.itertuples()}
    beh = CP.Behavior()
    par = AE.load_params()
    resp = pd.read_csv(PROC / 'atus_respondents_weighted.csv')
    ep = pd.read_csv(PROC / 'atus_episodes.csv')
    _, eng = AE.build_person_arrays(resp, ep, par)
    eng = eng > 0
    w = resp.w_shelby.values.astype(float)
    is_wd = (resp.day_type == 'weekday').values
    anchor_min = anchor_s / 60

    def t0_of(clock):
        return int(round(clock - anchor_min)) % M

    def run(clock):
        t0 = t0_of(clock)
        return t0, {s: SC.metrics(beh, fm[f'f_{s}'].values, t0, DT, eng, w, is_wd, ens[s]) for s in STRATS}

    # ---------------- C1 时间线
    tl = []
    for c in clocks:
        t0 = t0_of(c)
        row = {'start_clock': hm(c), 'anchor': anchor_lab, 'sim_t0_clock': hm(t0), 'warning_clock': hm(t0 + SC.WARN_S / 60)}
        for s in STRATS:
            a, b = win[s]
            row[f'{s}_outage_start'] = hm(t0 + a / 60)
            row[f'{s}_outage_end'] = hm(t0 + b / 60)
            row[f'{s}_outage_min'] = round((b - a) / 60, 1)
        tl.append(row)
    tl = pd.DataFrame(tl)
    tl.to_csv(OUT / 'C1_timeline.csv', index=False, encoding='utf-8-sig')
    print(f'锚点：{anchor_lab}（仿真 {anchor_s} s）；alpha = {args.alpha}')
    print(tl.to_string(index=False))

    # ---------------- C2 连续曲线
    rows = []
    for c in range(0, M, args.step):
        t0, res = run(c)
        for s in STRATS:
            rows.append({'start_clock': hm(c), 'start_hour': c / 60, 'strategy': s, 'sim_t0_clock': hm(t0), 'ENS_MWh': ens[s], **res[s]})
    cv = pd.DataFrame(rows)
    cv.round(5).to_csv(OUT / 'C2_curve_5min.csv', index=False, encoding='utf-8-sig')

    # ---------------- C3 指定钟点对比 + C4 人群
    rows, grows = [], []
    for c in clocks:
        t0, res = run(c)
        n = len(fm)
        mod = (t0 + np.arange(n)) % M
        for s in STRATS:
            r = res[s]
            rows.append({'start_clock': hm(c), 'strategy': s, 'label': SLAB[s], 'sim_t0_clock': hm(t0),
                         'outage_start': hm(t0 + win[s][0] / 60), 'outage_end': hm(t0 + win[s][1] / 60), 'ENS_MWh': ens[s], **r})
            f = fm[f'f_{s}'].values
            for gid in beh.groups:
                ag, popg, lg, pg = CP.couple(beh, f, mod, np.array([DT] * n), 1.0, gid)
                aph = (ag * popg).sum() / 60
                grows.append({'start_clock': hm(c), 'strategy': s, 'group_id': gid, 'group_label': beh.label[gid],
                              'reliability': beh.meta[(gid, DT)]['reliability'], 'pop_group': popg, 'A_ph': aph,
                              'T_loss_ph': pg[ACT_IX].sum() / 60,
                              'disrupted_min_per_affected_hour': pg[ACT_IX].sum() / aph if aph > 0 else np.nan,
                              'share_home_awake_engaged': pg[ACT_IX].sum() / (ag * popg).sum() if aph > 0 else np.nan})
    cmp_ = pd.DataFrame(rows)
    pr = cmp_[cmp_.strategy == 'PR'].set_index('start_clock')
    for k in ['E_loss_MWh', 'T_loss_ph', 'H_int_any']:
        cmp_[f'{k}_reduction_vs_PR_pct'] = [100 * (1 - r[k] / pr.loc[r.start_clock, k]) if pr.loc[r.start_clock, k] > 0 else np.nan
                                            for _, r in cmp_.iterrows()]
        cmp_[f'{k}_rank_among_clocks'] = cmp_.groupby('strategy')[k].rank(ascending=False).astype(int)
    hcols = [f'H_{c}' for c in ACTIVE_CATS]
    cmp_['top_interrupted_activity'] = [SHORT[ACTIVE_CATS[int(np.argmax(r[hcols].values))]] for _, r in cmp_.iterrows()]
    cmp_.round(4).to_csv(OUT / 'C3_clock_comparison.csv', index=False, encoding='utf-8-sig')
    grp = pd.DataFrame(grows)
    grp.round(4).to_csv(OUT / 'C4_clock_groups.csv', index=False, encoding='utf-8-sig')
    show = cmp_.pivot(index='start_clock', columns='strategy', values=['T_loss_ph', 'H_int_any']).round(0)
    print(show.to_string())

    # 全天汇总（连续曲线）
    print('\n连续曲线（每 %d 分钟）：' % args.step)
    for s in STRATS:
        g = cv[cv.strategy == s]
        print(f"  {s}: T_loss 期望 {g.T_loss_ph.mean():,.0f}（{g.T_loss_ph.min():,.0f} @ {g.loc[g.T_loss_ph.idxmin(), 'start_clock']} – "
              f"{g.T_loss_ph.max():,.0f} @ {g.loc[g.T_loss_ph.idxmax(), 'start_clock']}）；H_int 期望 {g.H_int_any.mean():,.0f}"
              f"（{g.H_int_any.min():,.0f} @ {g.loc[g.H_int_any.idxmin(), 'start_clock']} – {g.H_int_any.max():,.0f} @ {g.loc[g.H_int_any.idxmax(), 'start_clock']}）"
              f"；E_loss 期望 {g.E_loss_MWh.mean():.3f}")
    p = cv.pivot(index='start_clock', columns='strategy', values='H_int_any')
    print('  H_int 削减率（SPD, DPD）期望：', round(100 * (1 - p.SPD.mean() / p.PR.mean()), 2), round(100 * (1 - p.DPD.mean() / p.PR.mean()), 2))

    # ---------------- 详细情景
    t0 = t0_of(case)
    n = len(fm)
    mod = (t0 + np.arange(n)) % M
    act_rows, ts_rows, cpeople = [], [], {}
    for s in STRATS:
        f = fm[f'f_{s}'].values
        a, pop, lost, people = CP.couple(beh, f, mod, np.array([DT] * n))
        cpeople[s] = people
        h = SC.interrupted_headcount(f, mod, DT, eng, w, is_wd, pop)
        for k in range(8):
            act_rows.append({'strategy': s, 'activity': CAT_IDS[k], 'label': CATEGORIES[k][1],
                             'E_loss_MWh': lost[k].sum() / 60 if k < 6 else 0.0, 'T_loss_ph': people[k].sum() / 60,
                             'H_interrupted': h.get(CAT_IDS[k], np.nan), 'peak_people': people[k].max()})
        ts_rows.append(pd.DataFrame({'strategy': s, 'time_min': fm.time_min, 'clock': [hm(m) for m in mod], 'f': f,
                                     'affected_pop': a * pop, 'lost_MW': lost[:6].sum(0),
                                     **{f'people_{CAT_IDS[k]}': people[k] for k in range(8)}}))
    act = pd.DataFrame(act_rows)
    act.round(4).to_csv(OUT / 'C5_case_by_activity.csv', index=False, encoding='utf-8-sig')
    pd.concat(ts_rows).round(4).to_csv(OUT / 'C6_case_timeseries.csv', index=False, encoding='utf-8-sig')

    figures(cv, cmp_, grp, act, cpeople, t0, case, clocks, tl, win, beh, anchor_lab, anchor_s)
    print('输出：', OUT)


# ====================================================================== 图
def figures(cv, cmp_, grp, act, cpeople, t0, case, clocks, tl, win, beh, anchor_lab, anchor_s):
    plt = setup_matplotlib()
    cl = [hm(c) for c in clocks]

    # 图 1：连续曲线
    fig, axes = plt.subplots(3, 1, figsize=(14, 11), sharex=True)
    for ax, (k, lab) in zip(axes, [('H_int_any', 'H_int 活动被中断人数（人）'), ('T_loss_ph', 'T_loss 被打断活动（人·小时）'),
                                   ('E_loss_MWh', 'E_loss 损失行为用电（MWh）')]):
        for s in STRATS:
            g = cv[cv.strategy == s]
            ax.plot(g.start_hour, g[k], color=SCOL[s], label=SLAB[s], lw=1.6)
            if s == 'PR' and k != 'H_int_any':
                lo, hi = ('E_loss_p05', 'E_loss_p95') if k == 'E_loss_MWh' else ('T_loss_p05', 'T_loss_p95')
                ax.fill_between(g.start_hour, g[lo], g[hi], color=SCOL[s], alpha=0.15)
        for c in clocks:
            ax.axvline(c / 60, color='#999999', lw=0.6, ls=':')
        ax.axvline(case / 60, color='k', lw=1.2, ls='--')
        ax.set_yscale('log'); ax.set_ylabel(lab); ax.grid(alpha=0.3, which='both')
    axes[0].legend(frameon=False, fontsize=10, loc='lower right')
    off = {s: (win[s][0] - anchor_s) / 60 for s in STRATS}
    axes[2].set_xlabel(f'事件开始钟点（= {anchor_lab}）；停电开始相对该钟点：'
                       + '，'.join(f'{s} {off[s]:+.0f} 分钟' for s in STRATS))
    axes[2].set_xlim(0, 24); axes[2].set_xticks(range(0, 25, 1))
    fig.suptitle('同一仿真事件在一天中不同钟点开始时的人类活动影响（全周平均，对数坐标；虚线 = 详细情景，点线 = 指定钟点）', fontsize=12)
    fig.tight_layout(); fig.savefig(OUT / 'C_fig1_开始钟点连续曲线.png', dpi=140); plt.close(fig)

    # 图 2：指定钟点对比（柱状）
    fig, axes = plt.subplots(2, 1, figsize=(max(10, 0.62 * len(cl) + 3), 9), sharex=True)
    x = np.arange(len(cl))
    for ax, (k, lab) in zip(axes, [('H_int_any', '活动被中断人数（人，对数）'), ('T_loss_ph', '被打断活动（人·小时，对数）')]):
        for i, s in enumerate(STRATS):
            v = cmp_[cmp_.strategy == s].set_index('start_clock').reindex(cl)[k]
            ax.bar(x + (i - 1) * 0.27, v, width=0.27, color=SCOL[s], label=SLAB[s])
        ax.set_yscale('log'); ax.set_ylabel(lab); ax.grid(axis='y', alpha=0.3, which='both')
    v = cmp_[cmp_.strategy == 'DPD'].set_index('start_clock').reindex(cl)['H_int_any_reduction_vs_PR_pct']
    top = cmp_[cmp_.strategy == 'PR'].set_index('start_clock').reindex(cl)['H_int_any']
    for i, (r, h) in enumerate(zip(v, top)):
        axes[0].text(i, h * 1.35, f'{r:.1f}%', ha='center', va='bottom', fontsize=7.5, color='#3B6FB6')
    axes[0].set_ylim(top=top.max() * 8)
    axes[1].set_xticks(x); axes[1].set_xticklabels(cl, fontsize=8.5)
    axes[1].set_xlabel(f'事件开始钟点（= {anchor_lab}）；上图蓝字 = DPD 相对 PR 减少的被中断人数比例')
    axes[0].legend(frameon=False, fontsize=10, ncol=3, loc='upper left', bbox_to_anchor=(0, 1.13))
    fig.suptitle('指定开始钟点下三种策略的人类活动影响', fontsize=13)
    fig.tight_layout(); fig.savefig(OUT / 'C_fig2_指定钟点策略对比.png', dpi=140); plt.close(fig)

    # 图 3：被中断活动构成随钟点变化（PR）
    fig, axes = plt.subplots(1, 2, figsize=(16, 5.5), gridspec_kw={'width_ratios': [3, 2]})
    g = cmp_[cmp_.strategy == 'PR'].set_index('start_clock').reindex(cl)
    H = g[[f'H_{c}' for c in ACTIVE_CATS]].values
    bottom = np.zeros(len(cl))
    for j, c in enumerate(ACTIVE_CATS):
        axes[0].bar(x, H[:, j] / 1e3, bottom=bottom, color=CP.COLORS[j], label=SHORT[c], width=0.8)
        bottom += H[:, j] / 1e3
    axes[0].plot(x, g.H_int_any / 1e3, 'k.-', lw=1, label='被中断人数（去重）')
    axes[0].set_xticks(x); axes[0].set_xticklabels(cl, rotation=0 if len(cl) <= 12 else 90)
    axes[0].set_ylabel('千人次'); axes[0].legend(frameon=False, fontsize=8, ncol=2, loc='upper left'); axes[0].grid(axis='y', alpha=0.3)
    axes[0].set_title('PR：各钟点被中断的活动（分活动人次可重叠；黑线为去重人数）', fontsize=11)
    sh = H / H.sum(1, keepdims=True)
    bottom = np.zeros(len(cl))
    for j, c in enumerate(ACTIVE_CATS):
        axes[1].barh(x, sh[:, j] * 100, left=bottom, color=CP.COLORS[j], height=0.8)
        bottom += sh[:, j] * 100
    axes[1].set_yticks(x); axes[1].set_yticklabels(cl, fontsize=8); axes[1].invert_yaxis(); axes[1].set_xlim(0, 100)
    axes[1].set_xlabel('构成（%）'); axes[1].set_title('构成占比', fontsize=11)
    fig.suptitle('不同开始钟点"打断的是什么"：早晨以洗漱/烹饪为主，晚间以视听娱乐为主', fontsize=13)
    fig.tight_layout(); fig.savefig(OUT / 'C_fig3_被中断活动构成.png', dpi=140); plt.close(fig)

    # 图 4：详细情景钟点时间线
    fig, axes = plt.subplots(2, 1, figsize=(14, 9), gridspec_kw={'height_ratios': [1.1, 1]})
    pop = beh.pop('overall')
    lo, hi = win['SPD'][0] / 60 - 90, win['DPD'][1] / 60 + 90
    mm = np.arange(int(lo), int(hi))
    clk = (t0 + mm) % M
    E = beh.E[('overall', DT)]
    axes[0].stackplot(mm, [E[k][clk] * pop / 1e3 for k in ACT_IX], colors=CP.COLORS[:6], labels=[SHORT[c] for c in ACTIVE_CATS], alpha=0.85)
    axes[0].plot(mm, E[6][clk] * pop / 1e3, color='#555555', lw=1.2, label='居家睡眠')
    ym = axes[0].get_ylim()[1] * 1.3
    axes[0].set_ylim(0, ym)
    for i, s in enumerate(STRATS):
        a, b = win[s][0] / 60, win[s][1] / 60
        y0 = 0.94 - 0.065 * i
        axes[0].axvspan(a, b, ymin=y0, ymax=y0 + 0.045, color=SCOL[s], alpha=0.95)
        lab = f'{s} 停电 {hm(t0 + a)}–{hm(t0 + b)}'
        if s == 'SPD':
            axes[0].text(a - 1, ym * (y0 + 0.022), lab, fontsize=9, va='center', ha='right', color=SCOL[s])
        else:
            axes[0].text(b + 1, ym * (y0 + 0.022), lab, fontsize=9, va='center', color=SCOL[s])
    axes[0].axvline(SC.WARN_S / 60, color='k', ls=':', lw=1)
    axes[0].text(SC.WARN_S / 60 - 1, ym * 0.88, f'预警 {hm(t0 + SC.WARN_S / 60)}', fontsize=9, ha='right')
    axes[0].set_ylabel('全县正在进行该活动的人数（千人）')
    axes[0].legend(frameon=False, fontsize=9, ncol=7, loc='lower center', bbox_to_anchor=(0.5, 1.0))
    fig.suptitle(f'详细情景：{hm(case)} 开始（{anchor_lab}）——事件前后的居家用电活动背景与三种策略的停电窗口', fontsize=12)
    for s in STRATS:
        P = cpeople[s][ACT_IX].sum(0)
        axes[1].plot(np.arange(len(P)), np.where(P > 0, P, np.nan), color=SCOL[s], lw=1.8,
                     label=f"{SLAB[s]}（T_loss {P.sum() / 60:,.0f} 人·时）")
    axes[1].set_yscale('log'); axes[1].set_ylabel('该分钟被打断活动的人数（对数）'); axes[1].grid(alpha=0.3, which='both')
    for s in STRATS:
        axes[1].axvspan(win[s][0] / 60, win[s][1] / 60, color=SCOL[s], alpha=0.08)
    axes[1].legend(frameon=False, fontsize=9)
    for ax in axes:
        ax.set_xlim(lo, hi)
        ticks = [m for m in range(int(lo), int(hi)) if (t0 + m) % 15 == 0]
        ax.set_xticks(ticks); ax.set_xticklabels([hm(t0 + m) for m in ticks])
    axes[1].set_xlabel('钟点')
    fig.tight_layout(); fig.savefig(OUT / 'C_fig4_详细情景时间线.png', dpi=140); plt.close(fig)

    # 图 5：人群 × 钟点 热力图（PR）
    g = grp[grp.strategy == 'PR'].pivot(index='group_label', columns='start_clock', values='disrupted_min_per_affected_hour')
    order = [beh.label[x] for x in beh.groups]
    g = g.reindex(order)[cl]
    rel = grp.drop_duplicates('group_label').set_index('group_label').reliability.reindex(order)
    fig, ax = plt.subplots(figsize=(max(9, 0.55 * len(cl) + 4), 5.5))
    im = ax.imshow(g.values, aspect='auto', cmap='OrRd', vmin=0, vmax=60)
    ax.set_xticks(range(len(cl))); ax.set_xticklabels(cl, rotation=0 if len(cl) <= 12 else 90, fontsize=8)
    ax.set_yticks(range(len(order))); ax.set_yticklabels([f"{o}{'（样本少）' if rel[o] != 'ok' else ''}" for o in order], fontsize=9)
    for i in range(g.shape[0]):
        for j in range(g.shape[1]):
            v = g.values[i, j]
            if np.isfinite(v):
                ax.text(j, i, f'{v:.0f}', ha='center', va='center', fontsize=6.5, color='white' if v > 40 else 'black')
    fig.colorbar(im, ax=ax, label='分钟 / 受影响小时')
    ax.set_title('PR：不同开始钟点下各人群每停电 1 小时被打断的居家用电活动（分钟）', fontsize=12)
    ax.set_xlabel(f'事件开始钟点（= {anchor_lab}）')
    fig.tight_layout(); fig.savefig(OUT / 'C_fig5_人群钟点热力图.png', dpi=140); plt.close(fig)


if __name__ == '__main__':
    main()
