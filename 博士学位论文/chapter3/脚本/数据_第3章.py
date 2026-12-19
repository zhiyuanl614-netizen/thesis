# -*- coding: utf-8 -*-
"""第3章重绘图件的数据加载与公共断言

所有数值一律从 chapter3/结果/ 现算，不抄图面数字；断言与
`第3章数值冻结核算.py`（28 项冻结值）保持一致，图与正文因此不可能漂移。
"""
import json
import lzma
import pathlib

import pandas as pd

R = pathlib.Path(__file__).resolve().parents[1]          # chapter3/
RES = R / '结果'
OUT = R / '图件'

# 正文冻结值（第3章）
FROZEN = dict(
    p_mw=60.969, ens_mwh=18.886, peak_unserved_mw=60.969,
    buffer_min=253.84, heat_min=2.42, shed_min=39.00,
    boundary_s=15230.7, trip_s=15376.0, boundary_to_trip_s=145.3,
    pb_warn_s=121.9, pb_trip14_s=144.6, a1_min=203.08,
    level_max=3.500, level_min=0.998, qcw_max=0.931,
    tin_min=22.83, tin_max=24.40, tsat_min=36.81, tsat_max=54.08,
    pb_min=6.21, pb_max=15.07,
)


def trajectory():
    """冷端主案例逐秒轨迹（1 s 步长，含跳机前 15377 点）。"""
    d = json.loads(lzma.open(RES / 'IEEE30_DCOPF/ieee30_selected_run.json.xz', 'rt').read())
    tr = d['passive_dc']['trajectory']
    df = pd.DataFrame({k: tr[k] for k in (
        'time_s', 'water_level_m', 'qcw_frac', 'tin_c', 'tsat_c', 'pb_kpa', 'p_mw')})
    info = dict(trip_s=d['passive_dc']['trip_s'], ens_mwh=d['passive_dc']['ens_mwh'],
                peak_unserved_mw=d['passive_dc']['peak_unserved_mw'],
                demand_mw=tr['demand_mw'])
    # p_all_mw 为逐机组的出力列表，顺序同 case30.m 的 gen 行：节点 1、2、22、27、23、13
    gens = pd.DataFrame(tr['p_all_mw'], columns=['p_g1', 'p_g2', 'p_g22', 'p_g27', 'p_g23', 'p_g13'])
    extra = pd.concat([pd.DataFrame({'time_s': tr['power_time_s'], 'shed_mw': tr['load_shed_mw']}),
                       gens], axis=1)
    extra['p_all_mw'] = gens.sum(axis=1)
    info['gen_order'] = [1, 2, 22, 27, 23, 13]
    return df, info, extra


def info_side():
    d = json.loads((RES / '信息侧级联/信息侧仿真结果.json').read_text(encoding='utf-8'))
    return d


def sensitivity():
    return json.loads((RES / '冷端参数敏感性/汇总.json').read_text(encoding='utf-8'))['cases']['IEEE30']


def xlsx_main():
    return pd.read_excel(RES / '主案例_逐秒时序数据.xlsx', sheet_name='逐秒时序')


def close(a, b, tol):
    return abs(a - b) <= tol
