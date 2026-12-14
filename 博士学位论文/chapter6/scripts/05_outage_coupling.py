"""05_outage_coupling.py —— M5：把分钟级功率缺损 / 停电比例与 Shelby 分钟级行为耗电耦合，计算停电对人类活动的影响。

换算链条（方案 v2.1 §5）：
  ΔP(t) [MW] ──(缺损类型、备用)──► 切负荷 S(t) ──÷ 系统负荷 L(t)──► f(t) ──×α──► Shelby 被停电人口比例
  影响指标 = α·f(t) × 人口 × 行为曲线（按钟点 + 工作日/周末对齐）

输入 CSV（逐分钟或任意等间隔，非 1 分钟会按阶梯展开到 1 分钟），以下三种之一：
  A. time_min, f                          直接给停电比例（如 EAGLE-I 停电户数 / 总户数）
  B. time_min, delta_P_MW, load_MW        仿真同时给出功率缺损和系统负荷
  C. time_min, delta_P_MW                 + --load_MW 常数，或 --system_peak_MW（用 TVA 2024–2025 负荷形状构造 L(t)）
  --deficit_type load_shed（ΔP 即实际切负荷，默认）| generation_loss（切负荷 = max(0, ΔP − 备用 --reserve_MW)）
时间对齐：--start "YYYY-MM-DD HH:MM"（自动判定每分钟的工作日/周末，含联邦假日）或 --start_clock HH:MM + --day_type。

输出（outputs/coupling/<name>_*）：
  _timeseries.csv  逐分钟：f、受影响人口、损失行为功率（分活动、90% 区间、Table 9 口径）、受扰人数（分活动）
  _summary.csv     事件指标：E_loss（MWh）、T_loss（人·小时）、受扰人数峰值、受影响人·小时……
  _by_activity.csv 分活动 E_loss / T_loss
  _groups.csv      分人群（全周口径）：人均损失强度与总量
  _sweep.csv       起始时刻敏感性：同一条 f 曲线放在一天中每 15 分钟起始（工作日 / 周末）
  _fig1–3.png

用法示例：
  python3 05_outage_coupling.py --demo                       # 运行两个示范算例（Elliott 寒潮真实事件 + 机组跳闸模板）
  python3 05_outage_coupling.py --input sim.csv --name case1 --start "2025-01-21 07:30" \\
         --deficit_type generation_loss --reserve_MW 150 --system_peak_MW 3600
"""
import argparse
import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar
from common import ROOT, RAW, OUT_T, CATEGORIES, setup_matplotlib

M = 1440
CAT_IDS = [c for c, _ in CATEGORIES]
CAT_LABEL = dict(CATEGORIES)
ACT = CAT_IDS[:6]                      # 1–6 类：居家清醒用电活动
OUT_C = ROOT / 'outputs' / 'coupling'
SHORT = {'personal_care_home': '洗漱', 'cooking_home': '烹饪', 'housework_appliances_home': '洗烘家务',
         'leisure_elec_home': '视听娱乐', 'work_study_home': '居家办公学习', 'other_light_elec_home': '其他居家',
         'sleep_non_elec_home': '居家睡眠', 'out_of_home': '外出'}


# ====================================================================== 行为曲线
class Behavior:
    def __init__(self):
        g = pd.read_csv(ROOT / 'outputs' / 'shelby_activity_energy_profile_groups.csv.gz')
        self.groups = list(dict.fromkeys(g.group_id))
        self.label = g.drop_duplicates('group_id').set_index('group_id').group_label.to_dict()
        self.P, self.E, self.meta = {}, {}, {}
        for (gid, dt), s in g.groupby(['group_id', 'day_type']):
            self.P[(gid, dt)] = s.pivot(index='activity', columns='minute_of_day', values='w_per_person').reindex(CAT_IDS).values
            self.E[(gid, dt)] = s.pivot(index='activity', columns='minute_of_day', values='share_engaged').reindex(CAT_IDS).values
            self.meta[(gid, dt)] = s.iloc[0][['pop_group', 'n_diaries', 'n_eff', 'reliability']].to_dict()
        b = pd.read_csv(OUT_T / 'M4_bootstrap_minute_band.csv')
        t9 = pd.read_csv(OUT_T / 'M4_table9_minute.csv')
        self.band = {dt: s.sort_values('minute_of_day') for dt, s in b.groupby('day_type')}
        self.t9 = {dt: s.sort_values('minute_of_day').w_table9.values for dt, s in t9.groupby('day_type')}

    def pop(self, gid='overall'):
        return self.meta[(gid, 'all_days')]['pop_group']


