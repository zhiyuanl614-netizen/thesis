"""02_build_parameters.py —— 构建 Shelby County 行为耗电参数表（唯一参数源 config/parameters.csv）。

方法（与 docs/工作方案_v2.1.md 一致，M2 细化）：
  · 热/周期类电器（热水、灶具、洗烘、洗碗机）："能量标定法"
      RECS 2020 TN 城区（按 Shelby 采暖燃料结构后分层）分用途 kWh / 15+人·日 × (2024/2020 电器普及率变化)
      ÷ ATUS（Shelby 校准权重）对应活动分钟 → 每活动分钟能量 (Wh/min)；隐含使用系数 u = P_eff / (P_额定 × 普及率)
  · 持续开机类电器（电视、电脑、音响）：论文 Table 9 额定功率 × 活动分钟（u = 1，物理上全程开机）
  · 照明：RECS 照明 kWh × 室内比例，按"居家清醒分钟 × 昼夜权重"分配
  · 吹风机、吸尘器等小电器：RECS 未单列（包含在 KWHNEC），不单独建模，避免无来源系数和重复计算；只进入敏感性分析
  · 背景层：RECS 其余用途（冰箱、空调采暖、热水待机损失、电视外设/待机、其他）

输出：config/parameters.csv；outputs/tables/M2_*.csv
"""
import numpy as np
import pandas as pd
from common import RAW, PROC, CONFIG, OUT_T, SHELBY_GEO, ACTIVE_CATS, darkness_profile, read_acs, is_home, map_enduse_group

DAYS = 365.0
# ---------------------------------------------------------------- 文献/标准参数（全部带来源）
HW_STANDBY = 0.08          # 1-UEF；DOE 10 CFR 430.32(d)：电热水器(≤55 gal, medium draw) UEF=0.9307-0.0002·Vr，50 gal≈0.92
HW_SHARES = {               # 占"有效热水用量"比例
    'shower': 0.348, 'lavatory_faucet': 0.165, 'kitchen_faucet': 0.275,   # LBNL Chen et al. 2020 Table 6（ANSI 301-2019 + RECS 2015，全国）
    'bath': 0.060, 'clothes_washer': 0.102, 'dishwasher': 0.051,           # WRF REU2016（DeOreo et al. 2016），引自 ASHRAE J. 2021-03 (NIST)
}
P_TV, P_PC, P_AUDIO = 102.6, 140.1, 35.3        # 论文 Table 9（北美）：彩电均值；电脑76.1+显示器64；音响接收机
LIGHT_INDOOR_SHARE = 0.85   # 假设（RECS 未拆分室内/室外照明），敏感性 0.70–1.00
LIGHT_DAY_RATIO = 0.25      # 假设：白天单位时间照明强度 / 夜间（v1 取 10W/40W），敏感性 0–0.5
LAG_WINDOWS = {             # M3 用：电器运行窗口 = [活动开始, 活动结束 + 尾随分钟]（人停手后电器仍在运行）
    'grooming': 10,         # 电热水器补热：每次淋浴约 20 gal 热水（REU2016：每户每日淋浴热水 17.8 gal）× ΔT≈60°F ≈ 2.9 kWh ÷ 4.5 kW ≈ 40 min，
                            #   洗漱片段平均约 30 min，故尾随约 10 min
    'cooking': 0,           # 与活动同步
    'kitchen_cleanup': 120, # 清洁结束后洗碗机运行一个程序约 2 h（假设；敏感性：0 = 同步）
    'laundry': 60,          # 最后一批干衣约 60 min（假设；敏感性：0 = 同步）
}


def ws(x, w):
    return float(np.sum(np.asarray(x, float) * w) / np.sum(w))


def acs_shelby_heatfuel():
    a = read_acs()
    s = a[(a.geo_id == SHELBY_GEO) & (a.table_id == 'B25040')].set_index('column_id').estimate
    tot = s['B25040001']
    elec, gas = s['B25040004'] / tot, s['B25040002'] / tot
    return {'elec': elec, 'gas': gas, 'other': 1 - elec - gas}


