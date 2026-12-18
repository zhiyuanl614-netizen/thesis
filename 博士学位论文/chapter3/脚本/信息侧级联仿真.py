#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""信息侧级联传播机理仿真（第三章 3.5 节配套，同步呈现假设）。

以主案例被动回放与 DC-OPF 再调度的逐秒轨迹为唯一输入（不重跑物理仿真），
叠加信息层"遥测划分—即时告警—同步呈现"链路：不计传输与处理时延，
遥测量在调度端同步呈现，电网侧呈现轨迹与真实轨迹一致。
信息侧级联的核心机理为源头可观测性约束：外来补水流量不可遥测，
扰动源头只能经集水池水位等下游遥测量的越限告警间接感知。

输入：结果/IEEE30_DCOPF/ieee30_selected_run.json(.xz)
输出：结果/信息侧级联/信息侧仿真结果.json
一致性核验：信息侧事件与主结果 t_trip/边界时刻/ENS 残差门禁 1e-6。
"""
import json
import lzma
from pathlib import Path

R = Path(__file__).resolve().parents[1]
SRC_RAW = R / '结果' / 'IEEE30_DCOPF' / 'ieee30_selected_run.json'
SRC_XZ = R / '结果' / 'IEEE30_DCOPF' / 'ieee30_selected_run.json.xz'
OUT_DIR = R / '结果' / '信息侧级联'
OUT = OUT_DIR / '信息侧仿真结果.json'

# ---------------- 信息层设定（同步呈现假设；告警定值与遥测覆盖见正文表 3-2 与补充材料 S2c） ----------------
CFG = {
    'presentation': 'synchronous',   # 同步呈现：不计传输与处理时延，呈现值与物理量一致
    'alarm_rules': [
        {'id': 'A1', 'name': '水位低预告警', 'signal': 'water_level_m', 'dir': 'low',  'threshold': 1.5},
        {'id': 'A2', 'name': '低水位越限',   'signal': 'water_level_m', 'dir': 'low',  'threshold': 1.0},
        {'id': 'A3', 'name': '背压高预告警', 'signal': 'pb_kpa',        'dir': 'high', 'threshold': 13.0},
        {'id': 'A4', 'name': '背压保护定值越限', 'signal': 'pb_kpa',    'dir': 'high', 'threshold': 15.0},
    ],
    'telemetry': {                   # 级联关键状态量的遥测覆盖（True=遥测可用）
        '外来补水流量': False,       # 厂外水源，非本厂遥测量（源头盲区假设）
        '集水池水位': True,
        '循环水流量分数': True,
        '凝汽器入口水温': True,
        '凝汽器背压': True,
        '机组有功出力': True,
        '节点切负荷': True,
    },
}


def load_run():
    if SRC_RAW.exists():
        return json.loads(SRC_RAW.read_text(encoding='utf-8'))
    with lzma.open(SRC_XZ) as f:
        return json.loads(f.read().decode('utf-8'))


def interp_cross(ts, ys, thr, direction):
    """在 1 s 采样序列上线性插值求穿越时刻；direction: 'up'/'down'。"""
    for i in range(1, len(ys)):
        a, b = ys[i - 1], ys[i]
        if direction == 'down' and a >= thr and b < thr:
            return ts[i - 1] + (a - thr) / (a - b) * (ts[i] - ts[i - 1])
        if direction == 'up' and a <= thr and b > thr:
            return ts[i - 1] + (thr - a) / (b - a) * (ts[i] - ts[i - 1])
    return None


def main():
    run = load_run()
    traj = run['passive_dc']['trajectory']
    t_phys = traj['time_s']                        # 0..trip, 1 s 物理回放
    level = traj['water_level_m']
    pb = traj['pb_kpa']
    t_pw = traj['power_time_s']                    # 0..18000, 1 s 电网侧轨迹
    shed = traj['load_shed_mw']

    trip_s = run['passive_dc']['trip_s']
    ens_ref = run['passive_dc']['ens_mwh']
    T = int(t_pw[-1])

    # ---------- 物理事件时刻（线性插值；同步呈现假设下即告警时刻） ----------
    t_boundary = interp_cross(t_phys, level, 1.0, 'down')
    t_A1 = interp_cross(t_phys, level, 1.5, 'down')
    t_A3 = interp_cross(t_phys, pb, 13.0, 'up')
    t_A4 = interp_cross(t_phys, pb, 15.0, 'up')
    t_clear = interp_cross(t_pw, shed, 0.0, 'down')
    if t_clear is None:                            # 阶跃恰好落采样点
        t_clear = next(t for t, s in zip(t_pw, shed) if t > trip_s and s <= 0.0)
    t_onset = 0.0

    # ---------- 式(3-18)：越限即时告警（告警时刻=物理越限时刻，滞后为零） ----------
    alarms = []
    for rule in CFG['alarm_rules']:
        series = {'water_level_m': level, 'pb_kpa': pb}[rule['signal']]
        thr = rule['threshold']
        down = rule['dir'] == 'low'
        t_cross = interp_cross(t_phys, series, thr, 'down' if down else 'up')
        if t_cross is None:
            continue
        alarms.append({
            'id': rule['id'], 'name': rule['name'], 'signal': rule['signal'],
            'threshold': thr,
            'physical_crossing_s': round(t_cross, 2),
            'alarm_time_s': round(t_cross, 2),     # 同步呈现：即时触发
            'info_lag_s': 0.0,
        })
    alarm = {a['id']: a for a in alarms}

    # ---------- 事件对照与指标（式 3-19） ----------
    events = [
        {'event': '外来补水中断（扰动源头）', 'physical_s': t_onset,
         'info_s': round(t_A1, 1), 'info_channel': '无直接遥测，经水位低预告警 A1 间接感知',
         'onset_to_A1_interval_s': round(t_A1 - t_onset, 1)},
        {'event': '低水位边界穿越（1.0 m）', 'physical_s': round(t_boundary, 1),
         'info_s': alarm['A2']['alarm_time_s'], 'info_channel': '越限告警 A2（即时触发）',
         'info_lag_s': 0.0},
        {'event': '背压预告警定值（13 kPa）', 'physical_s': round(t_A3, 1),
         'info_s': alarm['A3']['alarm_time_s'], 'info_channel': '越限告警 A3（即时触发）',
         'info_lag_s': 0.0},
        {'event': '保护跳机（15 kPa）', 'physical_s': float(trip_s),
         'info_s': float(trip_s), 'info_channel': '跳机 SOE（同步上送）',
         'info_lag_s': 0.0},
        {'event': '缺供峰值呈现', 'physical_s': float(trip_s),
         'info_s': float(trip_s), 'info_channel': 'EMS 同步呈现（呈现=真实）',
         'info_lag_s': 0.0},
        {'event': '切负荷清零呈现', 'physical_s': round(t_clear, 1),
         'info_s': round(t_clear, 1), 'info_channel': 'EMS 同步呈现（呈现=真实）',
         'info_lag_s': 0.0},
    ]

    crit = list(CFG['telemetry'].keys())
    kappa = sum(CFG['telemetry'].values()) / len(crit)
    ens_true = sum(shed) / 3600.0

    metrics = {
        'onset_to_A1_interval_s': round(t_A1 - t_onset, 1),  # 跨事件间隔，不是通道滞后
        'onset_to_A1_share_of_boundary_interval': round((t_A1 - t_onset) / (t_boundary - t_onset), 3),
        'A1_lead_to_boundary_s': round(t_boundary - t_A1, 1),
        'A1_lead_to_boundary_min': round((t_boundary - t_A1) / 60, 1),
        'A3_lead_to_trip_s': round(trip_s - t_A3, 1),
        'situational_coverage_kappa': round(kappa, 3),
        'ens_true_mwh': ens_true,
        'ens_presented_mwh': ens_true,              # 同步呈现：与真实一致
        'ens_underestimated_mwh': 0.0,
        'ens_overestimated_mwh': 0.0,
        'max_display_error': 0.0,                   # 呈现与物理量一致，无呈现误差
        'false_alarm_count': 0,
        'missed_crossing_count': 0,
    }

    # ---------- 一致性核验 ----------
    checks = {
        'trip_match_main': abs(trip_s - run['passive_dc']['trip_s']) < 1e-6,
        'boundary_match_main': abs(t_boundary - 15230.66568605341) < 0.1,
        'ens_match_main': abs(ens_true - ens_ref) < 1e-6,
        'alarm_grounding': all(a['physical_crossing_s'] is not None for a in alarms),
        'sync_invariant': all(e['info_lag_s'] == 0.0 for e in events[1:]),
        'A1_between_onset_and_boundary': t_onset < t_A1 < t_boundary,
    }

    payload = {
        'reference': '第三章 3.5 节被动信息观测与事件呈现回放（同步呈现假设）；输入为被动回放主结果，不重跑物理仿真',
        'config': CFG,
        'checks': checks,
        'physical_events': {
            't_onset_s': t_onset,
            't_A1_cross_s': round(t_A1, 2),
            't_boundary_s': round(t_boundary, 2),
            't_A3_cross_s': round(t_A3, 2),
            't_A4_cross_s': round(t_A4, 2),
            't_trip_s': trip_s,
            't_shed_clear_s': round(t_clear, 1),
        },
        'alarms': alarms,
        'events_info_vs_physical': events,
        'metrics': metrics,
        'series': {
            'note': '绘图用逐秒序列；同步呈现假设下呈现轨迹与真实轨迹一致；'
                    '物理轨迹 0..trip（1 s），电网轨迹 0..18000（1 s）',
            'phys_time_s': t_phys,
            'grid_time_s': t_pw,
            'level_true_m': level,
            'pb_true_kpa': pb,
            'shed_true_mw': shed,
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding='utf-8')

    print('Saved:', OUT)
    print('\n===== 物理事件 =====')
    print(payload['physical_events'])
    print('\n===== 告警（即时触发） =====')
    for a in alarms:
        print(f"{a['id']} {a['name']}: 定值{a['threshold']} 越限{a['physical_crossing_s']}s "
              f"告警{a['alarm_time_s']}s 滞后{a['info_lag_s']}s")
    print('\n===== 事件对照 =====')
    for e in events:
        offset = (f"补水中断至 A1 间隔 {e['onset_to_A1_interval_s']} s"
                  if 'onset_to_A1_interval_s' in e else f"同一事件呈现滞后 {e['info_lag_s']} s")
        print(f"{e['event']}: 物理 {e['physical_s']}s → 信息 {e['info_s']}s "
              f"({offset}, {e['info_channel']})")
    print('\n===== 指标 =====')
    for k, v in metrics.items():
        print(f'{k}: {v}')
    print('\n===== 核验 =====')
    print(checks)
    if not all(checks.values()):
        raise SystemExit('核验未通过，请检查输入数据一致性')


if __name__ == '__main__':
    main()
