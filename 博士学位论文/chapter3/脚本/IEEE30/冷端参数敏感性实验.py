#!/usr/bin/env python3
"""IEEE30 冷端参数单因素（OAT）机理敏感性实验。只做被动机理仿真，不运行任何策略。

对集水池面积、浓缩倍数、泵/凝汽器/冷却塔时间常数与凝汽器清洁度共 14 组设定
（含基线），逐一进行被动响应物理回放与跳机后 DC-OPF 再调度，记录事件时间与
网络结果。不修改基线脚本与主结果。
"""
from pathlib import Path
from dataclasses import replace
import argparse
import importlib.util
import sys
import json
import lzma
import traceback
import numpy as np

R = Path(__file__).resolve().parents[2]
STEP = 60


def load(path, name):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


def plain(x):
    if isinstance(x, np.ndarray): return x.tolist()
    if isinstance(x, np.generic): return x.item()
    raise TypeError(str(type(x)))


def write(path, obj, compressed=False):
    if compressed:
        with lzma.open(path, 'wt', encoding='utf8', preset=6) as f:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':'), default=plain, allow_nan=False)
    else:
        path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=plain, allow_nan=False) + '\n')


def cross(t, v, vmin):
    a = np.flatnonzero(np.asarray(v) <= vmin + 1e-10)
    if not len(a): return None
    i = int(a[0])
    return float(t[i]) if i == 0 or v[i] == v[i - 1] else float(t[i - 1] + (v[i - 1] - vmin) / (v[i - 1] - v[i]) * (t[i] - t[i - 1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--duration-s', type=int, default=18000)
    ap.add_argument('--outdir', default='')
    a = ap.parse_args()
    T = a.duration_s
    outdir = Path(a.outdir) if a.outdir else (R / '结果/冷端参数敏感性' if T == 18000
                                                    else R / f'结果/冷端参数敏感性_{T}秒')
    outdir.mkdir(parents=True, exist_ok=True)
    pri = load(R / '脚本/IEEE30/IEEE30_主程序.py', 'param_primary')
    pri.CASE_PATH = R / 'data/IEEE30/case30.m'
    pri.GRID = pri.load_case()
    base = pri.load_base_module()
    selected = json.loads(lzma.open(R / '结果/IEEE30_DCOPF/ieee30_selected_run.json.xz', 'rt', encoding='utf8').read())
    settings = [('baseline', None, 1.)] + \
        [('area', 'basin_area_m2', x) for x in (.5, .8, 1.2, 1.5)] + \
        [('CoC', 'cycles_of_concentration', x) for x in (2., 6.)] + \
        [(key, field, x) for key, field in [('tau_p', 'pump_tau_s'), ('tau_c', 'condenser_tau_s'), ('tau_T', 'tower_tau_s')] for x in (.5, 1.5)] + \
        [('cleanliness', 'condenser_cleanliness', .85)]
    assert len(settings) == 14
    allres = {'status': 'in_progress',
              'assumptions': f'OAT; T={T}s; physical dt=1s; post-trip DC-OPF knots 60s; passive mechanism only; '
                             'each scenario uses its own cold-end initial equilibrium and passive comparator. '
                             'Capacity clipping or failed witnesses explicitly marked. Full files per scenario.',
              'cases': {}}
    res = allres['cases']['IEEE30'] = []
    orig_case_data = base.case_data
    for n, (factor, field, value) in enumerate(settings):
        label = f'IEEE30_{n:02d}_{factor}_{value:g}'
        e = {'id': label, 'factor': factor, 'field': field, 'setting': value,
             'setting_type': 'absolute' if factor in ('CoC', 'cleanliness') else 'multiplier', 'status': 'in_progress'}
        full = {}
        try:
            def wrapper(case_arg='ieee30', **kw):
                sy, m, cold, eng, pmin = orig_case_data(case_arg)
                if field is not None:
                    old = getattr(m, field)
                    new = value if factor in ('CoC', 'cleanliness') else old * value
                    m = replace(m, **{field: new})
                return sy, m, cold, eng, pmin
            base.case_data = wrapper
            sy, m, cold, eng, pmin = base.case_data('ieee30')
            v0 = cold.basin_v0_m3(m); vmin = cold.basin_vmin_m3(m)
            e['actual_parameter_value'] = None if field is None else getattr(m, field)
            e['v0_m3'] = v0; e['vmin_m3'] = vmin
            initial = cold.steady_state(m, p_setpoint_mw=float(sy.P0[sy.F]))
            e['initial_p_mw'] = float(initial['p_avail_mw'])
            e['initial_backpressure_kPa'] = float(initial['backpressure_kpa'])
            e['initial_shortfall_mw'] = max(0., float(sy.P0[sy.F] - initial['p_avail_mw']))
            sched = np.broadcast_to(sy.P0, (T + 1, sy.N)).copy()
            hold = base.replay(eng, m, sy, sched[:, sy.F], T + 1, T)
            t = np.asarray(hold.t_s); vol = np.asarray(hold.volume_m3)
            bt = cross(t, vol, vmin)
            trip = int(round(hold.t_trip_h * 3600)) if hold.t_trip_h is not None else None
            e['physical'] = {'boundary_s_interpolated': bt, 'trip_s': trip, 'stop_reason': hold.mechanism,
                             'capability_violations': int(hold.notes['capability_violation_count']),
                             'boundary_to_trip_s': (trip - bt) if trip is not None and bt is not None else None}
            full['passive_physical'] = {key: getattr(hold, key) for key in ('t_s', 'volume_m3', 'loss_m3s', 'p_mw', 'p_cap_mw', 'pb_kpa', 'qcw_frac', 'tin_c', 'tsat_c')}
            if e['initial_shortfall_mw'] > 1e-6 or hold.notes['capability_violation_count']:
                e['passive'] = {'status': 'unverified_capability_violation',
                                'count': int(hold.notes['capability_violation_count'])}
            elif trip is not None and 0 < trip < T:
                pa = pri.passive_dc(base, T, STEP)
                full['passive_network_trajectory'] = pa.pop('trajectory')
                e['passive'] = {'status': 'solved', **pa}
            else:
                e['passive'] = {'status': 'no_trip_in_horizon', 'trip_s': trip}
        except Exception as exc:
            e['status'] = 'error'; e['error'] = str(exc); e['traceback'] = traceback.format_exc()
            if factor == 'baseline':
                res.append(e); write(outdir / '汇总.json', allres); raise
        e['status'] = 'completed'
        res.append(e)
        write(outdir / (label + '.json.xz'), full, True)
        write(outdir / '汇总.json', allres)
        print(label, e['status'], 'physical trip', e.get('physical', {}).get('trip_s'),
              'PA', e.get('passive', {}).get('status'),
              'ENS', e.get('passive', {}).get('ens_mwh'), flush=True)
        base.case_data = orig_case_data
    if res[0]['factor'] == 'baseline':
        ref = selected['passive_dc']
        assert res[0]['physical']['trip_s'] == ref['trip_s']
        assert res[0]['passive']['status'] == 'solved'
        msg = 'passive trip matches the selected run'
        if T == selected['T_s']:
            assert abs(res[0]['passive']['ens_mwh'] - ref['ens_mwh']) < 1e-6
            msg += '; ENS matches the selected run within 1e-6 MWh'
        else:
            msg += f'; ENS evaluated over {T} s (selected run horizon is {selected["T_s"]} s), not directly comparable'
        res[0]['baseline_validation'] = msg
    allres['status'] = 'complete'
    write(outdir / '汇总.json', allres)
    print('DONE', flush=True)


if __name__ == '__main__':
    main()
