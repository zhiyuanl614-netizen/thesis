"""14_zhang2024_comparison.py —— 与 Zhang et al. (2024, Energy Build 304:113854，稿中文献 [29]) 的耗电量对照。

做法：把 [29] 的“房间法”原样套用到本研究 176 份 Memphis MSA 日志上，与 [29] 的英国结果、本研究能量标定法、
Table 9 额定功率法（[30]，04_validate.table9_power）逐人对比。

[29] 房间法（Section 3.5、Table 2、Table 4）：
  · 活动 → 房间（Table 2）：睡眠 → 卧室；进餐 → 厨房（含餐厅）；个人护理 → 卫生间；运动与户外、出行 → 户外；
    其余（工作、学习、家务与照料、志愿、社交娱乐、爱好与电脑、大众传媒）→ 起居室。
    正文另写“工作与学习 → 卧室”，与 Table 2 不一致，作敏感性（variant = text）。
  · 房间有人时，功率 = 该房间 Table 4 全部电器的算术平均：厨房 20 种 734.2 W、卫生间 10 种 1,086.2 W、
    起居室 15 种 80.5 W；卧室只计两个充电器 20 W。户外 0。
  · E = P_room × 在室时长（式 9），按个人逐日求和。
[29] 的英国结果取工作日、各组随机 120 份日志（Fig. 12，“actual” = 直接用 TUS 日志）。

输出：outputs/tables/M4_zhang2024_comparison.csv（分组汇总）、M4_zhang2024_by_room.csv（分房间时长与电量）
"""
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
from common import PROC, OUT_T

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('val', HERE / '04_validate.py')

KITCHEN = [1000, 20, 1500, 1200, 2150, 400, 1000, 1400, 1000, 800, 700, 700, 200, 700, 160, 650, 850, 100, 70, 83]
BATHROOM = [60, 5400, 1500, 15, 12, 1250, 1200, 75, 200, 1150]
LIVING = [3, 450, 25, 100, 20, 5, 3, 95, 50, 5, 200, 27, 85, 100, 40]
P_ROOM = {'kitchen': np.mean(KITCHEN), 'bathroom': np.mean(BATHROOM), 'living': np.mean(LIVING),
          'bedroom': 20.0, 'outdoor': 0.0}

# [29] Fig. 12（工作日，kWh/人·日）：(actual 中位数, actual 范围, stochastic 中位数, stochastic 范围)
UK = {'15-64': (2.81, '0–7.36', 2.61, '0–4.93'), '65+': (4.09, '0–8.04', 3.60, '0.87–5.65')}


def room(trcode, home, variant='table2'):
    if not home:
        return 'outdoor'
    s = str(int(trcode)).zfill(6)
    if s[:4] == '0101':
        return 'bedroom'                       # 睡眠（含失眠）
    if s[:2] == '01':
        return 'bathroom'                      # 个人护理（洗漱、穿衣、自我照护、私人活动）
    if s[:4] == '1101':
        return 'kitchen'                       # 进餐
    if s[:2] in ('13', '18'):
        return 'outdoor'                       # 运动与户外、出行
    if variant == 'text' and s[:2] in ('05', '06'):
        return 'bedroom'
    return 'living'


def wq(x, w, q):
    o = np.argsort(x); x, w = x[o], w[o]
    c = np.cumsum(w) / w.sum()
    return float(np.interp(q, c, x))