def recs_shares(df, w, year):
    """两年口径一致的电器普及率（TN 城区）。"""
    if year == 2024:
        elec_cook = (df.RANGEFUEL.isin([5, 13, 14])) | ((df.RANGE == 0) & (df.COOKTOPFUEL == 5))
    else:
        elec_cook = (df.RANGEFUEL.isin([5, 13])) | ((df.RANGE == 0) & (df.COOKTOPFUEL == 5))
    out = {
        'elec_cooking': ws(elec_cook, w),
        'microwave': ws(df.MICRO > 0, w),
        'clothes_washer': ws(df.CWASHER == 1, w),
        'elec_dryer': ws((df.DRYER == 1) & (df.DRYRFUEL == 5), w),
        'dishwasher_used': ws((df.DISHWASH == 1) & (df.DWASHUSE > 0), w),
        'led_all_or_most': ws(df.LGTINLED.isin([1, 2]), w),
        'desktop': ws(df.DESKTOP > 0, w),
    }
    if year == 2020:
        out['elec_water_heater'] = ws(df.FUELH2O == 5, w)
    return out


def south_daytype_ratios(groups=('grooming', 'cooking')):
    """Census South ATUS 2021–2025（14,589 份日志）：各终端组人均分钟数的周末/工作日比例。
    日类型定义与 01 相同（周六、周日或联邦假日 = 周末）；权重 TUFINLWGT；居家判定与分组同 common。"""
    r = pd.read_csv(RAW / 'atus_national' / 'atus_south_resp_2021_2025.csv')
    a = pd.read_csv(RAW / 'atus_national' / 'atus_south_act_2021_2025.csv')
    r['we'] = r.TUDIARYDAY.isin([1, 7]) | (r.TRHOLIDAY == 1)
    a = a[a.TUCASEID.isin(r.TUCASEID)].copy()
    a['g'] = [map_enduse_group(int(c), is_home(int(c), int(w))) for c, w in zip(a.TRCODE, a.TEWHERE)]
    out = {}
    for g in groups:
        m = a[a.g == g].groupby('TUCASEID').TUACTDUR24.sum()
        x = r.set_index('TUCASEID').join(m.rename('m')).fillna({'m': 0})
        mean = {k: np.average(v.m, weights=v.TUFINLWGT) for k, v in x.groupby('we')}
        out[g] = (mean[True] / mean[False], mean[False], mean[True], len(r))
    return out