# ====================================================================== 系统负荷形状代理（TVA，EIA-930）
def season_of(month):
    return 'winter' if month in (12, 1, 2) else ('summer' if month in (6, 7, 8) else 'shoulder')


def tva_shape():
    """TVA 2024–2025 小时需求 → 季节 × 日型的典型日形状（以该季节-日型平均日最大小时 = 1），插值到分钟。"""
    fs = sorted((RAW / 'eia930').glob('eia930_tva_demand_202[45]_*.csv'))
    d = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    d['t_end'] = pd.to_datetime(d['Local Time at End of Hour'], format='%m/%d/%Y %I:%M:%S %p')
    d['t'] = d.t_end - pd.Timedelta(hours=1)
    d['MW'] = pd.to_numeric(d['Demand (MW) (Adjusted)'], errors='coerce').fillna(pd.to_numeric(d['Demand (MW)'], errors='coerce'))
    d = d[d.MW.between(5000, 45000)]
    hol = set(USFederalHolidayCalendar().holidays('2024-01-01', '2025-12-31').date)
    d['day_type'] = np.where((d.t.dt.dayofweek >= 5) | d.t.dt.date.isin(hol), 'weekend', 'weekday')
    d['season'] = d.t.dt.month.map(season_of)
    d['hour'] = d.t.dt.hour
    prof = d.groupby(['season', 'day_type', 'hour']).MW.mean().reset_index()
    rows = []
    for (se, dt), s in prof.groupby(['season', 'day_type']):
        v = s.sort_values('hour').MW.values
        shape = v / v.max()
        xm = np.arange(M) / 60.0
        sm = np.interp(xm, np.arange(24) + 0.5, shape, period=24)
        rows.append(pd.DataFrame({'season': se, 'day_type': dt, 'minute_of_day': np.arange(M), 'load_shape': sm.round(4),
                                  'mean_MW_at_hour': np.interp(xm, np.arange(24) + 0.5, v, period=24).round(0)}))
    out = pd.concat(rows, ignore_index=True)
    out.to_csv(OUT_T / 'M5_tva_load_shape.csv', index=False, encoding='utf-8-sig')
    return {(se, dt): s.load_shape.values for (se, dt), s in out.groupby(['season', 'day_type'])}


# ====================================================================== 时间轴与 f(t)
def expand_to_minutes(df):
    """任意间隔 → 1 分钟阶梯。time_min 为相对起点分钟。"""
    df = df.sort_values('time_min').reset_index(drop=True)
    t0, t1 = int(np.floor(df.time_min.min())), int(np.ceil(df.time_min.max()))
    step = int(np.median(np.diff(df.time_min))) if len(df) > 1 else 1
    grid = pd.DataFrame({'time_min': np.arange(t0, t1 + max(step, 1))})
    return pd.merge_asof(grid, df, on='time_min', direction='backward')


def time_axis(n, start=None, start_clock=None, day_type=None):
    if start is not None:
        ts = pd.Timestamp(start) + pd.to_timedelta(np.arange(n), unit='min')
        hol = set(USFederalHolidayCalendar().holidays(ts.min() - pd.Timedelta(days=1), ts.max() + pd.Timedelta(days=1)).date)
        dts = np.where((ts.dayofweek >= 5) | pd.Index(ts.date).isin(hol), 'weekend', 'weekday')
        mod = (ts.hour * 60 + ts.minute).values
        return ts, mod, dts, ts[0].month
    h, m = map(int, start_clock.split(':'))
    mod = (h * 60 + m + np.arange(n)) % M
    return None, mod, np.array([day_type] * n), None


