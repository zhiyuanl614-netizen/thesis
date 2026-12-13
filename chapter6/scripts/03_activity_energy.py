"""03_activity_energy.py —— 分钟级行为耗电曲线（核心层），生成主接口表。

输入：data/processed/atus_*.csv（01 脚本）；config/parameters.csv（02 脚本）
输出：
  outputs/shelby_activity_energy_profile.csv          ★ 主接口表：总体 × {工作日, 周末, 全周} × 1440 分钟 × 8 类
  outputs/shelby_activity_energy_profile_groups.csv.gz  全部人群版（性别、年龄、脆弱人群）
  outputs/tables/M3_hourly_profile.csv                小时汇总（全部人群）
  outputs/tables/M3_daily_by_category.csv             日均耗电与时长（人群 × 日类型 × 8 类）
  outputs/tables/M3_individual_daily.csv              176 人个体日耗电
  outputs/tables/M3_group_distribution.csv            各人群个体分布（均值、P25/P50/P75/P90）
  outputs/figures/M3_*.png

方法要点：
  · 每人每分钟的活动 → 8 大类；电视 / 电脑 / 音响按 Table 9 额定功率计入当时活动类别
  · 照明：居家清醒（1–6 类）分钟 × 夜间等效功率 × 昼夜权重，计入当时活动类别
  · 热水 / 灶具 / 洗碗机 / 洗衣：每个片段能量 = 每活动分钟能量 × 时长，均匀分布在 [开始, 结束 + 尾随] 内，计入该片段类别
  · 稀疏组件（洗衣、洗碗机）：保留 Shelby 全周能量与时间形状，按 BLS 全国周末/工作日比例拆分，按人均分摊
  · 日类型校准（洗漱热水、灶具）：保留 Shelby 各日类型时间形状与全周能量，周末/工作日能量比取美国南部 ATUS 样本
  · 先做加权平均，再按组件平滑（默认 ±7 分钟 = 15 分钟滑动平均；洗衣、洗碗样本少，用 61 分钟），能量守恒
"""
import numpy as np
import pandas as pd
from common import (PROC, CONFIG, OUT_T, OUT_F, ROOT, CATEGORIES, CAT_LABEL, ACTIVE_CATS, darkness_profile, n_eff,
                    weighted_quantile, setup_matplotlib)

M = 1440
CAT_IDS = [c for c, _ in CATEGORIES]
CAT_IX = {c: i for i, c in enumerate(CAT_IDS)}
# (类别, 组件) 组合；组件决定功率计算方式与平滑窗口
PAIRS = [('personal_care_home', 'hot_water'), ('personal_care_home', 'lighting'),
         ('cooking_home', 'cooking'), ('cooking_home', 'lighting'),
         ('housework_appliances_home', 'dishwasher'), ('housework_appliances_home', 'laundry'), ('housework_appliances_home', 'lighting'),
         ('leisure_elec_home', 'tv'), ('leisure_elec_home', 'computer'), ('leisure_elec_home', 'audio'), ('leisure_elec_home', 'lighting'),
         ('work_study_home', 'computer'), ('work_study_home', 'lighting'),
         ('other_light_elec_home', 'computer'), ('other_light_elec_home', 'lighting')]
PAIR_IX = {p: i for i, p in enumerate(PAIRS)}
SMOOTH_DEFAULT, SMOOTH_SPARSE = 15, 61
SMOOTH_WIN = {'dishwasher': SMOOTH_SPARSE, 'laundry': SMOOTH_SPARSE}
ENERGY_GROUP_TO_COMP = {'grooming': 'hot_water', 'cooking': 'cooking', 'kitchen_cleanup': 'dishwasher', 'laundry': 'laundry'}
CONT_GROUP_TO_COMP = {'tv': 'tv', 'computer_leisure': 'computer', 'computer_work': 'computer', 'computer_shopping': 'computer', 'audio': 'audio'}
DAY_LABEL = {'weekday': '工作日', 'weekend': '周末/节假日', 'all_days': '全周平均'}


def load_params():
    p = pd.read_csv(CONFIG / 'parameters.csv').set_index('param_id').value
    return {k: float(v) if str(v).replace('.', '', 1).replace('-', '', 1).isdigit() else v for k, v in p.items()}


