#!/usr/bin/env python3
"""IEEE30 冷端闭合核验：复算凝汽器能量闭合与被动回放能量残差。

不修改模型、主程序与所选结果；仅针对被动机理回放做独立核验。
"""
from pathlib import Path
import importlib.util
import sys
import json
import numpy as np

R = Path(__file__).resolve().parents[2]


def load(path, name):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


def main():
    primary = load(R / '脚本/IEEE30/IEEE30_主程序.py', 'closure_primary')
    primary.CASE_PATH = R / 'data/IEEE30/case30.m'
    primary.GRID = primary.load_case()
    base = primary.load_base_module()
    sy, m, cold, engine, pmin = base.case_data('ieee30')
    qd = cold.heat_reject_mw_th(m); rd = cold.design_delta_t_c(m); ntu = cold.tower_design_ntu(m)
    ua = cold.condenser_ua_design_mw_per_k(m)
    W, G = cold.condenser_exchange(m, m.qcw_design_m3s, clean_design=True)
    Cc = m.condenser_tau_s * G
    out = {'reference': {'P_rated_MW': m.p_rated_mw, 'q_design_m3s': m.qcw_design_m3s,
                         'Qcond_design_MWth': qd, 'design_range_K': rd, 'design_NTU': ntu,
                         'UA_design_MW_per_K': ua, 'W_design_MW_per_K': W, 'G_design_MW_per_K': G,
                         'Cc_MJ_per_K': Cc}}
    # 被动回放：故障前出力保持恒定，直至保护跳机。
    power = np.full(18001, sy.P0[sy.F])
    run = base.replay(engine, m, sy, power, 18001, 18000)
    real_trip = None if run.t_trip_h is None else round(run.t_trip_h * 3600)
    out['passive'] = {'event_s': real_trip, 'mechanism': run.mechanism,
                      'max_step_cond_energy_residual_MJ': run.max_energy_residual_mj,
                      'min_volume_m3': min(run.volume_m3),
                      'capability_violation_steps': run.notes['capability_violation_count'],
                      'max_power_shortfall_MW': run.notes['max_power_shortfall_mw']}
    # 零流量时实现置 G=0；解析凝汽器试验使用正蓄热。
    zW, zG = cold.condenser_exchange(m, 0.)
    new, removed, resid = cold.advance_condenser(40., 25., 100., zG, Cc, 1.)
    out['zero_flow_test'] = {'W': zW, 'G': zG, 'Tsat_old_C': 40., 'Tsat_new_C': new,
                             'heat_input_MW': 100., 'removed_MW': removed, 'residual_MJ': resid,
                             'expected_Tsat_C': 40. + 100. / Cc}
    print('IEEE30', json.dumps(out, ensure_ascii=False), flush=True)
    (R / '结果/冷端闭合核验.json').write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    main()
