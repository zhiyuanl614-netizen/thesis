# -*- coding: utf-8 -*-
"""重绘 图3-1 IEEE 30 节点系统拓扑（单线图）

原图 10.5 × 13.5 cm 竖版、图例为英文 Generator／Bus、无中文说明，且占去近半页。
本版按 5.75 × 7.2 in 重绘：母线以粗横线表示、支路直线连接、发电机画圆圈、负荷画下行箭头；
图例中文化（发电机／负荷／母线），节点 2 橙色加粗并标注"本章扰动接入点"。
节点、支路、机组数量与 case30.m 逐项核对（30／41／6，机组接于 1、2、22、27、23、13）。
"""
import pathlib
import re
import sys

import matplotlib

matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch

R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R.parent / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, GRAY = plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE, plot_spec.GRAY
INK = '#1A202C'
OUT = R / '图件'
OUT.mkdir(exist_ok=True)

M = (R / 'data/IEEE30/case30.m').read_text(encoding='utf-8', errors='ignore')


def block(name):
    return re.search(rf'mpc\.{name}\s*=\s*\[(.*?)\];', M, re.S).group(1)


def rows(name, n):
    out = []
    for line in block(name).split('\n'):
        line = line.split('%')[0].strip().rstrip(';').strip()
        if not line:
            continue
        out.append([float(v) for v in line.split()[:n]])
    return out


BUS = rows('bus', 3)
BR = rows('branch', 2)
GEN = [int(r[0]) for r in rows('gen', 2)]
assert len(BUS) == 30 and len(BR) == 41 and len(GEN) == 6, (len(BUS), len(BR), len(GEN))
assert GEN == [1, 2, 22, 27, 23, 13], GEN
PD = {int(b[0]): b[2] for b in BUS}

# 版面坐标（手工排布，参照经典 IEEE 30 单线图；y 向上）
POS = {
    30: (2.2, 12.6), 29: (2.2, 10.4),
    27: (5.6, 12.5), 28: (10.2, 12.5),
    25: (7.9, 11.5), 26: (6.1, 11.5),
    23: (5.6, 9.9), 24: (9.0, 9.9),
    15: (3.9, 8.2), 18: (6.1, 8.2), 19: (7.9, 8.2),
    20: (7.1, 7.2), 17: (6.7, 6.4), 21: (9.2, 6.6),
    22: (9.2, 5.4),
    14: (3.0, 5.6), 16: (4.9, 5.6), 10: (7.1, 4.9),
    13: (2.4, 4.3), 12: (3.7, 4.3), 11: (5.2, 3.9), 9: (6.1, 3.9),
    1: (1.1, 2.4), 3: (2.6, 2.4), 4: (3.9, 2.4), 6: (7.4, 2.4), 8: (10.0, 2.4),
    7: (7.7, 1.5), 2: (4.3, 0.9), 5: (6.5, 0.9),
}
assert len(POS) == 30

BAR = 0.34   # 母线半宽

fig = plt.figure(figsize=(5.75, 7.20))
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0.25, 11.15), ylim=(-0.75, 13.45))
ax.set_aspect('equal')
ax.axis('off')

for a, b in BR:
    a, b = int(a), int(b)
    xa, ya = POS[a]
    xb, yb = POS[b]
    ax.plot([xa, xb], [ya, yb], color=GRAY, lw=0.75, zorder=1, solid_capstyle='round')

for n, (x, y) in POS.items():
    hot = n == 2
    ax.plot([x - BAR, x + BAR], [y, y], color=ORANGE if hot else INK,
            lw=3.4 if hot else 2.6, zorder=3, solid_capstyle='butt')
    ax.text(x, y + 0.13, str(n), ha='center', va='bottom', fontsize=7.4,
            color=ORANGE if hot else INK, zorder=4)
    if n in GEN:
        ax.add_patch(Circle((x, y - 0.34), 0.17, facecolor='white', edgecolor=GREEN, lw=1.0,
                            zorder=3))
        ax.text(x, y - 0.34, '~', ha='center', va='center', fontsize=7.2, color=GREEN, zorder=4)
    if PD.get(n, 0) > 0 and n not in GEN:
        ax.add_patch(FancyArrowPatch((x, y - 0.10), (x, y - 0.52), arrowstyle='-|>',
                                     mutation_scale=6, color=GRAY, lw=0.8, shrinkA=0, shrinkB=0,
                                     zorder=2))

handles = [
    Line2D([], [], color=INK, lw=2.6, label='母线（节点）'),
    Line2D([], [], color=GRAY, lw=0.9, label='支路（41 条）'),
    Line2D([], [], marker='o', color='none', markerfacecolor='white', markeredgecolor=GREEN,
           markersize=7, label='发电机（6 台）'),
    Line2D([], [], marker='v', color='none', markerfacecolor=GRAY, markersize=5, label='负荷'),
    Line2D([], [], color=ORANGE, lw=3.4, label='扰动接入点（节点 2）'),
]
ax.legend(handles=handles, loc='lower left', bbox_to_anchor=(0.00, -0.005), ncol=2, fontsize=7.3,
          frameon=False, handletextpad=0.6, columnspacing=1.4)

plot_spec.save(fig, OUT / '图3-1_IEEE30拓扑.png')
plt.close(fig)
print('已输出 图3-1：30 节点 / 41 支路 / 6 机组')
