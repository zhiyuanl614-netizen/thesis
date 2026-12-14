"""04_validate.py —— M4：不确定性、敏感性、方法对照、外部核对。

输入：01–03 的产物（atus_*.csv、parameters.csv、RECS 2020 东南中部摘录、M2_appliance_shares.csv）
输出（outputs/tables/M4_*.csv，outputs/figures/M4_*.png）：
  M4_recs_replicate_uncertainty.csv  RECS 2020 复制权重（Fay BRR，60 组）→ 标定能量与总用电的抽样标准误
  M4_bootstrap_summary.csv           自助法 500 次（日记分层重抽 × RECS 复制权重）→ 日耗电、峰值、晚高峰的 90% 区间
  M4_bootstrap_minute_band.csv       逐分钟总功率与居家用电参与率的 P05/P50/P95（M5 不确定性传递用）
  M4_sensitivity_oat.csv             单因素敏感性（14 项情景）
  M4_table9_comparison.csv           能量标定法 vs 论文 Table 9 原法（逐小时）；M4_table9_minute.csv 逐分钟（M5 用）
  M4_timeuse_vs_BLS.csv              Memphis 日记 vs BLS ATUS 2025 全国（工作日 / 周末）
  M4_reconciliation_summary.csv      总量对账汇总

方法说明：
  · 功率对参数是线性的：先以单位参数（epm=1、夜间照明 1 W）构建个人逐分钟“单位曲线”，
    每个情景/重抽只需重新标定系数并加权聚合，速度快且与 03 完全一致（自检：主情景复现 03 结果）。
  · 自助法每次重抽都按能量标定法重新标定（标定能量固定于 RECS，分钟数随样本变化），
    同时随机抽一组 RECS 复制权重，按 E* = E + 2(E_r − E) 扰动标定能量（Fay 系数 0.5），
    因此区间同时包含“行为样本”和“RECS 样本”两类抽样误差。
"""
import importlib.util
import numpy as np
import pandas as pd
from common import (PROC, RAW, CONFIG, OUT_T, OUT_F, CATEGORIES, ACTIVE_CATS, n_eff, setup_matplotlib)

HERE = __import__('pathlib').Path(__file__).resolve().parent


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, HERE / fn)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


AE = _load('ae', '03_activity_energy.py')
BP = _load('bp', '02_build_parameters.py')
PR = _load('pr', '01_prepare_atus.py')

M = 1440
PAIRS, PAIR_IX, CAT_IDS, CAT_IX = AE.PAIRS, AE.PAIR_IX, AE.CAT_IDS, AE.CAT_IX
COMP_GROUP = {'hot_water': 'grooming', 'cooking': 'cooking', 'dishwasher': 'kitchen_cleanup', 'laundry': 'laundry'}
SPARSE_PAIRS = {PAIR_IX[('housework_appliances_home', 'laundry')]: 'bls_ratio_weekend_weekday_housework',
                PAIR_IX[('housework_appliances_home', 'dishwasher')]: 'bls_ratio_weekend_weekday_foodprep_cleanup'}
LIGHT_J = [j for (c, comp), j in PAIR_IX.items() if comp == 'lighting']
DTS = ['weekday', 'weekend', 'all_days']
EVE = slice(17 * 60, 22 * 60)            # 晚高峰窗口 17:00–22:00
HW_ALT_REU2016 = {'shower': 0.411, 'lavatory_faucet': 0.356 * 0.165 / 0.44, 'kitchen_faucet': 0.356 * 0.275 / 0.44,
                  'bath': 0.060, 'clothes_washer': 0.102, 'dishwasher': 0.051}   # ASHRAE J. 2021（REU2016），龙头按 LBNL 比例拆分
VACUUM_W = 1500 * 0.35                   # 吸尘器 Table 9 额定 1500 W × v1 假设占空比 35%（仅敏感性）


# ====================================================================== RECS：标定能量
class Recs:
    def __init__(self):
        r20 = pd.read_csv(RAW / 'recs' / 'recs2020_eastsouthcentral_extract.csv', low_memory=False)
        t = r20[(r20.state_postal == 'TN') & (r20.UATYP10 == 'U')].copy()
        t['hf'] = np.select([t.FUELHEAT == 5, t.FUELHEAT == 1], ['elec', 'gas'], 'other')
        t['adults'] = (t.NUMADULT1 + t.NUMADULT2 + t.NUMCHILD * 3 / 18).clip(lower=1)
        self.t = t
        self.tgt = BP.acs_shelby_heatfuel()
        sh = pd.read_csv(OUT_T / 'M2_appliance_shares.csv').set_index('item')
        self.ratio = sh.ratio_2024_vs_2020.to_dict()

    def energies(self, wcol='NWEIGHT', adj=True, standby=BP.HW_STANDBY, hw=None, indoor=BP.LIGHT_INDOOR_SHARE, led=1.0):
        t, hw = self.t, (hw or BP.HW_SHARES)
        w = t[wcol].values.astype(float)
        if adj:
            cur = pd.Series(w).groupby(t.hf.values).sum() / w.sum()
            w = w * t.hf.map(lambda h: self.tgt[h] / cur[h]).values
        den = np.sum(t.adults.values * w) * BP.DAYS / 1000
        E = {c: float(np.sum(t[c].values * w) / den) for c in ['KWH', 'KWHWTH', 'KWHCOK', 'KWHMICRO', 'KWHCW', 'KWHCDR', 'KWHDWH', 'KWHLGT']}
        hw_eff = E['KWHWTH'] * (1 - standby)
        r = self.ratio
        return {'grooming': hw_eff * (hw['shower'] + hw['lavatory_faucet'] + hw['bath']),
                'cooking_appliance': E['KWHCOK'] * r['elec_cooking'] + E['KWHMICRO'] * r['microwave'],
                'kitchen_hotwater': hw_eff * hw['kitchen_faucet'],
                'dishwasher': E['KWHDWH'] * r['dishwasher_used'] + hw_eff * hw['dishwasher'],
                'laundry': E['KWHCW'] * r['clothes_washer'] + E['KWHCDR'] * r['elec_dryer'] + hw_eff * hw['clothes_washer'],
                'lighting_indoor': E['KWHLGT'] * indoor * led,
                'total_KWH': E['KWH']}


