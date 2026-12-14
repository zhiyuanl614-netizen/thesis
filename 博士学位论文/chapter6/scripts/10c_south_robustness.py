"""10c_south_robustness.py —— 行为样本稳健性：用美国南部（Census South）ATUS 日记替代 Memphis MSA 的 176 份日记（论文 3.5 / 4.7 节，附表 A9）。

做法（与主线完全相同，只换日记样本）
  1. 读取 data/raw/atus_national/ 中 2021–2025 南部受访者与活动日志（BLS 公开微数据，由 00 号下载流程记录于 SOURCES.csv）。
  2. 受访者特征与 01 相同（年龄、性别取住户名册第 1 行 TEAGE/TESEX；权重 TUFINLWGT/5）；
     以 01 的 rake() 与 shelby_targets() 校准到同一组 Shelby 边际（性别×年龄、独居、日类型）。
  3. 活动片段的钟表时间、居家判定与分类同 01；用 03 的 build_person_arrays 计算功率（参数与主线相同，
     即每分钟能量强度不重新标定 → 差异只来自行为时序与人口结构），稀疏组件按 03 的规则稳健化，洗漱热水、灶具按 03 的日类型校准。
  4. 用 10b 的逐人贡献法计算三种策略在全天均匀钟点下的 T、H、D、降幅及 PR 钟点曲线和人群强度。
  样本变体：Memphis CBSA（应复现主线）、East South Central 分区（GEDIV=6：AL、KY、MS、TN）、南部全区。
  主线输出不被覆盖；结果写入 outputs/robustness_south/。

输出
  S1_sample_summary.csv      各变体样本量、n_eff、g 系数范围
  S2_metrics_compare.csv     核心层日耗电、工作日峰值、T/H/D、降幅、钟点倍数、与主线钟点曲线的相关
  S3_group_compare.csv       各人群每受影响小时被中断分钟数及相对 15–64 岁之比
"""
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
from common import RAW, PROC, ROOT, DIARY_START_MIN, ACTIVE_CATS, is_home, map_category, map_enduse_group, n_eff

HERE = Path(__file__).resolve().parent
OUT = ROOT / 'outputs' / 'robustness_south'
M = 1440
CHUNK = 1200


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, HERE / fn)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


P1 = _load('p1', '01_prepare_atus.py')
AE = _load('ae', '03_activity_energy.py')
UB = _load('ub', '10b_uncertainty_people.py')


def prepare(resp):
    r = pd.DataFrame({
        'TUCASEID': resp.TUCASEID.values, 'age': resp.TEAGE.values,
        'sex': resp.TESEX.map({1: 'Male', 2: 'Female'}).values,
        'hh_size': resp.TRNUMHOU.values, 'alone_min': resp.TRTALONE.values, 'disabled': (resp.TUDIS == 1).astype(int).values,
        'diary_day': resp.TUDIARYDAY.values, 'holiday': resp.TRHOLIDAY.values,
        'GEDIV': resp.GEDIV.values, 'GTCBSA': resp.GTCBSA.values, 'state_fips': resp.GESTFIPS.values,
    })
    r['day_type'] = np.where(r.diary_day.isin([1, 7]) | (r.holiday == 1), 'weekend', 'weekday')
    r['age3'] = pd.cut(r.age, P1.AGE_BINS, labels=P1.AGE_LABELS).astype(str)
    r['lives_alone'] = np.where(r.hh_size == 1, 'alone', 'not_alone')
    r['sex_age'] = r.sex + '_' + r.age3
    r['w_base'] = resp.TUFINLWGT.values / 5.0
    return r


def calibrate(r, targets):
    pop15, sexage_t, alone_t = targets
    day_t = (r.groupby('day_type').w_base.sum() / r.w_base.sum()).to_dict()
    margins = [('sex_age', sexage_t), ('lives_alone', {'alone': alone_t, 'not_alone': 1 - alone_t}), ('day_type', day_t)]
    w_raw, iters = P1.rake(r, r.w_base.values.astype(float), margins)
    r = r.copy()
    r['w_shelby'] = w_raw / w_raw.sum() * pop15
    g = r.w_shelby / (r.w_base / r.w_base.sum() * pop15)
    return r, iters, g


def episodes(act):
    act = act.sort_values(['TUCASEID', 'TUACTIVITY_N']).copy()
    act['offset'] = act.groupby('TUCASEID').TUACTDUR24.cumsum() - act.TUACTDUR24
    ok = act.groupby('TUCASEID').TUACTDUR24.sum()
    bad = ok[ok != 1440].index
    act = act[~act.TUCASEID.isin(bad)]
    ep = pd.DataFrame({'TUCASEID': act.TUCASEID.values, 'trcode': act.TRCODE.astype(int).values, 'tewhere': act.TEWHERE.values,
                       'start_offset': act.offset.astype(int).values, 'dur': act.TUACTDUR24.astype(int).values})
    ep['start_clock'] = (DIARY_START_MIN + ep.start_offset) % 1440
    # 分类只依赖 (trcode, tewhere)：去重后映射以节省时间
    key = ep[['trcode', 'tewhere']].drop_duplicates()
    key['home'] = [is_home(c, w) for c, w in zip(key.trcode, key.tewhere)]
    key['category'] = [map_category(c, h) for c, h in zip(key.trcode, key.home)]
    key['enduse_group'] = [map_enduse_group(c, h) for c, h in zip(key.trcode, key.home)]
    ep = ep.merge(key, on=['trcode', 'tewhere'], how='left')
    return ep, set(bad)