def main():
    rows = []      # parameters.csv

    def P(pid, value, unit, layer, role, source, year='', geo='', note=''):
        rows.append({'param_id': pid, 'value': value, 'unit': unit, 'layer': layer, 'role': role,
                     'source': source, 'data_year': year, 'geography': geo, 'note': note})

    # ============================================================ 1. ATUS 活动分钟（Shelby 权重）
    resp = pd.read_csv(PROC / 'atus_respondents_weighted.csv')
    ep = pd.read_csv(PROC / 'atus_episodes.csv')
    w = resp.set_index('TUCASEID').w_shelby
    W = w.sum()
    grp_min = ep.groupby(['TUCASEID', 'enduse_group']).dur.sum().unstack(fill_value=0).reindex(w.index, fill_value=0)
    mins = (grp_min.mul(w, axis=0).sum() / W)              # 分钟/人·日（全周平均）

    # 照明：居家清醒（1–6 类）分钟 × 昼夜权重
    dark = darkness_profile()
    wt_min = dark + LIGHT_DAY_RATIO * (1 - dark)
    lit = ep[ep.category.isin(ACTIVE_CATS)]
    pm = np.zeros(len(lit))
    for i, (s, d) in enumerate(zip(lit.start_clock.values, lit.dur.values)):
        idx = (s + np.arange(d)) % 1440
        pm[i] = wt_min[idx].sum()
    lit = lit.assign(lw=pm)
    light_wmin = float((lit.groupby('TUCASEID').lw.sum().reindex(w.index, fill_value=0) * w).sum() / W)
    home_awake = float((lit.groupby('TUCASEID').dur.sum().reindex(w.index, fill_value=0) * w).sum() / W)

    # ============================================================ 2. RECS 2020 TN 城区 → Shelby 采暖燃料后分层
    r20 = pd.read_csv(RAW / 'recs' / 'recs2020_eastsouthcentral_extract.csv', low_memory=False)
    t20 = r20[(r20.state_postal == 'TN') & (r20.UATYP10 == 'U')].copy()
    t20['hf'] = np.select([t20.FUELHEAT == 5, t20.FUELHEAT == 1], ['elec', 'gas'], 'other')
    tgt = acs_shelby_heatfuel()
    cur = t20.groupby('hf').NWEIGHT.sum() / t20.NWEIGHT.sum()
    t20['w_adj'] = t20.NWEIGHT * t20.hf.map(lambda h: tgt[h] / cur[h])
    # 15+ 人口口径（与 ATUS / ACS 放大人口一致）：18+ 成人 + 15–17 岁（按 0–17 岁儿童的 3/18 估计）
    t20['adults'] = (t20.NUMADULT1 + t20.NUMADULT2 + t20.NUMCHILD * 3 / 18).clip(lower=1)
    wa, w0 = t20.w_adj.values, t20.NWEIGHT.values

    def per_adult_day(col, wt):
        return float(np.sum(t20[col] * wt) / np.sum(t20.adults * wt) / DAYS * 1000)   # Wh / 15+人·日

    enduse_cols = ['KWH', 'KWHSPH', 'KWHAHUHEAT', 'KWHCOL', 'KWHAHUCOL', 'KWHCFAN', 'KWHDHUM', 'KWHHUM', 'KWHWTH', 'KWHRFG', 'KWHFRZ',
                   'KWHCOK', 'KWHMICRO', 'KWHCW', 'KWHCDR', 'KWHDWH', 'KWHLGT', 'KWHTVREL', 'KWHPLPMP', 'KWHHTBPMP', 'KWHHTBHEAT', 'KWHEVCHRG', 'KWHNEC']
    recs_tab = pd.DataFrame({
        'enduse': enduse_cols,
        'TNurban_kWh_per_hh_yr': [ws(t20[c], w0) for c in enduse_cols],
        'Shelbyadj_kWh_per_hh_yr': [ws(t20[c], wa) for c in enduse_cols],
        'Shelbyadj_Wh_per_adult_day': [per_adult_day(c, wa) for c in enduse_cols],
    }).round(1)
    recs_tab.to_csv(OUT_T / 'M2_recs2020_enduse_TNurban_shelbyadj.csv', index=False, encoding='utf-8-sig')
    E = dict(zip(recs_tab.enduse, recs_tab.Shelbyadj_Wh_per_adult_day))

    # ============================================================ 3. RECS 2024 vs 2020 普及率（TN 城区）
    r24 = pd.read_csv(RAW / 'recs' / 'recs2024_eastsouthcentral_extract.csv', low_memory=False)
    t24 = r24[(r24.state_postal == 'TN') & (r24.UATYP20 == 'U')].copy()
    s20, s20a, s24 = recs_shares(t20, w0, 2020), recs_shares(t20, wa, 2020), recs_shares(t24, t24.NWEIGHT.values, 2024)
    keys = list(s20.keys())
    share_tab = pd.DataFrame({'item': keys,
                              'RECS2020_TNurban': [s20[k] for k in keys],
                              'RECS2020_TNurban_Shelbyadj': [s20a[k] for k in keys],
                              'RECS2024_TNurban': [s24.get(k, np.nan) for k in keys]})
    share_tab['ratio_2024_vs_2020'] = share_tab.RECS2024_TNurban / share_tab.RECS2020_TNurban
    share_tab['Shelby_2024_estimate'] = np.where(share_tab.ratio_2024_vs_2020.notna(),
                                                 (share_tab.RECS2020_TNurban_Shelbyadj * share_tab.ratio_2024_vs_2020).clip(upper=1),
                                                 share_tab.RECS2020_TNurban_Shelbyadj)
    share_tab = share_tab.round(4)
    share_tab.to_csv(OUT_T / 'M2_appliance_shares.csv', index=False, encoding='utf-8-sig')
    SH = share_tab.set_index('item')

    ratio = lambda k: float(SH.loc[k, 'ratio_2024_vs_2020'])
    hw_eff = E['KWHWTH'] * (1 - HW_STANDBY)                    # 扣除待机损失后的热水能量
    # ---- 各用电终端组：行为能量（Wh/成人·日）
    beh = {
        'grooming': hw_eff * (HW_SHARES['shower'] + HW_SHARES['lavatory_faucet'] + HW_SHARES['bath']),
        'cooking_appliance': E['KWHCOK'] * ratio('elec_cooking') + E['KWHMICRO'] * ratio('microwave'),
        'kitchen_hotwater': hw_eff * HW_SHARES['kitchen_faucet'],
        'dishwasher': E['KWHDWH'] * ratio('dishwasher_used') + hw_eff * HW_SHARES['dishwasher'],
        'laundry': E['KWHCW'] * ratio('clothes_washer') + E['KWHCDR'] * ratio('elec_dryer') + hw_eff * HW_SHARES['clothes_washer'],
        'lighting_indoor': E['KWHLGT'] * LIGHT_INDOOR_SHARE,
    }
    # ATUS 分钟
    m_groom, m_cook, m_clean, m_laun = mins.get('grooming', 0), mins.get('cooking', 0), mins.get('kitchen_cleanup', 0), mins.get('laundry', 0)
    m_kitchen = m_cook + m_clean
    m_tv, m_pcl, m_aud = mins.get('tv', 0), mins.get('computer_leisure', 0), mins.get('audio', 0)
    m_pcw, m_pcs = mins.get('computer_work', 0), mins.get('computer_shopping', 0)

    # 每活动分钟能量 (Wh/min)
    epm = {
        'grooming': beh['grooming'] / m_groom,
        'cooking': (beh['cooking_appliance'] + beh['kitchen_hotwater'] * m_cook / m_kitchen) / m_cook,
        'kitchen_cleanup': (beh['dishwasher'] + beh['kitchen_hotwater'] * m_clean / m_kitchen) / m_clean,
        'laundry': beh['laundry'] / m_laun,
    }
    rated = {'grooming': 4500 * SH.loc['elec_water_heater', 'Shelby_2024_estimate'],
             'cooking': 2200 * SH.loc['elec_cooking', 'Shelby_2024_estimate'],
             'kitchen_cleanup': 1200 * SH.loc['dishwasher_used', 'Shelby_2024_estimate'],
             'laundry': (1582 * SH.loc['elec_dryer', 'Shelby_2024_estimate'] + 260 * SH.loc['clothes_washer', 'Shelby_2024_estimate'])}
    light_w = beh['lighting_indoor'] / (light_wmin / 60)          # W / (夜间等效 人·分钟)

    tv_beh = P_TV * m_tv / 60
    pc_beh = P_PC * (m_pcl + m_pcw + m_pcs) / 60
    aud_beh = P_AUDIO * m_aud / 60

    eff_tab = pd.DataFrame([
        {'enduse_group': g, 'atus_min_per_person_day': round(mins.get(g, 0), 2), 'energy_Wh_per_person_day': round(epm[g] * mins.get(g, 0), 1),
         'Wh_per_activity_min': round(epm[g], 2), 'equiv_W_if_concurrent': round(epm[g] * 60, 0),
         'expected_rated_W(Table9×普及率)': round(rated[g], 0), 'implied_usage_factor_u': round(epm[g] * 60 / rated[g], 3),
         'tail_after_end_min(M3)': LAG_WINDOWS[g], 'method': 'RECS 能量标定'} for g in ['grooming', 'cooking', 'kitchen_cleanup', 'laundry']
    ] + [
        {'enduse_group': 'tv', 'atus_min_per_person_day': round(m_tv, 2), 'energy_Wh_per_person_day': round(tv_beh, 1), 'Wh_per_activity_min': round(P_TV / 60, 3),
         'equiv_W_if_concurrent': P_TV, 'expected_rated_W(Table9×普及率)': P_TV, 'implied_usage_factor_u': 1.0, 'tail_after_end_min(M3)': 0, 'method': 'Table 9 额定功率'},
        {'enduse_group': 'computer(leisure+work+shopping)', 'atus_min_per_person_day': round(m_pcl + m_pcw + m_pcs, 2), 'energy_Wh_per_person_day': round(pc_beh, 1),
         'Wh_per_activity_min': round(P_PC / 60, 3), 'equiv_W_if_concurrent': P_PC, 'expected_rated_W(Table9×普及率)': P_PC, 'implied_usage_factor_u': 1.0, 'tail_after_end_min(M3)': 0, 'method': 'Table 9 额定功率'},
        {'enduse_group': 'audio', 'atus_min_per_person_day': round(m_aud, 2), 'energy_Wh_per_person_day': round(aud_beh, 1), 'Wh_per_activity_min': round(P_AUDIO / 60, 3),
         'equiv_W_if_concurrent': P_AUDIO, 'expected_rated_W(Table9×普及率)': P_AUDIO, 'implied_usage_factor_u': 1.0, 'tail_after_end_min(M3)': 0, 'method': 'Table 9 额定功率'},
        {'enduse_group': 'lighting_indoor（1–6 类居家清醒时间）', 'atus_min_per_person_day': round(home_awake, 1), 'energy_Wh_per_person_day': round(beh['lighting_indoor'], 1),
         'Wh_per_activity_min': None, 'equiv_W_if_concurrent': round(light_w, 1), 'expected_rated_W(Table9×普及率)': None, 'implied_usage_factor_u': None,
         'tail_after_end_min(M3)': 0, 'method': f'RECS 照明×{LIGHT_INDOOR_SHARE}，夜间 {light_w:.1f} W/人、白天 ×{LIGHT_DAY_RATIO}'},
    ])
    eff_tab.to_csv(OUT_T / 'M2_effective_power.csv', index=False, encoding='utf-8-sig')

    core_total = sum(epm[g] * mins.get(g, 0) for g in epm) + tv_beh + pc_beh + aud_beh + beh['lighting_indoor']

    # ============================================================ 4. 背景层 + 总量对账
    bg = {
        '空调与采暖（含风机、吊扇、除湿/加湿）': E['KWHSPH'] + E['KWHAHUHEAT'] + E['KWHCOL'] + E['KWHAHUCOL'] + E['KWHCFAN'] + E['KWHDHUM'] + E['KWHHUM'],
        '冰箱与冰柜': E['KWHRFG'] + E['KWHFRZ'],
        '热水器待机损失': E['KWHWTH'] * HW_STANDBY,
        '电视外设/待机/背景开机（RECS 电视用电 − 行为部分）': max(E['KWHTVREL'] - tv_beh, 0),
        '室外照明': E['KWHLGT'] * (1 - LIGHT_INDOOR_SHARE),
        '其他（小电器、吹风机、吸尘器、充电等）− 电脑音响行为部分': max(E['KWHNEC'] - pc_beh - aud_beh, 0),
        '泳池/热水浴缸/电动车': E['KWHPLPMP'] + E['KWHHTBPMP'] + E['KWHHTBHEAT'] + E['KWHEVCHRG'],
    }
    # 灶具/洗烘按 2024 比例调整后与 2020 原值的差额，并入"普及率更新调整"
    adj = (E['KWHCOK'] + E['KWHMICRO'] + E['KWHDWH'] + E['KWHCW'] + E['KWHCDR']) - (
        beh['cooking_appliance'] + E['KWHDWH'] * ratio('dishwasher_used') + E['KWHCW'] * ratio('clothes_washer') + E['KWHCDR'] * ratio('elec_dryer'))
    bg_total = sum(bg.values())
    recs_total = E['KWH']

    a = read_acs(); s = a[a.geo_id == SHELBY_GEO]
    hh_size = float(s[(s.table_id == 'B25010') & (s.column_id == 'B25010001')].estimate.iloc[0])
    pop15 = float(resp.w_shelby.sum())
    b = s[s.table_id == 'B01001']; pop_tot = float(b[b.column_id == 'B01001001'].estimate.iloc[0])
    adults_per_hh = hh_size * pop15 / pop_tot
    mlgw_kwh_hh = 5_274_304_000 / 385_014
    mlgw_wh_adult_day = mlgw_kwh_hh / adults_per_hh / DAYS * 1000

    close = pd.DataFrame(
        [{'layer': '核心层（行为）', 'item': k, 'Wh_per_person15_day': round(v, 1)} for k, v in
         {'洗漱热水': epm['grooming'] * m_groom, '烹饪（灶具/微波+厨房热水）': epm['cooking'] * m_cook, '厨房清洁（洗碗机+热水）': epm['kitchen_cleanup'] * m_clean,
          '洗衣烘干（+洗衣热水）': epm['laundry'] * m_laun, '电视（Table 9）': tv_beh, '电脑（Table 9）': pc_beh, '音响（Table 9）': aud_beh, '室内照明': beh['lighting_indoor']}.items()]
        + [{'layer': '背景层（持续负荷）', 'item': k, 'Wh_per_person15_day': round(v, 1)} for k, v in bg.items()]
        + [{'layer': '调整项', 'item': '2024 普及率更新引起的差额（灶具/洗烘/洗碗）', 'Wh_per_person15_day': round(adj, 1)},
           {'layer': '合计', 'item': '核心层 + 背景层 + 调整项', 'Wh_per_person15_day': round(core_total + bg_total + adj, 1)},
           {'layer': '对账', 'item': 'RECS 2020 TN 城区（Shelby 采暖燃料后分层）总用电', 'Wh_per_person15_day': round(recs_total, 1)},
           {'layer': '对账', 'item': f'MLGW 2025 实测：13,699 kWh/户 ÷ 每户 15+ 人口 {adults_per_hh:.2f}', 'Wh_per_person15_day': round(mlgw_wh_adult_day, 1)}])
    close['share_of_total_pct'] = (close.Wh_per_person15_day / recs_total * 100).round(1)
    close.to_csv(OUT_T / 'M2_energy_closure.csv', index=False, encoding='utf-8-sig')

    # ============================================================ 5. parameters.csv
    G = 'Shelby County (FIPS 47157)'
    P('pop_15plus', int(pop15), '人', 'scale', 'main', 'ACS 2020–2024 5-year B01001', '2020–2024', G)
    P('adults_per_household', round(adults_per_hh, 3), '人/户', 'check', 'main', 'ACS B25010 平均户规模 × 15+ 人口占比', '2020–2024', G)
    P('mlgw_kwh_per_res_customer', round(mlgw_kwh_hh, 0), 'kWh/户·年', 'check', 'main', 'MLGW 2026 Utility Bill Comparisons p.15/p.17（2025 年数据）', '2025', 'MLGW 供区 ≈ Shelby')
    for k, v in tgt.items():
        P(f'shelby_heatfuel_share_{k}', round(v, 4), '比例', 'calibration', 'main', 'ACS B25040（用于 RECS 后分层）', '2020–2024', G)
    for k in keys:
        P(f'share_{k}', float(SH.loc[k, 'Shelby_2024_estimate']), '比例', 'core', 'diagnostic',
          'RECS 2020 TN 城区（Shelby 采暖燃料后分层）× RECS 2024/2020 TN 城区比值' if k != 'elec_water_heater' else 'RECS 2020 TN 城区（Shelby 采暖燃料后分层）；2024 v1 无热水变量',
          '2020→2024', 'TN 城区 → Shelby')
    P('hw_standby_share', HW_STANDBY, '比例', 'background', 'main', 'DOE 10 CFR 430.32(d)：电热水器 UEF=0.9307−0.0002·Vr（50 gal≈0.92）', '', '美国', '敏感性 0.05–0.20')
    for k, v in HW_SHARES.items():
        src = 'LBNL Chen et al. (2020) Table 6' if k in ('shower', 'lavatory_faucet', 'kitchen_faucet') else 'WRF REU2016 (DeOreo et al. 2016)，引自 ASHRAE Journal 2021-03'
        P(f'hw_share_{k}', v, '占有效热水比例', 'core', 'main', src, '2015–2016', '美国')
    for g in ['grooming', 'cooking', 'kitchen_cleanup', 'laundry']:
        P(f'epm_{g}', round(epm[g], 3), 'Wh/活动分钟', 'core', 'main', 'RECS 2020 分用途 kWh（Shelby 后分层、2024 普及率更新）÷ ATUS 活动分钟（Shelby 权重）', '2020/2024 + 2021–2025', G)
        P(f'tail_after_end_{g}', LAG_WINDOWS[g], '分钟', 'core', 'main', '物理估算（见脚本注释）' if g == 'grooming' else ('同步' if g == 'cooking' else '假设'), '', '', '运行窗口 = 活动开始 → 活动结束 + 尾随；敏感性：0 = 与活动同步')
    P('bls_ratio_weekend_weekday_housework', round(0.70 / 0.50, 4), '倍', 'core', 'main',
      'BLS ATUS 2025 Table 2：Housework 周末/节假日 0.70 h vs 工作日 0.50 h（全国 15+）', '2025', '美国',
      '稀疏组件（洗衣）稳健化：保留 Shelby 全周能量与时间形状，按此比例拆分工作日/周末')
    P('bls_ratio_weekend_weekday_foodprep_cleanup', round(0.74 / 0.70, 4), '倍', 'core', 'main',
      'BLS ATUS 2025 Table 2：Food preparation and cleanup 周末/节假日 0.74 h vs 工作日 0.70 h（全国 15+）', '2025', '美国',
      '稀疏组件（洗碗机）稳健化')
    for g, (rho, mwd, mwe, nn) in south_daytype_ratios().items():
        P(f'south_ratio_weekend_weekday_{g}', round(rho, 4), '倍', 'core', 'main',
          f'ATUS 2021–2025 Census South（{nn:,} 份日志）居家 {g} 人均分钟：周末 {mwe:.1f} vs 工作日 {mwd:.1f}', '2021–2025', '美国南部',
          '日类型校准：Memphis 周末日志样本少，热水/灶具能量的周末/工作日比例取南部样本；保留 Shelby 各日类型时间形状与全周能量')
    P('power_tv', P_TV, 'W', 'core', 'main', '论文 Table 9（彩电均值）', '', '北美')
    P('power_computer', P_PC, 'W', 'core', 'main', '论文 Table 9（电脑 76.1 + 显示器 64）', '', '北美', '敏感性：笔记本约 50 W')
    P('power_audio', P_AUDIO, 'W', 'core', 'main', '论文 Table 9（音响接收机）', '', '北美')
    P('light_indoor_share', LIGHT_INDOOR_SHARE, '比例', 'core', 'assumption', '假设（RECS 未拆分室内/室外）', '', '', '敏感性 0.70–1.00')
    P('light_day_ratio', LIGHT_DAY_RATIO, '比例', 'core', 'assumption', '假设（v1 取 10W/40W）', '', '', '敏感性 0–0.5')
    P('light_night_W_per_person', round(light_w, 2), 'W/人', 'core', 'main', 'RECS 照明 kWh × 室内比例 ÷ ATUS 居家清醒夜间等效分钟；日照按 Memphis 35.15°N 计算', '2020 + 2021–2025', G)
    P('vacuum_power_sensitivity', 1500, 'W', 'core', 'sensitivity', '论文 Table 9（吸尘器）；主结果不计（RECS 未单列，含在"其他"）', '', '北美')
    P('hairdryer_power_sensitivity', 1600, 'W', 'core', 'sensitivity', '论文 Table 9（吹风机）；主结果不计（RECS 未单列，含在"其他"）', '', '北美')
    for k, v in bg.items():
        P(f'background::{k}', round(v, 1), 'Wh/15+人·日', 'background', 'main', 'RECS 2020 TN 城区（Shelby 后分层）分用途 kWh', '2020', 'TN 城区 → Shelby')
    # 中断时长依赖参数（10_activity_duration_weighting.py 使用；论文 3.5 / 4.6 节）：只取两锚点之比确定形状 φ(d)，不报告金额
    P('n_res_customers', 385014, '户', 'scale', 'robustness', 'MLGW 2026 Utility Bill Comparisons（居民用户数）', '2025', 'MLGW 供区 ≈ Shelby', '10 号脚本时长加权（用户层）')
    P('ice_res_momentary_usd', 1.83, '美元/次（2025$）', 'duration_shape', 'robustness', 'Larsen et al. 2026 ICE Calculator 2 ES Table 3', '2025', 'US 全国平均居民用户', '≤5 min；仅用于形状 φ = C/C(2h)，瞬时 φ = 0.17；备选 Phase 1: 1.80')
    P('ice_res_2h_usd', 10.91, '美元/次（2025$）', 'duration_shape', 'robustness', 'Larsen et al. 2026 ICE Calculator 2 ES Table 3', '2025', 'US 全国平均居民用户', '归一化基准 φ(2h) = 1；对数-对数插值指数 0.56；备选 Phase 1: 10.49')
    pd.DataFrame(rows).to_csv(CONFIG / 'parameters.csv', index=False, encoding='utf-8-sig')

    print('ATUS minutes/person/day by group:\n', mins.round(2).to_string())
    print(f'home awake min {home_awake:.1f}, light-weighted min {light_wmin:.1f}')
    print(share_tab.to_string(index=False))
    print(eff_tab.to_string(index=False))
    print(close.to_string(index=False))


if __name__ == '__main__':
    main()