# ====================================================================== 个人单位曲线
class Units:
    """功率 = Σ_pair 系数 × 单位曲线。系数：能量组件 = epm；照明 = L_night ×(暗 + r × 亮)；电视/电脑/音响 = 1。"""

    def __init__(self, resp, ep, par, tails=None):
        p = dict(par)
        for g in COMP_GROUP.values():
            p[f'epm_{g}'] = 1.0
            if tails is not None:
                p[f'tail_after_end_{g}'] = tails[g]
        p['light_night_W_per_person'] = 1.0
        p['light_day_ratio'] = 0.0
        self.A, self.eng = AE.build_person_arrays(resp, ep, p)           # 照明列 = 暗度
        p['light_day_ratio'] = 1.0
        B, _ = AE.build_person_arrays(resp, ep, p)
        self.D = np.zeros_like(self.A)
        self.D[:, LIGHT_J, :] = B[:, LIGHT_J, :] - self.A[:, LIGHT_J, :]  # 亮时段（1−暗度）
        self.light_dark_min = self.A[:, LIGHT_J, :].sum(axis=(1, 2))      # 个人“暗度加权分钟”
        self.light_day_min = self.D[:, LIGHT_J, :].sum(axis=(1, 2))
        gm = ep.groupby(['TUCASEID', 'enduse_group']).dur.sum().unstack(fill_value=0).reindex(resp.TUCASEID, fill_value=0)
        self.mins = {g: gm[g].values.astype(float) if g in gm else np.zeros(len(resp)) for g in list(COMP_GROUP.values()) + ['interior_cleaning']}
        vac = np.zeros((len(resp), M), np.float32)
        pos = {c: i for i, c in enumerate(resp.TUCASEID.values)}
        for r in ep[ep.enduse_group == 'interior_cleaning'].itertuples(index=False):
            vac[pos[r.TUCASEID], (r.start_clock + np.arange(r.dur)) % M] += VACUUM_W
        self.vac = vac


def calibrate(units, wv, E, day_ratio):
    """能量标定法：epm_g = 标定能量 / 加权活动分钟；夜间照明功率 = 照明能量 / 加权暗度分钟。"""
    W = wv.sum()
    m = {g: float(np.sum(units.mins[g] * wv) / W) for g in units.mins}
    mk = m['cooking'] + m['kitchen_cleanup']
    epm = {'grooming': E['grooming'] / m['grooming'],
           'cooking': (E['cooking_appliance'] + E['kitchen_hotwater'] * m['cooking'] / mk) / m['cooking'],
           'kitchen_cleanup': (E['dishwasher'] + E['kitchen_hotwater'] * m['kitchen_cleanup'] / mk) / m['kitchen_cleanup'],
           'laundry': E['laundry'] / m['laundry']}
    lmin = float(np.sum((units.light_dark_min + day_ratio * units.light_day_min) * wv) / W)
    return epm, E['lighting_indoor'] / (lmin / 60)


