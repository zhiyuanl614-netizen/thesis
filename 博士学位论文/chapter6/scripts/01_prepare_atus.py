"""01_prepare_atus.py —— ATUS 样本准备 + 权重校准（raking）到 Shelby County。

输入：data/raw/atus/*.csv；data/raw/acs/acs2024_5yr_tables_long.csv
输出：
  data/processed/atus_respondents_weighted.csv   176 人：人口特征、日类型、基础权重 w_base、Shelby 校准权重 w_shelby
  data/processed/atus_episodes.csv               2,994 条活动片段：起止钟表分钟、居家判定、8 大类、用电终端组
  outputs/tables/M2_weighting_margins.csv        各校准边际：Shelby 目标 vs 校准前 vs 校准后
  outputs/tables/M2_weighting_summary.csv        权重诊断（有效样本量、调整系数范围等）
"""
import numpy as np
import pandas as pd
from common import RAW, PROC, OUT_T, SHELBY_GEO, DIARY_START_MIN, is_home, map_category, map_enduse_group, n_eff, read_acs

G_LOW, G_HIGH = 0.30, 3.50      # 调整系数上下限，防止少数样本权重过大
AGE_BINS = [14, 44, 64, 200]
AGE_LABELS = ['15-44', '45-64', '65+']


# ---------------------------------------------------------------- Shelby 目标边际
def shelby_targets():
    a = read_acs()
    s = a[a.geo_id == SHELBY_GEO]
    b = s[s.table_id == 'B01001'].copy()
    b['sex'] = b.label.str.extract(r'^Total: \| (Male|Female)')
    b['lo'] = b.label.str.extract(r'\| (?:Male|Female): \| (\d+)')[0].astype(float)
    leaf = b[b.lo.notna() & (b.lo >= 15)].copy()
    leaf['age3'] = pd.cut(leaf.lo, AGE_BINS, labels=AGE_LABELS)
    pop15 = leaf.estimate.sum()
    sex = leaf.groupby('sex').estimate.sum() / pop15
    age = leaf.groupby('age3', observed=True).estimate.sum() / pop15
    sexage = leaf.groupby(['sex', 'age3'], observed=True).estimate.sum()
    l = s[s.table_id == 'B09021'].set_index('column_id').estimate
    alone = l['B09021002'] / l['B09021001']          # 18+ 住户人口中独居比例
    return pop15, sex.to_dict(), age.to_dict(), float(alone), sexage


# ---------------------------------------------------------------- raking
def rake(df, w0, margins, max_iter=200, tol=1e-8):
    """margins: list of (column, {level: target_share})。带上下限截断的迭代比例拟合。"""
    w = w0.copy()
    for it in range(max_iter):
        w_prev = w.copy()
        for col, tgt in margins:
            tot = w.sum()
            for lev, share in tgt.items():
                m = df[col] == lev
                cur = w[m].sum() / tot
                if cur > 0:
                    w[m] *= share / cur
        g = np.clip(w / w0, G_LOW, G_HIGH)
        w = w0 * g
        if np.max(np.abs(w - w_prev) / w_prev) < tol:
            break
    return w, it + 1


