# -*- coding: utf-8 -*-
"""重绘 图3-8 连续遥测与事件提示的被动呈现

原图（PIL 栅格，10.5 pt）上下面板 x 轴范围不同（上图 0—240 min、下图 0—300 min）易被误读为同一刻度。
本版按 5.75 in 画布重排：两面板同为 0—300 min，（a）水位遥测与 A1 阈值，（b）六类事件的
物理时刻与信息呈现时刻对照（同步设定下二者重合，热力图式地表达"无提前量"）。
断言：补水中断至 A1 提示 203.08 min（12 184.5 s）；各事件呈现滞后 0 s。
"""
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.patches import FancyArrowPatch

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402
import 数据_第3章 as D  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, RED, GRAY = (plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE,
                                 plot_spec.RED, plot_spec.GRAY)
INK = '#1A202C'
F = D.FROZEN

d = D.info_side()
alarms = {a['id']: a for a in d['alarms']}
a1_s = alarms['A1']['alarm_time_s']
a1_min = a1_s / 60
assert abs(a1_min - F['a1_min']) < 0.02, a1_min
assert all(a['info_lag_s'] == 0 for a in d['alarms'])

ser = d['series']
t_phys = np.asarray(ser['phys_time_s']) / 60
lvl = np.asarray(ser['level_true_m'])
ev = d['events_info_vs_physical']
assert len(ev) == 6

fig = plt.figure(figsize=(5.75, 5.05))
axA = fig.add_axes([0.135, 0.575, 0.790, 0.320])
axB = fig.add_axes([0.330, 0.130, 0.595, 0.300])

# ---------------- (a) 水位遥测 ----------------
axA.plot(t_phys, lvl, color=BLUE, lw=1.3, label='物理水位')
axA.axhline(alarms['A1']['threshold'], color=RED, lw=0.9, ls=(0, (4, 2)))
axA.text(t_phys.max() - 2, alarms['A1']['threshold'] + 0.10, 'A1 阈值 1.5 m', fontsize=7.2,
         color=RED, ha='right', va='bottom')
i1 = int(np.argmin(np.abs(t_phys - a1_min)))
axA.plot([t_phys[i1]], [lvl[i1]], 'o', ms=5.0, color=RED, zorder=4)
axA.set_title('（a）集水池水位遥测与 A1 提示', loc='left', fontsize=8.6, color=INK, pad=6)
axA.set_ylabel('水位／m', fontsize=8.2)
axA.set_xlim(0, t_phys.max())
axA.set_ylim(0.9, 3.7)
axA.set_xlabel('补水中断后时间／min', fontsize=8.2)
for s in ('top', 'right'):
    axA.spines[s].set_visible(False)
axA.grid(axis='both')

# ---------------- (b) 事件呈现 ----------------
axB.set_title('（b）事件同步呈现（呈现 = 真实，滞后 0 s）', loc='left', fontsize=8.6, color=INK,
              pad=6)
short = ['补水中断（源头）', '低水位越限 A2', '背压预告警 A3', '保护跳机 A4／SOE',
         '缺供峰值呈现', '切负荷清零']
for k, (e, lab) in enumerate(zip(ev, short)):
    y = len(ev) - 1 - k
    xp = e['physical_s'] / 60
    xi = e['info_s'] / 60
    axB.plot([0, max(xp, xi)], [y, y], color=GRAY, lw=0.6, alpha=0.5, zorder=1)
    axB.plot([xp], [y], 'o', ms=5.4, color=BLUE, zorder=3)
    axB.plot([xi], [y], 'D', ms=3.4, color=GREEN, mec='white', mew=0.6, zorder=4)
    if xp > 260:
        axB.text(xp - 15, y, f'{xp:.1f} min', fontsize=6.9, color=GRAY, va='center', ha='right',
                 bbox=dict(facecolor='white', edgecolor='none', pad=0.8))
    elif xp > 1:
        axB.text(xp + 9, y, f'{xp:.1f} min', fontsize=6.9, color=GRAY, va='center',
                 bbox=dict(facecolor='white', edgecolor='none', pad=0.8))
    else:
        axB.text(xp + 14, y, '0.0 min（源头）', fontsize=6.9, color=GRAY, va='center',
                 bbox=dict(facecolor='white', edgecolor='none', pad=0.8))
axB.set_yticks(range(len(ev)))
axB.set_yticklabels(short[::-1], fontsize=7.6)
axB.set_ylim(-0.6, len(ev) - 0.4)
axB.set_xlim(0, 300)
axB.set_xlabel('补水中断后时间／min', fontsize=8.2)
for s in ('top', 'right', 'left'):
    axB.spines[s].set_visible(False)
axB.tick_params(axis='y', length=0)
axB.grid(axis='x')

axA.axvline(a1_min, color=GRAY, lw=0.8, ls=(0, (3, 2)), ymax=0.88, zorder=1)
axA.text(a1_min + 4, 3.52, 'A1 提示（203.08 min）', fontsize=7.2, color=RED, ha='left', va='top')

handles = [plt.Line2D([], [], marker='o', ls='', color=BLUE, ms=5, label='物理时刻'),
           plt.Line2D([], [], marker='D', ls='', color=GREEN, ms=4.6, label='信息呈现时刻')]
fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(0.53, 0.005), ncol=2,
           fontsize=7.2, frameon=False, handletextpad=0.3)

plot_spec.save(fig, D.OUT / '图3-8_信息呈现.png')
plt.close(fig)
print(f'已输出 图3-8：A1 {a1_min:.2f} min；事件 {len(ev)} 类')