def run_variant(r, ep, par, fm):
    """返回 (指标字典, 人群表, PR 钟点曲线)。"""
    w = r.w_shelby.values.astype(float)
    is_wd = (r.day_type == 'weekday').values
    n, P = len(r), len(AE.PAIRS)
    sums = {dt: np.zeros((P, M)) for dt in ['weekday', 'weekend']}
    allw = np.zeros((P, M))
    A = np.zeros((n, M), bool)
    ep_g = ep.groupby('TUCASEID')
    act_ix = [AE.CAT_IX[c] for c in ACTIVE_CATS]
    for k0 in range(0, n, CHUNK):
        rc = r.iloc[k0:k0 + CHUNK]
        ec = ep[ep.TUCASEID.isin(set(rc.TUCASEID))]
        power, engaged = AE.build_person_arrays(rc, ec, par)
        wc = w[k0:k0 + CHUNK]
        for dt, m in [('weekday', is_wd[k0:k0 + CHUNK]), ('weekend', ~is_wd[k0:k0 + CHUNK])]:
            sums[dt] += np.tensordot(wc[m], power[m], axes=(0, 0))
        allw += np.tensordot(wc, power, axes=(0, 0))
        A[k0:k0 + CHUNK] = engaged[:, act_ix, :].max(1) > 0
        del power, engaged
    W = {'weekday': w[is_wd].sum(), 'weekend': w[~is_wd].sum()}
    pw = {dt: sums[dt] / W[dt] for dt in sums}
    pw_all = allw / w.sum()
    # 稀疏组件稳健化（与 03 相同：全周人均曲线按 BLS 周末/工作日比例拆分）
    s = W['weekday'] / w.sum()
    for pair, rkey in AE.SPARSE.items():
        j = AE.PAIR_IX[pair]
        rho = par[rkey]
        f_wd = 1.0 / (s + rho * (1 - s))
        pw['weekday'][j] = pw_all[j] * f_wd
        pw['weekend'][j] = pw_all[j] * rho * f_wd
    for pair, rkey in AE.DAYTYPE_CAL.items():      # 与 03 相同：洗漱热水、灶具按南部周末/工作日比例
        j = AE.PAIR_IX[pair]
        a, b = AE.daytype_factors(pw['weekday'][j].sum(), pw['weekend'][j].sum(), s, par[rkey])
        pw['weekday'][j] = pw['weekday'][j] * a
        pw['weekend'][j] = pw['weekend'][j] * b
    pw_all = s * pw['weekday'] + (1 - s) * pw['weekend']
    kwh = pw_all.sum() / 60 / 1000
    wd_curve = AE.pairs_to_cats(pw['weekday'], True).sum(0)
    C = UB.contributions(A, fm)
    groups = AE.group_defs(r)
    met = UB.summarize(w, C, w.sum(), groups, A)
    met['kwh_core'] = kwh
    met.update(peaks(pw['weekday']))
    return met, groups