def compute_f(df, args, mod, dts, month, shapes):
    info = {}
    if 'f' in df:
        f = df.f.values.astype(float)
        info['input_mode'] = 'A：直接给停电比例 f'
    else:
        dP = df.delta_P_MW.values.astype(float)
        shed = dP if args.deficit_type == 'load_shed' else np.maximum(0.0, dP - args.reserve_MW)
        info['deficit_type'] = args.deficit_type + (f'（备用 {args.reserve_MW} MW）' if args.deficit_type == 'generation_loss' else '')
        if 'load_MW' in df:
            L = df.load_MW.values.astype(float); info['input_mode'] = 'B：ΔP + 仿真系统负荷 L(t)'
        elif args.load_MW:
            L = np.full(len(df), args.load_MW); info['input_mode'] = f'C：ΔP + 常数负荷 {args.load_MW} MW'
        elif args.system_peak_MW:
            se = args.season or season_of(month or 1)
            L = args.system_peak_MW * np.array([shapes[(se, d)][m] for m, d in zip(mod, dts)])
            info['input_mode'] = f'C：ΔP + TVA 负荷形状代理（{se}）× 系统峰值 {args.system_peak_MW} MW'
        else:
            raise SystemExit('缺少系统负荷：请提供 load_MW 列、--load_MW 或 --system_peak_MW')
        f = shed / L
        df['shed_MW'] = shed; df['load_MW_used'] = L
    if (f > 1).any():
        info['warning'] = f'f 有 {(f > 1).sum()} 分钟 > 1，已截断为 1'
    return np.clip(f, 0, 1), info


# ====================================================================== 核心计算
def couple(beh, f, mod, dts, alpha=1.0, gid='overall'):
    pop = beh.pop(gid)
    a = alpha * f                                                   # 被停电人口比例
    P = np.stack([beh.P[(gid, d)][:, m] for m, d in zip(mod, dts)], axis=1)     # [8, n] W/人
    E = np.stack([beh.E[(gid, d)][:, m] for m, d in zip(mod, dts)], axis=1)     # [8, n] 比例
    lost_MW = a * pop * P / 1e6
    people = a * pop * E
    return a, pop, lost_MW, people


