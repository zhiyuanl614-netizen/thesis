# -*- coding: utf-8 -*-
"""重绘 图3-9 冷端参数单因素事件时间对照

原图（PIL 栅格，10.5 pt，表格＋散点三列并置）信息完整，但"窗口内未发生"用红 ▷ 与"保护跳机"红 ◆
近色难分。本版改为上下两栏 lollipop：（a）低水位边界时刻／min；（b）边界后时长／s（基线 145.3 s
虚线）。未发生的算例统一用灰蓝空心 △ 并标注"窗口内未发生"，与保护类红色标记拉开。
断言：基线边界后 145.3 s；面积 1.2×／1.5× 未发生；凝汽器时间常数 0.5×→79.7 s、1.5×→211.0 s。
"""
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
from matplotlib import pyplot as plt

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402
import 数据_第3章 as D  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, RED, GRAY = (plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE,
                                 plot_spec.RED, plot_spec.GRAY)
INK = '#1A202C'
F = D.FROZEN
NONE_COL = '#8FA8C8'

GROUP = [('area', '集水池面积', ['0.5×', '0.8×', '1.2×', '1.5×']),
         ('CoC', '浓缩倍数 CoC', ['2', '6']),
         ('tau_p', '泵时间常数', ['0.5×', '1.5×']),
         ('tau_c', '凝汽器时间常数', ['0.5×', '1.5×']),
         ('tau_T', '冷却塔时间常数', ['0.5×', '1.5×']),
         ('cleanliness', '凝汽器清洁度', ['0.85'])]

cases = D.sensitivity()
by = {(c['factor'], str(c['setting'])): c for c in cases}
base = next(c for c in cases if c['factor'] == 'baseline')
b2t0 = base['physical']['boundary_to_trip_s']
assert abs(b2t0 - F['boundary_to_trip_s']) < 0.1
for key, setv in [('area', 1.2), ('area', 1.5)]:
    assert by[('area', str(setv))]['physical']['boundary_s_interpolated'] is None
assert abs(by[('tau_c', '0.5')]['physical']['boundary_to_trip_s'] - 79.7) < 0.1
assert abs(by[('tau_c', '1.5')]['physical']['boundary_to_trip_s'] - 211.0) < 0.1

rows = []          # (组名, 设定, 边界分钟, 边界后秒)
for fac, name, sets in GROUP:
    for s in sets:
        c = by.get((fac, s.replace('×', '').split('.')[0] + '.0' if '×' in s else s)) or \
            by.get((fac, s))
        if c is None:
            c = next(x for x in cases if x['factor'] == fac
                     and abs(x['setting'] - float(s.rstrip('×'))) < 1e-9)
        ph = c['physical']
        rows.append((name, s,
                     None if ph['boundary_s_interpolated'] is None else ph['boundary_s_interpolated'] / 60,
                     ph['boundary_to_trip_s']))
assert len(rows) == 13

fig = plt.figure(figsize=(5.75, 6.30))
axA = fig.add_axes([0.400, 0.560, 0.545, 0.290])
axB = fig.add_axes([0.400, 0.110, 0.545, 0.290])


def draw(ax, key, xlabel, xlim, base_line=None, fmt='{:.1f}'):
    n = len(rows)
    for k, (name, s, bmin, sec) in enumerate(rows):
        y = n - 1 - k
        val = bmin if key == 0 else sec
        if val is None:
            ax.plot([xlim[1]], [y], marker='^', ms=5.0, mfc='none', mec=NONE_COL, mew=1.1, zorder=3)
            ax.text(xlim[1] - 4, y, '窗口内未发生', fontsize=6.8, color=NONE_COL, ha='right',
                    va='center')
            continue
        col = BLUE if sec is None or key == 0 else (RED if abs(val - base_line) > 5 else GREEN)
        ax.plot([0, val], [y, y], color=col, lw=0.7, alpha=0.45, zorder=1)
        ax.plot([val], [y], 'o', ms=4.6, color=col, zorder=3)
        ax.text(val + 5, y, fmt.format(val), fontsize=6.9, color=GRAY, va='center',
                bbox=dict(facecolor='white', edgecolor='none', pad=0.6))
    if base_line is not None:
        ax.axvline(base_line, color=GRAY, lw=0.9, ls=(0, (4, 2)), zorder=0)
        ax.text(base_line + 3, n - 0.55, f'基线 {base_line:.1f} s', fontsize=6.9, color=GRAY,
                va='bottom')
    ax.set_ylim(-0.7, n - 0.3)
    ax.set_xlim(*xlim)
    ax.set_yticks([])
    ax.set_xlabel(xlabel, fontsize=8.2)
    for sp in ('top', 'right', 'left'):
        ax.spines[sp].set_visible(False)
    ax.grid(axis='x')


draw(axA, 0, '低水位边界时刻／min', (0, 330))
draw(axB, 1, '边界后时长（低水位边界→保护跳机）／s', (0, 230), base_line=b2t0)

# 左侧行标签（组名只出现一次）
n = len(rows)
for k, (name, s, bmin, sec) in enumerate(rows):
    y = n - 1 - k
    axA.text(-0.02, y, s, transform=axA.get_yaxis_transform(), ha='right', va='center',
             fontsize=7.2, color=INK)
    axB.text(-0.02, y, s, transform=axB.get_yaxis_transform(), ha='right', va='center',
             fontsize=7.2, color=INK)
k = 0
for fac, name, sets in GROUP:
    y0 = n - 1 - k
    y1 = y0 - (len(sets) - 1)
    axA.text(-0.44, (y0 + y1) / 2, name, transform=axA.get_yaxis_transform(), ha='left',
             va='center', fontsize=7.6, color=BLUE)
    k += len(sets)
fig.text(0.02, 0.905, '（a）低水位边界出现时刻', fontsize=8.6, color=INK)
fig.text(0.02, 0.455, '（b）边界后时长', fontsize=8.6, color=INK)

plot_spec.save(fig, D.OUT / '图3-9_参数单因素事件时间对照.png')
plt.close(fig)
print('已输出 图3-9：13 个单因素算例')
