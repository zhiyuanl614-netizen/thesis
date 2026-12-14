#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IEEE30 冷却水中断主仿真：冷端运行机理被动响应 + 跳机后网络直流再调度。

本章仅开展运行机理建模与仿真：导入聚合冷端机理模型，进行被动响应物理回放；
保护跳机后，对受影响机组置零，在节点直流最优潮流（DC-OPF）约束下对健康机组
进行紧急再调度，以最小化未供电量（ENS）。不包含预警与主动调度策略。

IEEE30 数据从项目根目录 data/IEEE30/case30.m 读取。
"""
from __future__ import annotations
import argparse
import importlib.util
import json
import math
import re
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

ROOT = Path(__file__).resolve().parents[2]
BASE_PATH = ROOT / '脚本' / 'IEEE30' / 'IEEE30_冷却水仿真_aggregate_backup.py'
CASE_PATH = ROOT / 'data' / 'IEEE30' / 'case30.m'

# 跳机后网络再调度的机组成本权重（相对缺供成本 c_shed=1 的最大归一化权重）。
DEFAULT_COST_RATIO = 0.45


def load_case():
    text = CASE_PATH.read_text(encoding='utf-8')
    def get(name):
        m = re.search(r'mpc\.' + name + r'\s*=\s*\[(.*?)\];', text, re.S)
        if not m: raise ValueError(f'MATPOWER case missing {name}')
        return np.asarray([[float(x) for x in row.split('%', 1)[0].strip().rstrip(';').split()]
                           for row in m.group(1).splitlines() if row.split('%', 1)[0].strip()], float)
    bus, gen, branch = get('bus'), get('gen'), get('branch')
    base = float(re.search(r'mpc\.baseMVA\s*=\s*([\d.eE+-]+)', text).group(1))
    ids = {int(v): i for i, v in enumerate(bus[:, 0])}
    nb, ng, nl = len(bus), len(gen), len(branch)
    inc = np.zeros((nb, nl)); fb = np.empty(nl, int); tb = np.empty(nl, int)
    bval = np.zeros(nl); shift = np.deg2rad(branch[:, 9]); status = branch[:, 10] != 0
    taps = branch[:, 8].copy(); taps[taps == 0] = 1.
    for l, row in enumerate(branch):
        fb[l] = ids[int(row[0])]; tb[l] = ids[int(row[1])]
        inc[fb[l], l] = 1.; inc[tb[l], l] = -1.
        if status[l]:
            if abs(row[3]) < 1e-12: raise ValueError(f'zero x on branch {l}')
            bval[l] = base / (row[3] * taps[l])
    rate = branch[:, 5].copy()
    if np.any(rate[status] <= 0): raise ValueError('active line missing positive rateA')
    gb = np.asarray([ids[int(v)] for v in gen[:, 0]], int)
    return SimpleNamespace(bus=bus, gen=gen, branch=branch, nb=nb, ng=ng, nl=nl, base=base,
        ids=ids, inc=inc, fb=fb, tb=tb, bval=bval, shift=shift, status=status, rate=rate, gb=gb,
        pd=bus[:, 2].copy(), ref=int(np.flatnonzero(bus[:, 1] == 3)[0]))

GRID = load_case()
DC_CHECKS = []


def load_base_module():
    spec = importlib.util.spec_from_file_location('ieee30_cooling_aggregate_base', BASE_PATH)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod


def passive_dc(base, T, step, rho=DEFAULT_COST_RATIO):
    """Passive mechanism run with DC-feasible emergency redispatch after the physical trip.

    Until the cold-end protection event, generators remain at the base schedule.
    At the trip instant the affected unit is forced to zero and healthy units are
    held at their pre-trip outputs; subsequent healthy ramp-up is optimized to
    minimize ENS subject to DC network and thermal limits.
    """
    sy, model, cold, engine, pmin = base.case_data('ieee30')
    cgen = float(rho) * sy.normalized_mc
    schedule = np.broadcast_to(sy.P0, (T + 1, sy.N)).copy()
    cold_run = base.replay(engine, model, sy, schedule[:, sy.F], T + 1, T)
    if cold_run.t_trip_h is None: raise RuntimeError('passive case has no protection trip in horizon')
    trip = int(round(cold_run.t_trip_h * 3600))
    if trip <= 0 or trip >= T: raise RuntimeError(f'passive trip outside horizon: {trip}')
    # Post-trip event grid; timestep immediately at trip captures instantaneous loss.
    times = np.asarray(sorted(set([trip] + list(range(trip + step, T, step)) + [T])), int)
    K = len(times); g = GRID; ng, nb, nl = g.ng, g.nb, g.nl
    if K < 2: raise RuntimeError('post-trip horizon too short')
    pgid = np.arange(K * ng).reshape(K, ng); sid = pgid.size + np.arange(K * nb).reshape(K, nb)
    tid = pgid.size + sid.size + np.arange(K * nb).reshape(K, nb)
    fid = pgid.size + sid.size + tid.size + np.arange(K * nl).reshape(K, nl); nv = pgid.size + sid.size + tid.size + fid.size
    weights = np.zeros(K)
    for k, dt in enumerate(np.diff(times)):
        weights[k] += (dt + 1) / 2.; weights[k + 1] += (dt - 1) / 2.
    c = np.zeros(nv); c[pgid.ravel()] = np.repeat(weights, ng) * np.tile(cgen, K) / 3600.
    c[sid.ravel()] = np.repeat(weights, nb) * sy.c_shed / 3600.
    # DC equalities at every post-event knot.
    er = []; ec = []; ev = []; beq = []; row = 0
    for k in range(K):
        for n in range(nb):
            for i in np.flatnonzero(g.gb == n): er.append(row); ec.append(pgid[k, i]); ev.append(1.)
            er.append(row); ec.append(sid[k, n]); ev.append(1.)
            for l in np.flatnonzero(g.inc[n]): er.append(row); ec.append(fid[k, l]); ev.append(-g.inc[n, l])
            beq.append(g.pd[n]); row += 1
        for l in range(nl):
            er.append(row); ec.append(fid[k, l]); ev.append(1.)
            if g.status[l]:
                er.extend([row, row]); ec.extend([tid[k, g.fb[l]], tid[k, g.tb[l]]]); ev.extend([-g.bval[l], g.bval[l]])
                beq.append(-g.bval[l] * g.shift[l])
            else: beq.append(0.)
            row += 1
    Aeq = coo_matrix((ev, (er, ec)), shape=(row, nv)).tocsr()
    # Healthy units are fixed through the instantaneous trip at t_trip.
    bounds = []
    for k in range(K):
        for i in range(ng):
            if i == sy.F: bounds.append((0., 0.))
            elif k == 0: bounds.append((float(sy.P0[i]), float(sy.P0[i])))
            else: bounds.append((0., float(sy.PMAX[i])))
    bounds += [(0., float(g.pd[n])) for k in range(K) for n in range(nb)]
    bounds += [((0., 0.) if n == g.ref else (-math.pi, math.pi)) for k in range(K) for n in range(nb)]
    bounds += [((-float(g.rate[l]), float(g.rate[l])) if g.status[l] else (0., 0.)) for k in range(K) for l in range(nl)]
    # Healthy ramp-up only after the trip instant.
    ar = []; ac = []; av = []; bub = []; rr = 0
    for k in range(1, K):
        dt = times[k] - times[k - 1]
        for i in range(ng):
            if i == sy.F: continue
            ar.extend([rr, rr]); ac.extend([pgid[k, i], pgid[k - 1, i]]); av.extend([1., -1.]); bub.append(float(sy.RU[i] * dt)); rr += 1
            ar.extend([rr, rr]); ac.extend([pgid[k, i], pgid[k - 1, i]]); av.extend([-1., 1.]); bub.append(0.); rr += 1
    Aub = coo_matrix((av, (ar, ac)), shape=(rr, nv)).tocsr()
    res = linprog(c, A_eq=Aeq, b_eq=np.asarray(beq), A_ub=Aub, b_ub=np.asarray(bub), bounds=bounds, method='highs')
    if not res.success: raise RuntimeError(f'passive post-trip DC-OPF failed: {res.message}')
    pg = res.x[pgid]; shed = res.x[sid]; th = res.x[tid]; flow = res.x[fid]
    sec = np.arange(trip, T + 1); p = np.empty((len(sec), ng)); s = np.zeros((len(sec), nb)); theta = np.zeros((len(sec), nb)); fl = np.zeros((len(sec), nl))
    for i in range(ng): p[:, i] = np.interp(sec, times, pg[:, i])
    for i in range(nb): s[:, i] = np.interp(sec, times, shed[:, i]); theta[:, i] = np.interp(sec, times, th[:, i])
    for i in range(nl): fl[:, i] = np.interp(sec, times, flow[:, i])
    # Include the event instant and every second through T-1 in metrics.
    ens = float(s[:-1].sum() / 3600.); peak = float(s[:-1].sum(axis=1).max())
    nodal = np.zeros((len(sec), nb))
    for i in range(ng): nodal[:, g.gb[i]] += p[:, i]
    nodal -= g.pd[None, :] - s; nodal -= fl @ g.inc.T
    dcflow = g.bval[None, :] * (theta[:, g.fb] - theta[:, g.tb] - g.shift[None, :]); dcflow[:, ~g.status] = 0.
    bal = float(np.max(np.abs(nodal))); dc = float(np.max(np.abs(dcflow - fl)))
    lim = float(max(0., np.max(np.abs(fl[:, g.status]) - g.rate[g.status])))
    if max(bal, dc, lim) > 2e-5: raise RuntimeError(f'passive DC trajectory validation failed: {bal}, {dc}, {lim}')
    # ramp checks across interpolated second-by-second trajectory
    healthy = np.arange(ng) != sy.F; dp = np.diff(p, axis=0)
    if np.max(dp[:, healthy] - sy.RU[healthy]) > 2e-5 or np.min(dp[:, healthy]) < -2e-5:
        raise RuntimeError('passive healthy ramp validation failed')
    p_full = np.broadcast_to(sy.P0, (T + 1, ng)).copy(); p_full[trip:] = p
    shed_full = np.zeros(T + 1); shed_full[trip:] = s.sum(axis=1)
    trajectory = {'time_s': np.asarray(cold_run.t_s, dtype=float),
        'water_m3': np.asarray(cold_run.volume_m3, dtype=float),
        'water_level_m': np.asarray(cold_run.level_m, dtype=float),
        'qcw_frac': np.asarray(cold_run.qcw_frac, dtype=float),
        'tin_c': np.asarray(cold_run.tin_c, dtype=float),
        'tsat_c': np.asarray(cold_run.tsat_c, dtype=float),
        'pb_kpa': np.asarray(cold_run.pb_kpa, dtype=float),
        'p_mw': np.asarray(cold_run.p_mw, dtype=float),
        'p_cap_mw': np.asarray(cold_run.p_cap_mw, dtype=float),
        'loss_m3s': np.asarray(cold_run.loss_m3s, dtype=float),
        'p_all_mw': p_full, 'power_time_s': np.arange(T + 1, dtype=float),
        'load_shed_mw': shed_full, 'shed_time_s': np.arange(T + 1, dtype=float),
        'demand_mw': float(g.pd.sum()), 'affected_index': int(sy.F),
        'pmin_mw': float(pmin), 'trip_s': trip, 'stop_reason': 'backpressure_protection'}
    return {'trip_s': trip, 'ens_mwh': ens, 'peak_unserved_mw': peak,
        'max_nodal_residual_mw': bal, 'max_dc_equation_residual_mw': dc,
        'max_line_limit_violation_mw': lim,
        'basin_area_m2': float(model.basin_area_m2),
        'normal_level_m': float(model.basin_level_normal_m),
        'trip_level_m': float(model.basin_level_trip_m),
        'p_rated_mw': float(model.p_rated_mw),
        'max_line_utilization': float(np.max(np.abs(fl[:, g.status]) / g.rate[g.status])),
        'shed_at_trip_mw': float(s[0].sum()), 'post_trip_knot_count': K,
        'trajectory': trajectory}


def save_run(passive, args):
    out = ROOT / '结果' / 'IEEE30_DCOPF'; out.mkdir(parents=True, exist_ok=True)
    payload = {'case': 'IEEE30', 'T_s': args.duration_s, 'LP_step_s': args.step_s,
      'cost_ratio': args.rho,
      'network': {'buses': GRID.nb, 'generators': GRID.ng, 'branches': GRID.nl},
      'case_setup': {'basin_area_m2': passive['basin_area_m2'],
                     'normal_level_m': passive['normal_level_m'],
                     'trip_level_m': passive['trip_level_m'],
                     'p_rated_mw': passive['p_rated_mw']},
      'passive_dc': passive,
      'qualification': 'DC-OPF IEEE30 case with the manuscript cooling-water mechanism model; passive response only.'}
    (out / 'ieee30_selected_run.json').write_text(json.dumps(payload, indent=2, ensure_ascii=False,
       default=lambda x: x.tolist() if isinstance(x, np.ndarray) else (x.item() if hasattr(x, 'item') else str(x))) + '\n', encoding='utf-8')


def main():
    ap = argparse.ArgumentParser(description='IEEE30 冷却水中断被动机理仿真 + 跳机后 DC-OPF 再调度')
    ap.add_argument('--duration-s', type=int, default=18000)
    ap.add_argument('--step-s', type=int, default=60)
    ap.add_argument('--rho', type=float, default=DEFAULT_COST_RATIO,
                   help='跳机后再调度的机组成本相对权重（相对缺供成本 c_shed=1）')
    args = ap.parse_args()
    if args.duration_s < 2 or args.step_s < 1: ap.error('invalid duration/step')
    base = load_base_module()
    passive = passive_dc(base, args.duration_s, args.step_s, args.rho)
    save_run(passive, args)
    print('IEEE30 冷却水中断被动机理仿真')
    print(f'T={args.duration_s}s, step={args.step_s}s, cost ratio={args.rho:g}')
    print(f'network: {GRID.nb} buses, {GRID.ng} generators, {GRID.nl} branches')
    print(f'trip={passive["trip_s"]} s; ENS={passive["ens_mwh"]:.6f} MWh; peak unmet={passive["peak_unserved_mw"]:.6f} MW')
    print(f'max nodal residual={passive["max_nodal_residual_mw"]:.3e} MW; '
          f'max DC residual={passive["max_dc_equation_residual_mw"]:.3e} MW; '
          f'max line violation={passive["max_line_limit_violation_mw"]:.3e} MW')
    print('Saved:', ROOT / '结果' / 'IEEE30_DCOPF' / 'ieee30_selected_run.json')

if __name__ == '__main__':
    main()
