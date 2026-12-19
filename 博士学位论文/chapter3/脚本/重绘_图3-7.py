# -*- coding: utf-8 -*-
"""重绘 图3-7 机组退出后的电网再调度与供电损失

原图（PIL 栅格，10.5 pt，三面板，14.7 × 12.4 cm）信息完整，仅图例占两行、面板标题分散。
本版按 5.75 in 画布重排，三面板共享 x 轴（保护跳机后时间／min），标题左对齐：
（a）健康机组增发量（5 台堆叠）＋退出注入 60.969 MW 参考线；（b）未供电功率；
（c）累计 ENS。断言：峰值 60.969 MW、切负荷清零 39.00 min、终值 18.886 MWh。
"""
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
import numpy as np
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

df, info, extra = D.trajectory()
trip_s = info['trip_s']
e = extra[extra['time_s'] >= trip_s].copy()
e['t_min'] = (e['time_s'] - trip_s) / 60

GEN_COLS = ['p_g1', 'p_g22', 'p_g27', 'p_g23', 'p_g13']
inc = e[GEN_COLS] - e[GEN_COLS].iloc[0]
total_inc = inc.sum(axis=1)
ens = np.trapezoid(e['shed_mw'].to_numpy(), e['time_s'].to_numpy()) / 3600

assert abs(e['shed_mw'].max() - F['peak_unserved_mw']) < 0.01
assert abs(total_inc.max() - F['p_mw']) < 0.2, total_inc.max()
assert abs(ens - F['ens_mwh']) < 0.02, ens
shed_end = e.loc[e['shed_mw'] > 1e-6, 't_min'].max()
assert abs(shed_end - F['shed_min']) < 0.05
pre = extra[extra['time_s'] < trip_s].iloc[-1]
assert abs(pre['p_g2'] - F['p_mw']) < 0.01, pre['p_g2']

fig = plt.figure(figsize=(5.75, 5.45))
axA = fig.add_axes([0.135, 0.700, 0.790, 0.230])
axB = fig.add_axes([0.135, 0.400, 0.790, 0.215])
axC = fig.add_axes([0.135, 0.110, 0.790, 0.200])

colors = [BLUE, '#5B8FC9', '#9CB8DC', GREEN, '#71B394']
labels = ['节点 1', '节点 22', '节点 27', '节点 23', '节点 13']
axA.stackplot(e['t_min'], [inc[c] for c in GEN_COLS], colors=colors, labels=labels,
              edgecolor='white', linewidth=0.4)
axA.axhline(F['p_mw'], color=GRAY, lw=0.9, ls=(0, (4, 2)))
axA.axvline(shed_end, color=GREEN, lw=0.9, ls=(0, (4, 2)))
axA.text(e['t_min'].max() - 0.3, F['p_mw'] + 1.5, '退出注入 60.969 MW', fontsize=7.0, color=GRAY,
         ha='right', va='bottom')
axA.set_title('（a）健康机组增发量（合计 60.969 MW）', loc='left', fontsize=8.6, color=INK, pad=6)
axA.set_ylabel('增发／MW', fontsize=8.0)
axA.set_ylim(0, 74)
axA.legend(loc='upper left', fontsize=7.0, ncol=3, frameon=False, handlelength=1.2,
           handletextpad=0.4, columnspacing=1.0)

axB.plot(e['t_min'], e['shed_mw'], color=RED, lw=1.2)
axB.fill_between(e['t_min'], 0, e['shed_mw'], color=RED, alpha=0.10)
axB.axvline(shed_end, color=GREEN, lw=0.9, ls=(0, (4, 2)))
axB.text(shed_end + 0.5, 54, '切负荷清零 39.00 min', fontsize=7.0, color=GREEN, va='top')
axB.text(0.4, 54, '峰值 60.969 MW', fontsize=7.0, color=RED, va='top')
axB.set_title('（b）未供电功率', loc='left', fontsize=8.6, color=INK, pad=6)
axB.set_ylabel('功率／MW', fontsize=8.0)
axB.set_ylim(0, 68)

cum = np.concatenate([[0], np.cumsum(
    0.5 * (e['shed_mw'].to_numpy()[1:] + e['shed_mw'].to_numpy()[:-1])
    * np.diff(e['time_s'].to_numpy()))]) / 3600
axC.plot(e['t_min'], cum, color=BLUE, lw=1.2)
axC.fill_between(e['t_min'], 0, cum, color=BLUE, alpha=0.10)
axC.axvline(shed_end, color=GREEN, lw=0.9, ls=(0, (4, 2)))
axC.text(e['t_min'].max() - 0.3, F['ens_mwh'] + 1.2, '终值 18.886 MWh', fontsize=7.2, color=BLUE,
         ha='right', va='bottom')
axC.set_title('（c）累计缺供电量', loc='left', fontsize=8.6, color=INK, pad=6)
axC.set_ylabel('累计 ENS／MWh', fontsize=8.0)
axC.set_xlabel('保护跳机后时间／min', fontsize=8.2)
axC.set_ylim(0, 22)
axC.set_xlim(0, e['t_min'].max())

for ax in (axA, axB, axC):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.set_xlim(0, e['t_min'].max())
    ax.grid(axis='y')
for ax in (axA, axB):
    ax.set_xticklabels([])

plot_spec.save(fig, D.OUT / '图3-7_电网再调度与供电损失.png')
plt.close(fig)
print(f'已输出 图3-7：峰值 {e["shed_mw"].max():.3f} MW；ENS {ens:.3f} MWh；清零 {shed_end:.2f} min')
