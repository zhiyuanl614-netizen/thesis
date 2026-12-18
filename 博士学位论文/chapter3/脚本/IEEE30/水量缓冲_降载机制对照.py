#!/usr/bin/env python3
"""水量缓冲—降载机制对照：预设降负荷轨迹下的冷端机理演示（无电网优化、无策略）。

从补水中断时刻起，将受影响机组出力按不同时长线性降至零（保持与降为零两组
中间档），物理回放比较各轨迹下耗水率、水位衰减、背压演化与保护跳机时刻，
展示水量缓冲与降负荷速率之间的机理耦合。降负荷速率为假设设定，非设备标定。
"""
from pathlib import Path
import json
import importlib.util
import lzma
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parents[2]
T = 18000


def load(path, name):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m)
    return m


def main():
    primary = load(R / '脚本/IEEE30/IEEE30_主程序.py', 'mechanism_primary')
    primary.CASE_PATH = R / 'data/IEEE30/case30.m'
    base = primary.load_base_module()
    sy, m, cold, engine, _ = base.case_data('ieee30')
    # 被动基线：求水位到达 1.0 m 保护边界的时刻，作为降载时长的参照。
    hold = base.replay(engine, m, sy, np.full(T + 1, sy.P0[sy.F]), T + 1, T)
    t = np.asarray(hold.t_s); v = np.asarray(hold.volume_m3)
    vmin = float(cold.basin_vmin_m3(m))
    cross_ix = np.flatnonzero(v <= vmin + 1e-10)
    if len(cross_ix):
        z = int(cross_ix[0])
        t_bound = float(t[z]) if z == 0 or v[z] == v[z - 1] else float(t[z - 1] + (v[z - 1] - vmin) / (v[z - 1] - v[z]) * (t[z] - t[z - 1]))
    else:
        t_bound = float(t[-1])
    p0 = float(sy.P0[sy.F])
    times = np.arange(T + 1, dtype=int)
    # 预设轨迹：保持出力；或自中断时刻起在 d 秒内线性降至零。
    cases = {'hold': None, 'fast': 0.5, 'medium': 1.0, 'slow': 2.0}
    rows = {}
    runs = {}
    for label, mult in cases.items():
        duration = None if mult is None else int(round(mult * t_bound))
        planned = T + 1 if duration is None else duration
        desired = np.full(T + 1, p0) if duration is None else p0 * np.maximum(0., 1. - np.maximum(times, 0) / duration)
        run = base.replay(engine, m, sy, desired, planned, T)
        tt = np.asarray(run.t_s); vv = np.asarray(run.volume_m3); loss = np.asarray(run.loss_m3s)
        pp = np.asarray(run.p_mw); pb = np.asarray(run.pb_kpa); cap = np.asarray(run.p_cap_mw)
        cross = np.flatnonzero(vv <= vmin + 1e-10)
        cross_t = None
        if len(cross):
            z = int(cross[0])
            cross_t = float(tt[z]) if z == 0 or vv[z] == vv[z - 1] else float(tt[z - 1] + (vv[z - 1] - vmin) / (vv[z - 1] - vv[z]) * (tt[z] - tt[z - 1]))
        trip = None if run.t_trip_h is None else round(run.t_trip_h * 3600)
        # 跳机样本的耗水被置零，从诊断中剔除。
        good = (loss > 0) & (vv > vmin) & ((tt < trip) if trip is not None else True)
        est = np.full(len(tt), np.nan); est[good] = (vv[good] - vmin) / loss[good]
        rows[label] = {'planned_duration_s': duration, 'planned_stop_s': None if duration is None else planned,
                       'assumed_rate_MW_per_min': None if duration is None else p0 * 60 / duration,
                       'stop_reason': run.mechanism, 'actual_stop_s': trip,
                       'boundary_cross_s_interpolated': cross_t,
                       'boundary_cross_precedes_event': cross_t is not None and (trip is None or cross_t < trip - 1e-9),
                       'last_pre_event_power_MW': float(pp[-1]),
                       'minimum_water_before_event_m3': float(np.min(vv[:len(tt)])),
                       'capability_violation_count': int(run.notes['capability_violation_count']),
                       'max_capability_shortfall_MW': float(run.notes['max_power_shortfall_mw'])}
        runs[label] = {'time_s': tt.tolist(), 'power_MW': pp.tolist(), 'water_m3': vv.tolist(),
                       'loss_m3_s': loss.tolist(), 'backpressure_kPa': pb.tolist(),
                       'capacity_MW': cap.tolist(),
                       'est_time_to_boundary_s': [None if not np.isfinite(vvv) else float(vvv) for vvv in est]}
        print('IEEE30', label, json.dumps(rows[label], ensure_ascii=False), flush=True)
    out = {'qualification': 'Prescribed trajectories; physical replay only; ramp speeds hypothetical, '
                           'no economic or grid feasibility, post-trip auxiliaries not simulated.',
           'duration_s': T, 'boundary_reference_s': t_bound,
           'cases': {'IEEE30': {'p0_MW': p0, 'water_boundary_m3': vmin, 'trajectories': rows, 'series': runs}}}
    dest = R / '结果/水量缓冲_降载机制对照.json.xz'
    dest.write_bytes(lzma.compress(json.dumps(out, ensure_ascii=False, indent=2).encode('utf-8'), preset=9))
    print(f'[写出] {dest}（XZ 压缩）')
    colors = {'hold': '#566675', 'fast': '#cc7722', 'medium': '#1d78aa', 'slow': '#1c806c'}
    labels = {'hold': 'Hold output', 'fast': f'Fast (0.5 × depletion)', 'medium': 'Medium (1 × depletion)', 'slow': 'Slow (2 × depletion)'}
    fig, axs = plt.subplots(4, 1, figsize=(9.0, 12), sharex=True, constrained_layout=True)
    for label in cases:
        run = runs[label]; tt = np.array(run['time_s'])
        end = rows[label]['actual_stop_s']
        mask = np.ones(len(tt), bool) if end is None else tt < end
        x = tt[mask] / 60
        ys = [np.asarray(run['power_MW'])[mask], np.asarray(run['loss_m3_s'])[mask],
              np.asarray(run['water_m3'])[mask] - vmin,
              np.array([np.nan if q is None else q / 60 for q in run['est_time_to_boundary_s']])[mask]]
        for ax, y in zip(axs, ys):
            ax.plot(x, y, color=colors[label], label=labels[label], lw=1.7)
        if end is not None:
            for ax in axs: ax.axvline(end / 60, color=colors[label], lw=.65, alpha=.3, ls=':')
    axs[0].set_title('IEEE 30-bus — prescribed output trajectories (mechanism replay, not grid dispatch)', fontweight='bold')
    axs[2].axhline(0, color='#aa4444', lw=1, ls='--')
    for ax, lab in zip(axs, ('Affected unit output (MW)', 'Water loss (m³/s)', 'Water above boundary (m³)', 'Estimated time to boundary (min)')):
        ax.set_ylabel(lab); ax.grid(alpha=.2)
    axs[-1].set_xlabel('Time after interruption (min)')
    axs[0].legend(fontsize=8, loc='upper right')
    path = R / '结果/水量缓冲_降载机制对照.png'
    fig.savefig(path, dpi=180); plt.close(fig)
    print('Saved', dest, path)


if __name__ == '__main__':
    main()
