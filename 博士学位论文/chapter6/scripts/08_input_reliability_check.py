"""08_input_reliability_check.py —— 直接用 EAGLE-I 停电户数与 TVA 小时负荷作为输入，结果会不会更可靠？（诊断）

做三件事：
  1) EAGLE-I（2022–2023，Shelby，15 分钟）：停电事件的规模、持续时间、发生钟点，与前序仿真事件（发电侧短缺，3–26 分钟）比较。
  2) EIA-930 TVA 小时负荷：日内峰谷比、高负荷时段分布；检查"系统负荷随钟点变化"对 f 的影响。
  3) 用两种数据给 M6b 的"开始钟点"加权（替代均匀分布），看期望值改变多少：
       a) 均匀分布（M6b 主口径）
       b) EAGLE-I：Shelby 实际停电（>1% 户）开始钟点的分布
       c) TVA：全年最高 10% 负荷小时的钟点分布（发电/冷却水约束最可能出现的时段）
     另做 d) 负荷随钟点变化的 f 修正：f'(t) = 未供电 / [1,434 × s(t) / s̄]，s 为 TVA 夏季负荷形状
       （仅作示意：仿真中未供电功率本身是在 1,434 MW 下算出的，严格做法须让前序仿真在该负荷下重跑）。
输出：outputs/reliability_check/R1_eaglei_events.csv、R2_weighting.csv、R_fig1_输入数据诊断.png
"""
import glob
import numpy as np
import pandas as pd
from common import ROOT, RAW, setup_matplotlib

OUT = ROOT / 'outputs' / 'reliability_check'
CUST = 422904
LEAD = {'PR': 27, 'SPD': 25, 'DPD': 51}       # 预警 → 停电开始（分钟）


def eaglei():
    a = pd.read_csv(RAW / 'eaglei' / 'eaglei_shelby_2022.csv').rename(columns={'customers_out': 'out'})
    b = pd.read_csv(RAW / 'eaglei' / 'eaglei_shelby_2023.csv').rename(columns={'sum': 'out'})
    d = pd.concat([a, b])
    d['t'] = pd.to_datetime(d.run_start_time).dt.tz_localize('UTC').dt.tz_convert('America/Chicago')
    idx = pd.date_range('2022-01-01', '2024-01-01', freq='15min', tz='UTC', inclusive='left').tz_convert('America/Chicago')
    f = d.groupby('t').out.sum().reindex(idx).fillna(0) / CUST
    on = f > 0.01
    g = (on != on.shift()).cumsum()
    rows = []
    for _, s in f[on].groupby(g[on]):
        rows.append({'start_local': s.index[0], 'peak_f': s.max(), 'duration_h': len(s) * 0.25,
                     'customer_hours': s.sum() * 0.25 * CUST, 'start_hour': s.index[0].hour})
    ep = pd.DataFrame(rows)
    return f, ep


