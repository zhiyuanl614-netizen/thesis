# -*- coding: utf-8 -*-
"""重绘 图3-6 基准工况的跨时间尺度事件时序

原图（matplotlib，约 9.5 pt，14.7 × 11.8 cm）问题："边界后热响应"仅 2.42 min，条宽不足 1 mm
实际不可见；图内文字"水量缓冲时长约为边界后热响应的 105 倍"属结论性说明，应入图注。
本版按 5.75 in 画布重排：（a）阶段时长带图（热响应以最小可见宽度＋引线标注）与（b）事件定位。
断言：253.84／2.42／39.00 min；0／121.9／144.6／145.3 s。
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

df, info, extra = D.trajectory()
b_s, trip_s = F['boundary_s'], info['trip_s']
buf_min = b_s / 60
heat_min = (trip_s - b_s) / 60
shed_end = extra.loc[extra['shed_mw'] > 1e-6, 'time_s'].max()
shed_min = (shed_end - trip_s) / 60
assert abs(buf_min - F['buffer_min']) < 0.02, buf_min
assert abs(heat_min - F['heat_min']) < 0.02, heat_min
assert abs(shed_min - F['shed_min']) < 0.05, shed_min
assert buf_min / heat_min > 100

# 事件定位（相对低水位边界）
pb = df['pb_kpa'].to_numpy()
t = df['time_s'].to_numpy()
m = t >= b_s
def crossing(level):
    idx = int(np.argmax(m & (pb >= level)))
    t0, t1 = t[idx - 1], t[idx]
    p0, p1 = pb[idx - 1], pb[idx]
    return (t0 + (level - p0) / (p1 - p0) * (t1 - t0)) - b_s


e13 = crossing(13.0)
e15 = crossing(15.0)
e_trip = trip_s - b_s
assert abs(e13 - F['pb_warn_s']) < 1.0 and abs(e15 - F['pb_trip14_s']) < 1.0
assert abs(e_trip - F['boundary_to_trip_s']) < 0.1

fig = plt.figure(figsize=(5.75, 4.55))
axA = fig.add_axes([0.235, 0.545, 0.615, 0.310])
axB = fig.add_axes([0.235, 0.085, 0.615, 0.300])

# ---------------- (a) 阶段时长 ----------------
axA.set_title(f'（a）全程阶段时长（水量缓冲为热响应的 {buf_min / heat_min:.0f} 倍）', loc='left',
              fontsize=8.6, color=INK, pad=6)
phases = [('水量缓冲', 0.0, buf_min, BLUE, f'{buf_min:.2f}'),
          ('边界后热响应', buf_min, buf_min + heat_min, RED, f'{heat_min:.2f}'),
          ('电网缺供消减', buf_min + heat_min, buf_min + heat_min + shed_min, GREEN, f'{F["shed_min"]:.2f}')]
MIN_W = 0.62          # 最小可见宽度（min）
for k, (lab, a, b, col, txt) in enumerate(phases):
    y = 2 - k
    w = b - a
    axA.add_patch(plt.Rectangle((a, y - 0.26), w, 0.52, facecolor=col, edgecolor='none', zorder=2))
    if y != 1:
        axA.text(1.03, y, f'{txt} min', transform=axA.get_yaxis_transform(), ha='left', va='center',
                 fontsize=7.8, color=col)
axA.annotate('2.42 min（放大显示）', xy=(buf_min + 0.35, 1.0), xytext=(buf_min - 52, 1.42),
             fontsize=7.0, color=RED, ha='left', va='center', linespacing=1.5,
             arrowprops=dict(arrowstyle='-', color=RED, lw=0.7,
                             connectionstyle='arc3,rad=0.2'))
axA.set_yticks(range(3))
axA.set_yticklabels([p[0] for p in phases][::-1], fontsize=7.8)
axA.set_ylim(-0.6, 2.6)
axA.set_xlim(0, 300)
axA.set_xticks([0, 60, 120, 180, 240, 300])
axA.set_xlabel('补水中断后时间／min', fontsize=8.2)
for s in ('top', 'right', 'left'):
    axA.spines[s].set_visible(False)
axA.tick_params(axis='y', length=0)
axA.grid(axis='x')

# ---------------- (b) 事件定位 ----------------
axB.set_title('（b）事件定位：相对低水位边界时间／s', loc='left', fontsize=8.6, color=INK, pad=6)
events = [('低水位边界（1.0 m）', 0.0, BLUE, 'o', 'A2'),
          ('背压达 13 kPa(a)', e13, ORANGE, 'o', 'A3'),
          ('背压达 15 kPa(a)', e15, RED, 'o', 'A4'),
          ('保护跳机', e_trip, RED, 'D', 'SOE')]
for k, (lab, x, col, mk, tag) in enumerate(events):
    y = 3 - k
    axB.plot([0, x], [y, y], color=col, lw=0.9, alpha=0.55, zorder=1)
    axB.plot([x], [y], marker=mk, ms=5.0, color=col, zorder=3)
    axB.text(-4, y, lab, ha='right', va='center', fontsize=7.8, color=INK)
    axB.text(x + 3.5, y, f'{x:.1f} s', ha='left', va='center', fontsize=7.6, color=col)
axB.set_xlim(0, 175)
axB.set_ylim(-0.6, 3.4)
axB.set_yticks([])
axB.set_xticks([0, 30, 60, 90, 120, 145.3])
axB.set_xticklabels(['0', '30', '60', '90', '120', '145.3'])
axB.set_xlabel('相对低水位边界时间／s', fontsize=8.2)
for s in ('top', 'right', 'left'):
    axB.spines[s].set_visible(False)
axB.grid(axis='x')



plot_spec.save(fig, D.OUT / '图3-6_跨时间尺度事件时序.png')
plt.close(fig)
print(f'已输出 图3-6：{buf_min:.2f}/{heat_min:.2f}/{shed_min:.2f} min；{e13:.1f}/{e15:.1f}/{e_trip:.1f} s')
