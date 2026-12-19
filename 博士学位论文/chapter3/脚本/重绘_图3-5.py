# -*- coding: utf-8 -*-
"""重绘 图3-5 补水中断后的冷端热—水力演化

原图（PIL 栅格管线，10.5 pt，色标列与主体并排三列）信息完整但"色标／状态"列拥挤。
本版按 5.75 in 画布重排为上下两块：全时段（水位、循环流量分数）与边界邻域（流量分数、
凝汽器入口水温、饱和温度、背压、机组出力），色标改为行末极值标注，灰度打印可辨。
数值全部由轨迹现算，并与正文冻结值断言：边界处流量 0.930、饱和温度 36.815 °C、背压 6.212 kPa(a)，
跳机前水位 0.998 m、出力 60.969 MW、边界后 145.3 s 保护跳机。
"""
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402
import 数据_第3章 as D  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, RED, GRAY = (plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE,
                                 plot_spec.RED, plot_spec.GRAY)
INK = '#1A202C'
F = D.FROZEN


def ramp(color):
    return LinearSegmentedColormap.from_list('r', ['#FFFFFF', color])


df, info, _ = D.trajectory()
t = df['time_s'].to_numpy()
b_s = F['boundary_s']
trip_s = info['trip_s']
assert trip_s == F['trip_s']

# 边界处（插值参考）与窗口起点的取值
i_b = int(round(b_s))
assert abs(df['qcw_frac'][i_b] - F['qcw_max']) < 0.002, df['qcw_frac'][i_b]
assert abs(df['tsat_c'][i_b] - F['tsat_min']) < 0.02, df['tsat_c'][i_b]
assert abs(df['pb_kpa'][i_b] - F['pb_min']) < 0.02, df['pb_kpa'][i_b]
assert abs(df['water_level_m'].iloc[-1] - F['level_min']) < 0.002
assert abs(df['p_mw'].max() - F['p_mw']) < 0.001

fig = plt.figure(figsize=(5.75, 6.10))
axA = fig.add_axes([0.315, 0.575, 0.545, 0.245])
axB = fig.add_axes([0.315, 0.135, 0.545, 0.300])

# ---------------- 全时段 ----------------
mA = t <= b_s
axA.set_title('（a）全时段：t = 0 至低水位边界（253.84 min）', loc='left', fontsize=8.6, color=INK,
              pad=6)
rowsA = [('集水池水位 h／m', df['water_level_m'][mA], BLUE, F['level_max'], F['level_min']),
         ('循环流量分数 x／1', df['qcw_frac'][mA], BLUE, 1.000, 0.930)]
for k, (lab, series, col, vmax, vmin) in enumerate(rowsA):
    y0 = len(rowsA) - 1 - k
    axA.imshow(np.asarray(series)[None, :], extent=[0, b_s / 60, y0 - 0.30, y0 + 0.30],
               aspect='auto', cmap=ramp(col), vmin=vmin, vmax=vmax, interpolation='bilinear',
               zorder=2)
    axA.text(1.02, y0, f'{vmax:.3f}'.rstrip('0').rstrip('.') if vmax > 1.5 else f'{vmax:.3f}',
             transform=axA.get_yaxis_transform(), ha='left', va='center', fontsize=7.2, color=GRAY)
    axA.text(1.02, y0 - 0.36, f'{vmin:.3f}', transform=axA.get_yaxis_transform(), ha='left',
             va='center', fontsize=7.2, color=GRAY)
axA.set_yticks(range(len(rowsA)))
axA.set_yticklabels([r[0] for r in rowsA][::-1], fontsize=7.8)
axA.set_ylim(-0.55, len(rowsA) - 0.45)
axA.set_xlim(0, b_s / 60)
axA.set_xlabel('补水中断后时间／min', fontsize=8.2)
axA.set_xticks([0, 60, 120, 180, 240])
# panel 标记已由 axes 标题承担
for s in ('top', 'right', 'left'):
    axA.spines[s].set_visible(False)
