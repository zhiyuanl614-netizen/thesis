# -*- coding: utf-8 -*-
"""重绘 图2-4 水—电级联知识图谱跨文献共识核心网类别聚类拓扑（doc_lb ≥ 2，不含 SRC）

原图 14.6×9.6 cm、3386×2227 px，1 743 个节点与 4 249 条边叠在一起且图内字号约 4 pt。
本版按终稿尺寸 5.75 in 宽重画：节点按 9 类领域分簇（簇半径随该类节点数开方缩放），
边以低透明度灰线铺底，簇心只标"类名＋节点数"，字号 8—9 pt；配色按语义三层。
数据口径与原图一致：doc_lb ≥ 2 的共识核心 1 743 节点 / 4 249 边（现场断言）。
"""
import csv
import math
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R.parent / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, RED, GRAY = plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE, plot_spec.RED, plot_spec.GRAY
INK = '#1A202C'
FS = plot_spec.SIZE_BASE
OUT = R / '03_图件'

nodes = {r['l2_clean_id']: r for r in
         csv.DictReader(open(R / '01_数据表/05_清洗归一图_L2_clean/nodes_l2_clean.csv', encoding='utf-8-sig'))
         if r['type'] != 'SRC'}
edges = [e for e in csv.DictReader(open(R / '01_数据表/05_清洗归一图_L2_clean/edges_l2_clean.csv',
                                        encoding='utf-8-sig'))
         if e['source_clean'] in nodes and e['target_clean'] in nodes]
core = {k for k, r in nodes.items() if int(r['doc_count_lb']) >= 2}
core_e = [e for e in edges if e['source_clean'] in core and e['target_clean'] in core]
assert len(core) == 1743 and len(core_e) == 4249, (len(core), len(core_e))

ORDER = ['FAC', 'SYS', 'MTH', 'DIS', 'IND', 'CAS', 'THY', 'STR', 'IMP']
ZH = {'FAC': '设施设备', 'SYS': '系统', 'MTH': '方法模型', 'DIS': '故障扰动', 'IND': '评价指标',
      'CAS': '研究案例', 'THY': '基础理论', 'STR': '优化策略', 'IMP': '影响评价'}
TIER = {'FAC': BLUE, 'SYS': BLUE, 'DIS': BLUE, 'IMP': BLUE,
        'MTH': GREEN, 'IND': GREEN, 'THY': GREEN, 'STR': GREEN, 'CAS': ORANGE}
SHADE = {'FAC': '#2B6CB0', 'SYS': '#4299E1', 'DIS': '#63B3ED', 'IMP': '#90CDF4',
         'MTH': '#2F855A', 'IND': '#48A06B', 'THY': '#68B884', 'STR': '#8FCDA1', 'CAS': '#B7791F'}

rng = np.random.default_rng(7)
buckets = {t: [k for k in core if nodes[k]['type'] == t] for t in ORDER}
nmax = max(len(v) for v in buckets.values())

# 3×3 网格布局：每类占一格，簇半径随 sqrt(n) 缩放，避免相互压叠
CELL = 1.0
CENT = {t: (0.5 + (i % 3) * CELL, 2.5 - (i // 3) * CELL) for i, t in enumerate(ORDER)}
pos = {}
for t in ORDER:
    cx, cy = CENT[t]
    ids = buckets[t]
    rad = 0.34 * math.sqrt(len(ids) / nmax)
    rr = rad * np.sqrt(rng.random(len(ids)))
    th = rng.random(len(ids)) * 2 * np.pi
    for k, r_, a_ in zip(ids, rr, th):
        pos[k] = (cx + r_ * math.cos(a_), cy + r_ * math.sin(a_) - 0.05)

fig = plt.figure(figsize=(5.75, 5.05))
ax = fig.add_axes([0.01, 0.10, 0.98, 0.85])
ax.set(xlim=(-0.05, 3.05), ylim=(-0.05, 3.22))
ax.set_aspect('equal')
ax.axis('off')

for e in core_e:
    a, b = pos[e['source_clean']], pos[e['target_clean']]
    ax.plot([a[0], b[0]], [a[1], b[1]], color='#A0AEC0', lw=0.14, alpha=0.30, zorder=1)

for t in ORDER:
    xs = [pos[k][0] for k in buckets[t]]
    ys = [pos[k][1] for k in buckets[t]]
    ax.scatter(xs, ys, s=3.0, c=SHADE[t], linewidths=0, zorder=3, alpha=0.95)

# 簇心标注
for t in ORDER:
    cx, cy = CENT[t]
    ax.text(cx, cy + 0.40, f'{ZH[t]}（{len(buckets[t])}）', ha='center', va='center', fontsize=7.5,
            color=INK, zorder=4, bbox=dict(boxstyle='round,pad=0.18', fc='white', ec=SHADE[t], lw=0.7))

ax.text(1.5, 3.02, f'共识核心（doc_lb ≥ 2）：{len(core)} 节点 ／ {len(core_e)} 边', ha='center', va='bottom',
        fontsize=8, color=GRAY)

fig.legend(handles=[Line2D([], [], marker='o', ls='', markerfacecolor=BLUE, markersize=5, label='物理与对象层（SYS/FAC/DIS/IMP）'),
                   Line2D([], [], marker='o', ls='', markerfacecolor=GREEN, markersize=5, label='方法与决策层（THY/MTH/STR/IND）'),
                   Line2D([], [], marker='o', ls='', markerfacecolor=ORANGE, markersize=5, label='验证层（CAS）')],
          loc='lower center', bbox_to_anchor=(0.5, 0.02), ncol=3, fontsize=7, frameon=False,
          handletextpad=0.4, columnspacing=1.2)

plot_spec.save(fig, OUT / '图2-4_共识核心网类别聚类拓扑.png')
plt.close(fig)
print('已输出 图2-4：', {t: len(buckets[t]) for t in ORDER})
