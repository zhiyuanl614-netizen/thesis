#!/usr/bin/env python3
"""由主结果导出 IEEE30 被动机理逐秒时序数据（xlsx）。

仅包含被动响应与跳机后网络再调度的逐秒数据，不含任何主动策略列。
"""
from pathlib import Path
import json
import lzma
import numpy as np
from openpyxl import Workbook

R = Path(__file__).resolve().parents[2]


def main():
    run = json.loads(lzma.open(R / '结果/IEEE30_DCOPF/ieee30_selected_run.json.xz', 'rt', encoding='utf8').read())
    passive = run['passive_dc']
    tr = passive['trajectory']
    t_full = np.asarray(tr['power_time_s'], float)
    n = len(t_full)
    p_all = np.asarray(tr['p_all_mw'], float)
    shed = np.asarray(tr['load_shed_mw'], float)
    affected = int(tr['affected_index'])
    t_cold = np.asarray(tr['time_s'], float)

    def col_cold(key):
        v = np.asarray(tr[key], float)
        out = np.full(n, np.nan)
        out[:len(v)] = v
        return out

    ens_cum = np.cumsum(shed) / 3600.
    cold_cols = {key: col_cold(key) for key in ('water_m3', 'water_level_m', 'qcw_frac', 'tin_c', 'tsat_c', 'pb_kpa', 'p_cap_mw', 'loss_m3s')}
    rows = []
    for i in range(n):
        row = [
            int(t_full[i]),
            round(float(shed[i]), 6),
            round(float(ens_cum[i]), 9),
            round(float(p_all[i, affected]), 6),
            round(float(p_all[i].sum() - p_all[i, affected]), 6),
        ]
        for key, digits in (('water_m3', 4), ('water_level_m', 6), ('qcw_frac', 8), ('tin_c', 6),
                            ('tsat_c', 6), ('pb_kpa', 6), ('p_cap_mw', 6), ('loss_m3s', 8)):
            v = cold_cols[key][i]
            row.append(None if np.isnan(v) else round(float(v), digits))
        rows.append(row)
    headers = ['时间_s', '未供电功率_MW', '累计ENS_MWh', '受影响机组_MW', '其余机组合计_MW', '水池水量_m3',
               '水位_m', '循环水流量分数', '凝汽器入口水温_℃', '饱和水温_℃', '背压_kPa', '机组可用出力_MW', '耗水率_m3_s']
    wb = Workbook()
    ws0 = wb.active
    ws0.title = '说明与校验'
    notes = [
        ('项目', '说明'),
        ('内容', 'IEEE30 冷却水补水中断被动机理逐秒时序数据（含跳机后 DC-OPF 再调度）'),
        ('时域', f'{int(t_full[0])}–{int(t_full[-1])} s（1 s 步长）'),
        ('跳机时刻', f"{passive['trip_s']} s（{tr['stop_reason']}）"),
        ('受影响机组', f"bus 2，额定 {run['case_setup']['p_rated_mw']:.0f} MW，初始出力 {tr['p_mw'][0]:.3f} MW"),
        ('水池', f"面积 {run['case_setup']['basin_area_m2']:.0f} m²，正常水位/低水位边界 {run['case_setup']['normal_level_m']:.1f}/{run['case_setup']['trip_level_m']:.1f} m"),
        ('范围', '仅被动机理响应；不含预警与主动调度策略'),
        ('来源', '结果/IEEE30_DCOPF/ieee30_selected_run.json.xz（恢复主结果.py 可解出原始 JSON）'),
    ]
    for r in notes:
        ws0.append(r)
    ws1 = wb.create_sheet('逐秒时序')
    ws1.append(headers)
    for r in rows:
        ws1.append(r)
    out = R / '结果/主案例_逐秒时序数据.xlsx'
    wb.save(out)
    print('Saved', out, f'{len(rows)} 行')


if __name__ == '__main__':
    main()