def circ_smooth(x, win):
    """环形（跨午夜）滑动平均，能量守恒。x 的最后一维为 1440 分钟。"""
    if win <= 1:
        return x
    k = np.ones(win) / win
    h = win // 2
    xp = np.concatenate([x[..., -h:], x, x[..., :h]], axis=-1)
    return np.apply_along_axis(lambda v: np.convolve(v, k, mode='valid'), -1, xp)


def build_person_arrays(resp, ep, par):
    """返回 power[i, pair, m] (W) 与 engaged[i, cat, m] (0/1)。"""
    ids = resp.TUCASEID.values
    pos = {cid: i for i, cid in enumerate(ids)}
    n = len(ids)
    power = np.zeros((n, len(PAIRS), M), dtype=np.float32)
    engaged = np.zeros((n, len(CAT_IDS), M), dtype=np.float32)
    dark = darkness_profile()
    light_w = par['light_night_W_per_person'] * (dark + par['light_day_ratio'] * (1 - dark))
    cont_w = {'tv': par['power_tv'], 'computer': par['power_computer'], 'audio': par['power_audio']}
    for r in ep.itertuples(index=False):
        i = pos[r.TUCASEID]
        mins = (r.start_clock + np.arange(r.dur)) % M
        c = r.category
        engaged[i, CAT_IX[c], mins] = 1.0
        if c not in ACTIVE_CATS:
            continue
        power[i, PAIR_IX[(c, 'lighting')], mins] += light_w[mins]
        g = r.enduse_group
        if g in CONT_GROUP_TO_COMP:
            comp = CONT_GROUP_TO_COMP[g]
            power[i, PAIR_IX[(c, comp)], mins] += cont_w[comp]
        elif g in ENERGY_GROUP_TO_COMP:
            comp = ENERGY_GROUP_TO_COMP[g]
            energy_wh = par[f'epm_{g}'] * r.dur
            win = int(r.dur + par[f'tail_after_end_{g}'])
            wmins = (r.start_clock + np.arange(win)) % M
            power[i, PAIR_IX[(c, comp)], wmins] += energy_wh * 60.0 / win      # W，窗口内均匀分布
    return power, engaged


SPARSE = {('housework_appliances_home', 'laundry'): 'bls_ratio_weekend_weekday_housework',
          ('housework_appliances_home', 'dishwasher'): 'bls_ratio_weekend_weekday_foodprep_cleanup'}


def robustify_sparse(power, resp, w, par):
    """稀疏组件（洗衣 17 人、洗碗 35 人）：保留 Shelby 全周人均能量与合并时间形状，
    按 BLS 全国周末/工作日比例拆分，并按人均分摊（家庭共用电器）。返回诊断信息。"""
    is_wd = (resp.day_type == 'weekday').values
    s = w[is_wd].sum() / w.sum()
    info = []
    for pair, rkey in SPARSE.items():
        j = PAIR_IX[pair]
        rho = par[rkey]
        v = np.tensordot(w, power[:, j, :], axes=(0, 0)) / w.sum()          # 全周人均分钟曲线
        f_wd = 1.0 / (s + rho * (1 - s)); f_we = rho * f_wd
        before = {dt: float(np.average(power[is_wd == (dt == 'weekday'), j, :].sum(1), weights=w[is_wd == (dt == 'weekday')]) / 60) for dt in ['weekday', 'weekend']}
        power[:, j, :] = np.where(is_wd[:, None], v * f_wd, v * f_we).astype(np.float32)
        info.append({'component': pair[1], 'rho_weekend_weekday': rho, 'weekday_weight_share': round(s, 4),
                     'raw_Wh_weekday': round(before['weekday'], 1), 'raw_Wh_weekend': round(before['weekend'], 1),
                     'robust_Wh_weekday': round(v.sum() / 60 * f_wd, 1), 'robust_Wh_weekend': round(v.sum() / 60 * f_we, 1),
                     'all_days_Wh(不变)': round(v.sum() / 60, 1)})
    return pd.DataFrame(info)


DAYTYPE_CAL = {('personal_care_home', 'hot_water'): 'south_ratio_weekend_weekday_grooming',
               ('cooking_home', 'cooking'): 'south_ratio_weekend_weekday_cooking'}