def profile(units, wv, masks, par, E, cfg):
    """返回 {day_type: {'cat': [8, M] 平滑功率, 'raw': [8, M], 'eng': [8, M] 原始参与率}}。"""
    r = cfg.get('day_ratio', par['light_day_ratio'])
    epm, Ln = calibrate(units, wv, E, r)
    coef = np.ones(len(PAIRS))
    for (c, comp), j in PAIR_IX.items():
        if comp in COMP_GROUP:
            coef[j] = epm[COMP_GROUP[comp]]
    rD = np.zeros(len(PAIRS)); rD[LIGHT_J] = r
    coefA = coef.copy(); coefA[LIGHT_J] = Ln
    coefD = rD * Ln
    agg = {}
    for dt in DTS:
        mk = masks[dt]
        ww = wv[mk]
        A = np.tensordot(ww, units.A[mk], axes=(0, 0)) / ww.sum()
        D = np.tensordot(ww, units.D[mk], axes=(0, 0)) / ww.sum()
        en = np.tensordot(ww, units.eng[mk], axes=(0, 0)) / ww.sum()
        pw = coefA[:, None] * A + coefD[:, None] * D
        vac = (ww @ units.vac[mk]) / ww.sum() if cfg.get('vacuum') else None
        agg[dt] = [pw, en, vac]
    if cfg.get('sparse_robust', True):
        s = wv[masks['weekday']].sum() / wv.sum()
        for j, rk in SPARSE_PAIRS.items():
            rho = par[rk]
            f_wd = 1.0 / (s + rho * (1 - s))
            v = agg['all_days'][0][j].copy()
            agg['weekday'][0][j] = v * f_wd
            agg['weekend'][0][j] = v * rho * f_wd
    if cfg.get('daytype_cal', True):          # 与 03 相同：洗漱热水、灶具的周末/工作日能量比取南部样本
        s = wv[masks['weekday']].sum() / wv.sum()
        for pair, rk in AE.DAYTYPE_CAL.items():
            j = PAIR_IX[pair]
            wd, we = agg['weekday'][0][j], agg['weekend'][0][j]
            a, b = AE.daytype_factors(wd.sum(), we.sum(), s, par[rk])
            agg['weekday'][0][j] = wd * a
            agg['weekend'][0][j] = we * b
            agg['all_days'][0][j] = s * agg['weekday'][0][j] + (1 - s) * agg['weekend'][0][j]
    sd, ss = cfg.get('smooth_default', AE.SMOOTH_DEFAULT), cfg.get('smooth_sparse', AE.SMOOTH_SPARSE)
    out = {}
    for dt, (pw, en, vac) in agg.items():
        raw = np.zeros((len(CAT_IDS), M)); sm = np.zeros((len(CAT_IDS), M))
        for (c, comp), j in PAIR_IX.items():
            raw[CAT_IX[c]] += pw[j]
            sm[CAT_IX[c]] += AE.circ_smooth(pw[j], ss if comp in AE.SMOOTH_WIN else sd)
        if vac is not None:
            k = CAT_IX['housework_appliances_home']
            raw[k] += vac; sm[k] += AE.circ_smooth(vac, sd)
        out[dt] = {'cat': sm, 'raw': raw, 'eng': en}
    return out


def metrics(out):
    res = {}
    for dt, d in out.items():
        tot = d['cat'].sum(0)
        res[(dt, 'daily_kwh')] = d['raw'].sum() / 60 / 1000
        res[(dt, 'peak_W')] = tot.max()
        res[(dt, 'peak_clock_h')] = tot.argmax() / 60
        t60 = AE.circ_smooth(d['raw'].sum(0), 61)
        res[(dt, 'peak60_W')] = t60.max()
        res[(dt, 'morning_05_09_max60_W')] = t60[300:540].max()
        res[(dt, 'evening_16_23_max60_W')] = t60[960:1380].max()
        res[(dt, 'evening_17_22_mean_W')] = tot[EVE].mean()
        res[(dt, 'night_00_05_mean_W')] = tot[:300].mean()
        for k, c in enumerate(CAT_IDS[:6]):
            res[(dt, f'kwh_{c}')] = d['raw'][k].sum() / 60 / 1000
    return res


METRIC_LABEL = {'daily_kwh': '日行为耗电 kWh/人', 'peak_W': '峰值 W/人（15 min 平滑）', 'peak_clock_h': '峰值时刻（时）',
                'peak60_W': '峰值小时平均 W/人（61 min 平滑）', 'morning_05_09_max60_W': '早峰（5–9 时）小时平均 W/人',
                'evening_16_23_max60_W': '晚峰（16–23 时）小时平均 W/人',
                'evening_17_22_mean_W': '晚高峰 17–22 时平均 W/人', 'night_00_05_mean_W': '夜间 0–5 时平均 W/人'}


# ====================================================================== 论文 Table 9 原法（Eq.13）
def table9_power(trcode, home):
    if not home:
        return 0.0
    s = str(int(trcode)).zfill(6)
    tab = {'010201': 3050.0, '020201': 1500.0, '020203': 1200.0, '020102': 921.0, '020101': 1500.0,
           '120303': 102.6, '120304': 102.6, '120305': 35.3, '120306': 35.3, '120307': 140.1, '120308': 140.1,
           '050101': 140.1, '050401': 140.1, '060101': 140.1, '060301': 140.1}
    return tab.get(s, 0.0)


def table9_arrays(resp, ep):
    pos = {c: i for i, c in enumerate(resp.TUCASEID.values)}
    arr = np.zeros((len(resp), M), np.float32)
    for r in ep.itertuples(index=False):
        p = table9_power(r.trcode, bool(r.home))
        if p > 0:
            arr[pos[r.TUCASEID], (r.start_clock + np.arange(r.dur)) % M] += p
    return arr


