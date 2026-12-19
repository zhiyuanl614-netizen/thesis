# -*- coding: utf-8 -*-
"""重绘 图1-2 冷端扰动传播与预警调度窗口示意

概念时序（间隔不按比例，与题注说明一致）。原图稿面字号约 6.5 pt，浅绿窗口与单色轨道对比不足。
本版按 5.75 in 画布重排：物理轨（蓝）／调度轨（绿）双轨，可用调整窗口浅蓝底＋虚线边框，
事件竖标改灰色点线，边界后热响应用橙色区带标示（灰度打印亦可通过线型与区带区分）。
"""
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R.parent / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, GRAY = plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE, plot_spec.GRAY
INK = '#1A202C'
OUT = R / '图件'
OUT.mkdir(exist_ok=True)

Y_PHY, Y_DIS = 3.35, 1.75
X0, X1 = 1.15, 9.95
E = dict(cut=1.60, warn=3.35, sched=4.95, bound=7.45, trip=8.95)

fig = plt.figure(figsize=(5.75, 2.95))
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, 10), ylim=(0, 5.15))
ax.axis('off')

# 可用调整窗口
ax.add_patch(Rectangle((E['warn'], 1.32), E['bound'] - E['warn'], 2.83, facecolor='#EBF4FF',
                       edgecolor=BLUE, lw=0.8, ls=(0, (4, 2)), zorder=1))
ax.text((E['warn'] + E['bound']) / 2, 2.55, '估算的可用调整窗口', ha='center', va='center',
        fontsize=8.0, color=BLUE)
ax.add_patch(FancyArrowPatch((E['warn'] + 0.12, 2.20), (E['bound'] - 0.12, 2.20),
                             arrowstyle='<|-|>', mutation_scale=8, color=BLUE, lw=0.9,
                             shrinkA=0, shrinkB=0, zorder=2))

# 边界后热响应区带
ax.add_patch(Rectangle((E['bound'], 1.32), E['trip'] - E['bound'], 2.83, facecolor='#FFFAF0',
                       edgecolor='none', zorder=1))
ax.add_patch(Rectangle((E['bound'], 1.32), E['trip'] - E['bound'], 2.83, facecolor='none',
                       edgecolor=ORANGE, lw=0.8, ls=(0, (4, 2)), zorder=2))
ax.text((E['bound'] + E['trip']) / 2, 2.55, '边界后\n热响应', ha='center', va='center',
        fontsize=7.6, color=ORANGE, linespacing=1.5)

# 事件竖标
for k, x in E.items():
    ax.plot([x, x], [1.24, 4.15], color=GRAY, lw=0.7, ls=(0, (2, 2)), zorder=1)

# 轨道
for y, col, lab in [(Y_PHY, BLUE, '物理'), (Y_DIS, GREEN, '调度')]:
    ax.add_patch(FancyArrowPatch((X0, y), (X1, y), arrowstyle='-|>', mutation_scale=9, color=col,
                                 lw=1.3, shrinkA=0, shrinkB=0, zorder=2))
    ax.text(0.50, y, lab, ha='center', va='center', fontsize=8.6, color=col, rotation=90)

for x, y, col in [(E['cut'], Y_PHY, BLUE), (E['bound'], Y_PHY, BLUE), (E['trip'], Y_PHY, BLUE),
                  (E['warn'], Y_DIS, GREEN), (E['sched'], Y_DIS, GREEN)]:
    ax.plot([x], [y], 'o', ms=5.0, mfc=col, mec='white', mew=0.8, zorder=3)

# 事件标签
for x, txt in [(E['cut'], '补水中断'), (E['bound'], '可用水边界'), (E['trip'], '被动保护退出')]:
    ax.text(x, 4.52, txt, ha='center', va='center', fontsize=8.2, color=INK)
for x, txt in [(E['warn'], '预警触发'), (E['sched'], '主动调度启动')]:
    ax.plot([x, x], [1.22, 1.02], color=GRAY, lw=0.7, zorder=1)
    ax.text(x, 0.78, txt, ha='center', va='center', fontsize=8.2, color=INK)

ax.add_patch(FancyArrowPatch((9.05, 0.28), (9.95, 0.28), arrowstyle='-|>', mutation_scale=8,
                             color=GRAY, lw=0.9, shrinkA=0, shrinkB=0))
ax.text(8.95, 0.28, '时间', ha='right', va='center', fontsize=7.4, color=GRAY)

plot_spec.save(fig, OUT / '图1-2_预警调度窗口.png')
plt.close(fig)
print('已输出 图1-2')