def tva():
    e = pd.concat([pd.read_csv(p) for p in glob.glob(str(RAW / 'eia930' / '*.csv'))])
    e['t'] = pd.to_datetime(e['Local Time at End of Hour'], format='%m/%d/%Y %I:%M:%S %p')
    e['MW'] = e['Demand (MW)']
    bad = (e.MW > 60000) | (e.MW < 5000)                    # EIA-930 偶有异常值（如 9,971,121 MW）
    e = e[~bad].copy()
    e['hour'] = (e.t.dt.hour - 1) % 24                       # 小时末 → 小时起
    top = e.MW >= e.MW.quantile(0.9)
    return e, int(bad.sum()), e[top].hour.value_counts(normalize=True).reindex(range(24), fill_value=0)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f, ep = eaglei()
    ep.sort_values('peak_f', ascending=False).round(4).to_csv(OUT / 'R1_eaglei_events.csv', index=False, encoding='utf-8-sig')
    print(f'EAGLE-I：>1% 户停电事件 {len(ep)} 次；持续时间中位数 {ep.duration_h.median():.2f} h；'
          f'峰值 >10% 的 {int((ep.peak_f > 0.1).sum())} 次，持续 {ep[ep.peak_f > 0.1].duration_h.round(1).tolist()} h')
    big = ep[ep.peak_f > 0.05]
    print(big.sort_values('peak_f', ascending=False)[['start_local', 'peak_f', 'duration_h']].to_string(index=False))
    e, nbad, wtop = tva()
    sh = pd.read_csv(ROOT / 'outputs' / 'tables' / 'M5_tva_load_shape.csv')
    s_sum = sh[(sh.season == 'summer') & (sh.day_type == 'weekday')].sort_values('minute_of_day').load_shape.values
    print(f'TVA：剔除异常值 {nbad} 条；夏季工作日峰谷比 {s_sum.max() / s_sum.min():.2f}；最高 10% 负荷小时中 '
          f'12–19 时占 {wtop.loc[12:19].sum():.0%}')

    # ---- 加权
    cv = pd.read_csv(ROOT / 'outputs' / 'clock_scenarios' / 'C2_curve_5min.csv')
    w_e = ep.start_hour.value_counts(normalize=True).reindex(range(24), fill_value=0)
    rows = []
    for s in ['PR', 'SPD', 'DPD']:
        g = cv[cv.strategy == s].copy()
        om = (g.start_hour * 60 + LEAD[s]).round().astype(int) % 1440      # 停电开始的钟点（分钟）
        oh = om // 60
        W = {'a 均匀（M6b 主口径）': np.ones(len(g)),
             'b EAGLE-I 停电开始钟点': w_e.values[oh],
             'c TVA 高负荷钟点': wtop.values[oh]}
        fac = s_sum.mean() / s_sum[om]                                       # 负荷随钟点变化的 f 修正系数
        for lab, wt in W.items():
            wt = wt / wt.sum()
            rows.append({'strategy': s, 'weighting': lab,
                         'E_loss_MWh': (g.E_loss_MWh * wt).sum(), 'T_loss_ph': (g.T_loss_ph * wt).sum(),
                         'H_int_any': (g.H_int_any * wt).sum()})
        wt = np.ones(len(g)) / len(g)
        rows.append({'strategy': s, 'weighting': 'd 均匀 + 负荷随钟点变化的 f 修正（示意）',
                     'E_loss_MWh': (g.E_loss_MWh * fac * wt).sum(), 'T_loss_ph': (g.T_loss_ph * fac * wt).sum(),
                     'H_int_any': (g.H_int_any * fac * wt).sum()})
    r = pd.DataFrame(rows)
    base = r[r.weighting.str.startswith('a')].set_index('strategy')
    for k in ['E_loss_MWh', 'T_loss_ph', 'H_int_any']:
        r[f'{k}_vs_uniform'] = [x[k] / base.loc[x.strategy, k] for _, x in r.iterrows()]
    pr = r[r.strategy == 'PR'].set_index('weighting')
    r['H_reduction_vs_PR_pct'] = [100 * (1 - x.H_int_any / pr.loc[x.weighting, 'H_int_any']) for _, x in r.iterrows()]
    r.round(4).to_csv(OUT / 'R2_weighting.csv', index=False, encoding='utf-8-sig')
    print(r.round(3).to_string(index=False))
    fac_range = (s_sum.mean() / s_sum).min(), (s_sum.mean() / s_sum).max()
    print('f 修正系数范围（夏季工作日）', np.round(fac_range, 3))

    # ---- 图
    plt = setup_matplotlib()
    fig, axes = plt.subplots(2, 2, figsize=(15, 9))
    ax = axes[0, 0]
    ax.plot(f.index, f * 100, lw=0.6, color='#555555')
    for _, x in big.iterrows():
        ax.annotate(x.start_local.strftime('%Y-%m-%d'), (x.start_local, x.peak_f * 100), fontsize=7, ha='left', va='bottom')
    ax.axhline(22.25, color='#C44E52', ls='--', lw=1); ax.text(f.index[30], 23, '仿真 PR 峰值 22.2%（26 分钟）', color='#C44E52', fontsize=8)
    ax.set_ylabel('停电户比例（%）'); ax.set_title('EAGLE-I Shelby 2022–2023：停电户比例（15 分钟）', fontsize=11); ax.grid(alpha=0.3)
    ax = axes[0, 1]
    sc = ax.scatter(ep.duration_h, ep.peak_f * 100, s=12, c='#3B6FB6', alpha=0.7, label='EAGLE-I 事件（>1% 户）')
    sim = {'PR': (26 / 60, 22.25), 'SPD': (6 / 60, 1.80), 'DPD': (3 / 60, 0.29)}
    for s, (x, y) in sim.items():
        ax.scatter(x, y, marker='*', s=160, color={'PR': '#C44E52', 'SPD': '#E07B39', 'DPD': '#1B3F7A'}[s], zorder=5)
        ax.annotate(f'仿真 {s}', (x, y), fontsize=8, xytext=(4, 4), textcoords='offset points')
    ax.set_xscale('log'); ax.set_yscale('log'); ax.set_xlabel('持续时间（小时，对数）'); ax.set_ylabel('峰值停电比例（%，对数）')
    ax.set_title('事件形态：实测停电（多为配网/天气）与仿真发电侧短缺', fontsize=11); ax.grid(alpha=0.3, which='both'); ax.legend(frameon=False, fontsize=8)
    ax = axes[1, 0]
    x = np.arange(24)
    ax.bar(x - 0.2, w_e.values * 100, width=0.4, color='#3B6FB6', label='EAGLE-I 停电开始钟点')
    ax.bar(x + 0.2, wtop.values * 100, width=0.4, color='#E07B39', label='TVA 最高 10% 负荷小时')
    ax.axhline(100 / 24, color='k', ls=':', lw=1, label='均匀分布')
    ax.set_xticks(x); ax.set_xlabel('钟点（当地时间）'); ax.set_ylabel('占比（%）'); ax.legend(frameon=False, fontsize=8)
    ax.set_title('事件钟点的三种权重', fontsize=11); ax.grid(axis='y', alpha=0.3)
    ax = axes[1, 1]
    sub = r[r.strategy == 'PR']
    labs = [w.split(' ', 1)[1] for w in sub.weighting]
    y = np.arange(len(labs))
    ax.barh(y - 0.2, sub.T_loss_ph_vs_uniform, height=0.4, color='#C44E52', label='T_loss')
    ax.barh(y + 0.2, sub.H_int_any_vs_uniform, height=0.4, color='#8C6BB1', label='H_int')
    ax.axvline(1, color='k', lw=0.8)
    for i, (a, b) in enumerate(zip(sub.T_loss_ph_vs_uniform, sub.H_int_any_vs_uniform)):
        ax.text(max(a, b) + 0.02, i, f'{a:.2f} / {b:.2f}', va='center', fontsize=8)
    ax.set_yticks(y); ax.set_yticklabels(labs, fontsize=8); ax.invert_yaxis(); ax.set_xlim(0, 1.6)
    ax.set_xlabel('相对均匀分布的倍数（PR）'); ax.legend(frameon=False, fontsize=8, loc='lower right')
    ax.set_title('期望值对权重与负荷口径的敏感性', fontsize=11); ax.grid(axis='x', alpha=0.3)
    fig.suptitle('EAGLE-I 与 TVA 小时负荷作为输入的诊断', fontsize=13)
    fig.tight_layout(); fig.savefig(OUT / 'R_fig1_输入数据诊断.png', dpi=140); plt.close(fig)


if __name__ == '__main__':
    main()