def run_case(beh, df, args, shapes, name, title):
    OUT_C.mkdir(parents=True, exist_ok=True)
    df = expand_to_minutes(df)
    n = len(df)
    ts, mod, dts, month = time_axis(n, args.start, args.start_clock, args.day_type)
    f, info = compute_f(df, args, mod, dts, month, shapes)
    a, pop, lost, people = couple(beh, f, mod, dts, args.alpha)
    # 不确定性（M4 自助法逐分钟 P05/P95）与 Table 9 口径
    bp = {q: np.array([beh.band[d][f'w_total_{q}'].values[m] for m, d in zip(mod, dts)]) for q in ['p05', 'p95', 'point']}
    eng = {q: np.array([beh.band[d][f'engaged_home_awake_{q}'].values[m] for m, d in zip(mod, dts)]) for q in ['p05', 'p95']}
    t9 = np.array([beh.t9[d][m] for m, d in zip(mod, dts)])
    tot = lost[:6].sum(0)
    ts_df = pd.DataFrame({'time_min': df.time_min, 'local_time': ts.strftime('%Y-%m-%d %H:%M') if ts is not None else '',
                          'clock': [f'{m // 60:02d}:{m % 60:02d}' for m in mod], 'day_type': dts, 'f': f.round(5),
                          'affected_pop': (a * pop).round(0), 'lost_MW_total': tot.round(4),
                          'lost_MW_p05': (a * pop * bp['p05'] / 1e6).round(4), 'lost_MW_p95': (a * pop * bp['p95'] / 1e6).round(4),
                          'lost_MW_table9': (a * pop * t9 / 1e6).round(4)})
    for k in range(6):
        ts_df[f'lost_MW_{CAT_IDS[k]}'] = lost[k].round(4)
    for k in range(8):
        ts_df[f'people_{CAT_IDS[k]}'] = people[k].round(0)
    for c in ['shed_MW', 'load_MW_used']:
        if c in df:
            ts_df[c] = df[c].round(2)
    ts_df.to_csv(OUT_C / f'{name}_timeseries.csv', index=False, encoding='utf-8-sig')

    awake = people[:6].sum(0)
    roll60 = pd.Series(awake).rolling(60, min_periods=1, center=True).mean().values
    summ = [
        ('事件时长（分钟，f>0）', int((f > 0).sum())),
        ('最大停电比例 f', round(f.max(), 4)),
        ('最大受影响人口（15+）', round((a * pop).max())),
        ('受影响人·小时（15+，全部状态）', round((a * pop).sum() / 60)),
        ('E_loss 损失行为用电（MWh，能量标定法）', round(tot.sum() / 60, 2)),
        ('E_loss 90% 区间下限（MWh）', round((a * pop * bp['p05'] / 1e6).sum() / 60, 2)),
        ('E_loss 90% 区间上限（MWh）', round((a * pop * bp['p95'] / 1e6).sum() / 60, 2)),
        ('E_loss Table 9 原法口径（MWh）', round((a * pop * t9 / 1e6).sum() / 60, 2)),
        ('T_loss 被打断的居家用电活动（人·小时，1–6 类）', round(awake.sum() / 60)),
        ('T_loss 90% 区间下限（人·小时）', round((a * pop * eng['p05']).sum() / 60)),
        ('T_loss 90% 区间上限（人·小时）', round((a * pop * eng['p95']).sum() / 60)),
        ('居家睡眠中受影响（人·小时，第 7 类）', round(people[6].sum() / 60)),
        ('外出未在家（人·小时，第 8 类）', round(people[7].sum() / 60)),
        ('受扰活动人数峰值（瞬时）', round(awake.max())),
        ('受扰活动人数峰值（60 分钟平均）', round(roll60.max())),
        ('受扰人数峰值时刻', (ts[int(roll60.argmax())].strftime('%Y-%m-%d %H:%M') if ts is not None else f'{mod[int(roll60.argmax())] // 60:02d}:{mod[int(roll60.argmax())] % 60:02d}')),
        ('平均损失强度（W / 受影响者）', round(1e6 * tot.sum() / max((a * pop).sum(), 1e-9), 1)),
    ]
    summ = pd.DataFrame(summ, columns=['metric', 'value'])
    meta = pd.DataFrame([('case', name), ('title', title), ('alpha', args.alpha)] + list(info.items()), columns=['metric', 'value'])
    # 可选：分时段汇总（如真实事件中的轮流停电窗口）
    for lab, w0, w1 in getattr(args, 'windows', None) or []:
        if ts is None:
            continue
        mk = (ts >= pd.Timestamp(w0)) & (ts < pd.Timestamp(w1))
        summ = pd.concat([summ, pd.DataFrame([
            (f'[{lab}] 时长（分钟）', int(mk.sum())),
            (f'[{lab}] 最大 f', round(f[mk].max(), 4)),
            (f'[{lab}] 受影响人·小时', round((a * pop)[mk].sum() / 60)),
            (f'[{lab}] E_loss（MWh）', round(tot[mk].sum() / 60, 2)),
            (f'[{lab}] T_loss（人·小时）', round(awake[mk].sum() / 60)),
            (f'[{lab}] 受扰活动人数峰值（60 分钟平均）', round(roll60[mk].max()))], columns=['metric', 'value'])], ignore_index=True)
    summ = pd.concat([meta, summ], ignore_index=True)
    summ.to_csv(OUT_C / f'{name}_summary.csv', index=False, encoding='utf-8-sig')

    act = pd.DataFrame({'activity': CAT_IDS, 'label': [CAT_LABEL[c] for c in CAT_IDS],
                        'E_loss_MWh': list((lost.sum(1) / 60).round(3)[:6]) + [0, 0],
                        'T_loss_person_hours': (people.sum(1) / 60).round(0),
                        'peak_people': people.max(1).round(0)})
    act['E_share_pct'] = (100 * act.E_loss_MWh / act.E_loss_MWh.sum()).round(1)
    act.to_csv(OUT_C / f'{name}_by_activity.csv', index=False, encoding='utf-8-sig')

    # 分人群（全周口径：可靠性更高；人均强度可比）
    grows = []
    for gid in beh.groups:
        ag, popg, lg, pg = couple(beh, f, mod, np.array(['all_days'] * n), args.alpha, gid)
        aff_ph = (ag * popg).sum() / 60
        grows.append({'group_id': gid, 'group_label': beh.label[gid], 'pop_group': round(popg),
                      'reliability_all_days': beh.meta[(gid, 'all_days')]['reliability'], 'n_eff': beh.meta[(gid, 'all_days')]['n_eff'],
                      'affected_person_hours': round(aff_ph), 'E_loss_MWh': round(lg[:6].sum() / 60, 3),
                      'lost_Wh_per_affected_hour': round(lg[:6].sum() / 60 * 1e6 / max(aff_ph, 1e-9), 1),
                      'disrupted_min_per_affected_hour': round(60 * pg[:6].sum() / 60 / max(aff_ph, 1e-9), 1),
                      'asleep_min_per_affected_hour': round(60 * pg[6].sum() / 60 / max(aff_ph, 1e-9), 1)})
    gdf = pd.DataFrame(grows)
    gdf.to_csv(OUT_C / f'{name}_groups.csv', index=False, encoding='utf-8-sig')

    # 起始时刻敏感性：f 曲线整体平移
    sw = []
    for dt in ['weekday', 'weekend']:
        for s0 in range(0, M, 15):
            md = (s0 + np.arange(n)) % M
            a2, _, l2, p2 = couple(beh, f, md, np.array([dt] * n), args.alpha)
            sw.append({'day_type': dt, 'start_clock': f'{s0 // 60:02d}:{s0 % 60:02d}', 'start_hour': s0 / 60,
                       'E_loss_MWh': round(l2[:6].sum() / 60, 3), 'T_loss_person_hours': round(p2[:6].sum() / 60),
                       'peak_disrupted_people_60min': round(pd.Series(p2[:6].sum(0)).rolling(60, min_periods=1, center=True).mean().max())})
    sweep = pd.DataFrame(sw)
    sweep.to_csv(OUT_C / f'{name}_sweep.csv', index=False, encoding='utf-8-sig')

    figures(name, title, ts_df, ts, people, sweep, gdf)
    print(f'\n==== {name}：{title}')
    print(summ.to_string(index=False))
    return summ, act, gdf, sweep


