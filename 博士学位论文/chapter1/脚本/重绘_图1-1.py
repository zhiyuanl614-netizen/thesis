# -*- coding: utf-8 -*-
"""重绘 图1-1 外部补水扰动向电网与居民活动传导的研究边界

原图为四段链＋框下灰色边界注，稿面字号约 7.5 pt、配色为深青/橄榄/砖红，非本卷语义色板。
本版保持信息结构与四条边界注不变，按 5.75 in 画布重排，字号 6.8—8.6 pt，套语义色板：
① 外部补水边界（蓝）→ ② 湿冷机组（绿）→ ③ 区域电网（深蓝）→ ④ 居民活动（橙）。
"""
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R.parent / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, GRAY = plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE, plot_spec.GRAY
NAVY = '#1A4E82'
INK = '#1A202C'
OUT = R / '图件'
OUT.mkdir(exist_ok=True)

STAGES = [
    ('①', '外部补水边界', '补水中断', '不解析供水管网', BLUE),
    ('②', '湿冷机组', '存水缓冲\n换热与保护', '不替代机组热力校核', GREEN),
    ('③', '区域电网', '注入变化\n再调度与缺供', '不替代交流潮流校核', NAVY),
    ('④', '居民活动', '给定分配下的\n中断估计', '不是实测停电', ORANGE),
]

fig = plt.figure(figsize=(5.75, 1.55))
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, 10), ylim=(0, 2.70))
ax.axis('off')

W, H, GAP = 2.18, 1.50, 0.26
x0 = (10 - (4 * W + 3 * GAP)) / 2
yc = 1.85
for i, (num, title, body, note, col) in enumerate(STAGES):
    cx = x0 + W / 2 + i * (W + GAP)
    ax.add_patch(FancyBboxPatch((cx - W / 2, yc - H / 2), W, H, boxstyle='round,pad=0.04',
                                facecolor='white', edgecolor=col, lw=1.1, zorder=2))
    ax.text(cx - W / 2 + 0.13, yc + H / 2 - 0.20, num, ha='left', va='center', fontsize=7.4,
            color=col, zorder=3)
    ax.text(cx, yc + 0.37, title, ha='center', va='center', fontsize=8.6, color=col, zorder=3)
    ax.text(cx, yc - 0.30, body, ha='center', va='center', fontsize=8.0, color=INK, zorder=3,
            linespacing=1.4)
    ax.plot([cx, cx], [yc - H / 2, yc - H / 2 - 0.30], color=GRAY, lw=0.7, ls=(0, (2, 2)), zorder=1)
    ax.text(cx, yc - H / 2 - 0.55, note, ha='center', va='center', fontsize=7.0, color=GRAY, zorder=3)
    if i < 3:
        ax.add_patch(FancyArrowPatch((cx + W / 2 + 0.02, yc), (cx + W / 2 + GAP - 0.02, yc),
                                     arrowstyle='-|>', mutation_scale=8, color=GRAY, lw=1.0,
                                     shrinkA=0, shrinkB=0, zorder=1))



plot_spec.save(fig, OUT / '图1-1_传导边界.png')
plt.close(fig)
print('已输出 图1-1')
