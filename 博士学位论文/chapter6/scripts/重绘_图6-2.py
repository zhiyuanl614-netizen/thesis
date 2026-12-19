# -*- coding: utf-8 -*-
"""重绘 图6-2 系统缺供与居民活动影响评估框架（接入绘图规范）

原图由 `scripts/16_chapter6_framework.py` 生成：7.1 × 4.1 in、自有调色板（#23598b／#147865／#96581c）、
标题加粗 12 pt／正文 11 pt，插入 14.5 cm 后稿面字号约 8.8—9.6 pt 但配色与全卷语义色板不一致，
亦无 PDF 矢量版。本版按 `绘图规范.py` 重排：5.75 in 画布、基准 9 pt、语义三色（系统侧蓝／居民数据绿／
分配估计橙）、600 dpi PNG ＋ PDF，信息结构与文字一字未改。
"""
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

R = pathlib.Path(__file__).resolve().parents[1]          # chapter6/
sys.path.insert(0, str(R.parent / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, GRAY = plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE, plot_spec.GRAY
INK = '#1A202C'
OUT = R / 'outputs' / '图件'
OUT.mkdir(parents=True, exist_ok=True)

fig = plt.figure(figsize=(5.75, 3.75))
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, 10), ylim=(0, 6.5))
ax.axis('off')

BOXES = [
    # (x, y, w, h, 色, 标题, 正文)
    (2.55, 5.62, 4.55, 1.40, BLUE, '第 5 章：系统侧缺供情景',
     'PR（即 PRS）、SPD、DPD\n逐秒缺供功率及事件记录'),
    (7.45, 5.62, 4.55, 1.40, GREEN, '居民活动与用电数据',
     'ATUS 时间利用日志\nACS 人口校准、RECS 电量标定'),
    (2.55, 3.92, 4.55, 1.32, BLUE, '分钟级系统缺供比例',
     '滤除数值微量缺供；按当秒负荷归一\n每 60 个样本取平均'),
    (7.45, 3.92, 4.55, 1.32, GREEN, '分钟级活动及用电曲线',
     '工作日与周末；核心活动层\n将预警时刻放置于不同钟点'),
]
for x, y, w, h, col, title, body in BOXES:
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.04',
                                facecolor='white', edgecolor=col, lw=1.1, zorder=2))
    ax.text(x, y + 0.36, title, ha='center', va='center', fontsize=8.6, color=col, zorder=3)
    ax.text(x, y - 0.25, body, ha='center', va='center', fontsize=7.9, color=INK, zorder=3,
            linespacing=1.5)

# 汇总框
ax.add_patch(FancyBboxPatch((5.0 - 3.15, 1.95 - 0.82), 6.30, 1.64, boxstyle='round,pad=0.04',
                            facecolor='#FFFAF0', edgecolor=ORANGE, lw=1.1, zorder=2))
ax.text(5.0, 1.95 + 0.45, '居民缺供分配与活动影响估计', ha='center', va='center', fontsize=8.6,
        color=ORANGE, zorder=3)
ax.text(5.0, 1.95 - 0.26,
        '以 γ 表示居民停电比例相对系统缺供比例的倍率\n叠加固定削减顺序，估计中断人数、时长和活动用电量',
        ha='center', va='center', fontsize=7.9, color=INK, linespacing=1.5, zorder=3)


def arrow(p0, p1):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=8, color=GRAY, lw=1.0,
                                 shrinkA=0, shrinkB=0, zorder=1))


arrow((2.55, 4.92), (2.55, 4.58))
arrow((7.45, 4.92), (7.45, 4.58))
arrow((2.55, 3.26), (3.05, 2.78))
arrow((7.45, 3.26), (6.95, 2.78))

ax.text(5.0, 0.45, '系统缺供不是居民停电观测；活动影响取决于分配假设。', ha='center', va='center',
        fontsize=7.2, color=GRAY)

plot_spec.save(fig, OUT / '图6-2_缺供与居民活动评估框架.png')
plt.close(fig)
print('已输出 图6-2')