# ====================================================================== 图
COLORS = ['#3B6FB6', '#E07B39', '#5AA469', '#C44E52', '#8172B2', '#B8A04A', '#9E9E9E', '#DDDDDD']


def figures(name, title, d, ts, people, sweep, gdf):
    plt = setup_matplotlib()
    import matplotlib.dates as mdates
    x = ts if ts is not None else d.time_min / 60
    fig, axes = plt.subplots(3, 1, figsize=(13, 11), sharex=True, gridspec_kw={'height_ratios': [1, 1.4, 1.4]})
    ax = axes[0]
    ax.plot(x, 100 * d.f, color='#16324F', lw=1.2)
    ax.set_ylabel('停电比例 f（%）'); ax.grid(alpha=0.3)
    ax2 = ax.twinx(); ax2.plot(x, d.affected_pop / 1e3, alpha=0)
    ax2.set_ylabel('受影响 15+ 人口（千人）')
    ax.set_title(title, fontsize=13)
    ax = axes[1]
    ys = [d[f'lost_MW_{c}'] for c in ACT]
    ax.stackplot(x, ys, colors=COLORS[:6], labels=[SHORT[c] for c in ACT], alpha=0.9)
    ax.fill_between(x, d.lost_MW_p05, d.lost_MW_p95, color='k', alpha=0.12, label='90% 区间（M4 自助法）')
    ax.plot(x, d.lost_MW_table9, color='k', ls='--', lw=1, label='Table 9 原法口径')
    ax.set_ylabel('损失的行为用电功率（MW）'); ax.grid(alpha=0.3); ax.legend(ncol=4, fontsize=8, frameon=False, loc='upper left')
    ax = axes[2]
    ax.stackplot(x, [people[k] / 1e3 for k in range(6)], colors=COLORS[:6], labels=[SHORT[c] for c in ACT], alpha=0.9)
    ax.plot(x, people[6] / 1e3, color='#555555', lw=1.2, label='居家睡眠中（第 7 类）')
    ax.set_ylabel('受扰人数（千人）'); ax.grid(alpha=0.3); ax.legend(ncol=4, fontsize=8, frameon=False, loc='upper left')
    if ts is not None:
        axes[2].xaxis.set_major_formatter(mdates.DateFormatter('%m-%d %H:%M'))
        fig.autofmt_xdate()
    else:
        axes[2].set_xlabel('事件开始后小时')
    fig.tight_layout(); fig.savefig(OUT_C / f'{name}_fig1_事件时间序列.png', dpi=140); plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(14, 4.8))
    for dt, c, lab in [('weekday', '#3B6FB6', '工作日'), ('weekend', '#C44E52', '周末/节假日')]:
        s = sweep[sweep.day_type == dt]
        axes[0].plot(s.start_hour, s.E_loss_MWh, color=c, label=lab)
        axes[1].plot(s.start_hour, s.T_loss_person_hours / 1e3, color=c, label=lab)
    axes[0].set_ylabel('E_loss（MWh）'); axes[1].set_ylabel('T_loss（千人·小时）')
    for ax in axes:
        ax.set_xlim(0, 24); ax.set_xticks(range(0, 25, 2)); ax.set_xlabel('事件起始时刻（时）'); ax.grid(alpha=0.3); ax.legend(frameon=False)
    fig.suptitle(f'{name}：同一停电曲线放在一天中不同起始时刻的影响', fontsize=13)
    fig.tight_layout(); fig.savefig(OUT_C / f'{name}_fig2_起始时刻敏感性.png', dpi=140); plt.close(fig)

    g = gdf.sort_values('disrupted_min_per_affected_hour')
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    lab = [f"{r.group_label}{'（样本少）' if r.reliability_all_days != 'ok' else ''}" for r in g.itertuples()]
    axes[0].barh(lab, g.disrupted_min_per_affected_hour, color='#C44E52', alpha=0.85, label='居家用电活动被打断')
    axes[0].barh(lab, g.asleep_min_per_affected_hour, left=g.disrupted_min_per_affected_hour, color='#9E9E9E', alpha=0.85, label='居家睡眠中')
    axes[0].set_xlabel('每停电 1 小时：分钟 / 受影响者'); axes[0].legend(frameon=False, fontsize=9); axes[0].grid(axis='x', alpha=0.3)
    axes[1].barh(lab, g.lost_Wh_per_affected_hour, color='#3B6FB6', alpha=0.85)
    axes[1].set_xlabel('每停电 1 小时：损失行为用电 Wh / 受影响者'); axes[1].grid(axis='x', alpha=0.3)
    fig.suptitle(f'{name}：分人群影响强度（全周口径）', fontsize=13)
    fig.tight_layout(); fig.savefig(OUT_C / f'{name}_fig3_分人群强度.png', dpi=140); plt.close(fig)