def daytype_factors(e_wd, e_we, s, rho):
    """全周能量守恒 s·a·e_wd + (1−s)·b·e_we = s·e_wd + (1−s)·e_we，且 b·e_we / (a·e_wd) = rho。返回 (a, b)。"""
    ebar = s * e_wd + (1 - s) * e_we
    t_wd = ebar / (s + rho * (1 - s))
    return t_wd / e_wd, rho * t_wd / e_we


def calibrate_daytype(power, resp, w, par):
    """洗漱热水与灶具：Memphis 周末日志（89 份）洗漱、做饭分钟偏少（南部样本周末/工作日分别为 0.96、1.06），
    按南部比例重标两种日类型的能量水平；个体间差异与各日类型的分钟形状保持不变。返回诊断信息。"""
    is_wd = (resp.day_type == 'weekday').values
    s = w[is_wd].sum() / w.sum()
    info = []
    for pair, rkey in DAYTYPE_CAL.items():
        j = PAIR_IX[pair]
        rho = par[rkey]
        e = {k: float(np.average(power[m, j, :].sum(1), weights=w[m]) / 60) for k, m in [('wd', is_wd), ('we', ~is_wd)]}
        a, b = daytype_factors(e['wd'], e['we'], s, rho)
        power[is_wd, j, :] *= np.float32(a)
        power[~is_wd, j, :] *= np.float32(b)
        info.append({'component': pair[1], 'rho_weekend_weekday': rho, 'weekday_weight_share': round(s, 4),
                     'raw_Wh_weekday': round(e['wd'], 1), 'raw_Wh_weekend': round(e['we'], 1),
                     'robust_Wh_weekday': round(e['wd'] * a, 1), 'robust_Wh_weekend': round(e['we'] * b, 1),
                     'all_days_Wh(不变)': round(s * e['wd'] + (1 - s) * e['we'], 1), 'method': 'south_daytype'})
    return pd.DataFrame(info)


def group_defs(resp):
    g = {'overall|总体': np.ones(len(resp), bool)}
    for s, lab in [('Male', '男性'), ('Female', '女性')]:
        g[f'sex_{s}|{lab}'] = (resp.sex == s).values
    for a in ['15-44', '45-64', '65+']:
        g[f'age3_{a}|{a}岁'] = (resp.age3 == a).values
    g['age2_15-64|15–64岁'] = (resp.age < 65).values
    g['vuln_disabled|残障(TUDIS=1)'] = (resp.disabled == 1).values
    g['vuln_high_alone|高独处(独处≥8h)'] = (resp.alone_min >= 480).values
    g['vuln_single_hh|独居单人户'] = (resp.hh_size == 1).values
    return g


def aggregate(power, engaged, w, mask):
    ww = w[mask]
    pw = np.tensordot(ww, power[mask], axes=(0, 0)) / ww.sum()        # [pair, m]
    en = np.tensordot(ww, engaged[mask], axes=(0, 0)) / ww.sum()      # [cat, m]
    return pw, en


def pairs_to_cats(pw, smooth):
    out = np.zeros((len(CAT_IDS), M))
    for (c, comp), j in PAIR_IX.items():
        x = pw[j]
        if smooth:
            x = circ_smooth(x, SMOOTH_WIN.get(comp, SMOOTH_DEFAULT))
        out[CAT_IX[c]] += x
    return out