axA.tick_params(axis='y', length=0)

# ---------------- 边界邻域 ----------------
w0, w1 = b_s - 30, trip_s
mB = (t >= w0) & (t <= w1)
tw = (t[mB] - b_s)
axB.set_title('（b）边界邻域：低水位边界前 30 s 至保护跳机（边界后 145.3 s）', loc='left',
              fontsize=8.6, color=INK, pad=6)
rowsB = [('循环流量分数 x／1', df['qcw_frac'][mB], BLUE, F['qcw_max'], 0.0),
         ('凝汽器入口水温／°C', df['tin_c'][mB], GREEN, F['tin_max'], F['tin_min']),
         ('凝汽器饱和温度／°C', df['tsat_c'][mB], GREEN, F['tsat_max'], F['tsat_min']),
         ('凝汽器背压／kPa(a)', df['pb_kpa'][mB], RED, F['pb_max'], F['pb_min'])]
for k, (lab, series, col, vmax, vmin) in enumerate(rowsB):
    y0 = len(rowsB) - 1 - k
    axB.imshow(np.asarray(series)[None, :], extent=[tw[0], tw[-1], y0 - 0.30, y0 + 0.30],
               aspect='auto', cmap=ramp(col), vmin=vmin, vmax=vmax, interpolation='bilinear',
               zorder=2)
    axB.text(1.02, y0 + 0.10, f'{vmax:.2f}', transform=axB.get_yaxis_transform(), ha='left',
             va='center', fontsize=7.2, color=GRAY)
    axB.text(1.02, y0 - 0.26, f'{vmin:.2f}', transform=axB.get_yaxis_transform(), ha='left',
             va='center', fontsize=7.2, color=GRAY)

# 出力状态带
yP = -1
axB.add_patch(plt.Rectangle((tw[0], yP - 0.30), tw[-1] - tw[0], 0.60, facecolor='#F0FFF4',
                            edgecolor='none', zorder=1))
axB.plot([tw[0], tw[-1]], [yP - 0.30, yP - 0.30], color=GREEN, lw=1.4, zorder=2)
axB.plot([tw[0], tw[-1]], [yP + 0.30, yP + 0.30], color=GREEN, lw=1.4, zorder=2)
axB.text((tw[0] + tw[-1]) / 2, yP, '机组实际出力 P = 60.969 MW', ha='center', va='center',
         fontsize=7.8, color=GREEN, zorder=3)
axB.plot([tw[-1]], [yP - 0.30], 'D', ms=4.4, color=RED, zorder=4)
axB.text(1.02, yP, '→ 0', transform=axB.get_yaxis_transform(), ha='left', va='center',
         fontsize=7.2, color=RED)

axB.axvline(0, color=GRAY, lw=0.9, ls=(0, (4, 2)), zorder=1)
axB.axvline(tw[-1], color=RED, lw=0.9, ls=(0, (4, 2)), zorder=1)
axB.set_yticks(range(-1, len(rowsB)))
axB.set_yticklabels(['机组实际出力 P／MW'] + [r[0] for r in rowsB][::-1], fontsize=7.8)
axB.set_ylim(-1.55, len(rowsB) - 0.45)
axB.set_xlim(tw[0], tw[-1] + 6)
axB.set_xticks([-30, 0, 30, 60, 90, 120, 145.3])
axB.set_xticklabels(['-30', '0', '30', '60', '90', '120', '145.3'])
axB.set_xlabel('相对低水位边界时间／s', fontsize=8.2)
for s in ('top', 'right', 'left'):
    axB.spines[s].set_visible(False)
axB.tick_params(axis='y', length=0)

fig.text(0.315, 0.035, '虚线：低水位边界（左）与保护跳机（右）；色标最小值取边界邻域起点，最大值取窗口末值',
         fontsize=6.8, color=GRAY)

plot_spec.save(fig, D.OUT / '图3-5_冷端热-水力演化.png')
plt.close(fig)
print('已输出 图3-5')