# ====================================================================== 示范算例
def demo_elliott():
    """Winter Storm Elliott：TVA Step 50 轮流停电（2022-12-23 周五 11:30 起 5%；12-24 周六晨 10%）。
    EAGLE-I Shelby 15 分钟停电户数 / MCC 总户数 = f(t)，含同期寒潮导致的配电故障。"""
    e = pd.read_csv(RAW / 'eaglei' / 'eaglei_shelby_2022.csv')
    cust = float(pd.read_csv(RAW / 'eaglei' / 'mcc_shelby.csv').Customers.iloc[0])
    e['t'] = pd.to_datetime(e.run_start_time).dt.tz_localize('UTC').dt.tz_convert('America/Chicago').dt.tz_localize(None)
    start, end = pd.Timestamp('2022-12-23 00:00'), pd.Timestamp('2022-12-25 00:00')
    grid = pd.DataFrame({'t': pd.date_range(start, end, freq='15min', inclusive='left')})
    x = grid.merge(e[['t', 'customers_out']], on='t', how='left').fillna({'customers_out': 0})
    x['time_min'] = ((x.t - start).dt.total_seconds() / 60).astype(int)
    x['f'] = x.customers_out / cust
    tpl = x[['time_min', 'f']]
    tpl.to_csv(OUT_C / 'input_elliott_2022-12-23_f.csv', index=False)
    return tpl, str(start)


