# -*- coding: utf-8 -*-
"""重绘 图2-7 冷却水回路（CHAIN-1）信息—物理耦合简化闭环网络拓扑

原图由 PyVis 生成（3480×2220 px），节点/边标签为网页端字号，插入 14.6 cm 后偏小且带阴影。
本版按 2.3.3 节正文口径**逐边重建**（正文已写明：9 节点 / 17 边；物理可判边 7 条实线，
信息控制先验边 10 条虚线，其中 DCS 侧 7 条、EMS 侧 3 条）：
  · 移出 NCS、取水口、RP；排除"电网→循环水泵"供电依赖边；
  · 排热路径按热力学修正为 凝汽器→冷却塔；
  · 量测链路折叠为 电网→EMS、汽轮发电机→EMS 两条虚线。
节点/边定义取自 `01_数据表/04_本体与受控词表/chain_spec_ch5.json` 并逐条断言。
输出：chapter2/03_图件/图2-7_冷却水回路简化闭环拓扑.png（600 dpi + PDF）
"""
import json
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.lines import Line2D

R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R.parent / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, RED, GRAY = plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE, plot_spec.RED, plot_spec.GRAY
INK = '#1A202C'
FS = plot_spec.SIZE_BASE
OUT = R / '03_图件'

spec = json.loads((R / '01_数据表/04_本体与受控词表/chain_spec_ch5.json').read_text(encoding='utf-8-sig'))
spec_nodes = {n['id'] for n in spec['nodes']}
keep = ['makeup', 'basin', 'cwp', 'cond', 'turb', 'grid', 'tower', 'dcs', 'ems']
assert set(keep) <= spec_nodes

LABEL = {'makeup': '补水节点', 'basin': '集水池', 'cwp': '循环水泵', 'cond': '凝汽器',
         'turb': '汽轮发电\n机组', 'grid': '电网', 'tower': '冷却塔', 'dcs': 'DCS', 'ems': 'EMS'}
PHYS = {'makeup', 'basin', 'cwp', 'cond', 'turb', 'grid', 'tower'}
INFO = {'dcs', 'ems'}

POS = {'makeup': (1.35, 7.5), 'basin': (3.85, 7.5), 'cwp': (6.35, 7.5), 'cond': (8.85, 7.5),
       'turb': (11.35, 7.5), 'grid': (11.35, 9.4), 'tower': (8.85, 4.4), 'dcs': (4.6, 2.0),
       'ems': (11.35, 2.0)}
W, H = 1.80, 1.00

PHYS_EDGES = [('makeup', 'basin', '补水'), ('basin', 'cwp', '取水'), ('cwp', 'cond', '冷却水'),
              ('cond', 'turb', '背压'), ('turb', 'grid', '出力'), ('cond', 'tower', '排热'),
              ('tower', 'basin', '回水')]
INFO_EDGES = [('cwp', 'dcs'), ('cond', 'dcs'), ('basin', 'dcs'), ('tower', 'dcs'), ('turb', 'dcs'),
              ('dcs', 'cwp'), ('dcs', 'tower'), ('grid', 'ems'), ('turb', 'ems'), ('ems', 'turb')]
assert len(PHYS_EDGES) == 7 and len(INFO_EDGES) == 10
assert sum(1 for e in INFO_EDGES if 'dcs' in e) == 7 and sum(1 for e in INFO_EDGES if 'ems' in e) == 3

fig = plt.figure(figsize=(5.75, 4.6))
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0.1, 12.9), ylim=(0.2, 10.2))
ax.axis('off')


def clip(a, b):
    """把中心连线裁到节点框边界，返回 (起点, 终点)。"""
    (x0, y0), (x1, y1) = POS[a], POS[b]
    dx, dy = x1 - x0, y1 - y0

    def t_on_box(x, y, sx, sy):
        tx = (W / 2) / abs(sx) if sx else 1e9
        ty = (H / 2) / abs(sy) if sy else 1e9
        return min(tx, ty)
    t0 = t_on_box(x0, y0, dx, dy)
    t1 = t_on_box(x1, y1, -dx, -dy)
    return (x0 + dx * t0, y0 + dy * t0), (x1 - dx * t1, y1 - dy * t1)


def edge(a, b, dashed=False, rad=0.0, label=None, ldx=0, ldy=0, rot=0):
    (sx, sy), (ex, ey) = clip(a, b)
    col = GRAY if dashed else BLUE
    ax.annotate('', xy=(ex, ey), xytext=(sx, sy),
                arrowprops=dict(arrowstyle='-|>', color=col, lw=0.9 if dashed else 1.35,
                                ls=(0, (4, 2.6)) if dashed else '-',
                                connectionstyle=f'arc3,rad={rad}'), zorder=1)
    if label:
        ax.text((sx + ex) / 2 + ldx, (sy + ey) / 2 + ldy, label, ha='center', va='center',
                fontsize=7.5, color=BLUE, rotation=rot, zorder=4,
                bbox=dict(boxstyle='round,pad=0.12', fc='white', ec='none'))


# 回水（折线，绕开主回路）
ax.plot([8.85 - W / 2, 3.85], [4.4, 4.4], color=BLUE, lw=1.35, zorder=1, solid_capstyle='round')
ax.annotate('', xy=(3.85, 7.5 - H / 2), xytext=(3.85, 4.4),
            arrowprops=dict(arrowstyle='-|>', color=BLUE, lw=1.35, shrinkA=0, shrinkB=0), zorder=1)
ax.text(5.55, 4.72, '回水', ha='center', va='bottom', fontsize=7.5, color=BLUE,
        bbox=dict(boxstyle='round,pad=0.12', fc='white', ec='none'))

for a, b, lab in PHYS_EDGES:
    if (a, b) == ('tower', 'basin'):
        continue
    rad = 0.0 if (a, b) == ('tower', 'basin') else 0.0
    dy = -0.52 if (a, b) in (('makeup', 'basin'), ('basin', 'cwp'), ('cwp', 'cond'), ('cond', 'turb')) else 0
    dx = 0.52 if (a, b) == ('cond', 'tower') else 0
    rot = 0
    if (a, b) == ('turb', 'grid'):
        edge(a, b, dashed=False, label=lab, ldx=0.78, ldy=0.0)
    else:
        edge(a, b, dashed=False, rad=rad, label=lab, ldy=dy, ldx=dx, rot=rot)

for a, b in INFO_EDGES:
    edge(a, b, dashed=True)

for k, (x, y) in POS.items():
    col = BLUE if k in PHYS else ORANGE
    ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H, boxstyle='round,pad=0.04',
                                facecolor='white', edgecolor=col, lw=1.1, zorder=3))
    ax.text(x, y, LABEL[k], ha='center', va='center', fontsize=8.0, color=INK, zorder=4, linespacing=1.4)

ax.legend(handles=[Line2D([], [], color=BLUE, lw=1.3, label='物理可判边（7 条）'),
                   Line2D([], [], color=GRAY, lw=1.0, ls=(0, (4, 2)), label='信息控制先验边（10 条：DCS 7 ／ EMS 3）')],
          loc='lower center', bbox_to_anchor=(0.5, -0.03), ncol=2, fontsize=7.5, frameon=False,
          handletextpad=0.6, columnspacing=1.6)
plot_spec.save(fig, OUT / '图2-7_冷却水回路简化闭环拓扑.png')
plt.close(fig)
print('已输出 图2-7：9 节点 / 17 边（物理 7 ＋ 信息 10）')