# ====================================================================== BLS 时间利用对照
BLS_2025 = {  # BLS ATUS 2025 Table 2（全国 15+；h/日、参与率%；含相关出行）：工作日, 周末/节假日
    'sleeping': ('睡眠', 8.76, 9.68, 99.9, 99.9),
    'tv': ('看电视', 2.33, 3.27, 73.0, 77.4),
    'food_prep_cleanup': ('备餐与清洁', 0.70, 0.74, 66.2, 62.9),
    'housework': ('家务（清洁/洗衣等）', 0.50, 0.70, 34.7, 39.6),
    'working': ('工作', 3.91, 0.98, 48.7, 18.3),
    'leisure_sports': ('休闲与运动', 4.60, 6.48, 94.7, 96.2),
}


def bls_classes(trcode):
    """一个活动可属于多个 BLS 类（看电视同时计入“休闲与运动”）。BLS 大类含相关出行（18xx），此处按活动地点无关口径计入出行。"""
    s = str(int(trcode)).zfill(6)
    out = []
    if s[:4] == '0101':
        out.append('sleeping')
    if s in ('120303', '120304'):
        out.append('tv')
    if s[:4] == '0202':
        out.append('food_prep_cleanup')
    if s[:4] == '0201':
        out.append('housework')
    if s[:4] == '0501' or s[:4] == '1805':
        out.append('working')
    if s[:2] in ('12', '13') or s[:4] in ('1812', '1813'):
        out.append('leisure_sports')
    return out