def demo_trip():
    """模板算例：机组跳闸。ΔP = 600 MW 持续 60 分钟，之后 60 分钟线性恢复；generation_loss，旋转备用 200 MW；
    系统峰值 3,600 MW（MLGW 峰值供电能力）× TVA 冬季负荷形状；2025-01-21（周二）07:00 开始。仅演示接口，不代表真实事件。"""
    t = np.arange(0, 150)
    dP = np.where(t < 60, 600.0, np.where(t < 120, 600.0 * (120 - t) / 60, 0.0))
    df = pd.DataFrame({'time_min': t, 'delta_P_MW': dP})
    df.to_csv(ROOT / 'config' / 'simulation_input_template.csv', index=False)
    return df


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--input'); ap.add_argument('--name', default='case')
    ap.add_argument('--start', help='"YYYY-MM-DD HH:MM"（当地时间）'); ap.add_argument('--start_clock', default='18:00')
    ap.add_argument('--day_type', default='weekday', choices=['weekday', 'weekend'])
    ap.add_argument('--deficit_type', default='load_shed', choices=['load_shed', 'generation_loss'])
    ap.add_argument('--reserve_MW', type=float, default=0.0)
    ap.add_argument('--load_MW', type=float); ap.add_argument('--system_peak_MW', type=float)
    ap.add_argument('--season', choices=['winter', 'summer', 'shoulder'])
    ap.add_argument('--alpha', type=float, default=1.0, help='居民相对系统平均的被切比例（默认 1 = 同比例分摊）')
    ap.add_argument('--demo', action='store_true')
    args = ap.parse_args()
    OUT_C.mkdir(parents=True, exist_ok=True)
    beh = Behavior()
    shapes = tva_shape()
    if args.demo:
        df, st = demo_elliott()
        a1 = argparse.Namespace(**{**vars(args), 'start': st, 'deficit_type': 'load_shed',
                                   'windows': [('12-23 周五 Step 50 轮流停电 11:15–14:00', '2022-12-23 11:15', '2022-12-23 14:00'),
                                               ('12-24 周六 Step 50 轮流停电 05:30–11:00', '2022-12-24 05:30', '2022-12-24 11:00')]})
        run_case(beh, df, a1, shapes, 'demo1_elliott_2022', '示范 1：Winter Storm Elliott（2022-12-23 周五 至 12-24 周六），EAGLE-I 实测停电比例')
        df2 = demo_trip()
        a2 = argparse.Namespace(**{**vars(args), 'start': '2025-01-21 07:00', 'deficit_type': 'generation_loss', 'reserve_MW': 200.0,
                                   'system_peak_MW': 3600.0, 'season': 'winter'})
        run_case(beh, df2, a2, shapes, 'demo2_generator_trip_template', '示范 2（模板）：机组跳闸 ΔP=600 MW，备用 200 MW，系统峰值 3,600 MW，周二 07:00')
        return
    if not args.input:
        raise SystemExit('请提供 --input，或使用 --demo')
    df = pd.read_csv(args.input)
    run_case(beh, df, args, shapes, args.name, args.name)


if __name__ == '__main__':
    main()