def main():
    val = importlib.util.module_from_spec(spec); spec.loader.exec_module(val)
    resp = pd.read_csv(PROC / 'atus_respondents_weighted.csv')
    ep = pd.read_csv(PROC / 'atus_episodes.csv')
    ind = pd.read_csv(OUT_T / 'M3_individual_daily.csv')[['TUCASEID', 'kwh_core_total']]

    rows_room = []
    for variant in ('table2', 'text'):
        ep['room'] = [room(t, h, variant) for t, h in zip(ep.trcode, ep.home)]
        ep['kwh_' + variant] = ep.dur / 60 * ep.room.map(P_ROOM) / 1000
        if variant == 'table2':
            g = ep.merge(resp[['TUCASEID', 'w_shelby', 'day_type']], on='TUCASEID')
            for dt, gg in [('weekday', g[g.day_type == 'weekday']), ('all_days', g)]:
                W = resp.loc[resp.day_type == 'weekday', 'w_shelby'].sum() if dt == 'weekday' else resp.w_shelby.sum()
                for rm, x in gg.groupby('room'):
                    rows_room.append({'day_type': dt, 'room': rm, 'P_room_W': round(P_ROOM[rm], 1),
                                      'min_per_person_day': round((x.dur * x.w_shelby).sum() / W, 1),
                                      'kwh_per_person_day': round((x.kwh_table2 * x.w_shelby).sum() / W, 3)})
    per = ep.groupby('TUCASEID')[['kwh_table2', 'kwh_text']].sum().reset_index()
    t9 = ep.assign(k=[val.table9_power(t, h) * d / 60 / 1000 for t, h, d in zip(ep.trcode, ep.home, ep.dur)])
    per = per.merge(t9.groupby('TUCASEID').k.sum().rename('kwh_table9').reset_index(), on='TUCASEID')
    d = resp[['TUCASEID', 'age', 'day_type', 'w_shelby']].merge(per, on='TUCASEID').merge(ind, on='TUCASEID')
    d['grp'] = np.where(d.age >= 65, '65+', '15-64')

    out = []
    for dt in ('weekday', 'all_days'):
        for grp in ('15-64', '65+', 'all 15+'):
            s = d[(d.day_type == 'weekday') if dt == 'weekday' else slice(None)]
            s = s if grp == 'all 15+' else s[s.grp == grp]
            for col, lab in [('kwh_table2', 'Zhang [29] room method on Memphis diaries (Table 2 mapping)'),
                             ('kwh_text', 'Zhang [29] room method, work/study in bedroom (text mapping)'),
                             ('kwh_table9', 'Table 9 rated-power method [30]'),
                             ('kwh_core_total', 'This study, energy-calibrated core layer')]:
                x, w = s[col].values, s.w_shelby.values
                out.append({'day_type': dt, 'group': grp, 'method': lab, 'n_diaries': len(s),
                            'median_unweighted': round(float(np.median(x)), 2),
                            'min': round(float(x.min()), 2), 'max': round(float(x.max()), 2),
                            'p25_unweighted': round(float(np.percentile(x, 25)), 2),
                            'p75_unweighted': round(float(np.percentile(x, 75)), 2),
                            'median_weighted': round(wq(x, w, 0.5), 2),
                            'mean_weighted': round(float(np.average(x, weights=w)), 2)})
            if dt == 'weekday' and grp in UK:
                a, ar, st, sr = UK[grp]
                out.append({'day_type': dt, 'group': grp, 'method': 'Zhang [29] UK TUS, actual diaries (Fig. 12)',
                            'n_diaries': 120, 'median_unweighted': a, 'min': float(ar.split('–')[0]),
                            'max': float(ar.split('–')[1])})
                out.append({'day_type': dt, 'group': grp, 'method': 'Zhang [29] UK TUS, stochastic model (Fig. 12)',
                            'n_diaries': 120, 'median_unweighted': st, 'min': float(sr.split('–')[0]),
                            'max': float(sr.split('–')[1])})
    pd.DataFrame(out).to_csv(OUT_T / 'M4_zhang2024_comparison.csv', index=False, encoding='utf-8-sig')
    pd.DataFrame(rows_room).to_csv(OUT_T / 'M4_zhang2024_by_room.csv', index=False, encoding='utf-8-sig')
    print(pd.DataFrame(out).to_string())
    print(pd.DataFrame(rows_room).to_string())


if __name__ == '__main__':
    main()