def peaks(pw_wd):
    """工作日：15 min 平滑峰值及时刻；早峰（05–09 时）与晚峰（16–23 时）61 min 平滑小时平均（与 04 的定义相同）。"""
    c15 = AE.pairs_to_cats(pw_wd, True).sum(0)
    c60 = AE.circ_smooth(AE.pairs_to_cats(pw_wd, False).sum(0), 61)
    return {'wd_peak_W': float(c15.max()), 'wd_peak_clock': UB.hm(int(c15.argmax())),
            'wd_morning60_W': float(c60[300:540].max()), 'wd_evening60_W': float(c60[960:1380].max())}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    par = AE.load_params()
    fm = pd.read_csv(PROC / 'simulation_f_minute.csv')
    resp = pd.read_csv(RAW / 'atus_national' / 'atus_south_resp_2021_2025.csv')
    act = pd.read_csv(RAW / 'atus_national' / 'atus_south_act_2021_2025.csv')
    pop15, sex_t, age_t, alone_t, sexage = P1.shelby_targets()
    sexage_t = sexage / sexage.sum()
    targets = (pop15, {f'{s}_{a}': v for (s, a), v in sexage_t.items()}, alone_t)

    r_all = prepare(resp)
    ep, bad = episodes(act)
    r_all = r_all[~r_all.TUCASEID.isin(bad) & r_all.TUCASEID.isin(set(ep.TUCASEID))].reset_index(drop=True)
    print(f'南部日记 {len(r_all)}（剔除未闭合 {len(bad)}）')

    variants = {'Memphis_CBSA': r_all.GTCBSA == 32820, 'East_South_Central': r_all.GEDIV == 6, 'South': np.ones(len(r_all), bool)}

    # 主线基准（Memphis MSA，01–07 的结果）
    base_resp = pd.read_csv(PROC / 'atus_respondents_weighted.csv')
    base_ep = pd.read_csv(PROC / 'atus_episodes.csv')
    base_w = base_resp.w_shelby.values.astype(float)
    pw0, _ = AE.build_person_arrays(base_resp, base_ep, par)
    AE.robustify_sparse(pw0, base_resp, base_w, par)
    AE.calibrate_daytype(pw0, base_resp, base_w, par)
    is_wd0 = (base_resp.day_type == 'weekday').values
    base_kwh = float((np.tensordot(base_w, pw0, axes=(0, 0)) / base_w.sum()).sum() / 60 / 1000)
    pk0 = peaks(np.tensordot(base_w[is_wd0], pw0[is_wd0], axes=(0, 0)) / base_w[is_wd0].sum())
    del pw0
    A0 = UB.any_core(base_resp, base_ep)
    g0 = AE.group_defs(base_resp)
    base = UB.summarize(base_w, UB.contributions(A0, fm), base_w.sum(), g0, A0)
    base.update({'kwh_core': base_kwh, **pk0})

    res = {'MSA_baseline': (base, g0, base_resp)}
    samp = [{'variant': 'MSA_baseline', 'n': len(base_resp), 'n_eff': round(n_eff(base_w), 1), 'rake_iter': None, 'g_min': None, 'g_max': None}]
    for name, mask in variants.items():
        r = r_all[mask.values if hasattr(mask, 'values') else mask].reset_index(drop=True)
        r, iters, g = calibrate(r, targets)
        met, groups = run_variant(r, ep[ep.TUCASEID.isin(set(r.TUCASEID))], par, fm)
        res[name] = (met, groups, r)
        samp.append({'variant': name, 'n': len(r), 'n_eff': round(n_eff(r.w_shelby), 1), 'rake_iter': iters,
                     'g_min': round(float(g.min()), 2), 'g_max': round(float(g.max()), 2)})
        print(name, len(r), 'done')
    pd.DataFrame(samp).to_csv(OUT / 'S1_sample_summary.csv', index=False, encoding='utf-8-sig')

    keys = [('kwh_core', 'Core-layer use, kWh/person·day'), ('wd_peak_W', 'Weekday peak, W/person'), ('wd_peak_clock', 'Weekday peak clock'),
            ('wd_morning60_W', 'Weekday morning peak (05–09 h), hourly mean W/person'), ('wd_evening60_W', 'Weekday evening peak (16–23 h), hourly mean W/person'),
            ('T_PR', 'T_loss PR, person-h'), ('T_SPD', 'T_loss SPD'), ('T_DPD', 'T_loss DPD'),
            ('H_PR', 'H_int PR, persons'), ('H_SPD', 'H_int SPD'), ('H_DPD', 'H_int DPD'),
            ('D_PR', 'D PR, min/person'), ('D_SPD', 'D SPD'), ('D_DPD', 'D DPD'),
            ('RT_SPD', 'T reduction SPD vs PR, %'), ('RT_DPD', 'T reduction DPD vs PR, %'),
            ('RH_SPD', 'H reduction SPD vs PR, %'), ('RH_DPD', 'H reduction DPD vs PR, %'),
            ('PR_worst_clock', 'PR worst warning clock'), ('PR_best_clock', 'PR best warning clock'),
            ('PR_worst_best', 'PR worst/best ratio'), ('PR_p90_p10', 'PR P90/P10 ratio')]
    rows = []
    T0 = base['Tclock_PR']
    for k, lab in keys:
        row = {'metric': lab}
        for name, (met, _, _) in res.items():
            v = met[k]
            row[name] = UB.hm(v) if k.endswith('_clock') and not isinstance(v, str) else v
        rows.append(row)
    row = {'metric': 'Pearson r of PR clock curve with MSA baseline'}
    for name, (met, _, _) in res.items():
        row[name] = float(np.corrcoef(T0, met['Tclock_PR'])[0, 1])
    rows.append(row)
    s2 = pd.DataFrame(rows)
    s2.to_csv(OUT / 'S2_metrics_compare.csv', index=False, encoding='utf-8-sig')

    rows = []
    for gid in g0:
        row = {'group_id': gid}
        for name, (met, groups, r) in res.items():
            row[f'{name}_n'] = int(groups[gid].sum())
            row[f'{name}_min_per_h'] = met[f'grp_{gid}']
            row[f'{name}_ratio'] = met[f'ratio_{gid}']
        rows.append(row)
    s3 = pd.DataFrame(rows)
    s3.to_csv(OUT / 'S3_group_compare.csv', index=False, encoding='utf-8-sig')
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 30)
    print(pd.DataFrame(samp).to_string(index=False))
    print(s2.to_string(index=False))
    print(s3.round(3).to_string(index=False))


if __name__ == '__main__':
    main()