# ====================================================================== 主程序
def main():
    rng = np.random.default_rng(20261130)
    par = AE.load_params()
    resp = pd.read_csv(PROC / 'atus_respondents_weighted.csv')
    ep = pd.read_csv(PROC / 'atus_episodes.csv')
    w = resp.w_shelby.values.astype(float)
    is_wd = (resp.day_type == 'weekday').values
    masks = {'weekday': is_wd, 'weekend': ~is_wd, 'all_days': np.ones(len(resp), bool)}
    recs = Recs()
    E0 = recs.energies()
    units = Units(resp, ep, par)

    # ---------------------------------------------------------- 0. 自检：主情景复现 03
    epm0, L0 = calibrate(units, w, E0, par['light_day_ratio'])
    print('epm 复算', {k: round(v, 3) for k, v in epm0.items()}, '夜间照明', round(L0, 2))
    for g in epm0:
        assert abs(epm0[g] / par[f'epm_{g}'] - 1) < 2e-4, g     # 普及率比值表保留 4 位小数，允许 0.02% 舍入差
    assert abs(L0 / par['light_night_W_per_person'] - 1) < 2e-4
    base = profile(units, w, masks, par, E0, {})
    m3 = pd.read_csv(HERE.parent / 'outputs' / 'shelby_activity_energy_profile.csv')
    for dt in DTS:
        ref = m3[m3.day_type == dt].pivot(index='activity', columns='minute_of_day', values='w_per_person').reindex(CAT_IDS).values
        err = np.abs(ref - base[dt]['cat']).max()
        assert err < 0.2, (dt, err)
    M0 = metrics(base)
    print('自检通过：主情景逐分钟曲线与 03 主接口表一致（最大误差 < 0.2 W，源于舍入）')

    # ---------------------------------------------------------- 1. RECS 复制权重
    rep_cols = [f'NWEIGHT{i}' for i in range(1, 61)]
    Er = [recs.energies(c) for c in rep_cols]
    keys = list(E0.keys())
    rows = []
    for k in keys:
        reps = np.array([e[k] for e in Er])
        se = np.sqrt(4 / 60 * np.sum((reps - E0[k]) ** 2))
        rows.append({'item': k, 'Wh_per_person15_day': round(E0[k], 1), 'SE': round(se, 1), 'RSE_pct': round(100 * se / E0[k], 1),
                     'CI90_low': round(E0[k] - 1.645 * se, 1), 'CI90_high': round(E0[k] + 1.645 * se, 1)})
    recs_unc = pd.DataFrame(rows)
    recs_unc.to_csv(OUT_T / 'M4_recs_replicate_uncertainty.csv', index=False, encoding='utf-8-sig')
    print(recs_unc.to_string(index=False))

    # ---------------------------------------------------------- 2. 自助法
    B = 500
    strata = {dt: np.where(masks[dt])[0] for dt in ['weekday', 'weekend']}
    tot_w = {dt: w[ix].sum() for dt, ix in strata.items()}
    boot_m, boot_curve, boot_eng = [], {dt: [] for dt in DTS}, {dt: [] for dt in DTS}
    act_ix = [CAT_IX[c] for c in ACTIVE_CATS]
    for b in range(B):
        wv = np.zeros(len(resp))
        for dt, ix in strata.items():
            cnt = np.bincount(rng.integers(0, len(ix), len(ix)), minlength=len(ix))
            wv[ix] = w[ix] * cnt
            wv[ix] *= tot_w[dt] / wv[ix].sum()
        er = Er[rng.integers(0, 60)]
        Eb = {k: E0[k] + 2 * (er[k] - E0[k]) for k in keys}
        out = profile(units, wv, masks, par, Eb, {})
        boot_m.append(metrics(out))
        for dt in DTS:
            boot_curve[dt].append(out[dt]['cat'].sum(0).astype(np.float32))
            boot_eng[dt].append(AE.circ_smooth(out[dt]['eng'][act_ix].sum(0), AE.SMOOTH_DEFAULT).astype(np.float32))
    bm = pd.DataFrame(boot_m)
    rows = []
    for (dt, mt) in bm.columns:
        v = bm[(dt, mt)].values
        rows.append({'day_type': dt, 'metric': mt, 'label': METRIC_LABEL.get(mt, mt.replace('kwh_', 'kWh/人：')),
                     'point': round(M0[(dt, mt)], 4), 'boot_p05': round(np.percentile(v, 5), 4), 'boot_p50': round(np.percentile(v, 50), 4),
                     'boot_p95': round(np.percentile(v, 95), 4), 'boot_sd': round(v.std(ddof=1), 4)})
    bsum = pd.DataFrame(rows)
    bsum.to_csv(OUT_T / 'M4_bootstrap_summary.csv', index=False, encoding='utf-8-sig')
    band = []
    for dt in DTS:
        C, G = np.array(boot_curve[dt]), np.array(boot_eng[dt])
        band.append(pd.DataFrame({'day_type': dt, 'minute_of_day': np.arange(M),
                                  'w_total_point': base[dt]['cat'].sum(0).round(2),
                                  'w_total_p05': np.percentile(C, 5, axis=0).round(2), 'w_total_p50': np.percentile(C, 50, axis=0).round(2),
                                  'w_total_p95': np.percentile(C, 95, axis=0).round(2),
                                  'engaged_home_awake_point': AE.circ_smooth(base[dt]['eng'][act_ix].sum(0), AE.SMOOTH_DEFAULT).round(4),
                                  'engaged_home_awake_p05': np.percentile(G, 5, axis=0).round(4),
                                  'engaged_home_awake_p95': np.percentile(G, 95, axis=0).round(4)}))
    band = pd.concat(band, ignore_index=True)
    band.to_csv(OUT_T / 'M4_bootstrap_minute_band.csv', index=False, encoding='utf-8-sig')
    print(bsum[bsum.metric.isin(METRIC_LABEL)].to_string(index=False))

    # ---------------------------------------------------------- 3. 单因素敏感性
    tails0 = dict(BP.LAG_WINDOWS)
    units_t0 = Units(resp, ep, par, tails={g: 0 for g in tails0})
    units_t2 = Units(resp, ep, par, tails={g: 2 * v for g, v in tails0.items()})
    wb = resp.w_base.values.astype(float); wb = wb * w.sum() / wb.sum()
    # 增加就业边际的 raking（ATUS 样本就业率偏高：见 BLS 对照中工作时长）
    acs_emp = pd.read_csv(RAW / 'acs' / 'acs2024_5yr_B23025_shelby.csv').set_index('column_id').estimate
    emp_t = float(acs_emp['B23025004'] / par['pop_15plus'])          # 15 岁就业近似为 0
    rr = resp.assign(employed=np.where(resp.labor_status.isin([1, 2]), 'emp', 'not'))
    marg = [(c, (rr.groupby(c).w_shelby.sum() / rr.w_shelby.sum()).to_dict()) for c in ['sex_age', 'lives_alone', 'day_type']]
    marg.append(('employed', {'emp': emp_t, 'not': 1 - emp_t}))
    we, _ = PR.rake(rr, rr.w_base.values.astype(float), marg)
    we = we * w.sum() / we.sum()
    print(f'就业率：样本(Shelby 权重) {np.average(rr.employed == "emp", weights=w):.3f} → ACS 目标 {emp_t:.3f}，'
          f'加边际后 {np.average(rr.employed == "emp", weights=we):.3f}，n_eff {n_eff(w):.1f} → {n_eff(we):.1f}')
    scen = [  # (id, 参数, 取值说明, 方向, units, weights, E, cfg)
        ('light_indoor_070', '室内照明比例', '0.70（主 0.85）', 'low', units, w, recs.energies(indoor=0.70), {}),
        ('light_indoor_100', '室内照明比例', '1.00', 'high', units, w, recs.energies(indoor=1.00), {}),
        ('led_minus15', 'LED 普及更新', '照明 −15%（RECS 2020→2024 LED 0.48→0.60）', 'low', units, w, recs.energies(led=0.85), {}),
        ('day_ratio_0', '白天照明系数', '0（主 0.25）', 'low', units, w, E0, {'day_ratio': 0.0}),
        ('day_ratio_05', '白天照明系数', '0.5', 'high', units, w, E0, {'day_ratio': 0.5}),
        ('standby_005', '热水器待机损失', '0.05（主 0.08）', 'high', units, w, recs.energies(standby=0.05), {}),
        ('standby_020', '热水器待机损失', '0.20', 'low', units, w, recs.energies(standby=0.20), {}),
        ('hw_reu2016', '热水用途比例', 'REU2016（淋浴 0.411）替代 LBNL（0.348）', 'high', units, w, recs.energies(hw=HW_ALT_REU2016), {}),
        ('tails_zero', '电器尾随运行窗口', '全部为 0（与活动同步）', 'low', units_t0, w, E0, {}),
        ('tails_double', '电器尾随运行窗口', '加倍', 'high', units_t2, w, E0, {}),
        ('smooth_5', '平滑窗宽', '5 / 31 min（主 15 / 61）', 'low', units, w, E0, {'smooth_default': 5, 'smooth_sparse': 31}),
        ('smooth_31', '平滑窗宽', '31 / 121 min', 'high', units, w, E0, {'smooth_default': 31, 'smooth_sparse': 121}),
        ('no_sparse_robust', '稀疏组件稳健化', '关闭（用原始日型拆分）', 'low', units, w, E0, {'sparse_robust': False}),
        ('w_base', '行为权重', 'ATUS 原始权重（不校准到 Shelby）', 'low', units, wb, E0, {}),
        ('w_plus_employment', '行为权重', '增加就业边际（ACS 就业率 58.8%）', 'high', units, we, E0, {}),
        ('recs_unadj', 'RECS 采暖燃料后分层', '不做（TN 城区原始）', 'low', units, w, recs.energies(adj=False), {}),
        ('vacuum_on', '吸尘器', '按 1500 W×35% 计入室内清洁（主结果不计）', 'high', units, w, E0, {'vacuum': True}),
    ]
    rows = []
    for sid, pname, val, direction, uu, ww, EE, cfg in scen:
        mm = metrics(profile(uu, ww, masks, par, EE, cfg))
        row = {'scenario_id': sid, 'parameter': pname, 'value': val, 'side': direction}
        for dt in DTS:
            for mt in ['daily_kwh', 'peak_W', 'peak60_W', 'peak_clock_h', 'evening_17_22_mean_W']:
                row[f'{dt}:{mt}'] = round(mm[(dt, mt)], 3)
                if mt != 'peak_clock_h':
                    row[f'{dt}:{mt}:pct_vs_main'] = round(100 * (mm[(dt, mt)] / M0[(dt, mt)] - 1), 1)
        rows.append(row)
    main_row = {'scenario_id': 'main', 'parameter': '主结果', 'value': '', 'side': ''}
    for dt in DTS:
        for mt in ['daily_kwh', 'peak_W', 'peak60_W', 'peak_clock_h', 'evening_17_22_mean_W']:
            main_row[f'{dt}:{mt}'] = round(M0[(dt, mt)], 3)
    sens = pd.DataFrame([main_row] + rows)
    sens.to_csv(OUT_T / 'M4_sensitivity_oat.csv', index=False, encoding='utf-8-sig')
    show = ['scenario_id', 'all_days:daily_kwh:pct_vs_main', 'weekday:peak_W:pct_vs_main', 'weekday:evening_17_22_mean_W:pct_vs_main',
            'weekend:peak_W:pct_vs_main', 'weekday:peak_clock_h', 'weekend:peak_clock_h']
    print(sens[show].to_string(index=False))

    # ---------------------------------------------------------- 4. Table 9 原法对照
    t9 = table9_arrays(resp, ep)
    rows, t9curves = [], {}
    for dt in DTS:
        mk = masks[dt]
        c9 = (w[mk] @ t9[mk]) / w[mk].sum()
        t9curves[dt] = AE.circ_smooth(c9, AE.SMOOTH_DEFAULT)
        main_raw = base[dt]['raw'].sum(0)
        hr = np.arange(M) // 60
        rows.append(pd.DataFrame({'day_type': dt, 'hour': np.arange(24),
                                  'wh_main_energy_calibrated': (np.bincount(hr, main_raw, 24) / 60).round(2),
                                  'wh_table9_original': (np.bincount(hr, c9, 24) / 60).round(2)}))
    t9tab = pd.concat(rows, ignore_index=True)
    t9tab['ratio_main_to_table9'] = (t9tab.wh_main_energy_calibrated / t9tab.wh_table9_original.replace(0, np.nan)).round(2)
    t9tab.to_csv(OUT_T / 'M4_table9_comparison.csv', index=False, encoding='utf-8-sig')
    pd.concat([pd.DataFrame({'day_type': dt, 'minute_of_day': np.arange(M), 'w_table9': t9curves[dt].round(3)}) for dt in DTS]
              ).to_csv(OUT_T / 'M4_table9_minute.csv', index=False, encoding='utf-8-sig')      # M5 对照口径用
    print('Table 9 原法日耗电', {dt: round(t9tab[t9tab.day_type == dt].wh_table9_original.sum() / 1000, 3) for dt in DTS})

    # ---------------------------------------------------------- 5. BLS 对照
    ep2 = ep.assign(bc=ep.trcode.map(bls_classes)).explode('bc').dropna(subset=['bc'])
    pm = ep2.groupby(['TUCASEID', 'bc']).dur.sum().unstack(fill_value=0).reindex(resp.TUCASEID, fill_value=0)
    rows = []
    for k, (lab, h_wd, h_we, p_wd, p_we) in BLS_2025.items():
        for dt, hb, pb in [('weekday', h_wd, p_wd), ('weekend', h_we, p_we)]:
            mk = masks[dt]
            v = pm[k].values[mk]
            hrs = np.average(v, weights=w[mk]) / 60
            pct = 100 * np.average(v > 0, weights=w[mk])
            # 自助法 90% 区间
            bs = []
            ix = np.where(mk)[0]
            for _ in range(400):
                s = rng.integers(0, len(ix), len(ix))
                bs.append(np.average(pm[k].values[ix][s], weights=w[ix][s]) / 60)
            rows.append({'activity': k, 'label': lab, 'day_type': dt, 'memphis_hours': round(hrs, 2),
                         'memphis_p05': round(np.percentile(bs, 5), 2), 'memphis_p95': round(np.percentile(bs, 95), 2),
                         'bls_national_2025_hours': hb, 'diff_hours': round(hrs - hb, 2),
                         'bls_inside_90CI': bool(np.percentile(bs, 5) <= hb <= np.percentile(bs, 95)),
                         'memphis_pct_engaged': round(pct, 1), 'bls_pct_engaged': pb, 'n_diaries': int(mk.sum())})
    bls = pd.DataFrame(rows)
    bls.to_csv(OUT_T / 'M4_timeuse_vs_BLS.csv', index=False, encoding='utf-8-sig')
    print(bls.to_string(index=False))

    # ---------------------------------------------------------- 6. 总量对账汇总
    clo = pd.read_csv(OUT_T / 'M2_energy_closure.csv')
    tot_model = float(clo[clo.layer == '合计'].Wh_per_person15_day.iloc[0])
    mlgw = float(clo[clo['item'].str.startswith('MLGW')].Wh_per_person15_day.iloc[0])
    se_tot = float(recs_unc.set_index('item').loc['total_KWH', 'SE'])
    core = M0[('all_days', 'daily_kwh')] * 1000
    pop = par['pop_15plus']
    rec = pd.DataFrame([
        {'item': '模型合计（核心层 + 背景层）', 'Wh_per_person15_day': round(tot_model, 1), 'note': 'M2'},
        {'item': 'RECS 2020 TN 城区（Shelby 后分层）总用电 ± 1.645·SE', 'Wh_per_person15_day': round(E0['total_KWH'], 1),
         'note': f'SE={se_tot:.0f}；90% CI {E0["total_KWH"] - 1.645 * se_tot:.0f}–{E0["total_KWH"] + 1.645 * se_tot:.0f}'},
        {'item': 'MLGW 2025 实测', 'Wh_per_person15_day': round(mlgw, 1),
         'note': f'相对 RECS {100 * (mlgw / E0["total_KWH"] - 1):+.1f}%；z = {(mlgw - E0["total_KWH"]) / se_tot:.2f}（|z|<1.645 即在 RECS 抽样误差内）'},
        {'item': '核心层（行为驱动）', 'Wh_per_person15_day': round(core, 1), 'note': f'占模型合计 {100 * core / tot_model:.1f}%'},
        {'item': '核心层县域年用电（GWh/年）', 'Wh_per_person15_day': round(core * pop * 365 / 1e12 * 1000, 1),
         'note': f'MLGW 居民年售电约 {385014 * 13699 / 1e6:,.0f} GWh 的 {100 * (core * pop * 365 / 1e9) / (385014 * 13699 / 1e6):.1f}%'},
    ])
    rec.to_csv(OUT_T / 'M4_reconciliation_summary.csv', index=False, encoding='utf-8-sig')
    print(rec.to_string(index=False))

    make_figures(base, band, sens, t9curves, bls, M0)