def main():
    par = load_params()
    resp = pd.read_csv(PROC / 'atus_respondents_weighted.csv')
    ep = pd.read_csv(PROC / 'atus_episodes.csv')
    w = resp.w_shelby.values.astype(float)
    power, engaged = build_person_arrays(resp, ep, par)
    rob = robustify_sparse(power, resp, w, par)
    rob['method'] = 'bls_sparse'
    rob = pd.concat([rob, calibrate_daytype(power, resp, w, par)], ignore_index=True)
    rob.to_csv(OUT_T / 'M3_sparse_component_robustification.csv', index=False, encoding='utf-8-sig')
    print(rob.to_string(index=False))

    # ---------------------------------------------------------- 个体日耗电
    ind = resp[['TUCASEID', 'day_type', 'sex', 'age', 'age3', 'hh_size', 'alone_min', 'disabled', 'w_shelby']].copy()
    cat_e = np.zeros((len(resp), len(CAT_IDS)))
    for (c, comp), j in PAIR_IX.items():
        cat_e[:, CAT_IX[c]] += power[:, j, :].sum(axis=1) / 60.0          # Wh/日
    for c in CAT_IDS[:6]:
        ind[f'wh_{c}'] = cat_e[:, CAT_IX[c]].round(1)
    ind['kwh_core_total'] = (cat_e.sum(axis=1) / 1000).round(4)
    ind['home_awake_min'] = engaged[:, [CAT_IX[c] for c in ACTIVE_CATS], :].sum(axis=(1, 2))
    ind['home_min'] = ind.home_awake_min + engaged[:, CAT_IX['sleep_non_elec_home'], :].sum(axis=1)
    ind.to_csv(OUT_T / 'M3_individual_daily.csv', index=False, encoding='utf-8-sig')

    # ---------------------------------------------------------- 分组 × 日类型 聚合
    groups = group_defs(resp)
    long_rows, hourly_rows, daily_rows, dist_rows = [], [], [], []
    minute = np.arange(M)
    for gkey, gmask in groups.items():
        gid, glab = gkey.split('|')
        pop_g = w[gmask].sum()
        for dt in ['weekday', 'weekend', 'all_days']:
            mask = gmask & ((resp.day_type == dt).values if dt != 'all_days' else True)
            nn = int(mask.sum())
            if nn == 0:
                continue
            ne = n_eff(w[mask])
            pw, en = aggregate(power, engaged, w, mask)
            p_raw, p_sm = pairs_to_cats(pw, False), pairs_to_cats(pw, True)
            e_sm = circ_smooth(en, SMOOTH_DEFAULT)
            for k, c in enumerate(CAT_IDS):
                long_rows.append(pd.DataFrame({
                    'group_id': gid, 'group_label': glab, 'day_type': dt, 'minute_of_day': minute,
                    'clock': [f'{m // 60:02d}:{m % 60:02d}' for m in minute], 'activity': c, 'activity_label': CAT_LABEL[c],
                    'w_per_person': p_sm[k].round(3), 'w_per_person_raw': p_raw[k].round(3),
                    'share_engaged': e_sm[k].round(5), 'share_engaged_raw': en[k].round(5),
                    'pop_group': round(pop_g), 'n_diaries': nn, 'n_eff': round(ne, 1),
                    'reliability': 'ok' if ne >= 30 else ('low' if ne >= 10 else 'very_low')}))
                hr = minute // 60
                wh_h = np.bincount(hr, weights=p_raw[k], minlength=24) / 60.0
                mn_h = np.bincount(hr, weights=en[k], minlength=24)
                hourly_rows.append(pd.DataFrame({'group_id': gid, 'group_label': glab, 'day_type': dt, 'hour': np.arange(24),
                                                 'activity': c, 'activity_label': CAT_LABEL[c], 'wh_per_person': wh_h.round(2),
                                                 'minutes_engaged_per_person': mn_h.round(2), 'n_diaries': nn, 'n_eff': round(ne, 1)}))
                daily_rows.append({'group_id': gid, 'group_label': glab, 'day_type': dt, 'activity': c, 'activity_label': CAT_LABEL[c],
                                   'kwh_per_person_day': round(p_raw[k].sum() / 60 / 1000, 4), 'minutes_per_person_day': round(en[k].sum(), 1),
                                   'n_diaries': nn, 'n_eff': round(ne, 1), 'pop_group': round(pop_g)})
            # 个体分布
            sub = ind[mask]
            qs = weighted_quantile(sub.kwh_core_total, [0.25, 0.5, 0.75, 0.9], sub.w_shelby)
            dist_rows.append({'group_id': gid, 'group_label': glab, 'day_type': dt, 'n_diaries': nn, 'n_eff': round(ne, 1),
                              'pop_group': round(pop_g),
                              'home_hours': round(np.average(sub.home_min, weights=sub.w_shelby) / 60, 2),
                              'home_awake_elec_active_hours': round(np.average(sub.home_awake_min, weights=sub.w_shelby) / 60, 2),
                              'mean_kwh': round(np.average(sub.kwh_core_total, weights=sub.w_shelby), 3),
                              'p25': round(qs[0], 3), 'p50': round(qs[1], 3), 'p75': round(qs[2], 3), 'p90': round(qs[3], 3)})

    prof = pd.concat(long_rows, ignore_index=True)
    main_cols = ['group_id', 'day_type', 'minute_of_day', 'clock', 'activity', 'activity_label', 'w_per_person', 'w_per_person_raw',
                 'share_engaged', 'share_engaged_raw', 'pop_group', 'n_diaries', 'n_eff', 'reliability']
    prof[prof.group_id == 'overall'][main_cols].to_csv(ROOT / 'outputs' / 'shelby_activity_energy_profile.csv', index=False, encoding='utf-8-sig')
    prof.to_csv(ROOT / 'outputs' / 'shelby_activity_energy_profile_groups.csv.gz', index=False, encoding='utf-8-sig', compression='gzip')
    hourly = pd.concat(hourly_rows, ignore_index=True)
    hourly.to_csv(OUT_T / 'M3_hourly_profile.csv', index=False, encoding='utf-8-sig')
    daily = pd.DataFrame(daily_rows)
    daily.to_csv(OUT_T / 'M3_daily_by_category.csv', index=False, encoding='utf-8-sig')
    dist = pd.DataFrame(dist_rows)
    dist.to_csv(OUT_T / 'M3_group_distribution.csv', index=False, encoding='utf-8-sig')

    # ---------------------------------------------------------- 自检
    ov = daily[(daily.group_id == 'overall') & (daily.day_type == 'all_days')]
    tot = ov.kwh_per_person_day.sum()
    sm_tot = prof[(prof.group_id == 'overall') & (prof.day_type == 'all_days')].w_per_person.sum() / 60 / 1000
    eng = prof[(prof.group_id == 'overall') & (prof.day_type == 'all_days')].groupby('minute_of_day').share_engaged_raw.sum()
    print(f'全周总体核心层：原始 {tot:.4f} kWh/人·日；平滑后 {sm_tot:.4f}（应相等）；每分钟 8 类参与率之和 min={eng.min():.4f} max={eng.max():.4f}（应为 1）')
    print(daily[(daily.group_id == 'overall')].pivot(index='activity_label', columns='day_type', values='kwh_per_person_day').round(3))
    print(dist[dist.day_type == 'all_days'].to_string(index=False))

    make_figures(prof, daily, dist)