def main():
    resp = pd.read_csv(RAW / 'atus' / 'memphis_msa_atusresp_pooled_2021_2025.csv')
    act = pd.read_csv(RAW / 'atus' / 'memphis_msa_atusact_pooled_2021_2025.csv')

    # ---- 受访者特征
    r = pd.DataFrame({
        'TUCASEID': resp.TUCASEID, 'year': resp.TUYEAR, 'month': resp.TUMONTH,
        'state_fips': resp.GESTFIPS, 'age': resp.PRTAGE,
        'sex': resp.PESEX.map({1: 'Male', 2: 'Female'}),
        'hh_size': resp.TRNUMHOU, 'alone_min': resp.TRTALONE, 'disabled': (resp.TUDIS == 1).astype(int),
        'labor_status': resp.TELFS, 'diary_day': resp.TUDIARYDAY, 'holiday': resp.TRHOLIDAY,
    })
    # BLS 惯例：周末与法定节假日合并为"周末/节假日"
    r['day_type'] = np.where(r.diary_day.isin([1, 7]) | (r.holiday == 1), 'weekend', 'weekday')
    r['age3'] = pd.cut(r.age, AGE_BINS, labels=AGE_LABELS).astype(str)
    r['lives_alone'] = np.where(r.hh_size == 1, 'alone', 'not_alone')
    r['sex_age'] = r.sex + '_' + r.age3
    r['w_base'] = resp.TUFINLWGT / 5.0                # 5 年合池

    # ---- 目标
    pop15, sex_t, age_t, alone_t, sexage = shelby_targets()
    sexage_t = (sexage / sexage.sum())
    sexage_t = {f'{s}_{a}': v for (s, a), v in sexage_t.items()}
    day_t = (r.groupby('day_type').w_base.sum() / r.w_base.sum()).to_dict()   # 保持 ATUS 原有的日类型结构
    margins = [('sex_age', sexage_t), ('lives_alone', {'alone': alone_t, 'not_alone': 1 - alone_t}), ('day_type', day_t)]

    w_raw, iters = rake(r, r.w_base.values.astype(float), margins)
    r['w_shelby'] = w_raw / w_raw.sum() * pop15       # 权重总和 = Shelby 15+ 人口，便于直接放大
    r['w_base_scaled'] = r.w_base / r.w_base.sum() * pop15
    r['g_factor'] = (r.w_shelby / r.w_base_scaled).round(4)

    # ---- 边际核对表
    rows = []
    for col, tgt in margins:
        for lev, share in tgt.items():
            m = r[col] == lev
            rows.append({'margin': col, 'level': lev, 'n': int(m.sum()), 'shelby_target': round(share, 4),
                         'atus_before': round(r.w_base[m].sum() / r.w_base.sum(), 4),
                         'atus_after': round(r.w_shelby[m].sum() / r.w_shelby.sum(), 4)})
    for col in ['sex', 'age3', 'state_fips']:
        for lev in sorted(r[col].unique()):
            m = r[col] == lev
            tgt = sex_t.get(lev) if col == 'sex' else age_t.get(lev) if col == 'age3' else (1.0 if lev == 47 else 0.0)
            rows.append({'margin': col + ('(参考)' if col == 'state_fips' else '(由 sex_age 推得)'), 'level': lev, 'n': int(m.sum()),
                         'shelby_target': round(tgt, 4) if tgt is not None else None,
                         'atus_before': round(r.w_base[m].sum() / r.w_base.sum(), 4),
                         'atus_after': round(r.w_shelby[m].sum() / r.w_shelby.sum(), 4)})
    marg = pd.DataFrame(rows)
    marg.to_csv(OUT_T / 'M2_weighting_margins.csv', index=False, encoding='utf-8-sig')

    summ = pd.DataFrame([
        {'item': 'Shelby 15+ 人口（ACS 2020–2024, B01001）', 'value': int(pop15)},
        {'item': '样本量 n', 'value': len(r)},
        {'item': '有效样本量 n_eff（校准前）', 'value': round(n_eff(r.w_base), 1)},
        {'item': '有效样本量 n_eff（校准后）', 'value': round(n_eff(r.w_shelby), 1)},
        {'item': '调整系数 g 最小 / 中位 / 最大', 'value': f'{r.g_factor.min():.2f} / {r.g_factor.median():.2f} / {r.g_factor.max():.2f}'},
        {'item': f'触及截断上下限 [{G_LOW}, {G_HIGH}] 的样本数', 'value': int(((r.g_factor <= G_LOW + 1e-3) | (r.g_factor >= G_HIGH - 1e-3)).sum())},
        {'item': 'raking 迭代次数', 'value': iters},
        {'item': '独居目标（ACS B09021，18+ 住户人口）', 'value': round(alone_t, 4)},
    ])
    summ.to_csv(OUT_T / 'M2_weighting_summary.csv', index=False, encoding='utf-8-sig')
    r.to_csv(PROC / 'atus_respondents_weighted.csv', index=False, encoding='utf-8-sig')

    # ---- 活动片段：钟表时间、居家、分类
    act = act.sort_values(['TUCASEID', 'TUACTIVITY_N']).copy()
    act['offset'] = act.groupby('TUCASEID').TUACTDUR24.cumsum() - act.TUACTDUR24
    assert (act.groupby('TUCASEID').TUACTDUR24.sum() == 1440).all(), '存在日记未闭合 1440 分钟'
    ep = pd.DataFrame({
        'TUCASEID': act.TUCASEID, 'seq': act.TUACTIVITY_N, 'trcode': act.TRCODE.astype(int), 'tewhere': act.TEWHERE,
        'start_offset': act.offset.astype(int), 'dur': act.TUACTDUR24.astype(int),
    })
    ep['start_clock'] = (DIARY_START_MIN + ep.start_offset) % 1440
    ep['home'] = [is_home(c, w) for c, w in zip(ep.trcode, ep.tewhere)]
    ep['category'] = [map_category(c, h) for c, h in zip(ep.trcode, ep.home)]
    ep['enduse_group'] = [map_enduse_group(c, h) for c, h in zip(ep.trcode, ep.home)]
    ep.to_csv(PROC / 'atus_episodes.csv', index=False, encoding='utf-8-sig')

    print(summ.to_string(index=False))
    print(marg.to_string(index=False))


if __name__ == '__main__':
    main()