# ====================================================================== 图
def make_figures(base, band, sens, t9curves, bls, M0):
    plt = setup_matplotlib()
    hrs = np.arange(M) / 60
    lab = {'weekday': '工作日', 'weekend': '周末/节假日'}

    # 图 1：自助法 90% 区间
    fig, axes = plt.subplots(2, 2, figsize=(14, 8.5), sharex=True)
    for col, dt in enumerate(['weekday', 'weekend']):
        b = band[band.day_type == dt]
        ax = axes[0, col]
        ax.fill_between(hrs, b.w_total_p05, b.w_total_p95, color='#3B6FB6', alpha=0.25, label='90% 区间（自助法 500 次）')
        ax.plot(hrs, b.w_total_point, color='#16324F', lw=1.3, label='主结果')
        ax.set_title(f'{lab[dt]}：人均行为用电功率', fontsize=12); ax.set_ylabel('W/人')
        ax.grid(alpha=0.3); ax.legend(frameon=False, fontsize=9, loc='upper left')
        ax = axes[1, col]
        ax.fill_between(hrs, 100 * b.engaged_home_awake_p05, 100 * b.engaged_home_awake_p95, color='#C44E52', alpha=0.25, label='90% 区间')
        ax.plot(hrs, 100 * b.engaged_home_awake_point, color='#7A1F22', lw=1.3, label='主结果')
        ax.set_title(f'{lab[dt]}：居家清醒用电参与率（1–6 类）', fontsize=12); ax.set_ylabel('%'); ax.set_xlabel('时刻（时）')
        ax.set_xlim(0, 24); ax.set_xticks(range(0, 25, 2)); ax.grid(alpha=0.3); ax.legend(frameon=False, fontsize=9, loc='upper left')
    fig.suptitle('M4 不确定性：行为样本（日记分层重抽）+ RECS 抽样误差（复制权重）', fontsize=14)
    fig.tight_layout(); fig.savefig(OUT_F / 'M4_fig1_自助法置信带.png', dpi=150); plt.close(fig)

    # 图 2：龙卷风图（3 个指标）
    s = sens[sens.scenario_id != 'main'].copy()
    mets = [('all_days:daily_kwh:pct_vs_main', '全周日耗电'), ('weekday:peak_W:pct_vs_main', '工作日峰值功率'),
            ('weekday:evening_17_22_mean_W:pct_vs_main', '工作日晚高峰 17–22 时平均功率')]
    fig, axes = plt.subplots(1, 3, figsize=(17, 6.5), sharey=True)
    params = list(dict.fromkeys(s.parameter))
    order = sorted(params, key=lambda p: s[s.parameter == p][mets[0][0]].abs().max() + 0.3 * s[s.parameter == p][mets[1][0]].abs().max())
    for ax, (mc, mt) in zip(axes, mets):
        for y, p in enumerate(order):
            vals = s[s.parameter == p][mc].values
            lo, hi = min(0.0, vals.min()), max(0.0, vals.max())
            if lo < 0:
                ax.barh(y, lo, color='#3B6FB6', alpha=0.8, height=0.6)
                ax.text(lo - 0.3, y, f'{lo:+.1f}', va='center', ha='right', fontsize=8)
            if hi > 0:
                ax.barh(y, hi, color='#C44E52', alpha=0.8, height=0.6)
                ax.text(hi + 0.3, y, f'{hi:+.1f}', va='center', ha='left', fontsize=8)
            if lo == 0 and hi == 0:
                ax.text(0.3, y, '≈0', va='center', ha='left', fontsize=8, color='#666666')
        ax.axvline(0, color='k', lw=0.8); ax.set_title(mt, fontsize=12); ax.set_xlabel('相对主结果变化（%）'); ax.grid(axis='x', alpha=0.3)
        lim = max(5, s[mc].abs().max() * 1.35); ax.set_xlim(-lim, lim)
    axes[0].set_yticks(range(len(order))); axes[0].set_yticklabels(order)
    fig.suptitle('M4 单因素敏感性（每个参数取低 / 高两个值，条长 = 变化范围；红 = 增加，蓝 = 减少）', fontsize=14)
    fig.tight_layout(); fig.savefig(OUT_F / 'M4_fig2_敏感性龙卷风图.png', dpi=150); plt.close(fig)

    # 图 3：Table 9 原法 vs 主结果
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    for ax, dt in zip(axes, ['weekday', 'weekend']):
        mt = base[dt]['cat'].sum(0)
        ax.plot(hrs, mt, color='#16324F', lw=1.5, label=f'能量标定法（主结果，{mt.sum() / 60000:.2f} kWh）')
        ax.plot(hrs, t9curves[dt], color='#E07B39', lw=1.3, ls='--', label=f'论文 Table 9 原法（{t9curves[dt].sum() / 60000:.2f} kWh）')
        ax.set_title(lab[dt], fontsize=12); ax.set_xlim(0, 24); ax.set_xticks(range(0, 25, 2)); ax.set_xlabel('时刻（时）')
        ax.grid(alpha=0.3); ax.legend(frameon=False, fontsize=9, loc='upper left')
    axes[0].set_ylabel('W/人（15 min 平滑）')
    fig.suptitle('方法对照：能量标定法 vs 论文 Eq.13 + Table 9（额定功率 × 活动时长）', fontsize=14)
    fig.tight_layout(); fig.savefig(OUT_F / 'M4_fig3_Table9原法对照.png', dpi=150); plt.close(fig)

    # 图 4：BLS 对照
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2), sharey=True)
    for ax, dt in zip(axes, ['weekday', 'weekend']):
        b = bls[bls.day_type == dt].reset_index(drop=True)
        y = np.arange(len(b))
        ax.barh(y + 0.2, b.memphis_hours, height=0.38, color='#3B6FB6', label='Memphis 日记（Shelby 权重，2021–2025）',
                xerr=[b.memphis_hours - b.memphis_p05, b.memphis_p95 - b.memphis_hours], error_kw={'lw': 1, 'capsize': 2})
        ax.barh(y - 0.2, b.bls_national_2025_hours, height=0.38, color='#BBBBBB', label='BLS 全国 2025')
        ax.set_yticks(y); ax.set_yticklabels(b.label); ax.invert_yaxis()
        ax.set_title(lab[dt], fontsize=12); ax.set_xlabel('小时/人·日'); ax.grid(axis='x', alpha=0.3)
        ax.legend(frameon=False, fontsize=9, loc='center right')
    fig.suptitle('外部核对：行为样本时间利用 vs BLS ATUS 2025 全国（误差线 = 自助法 90% 区间）', fontsize=14)
    fig.tight_layout(); fig.savefig(OUT_F / 'M4_fig4_BLS时间利用对照.png', dpi=150); plt.close(fig)


if __name__ == '__main__':
    main()