# ====================================================================== 图
COLORS = ['#3B6FB6', '#E07B39', '#5AA469', '#C44E52', '#8172B2', '#B8A04A', '#BBBBBB', '#DDDDDD']


def make_figures(prof, daily, dist):
    plt = setup_matplotlib()
    ov = prof[prof.group_id == 'overall']
    x = np.arange(M) / 60
    act6 = CAT_IDS[:6]

    # 图 1：24 小时堆叠功率曲线（工作日 / 周末）
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.2), sharey=True)
    for ax, dt in zip(axes, ['weekday', 'weekend']):
        d = ov[ov.day_type == dt]
        ys = [d[d.activity == c].sort_values('minute_of_day').w_per_person.values for c in act6]
        ax.stackplot(x, ys, labels=[CAT_LABEL[c] for c in act6], colors=COLORS[:6], alpha=0.9, linewidth=0)
        tot = np.sum(ys, axis=0)
        ax.set_title(f'{DAY_LABEL[dt]}（峰值 {tot.max():.0f} W/人 @ {int(tot.argmax()//60):02d}:{int(tot.argmax()%60):02d}；'
                     f'日均 {tot.sum()/60/1000:.2f} kWh/人）', fontsize=12)
        ax.set_xlim(0, 24); ax.set_xticks(range(0, 25, 2)); ax.set_xlabel('时刻（时）'); ax.grid(alpha=0.3)
    axes[0].set_ylabel('人均行为用电功率（W/人，15 分钟平滑）')
    axes[1].legend(loc='upper left', fontsize=9, frameon=False)
    fig.suptitle('Shelby County 15+ 居民分钟级行为用电曲线（核心层，8 大类中的 6 类用电活动）', fontsize=14, y=1.02)
    fig.savefig(OUT_F / 'M3_fig1_分钟级行为用电堆叠曲线.png'); plt.close(fig)

    # 图 2：用电活动参与率（正在做该类活动的人口比例）
    fig, axes = plt.subplots(1, 2, figsize=(15, 5), sharey=True)
    for ax, dt in zip(axes, ['weekday', 'weekend']):
        d = ov[ov.day_type == dt]
        for c, col in zip(act6, COLORS):
            ax.plot(x, d[d.activity == c].sort_values('minute_of_day').share_engaged.values * 100, color=col, lw=1.6, label=CAT_LABEL[c])
        tot = d[d.activity.isin(act6)].groupby('minute_of_day').share_engaged.sum().values * 100
        ax.plot(x, tot, color='k', lw=2.2, ls='--', label='1–6 类合计（居家清醒用电）')
        ax.set_title(DAY_LABEL[dt], fontsize=12); ax.set_xlim(0, 24); ax.set_xticks(range(0, 25, 2)); ax.set_xlabel('时刻（时）'); ax.grid(alpha=0.3)
    axes[0].set_ylabel('正在进行该类活动的人口比例（%）')
    axes[1].legend(fontsize=9, frameon=False, loc='upper left')
    fig.suptitle('各类居家用电活动的分钟级参与率（停电时"受影响人数"的基础）', fontsize=14, y=1.02)
    fig.savefig(OUT_F / 'M3_fig2_用电活动参与率.png'); plt.close(fig)

    # 图 3：日均分类耗电（工作日 / 周末 / 全周）
    fig, ax = plt.subplots(figsize=(11, 5))
    dd = daily[(daily.group_id == 'overall') & daily.activity.isin(act6)]
    width = 0.27
    for j, dt in enumerate(['weekday', 'weekend', 'all_days']):
        v = dd[dd.day_type == dt].set_index('activity').loc[act6].kwh_per_person_day.values
        ax.bar(np.arange(6) + (j - 1) * width, v, width, label=f'{DAY_LABEL[dt]}（合计 {v.sum():.2f}）', color=['#4C72B0', '#DD8452', '#55A868'][j])
        for i, vv in enumerate(v):
            ax.text(i + (j - 1) * width, vv + 0.02, f'{vv:.2f}', ha='center', fontsize=7.5)
    ax.set_xticks(range(6)); ax.set_xticklabels([CAT_LABEL[c] for c in act6], fontsize=9)
    ax.set_ylabel('kWh / 人·日'); ax.legend(frameon=False); ax.grid(axis='y', alpha=0.3)
    ax.set_title('Shelby County 各类居家行为日均用电（能量标定法，15+ 居民）', fontsize=13)
    fig.savefig(OUT_F / 'M3_fig3_日均分类耗电.png'); plt.close(fig)

    # 图 4：人群对比（全周）
    fig, ax = plt.subplots(figsize=(11, 5.5))
    dg = dist[dist.day_type == 'all_days'].sort_values('mean_kwh')
    yy = np.arange(len(dg))
    ax.hlines(yy, dg.p25, dg.p75, color='#9ab', lw=7, alpha=0.8, label='P25–P75')
    ax.hlines(yy, dg.p75, dg.p90, color='#9ab', lw=1.5, ls=':', label='P75–P90')
    ax.plot(dg.p50, yy, 'o', color='#C44E52', label='加权中位数')
    ax.plot(dg.mean_kwh, yy, 'D', color='k', ms=5, label='加权均值')
    ax.set_yticks(yy); ax.set_yticklabels([f'{l}（n={n}, n_eff={e:.0f}）' for l, n, e in zip(dg.group_label, dg.n_diaries, dg.n_eff)], fontsize=9)
    for y_, m_, h_ in zip(yy, dg.mean_kwh, dg.home_awake_elec_active_hours):
        ax.text(dg.p90.max() + 0.2, y_, f'均值 {m_:.2f} kWh｜居家清醒 {h_:.1f} h', va='center', fontsize=8.5)
    ax.set_xlabel('个体日行为用电（kWh/人·日）'); ax.legend(frameon=False, fontsize=8, loc='lower left'); ax.grid(axis='x', alpha=0.3)
    ax.set_xlim(0, dg.p90.max() + 3.2)
    ax.set_title('各人群个体日行为用电分布（全周，Shelby 校准权重）', fontsize=13)
    fig.savefig(OUT_F / 'M3_fig4_人群分布对比.png'); plt.close(fig)


if __name__ == '__main__':
    main()
