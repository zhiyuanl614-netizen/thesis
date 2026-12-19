# -*- coding: utf-8 -*-
"""按绘图规范重绘 图2-11、图2-12（第2章 图表重绘 · 第1批）

问题：原图按 12.0/12.2 in 宽绘制、图内字号 6.0—8.0 pt，插入正文后宽度仅 14.6 cm（5.75 in），
     等效字号被压缩到 3—4 pt，肉眼难辨。
做法：按**终稿实际尺寸 5.75 in 宽**重绘，字号直接取 8—9 pt；面板由横排三栏改为两行，
     内容密度下降、字号回到可读区间。
输出：chapter2/03_图件/图2-11_韧性策略类目与领域分布空白.png / 图2-12_召回基线与误差分解.png
      （PNG 600 dpi + 同名 PDF 留档）
"""
import json
import math
import pathlib
import sys
from collections import Counter, defaultdict

import numpy as np
import matplotlib

matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch

R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R.parent / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402

plot_spec.apply()
BLUE, GREEN, RED, ORANGE, GRAY, LIGHT = (plot_spec.BLUE, plot_spec.GREEN, plot_spec.RED,
                                         plot_spec.ORANGE, plot_spec.GRAY, plot_spec.LIGHT)
INK = '#1A202C'
OUT = R / '03_图件'
OUT.mkdir(exist_ok=True)
FS = plot_spec.SIZE_BASE          # 9 pt 基准
FT = FS - 1                       # 8 pt 刻度/图例

# ============================ 图2-11 ============================
GAP = json.loads((R / '01_数据表/03_缺口与级联判定/v85_gap_aggregates.json').read_text(encoding='utf-8-sig'))
g1 = GAP['gap1']
DOMS = ['water_power', 'multi_energy', 'power', 'water', 'gas_power']
DOM_ZH = ['水电', '多能', '电力', '供水', '气电']
dom_tot = [sum(v.get(d, 0) for v in g1.values()) for d in DOMS]
dom_unk = [g1['unknown'].get(d, 0) for d in DOMS]
dom_rest = [t - u for t, u in zip(dom_tot, dom_unk)]
assert sum(dom_tot) == 1097 and sum(dom_unk) == 229 and sum(dom_rest) == 868

SYN = {
    'infrastructure hardening': '基础设施加固', 'infrastructure_hardening': '基础设施加固',
    'infrastructure hardening strategy': '基础设施加固', '防灾加固': '基础设施加固',
    '防灾加固策略': '基础设施加固', 'hardening': '基础设施加固', 'hardening strategy': '基础设施加固',
    'hardening_strategy': '基础设施加固', 'hardening measures': '基础设施加固',
    'hardening strategies': '基础设施加固', 'physical hardening': '基础设施加固',
    'structural hardening': '基础设施加固', 'restoration strategy': '恢复策略',
    'restoration_strategy': '恢复策略', 'restoration strategies': '恢复策略',
    'restoration': '恢复策略', 'recovery strategy': '恢复策略', 'service restoration': '恢复策略',
    'service restoration strategy': '恢复策略', 'resilience enhancement': '韧性提升',
    'resilience enhancement strategy': '韧性提升', 'resilience enhancement strategies': '韧性提升',
    'resilience strategy': '韧性提升', '韧性优化/提升策略': '韧性提升', '韧性提升策略': '韧性提升',
    '韧性优化策略': '韧性提升', '韧性策略': '韧性提升', 'demand response': '需求响应',
    'demand response strategy': '需求响应', 'demand response strategies': '需求响应',
    'demand response programs': '需求响应', '需求响应': '需求响应',
    'network reconfiguration': '网络重构', 'network_reconfiguration': '网络重构',
    'network reconfiguration strategy': '网络重构', 'network reconfiguration strategies': '网络重构',
    'reconfiguration': '网络重构', 'reconfiguration strategy': '网络重构',
    'reconfiguration measure': '网络重构', 'topology reconfiguration': '网络重构',
    'operational strategy': '运行策略', 'operational_strategy': '运行策略',
    'operational strategies': '运行策略', 'emergency response strategy': '应急响应策略',
    'emergency response strategies': '应急响应策略', 'emergency_response_strategy': '应急响应策略',
    'emergency response': '应急响应策略', '应急响应策略': '应急响应策略',
    'load shedding': '切负荷', 'load shedding strategy': '切负荷', 'load shedding strategies': '切负荷',
    'operational constraint': '运行约束', 'operational constraints': '运行约束',
    'operational_constraint': '运行约束', 'protection strategy': '防护策略',
    'protection strategies': '防护策略', 'protection_strategies': '防护策略',
}
gm = defaultdict(Counter)
for k, d in g1.items():
    if k in {'unknown', 'uknown', 'str'}:
        continue
    canon = SYN.get(k, k)
    for dom, v in d.items():
        gm[canon][dom] += v
top10 = sorted(gm.items(), key=lambda x: (-sum(x[1].values()), x[0]))[:10]
rows_lbl = [n for n, _ in top10]
mat = np.array([[c[d] for d in DOMS] for _, c in top10], dtype=int)
row_sums = mat.sum(axis=1)
assert mat.sum() == 287

fig = plt.figure(figsize=(5.75, 5.2), layout='constrained')
gs = fig.add_gridspec(2, 2, height_ratios=[1.55, 1.0], width_ratios=[1, 0.03], hspace=0.30, wspace=0.03)

ax = fig.add_subplot(gs[0, 0])
cmap = LinearSegmentedColormap.from_list('spec_blue', ['#F7FAFC', '#BEE3F8', BLUE])
im = ax.imshow(mat, cmap=cmap, aspect='auto')
ax.set_xticks(range(len(DOM_ZH)))
ax.set_xticklabels(DOM_ZH, fontsize=FT, color=INK)
ax.set_yticks(range(len(rows_lbl)))
ax.set_yticklabels(rows_lbl, fontsize=FT, color=INK)
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
vmax = mat.max()
for i in range(mat.shape[0]):
    for j in range(mat.shape[1]):
        v = mat[i, j]
        ax.text(j, i, str(v), ha='center', va='center', fontsize=FT,
                color='white' if v > 0.55 * vmax else INK)
ax.set_title('（a）', loc='left', fontsize=FS + 0.5, fontweight='bold', pad=6)
cax = fig.add_subplot(gs[0, 1])
cb = fig.colorbar(im, cax=cax)
cb.set_label('策略节点—文献对计数', fontsize=FT - 0.5, color=GRAY)
cb.ax.tick_params(labelsize=FT - 1, colors=GRAY)
cb.outline.set_visible(False)

ax2 = fig.add_subplot(gs[1, 0])
y = np.arange(len(DOM_ZH))[::-1]
ax2.barh(y, dom_rest, color=GREEN, height=0.58, label='可归入具体策略')
ax2.barh(y, dom_unk, left=dom_rest, color=RED, height=0.58, label='类别标注缺失（unknown）')
for yi, t, r, u in zip(y, dom_tot, dom_rest, dom_unk):
    ax2.text(t + 8, yi, f'{t}', va='center', ha='left', fontsize=FT, color=INK, fontweight='bold')
    if u >= 30:
        ax2.text(r + u / 2, yi, f'{u}', va='center', ha='center', fontsize=FT - 1, color='white')
ax2.set_yticks(y)
ax2.set_yticklabels(DOM_ZH, fontsize=FT, color=INK)
ax2.set_xlim(0, 520)
ax2.set_xlabel('策略节点—文献对数（总计 1 097 对）', fontsize=FS - 0.5)
ax2.tick_params(labelsize=FT - 0.5)
for s in ('top', 'right'):
    ax2.spines[s].set_visible(False)
ax2.grid(axis='x')
ax2.set_axisbelow(True)
ax2.legend(loc='lower right', fontsize=FT - 1, ncol=1)
ax2.set_title('（b）', loc='left', fontsize=FS + 0.5, fontweight='bold', pad=6)
plot_spec.save(fig, OUT / '图2-11_韧性策略类目与领域分布空白.png')
plt.close(fig)

# ============================ 图2-12 ============================
def se(k, n):
    p = k / n
    return math.sqrt(p * (1 - p) / n) * 100

fig = plt.figure(figsize=(5.75, 4.55), layout='constrained')
gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 0.95], hspace=0.20, wspace=0.28)

# (a) 召回基线
ax = fig.add_subplot(gs[0, :])
lbl = ['字面规则匹配', 'Qwen 单模型', 'DeepSeek 单模型', '双模型并集 Q∪D', '人工穷举（基准）']
val = [5 / 197 * 100, 70 / 155 * 100, 90 / 155 * 100, 103 / 155 * 100, 100.0]
err = [se(5, 197), se(70, 155), se(90, 155), se(103, 155), 0.0]
cols = [ORANGE, LIGHT, BLUE, GREEN, GRAY]
yy = np.arange(len(lbl))[::-1]
ax.barh(yy, val, height=0.58, color=cols, edgecolor='none')
ax.errorbar(val[:4], yy[:4], xerr=err[:4], fmt='none', ecolor=INK, elinewidth=0.9, capsize=3)
ax.set_yticks(yy)
ax.set_yticklabels(lbl, fontsize=FT, color=INK)
ax.set_xlim(0, 132)
ax.set_xlabel('召回率 / 匹配率 / %', fontsize=FS - 0.5)
ax.tick_params(labelsize=FT - 0.5)
for yi, v, e, bm in zip(yy, val, err, [0, 0, 0, 0, 1]):
    ax.text(v + e + 2.5, yi, f'{v:.1f}%' if bm else f'{v:.1f}%（±{e:.1f}pp）',
            va='center', ha='left', fontsize=FT - 1, color=INK, fontweight='bold' if yi == yy[3] else 'normal')
ax.text(0.985, 0.55, '并集增益 +21.3pp（较 Qwen）\n+8.4pp（较 DeepSeek）\nJaccard = 0.031',
        transform=ax.transAxes, ha='right', va='top', fontsize=FT - 1.5, color=GRAY, linespacing=1.5)
for s in ('top', 'right'):
    ax.spines[s].set_visible(False)
ax.grid(axis='x')
ax.set_axisbelow(True)
ax.set_title('（a）', loc='left', fontsize=FS + 0.5, fontweight='bold', pad=6)

# (b) 精确率 / 召回率 / F1
ax = fig.add_subplot(gs[1, 0])
met = ['精确率 P', '召回率 R', 'F1']
ent = [784 / 825 * 100, 103 / 155 * 100, 78.2]
rel = [33 / 46 * 100, 33 / 69 * 100, 57.4]
ent_e = [se(784, 825), se(103, 155), 0.0]
rel_e = [se(33, 46), se(33, 69), 0.0]
xp = np.arange(len(met))
bw = 0.36
ax.bar(xp - bw / 2, ent, width=bw, color=BLUE, label='实体层')
ax.bar(xp + bw / 2, rel, width=bw, color=RED, label='关系层')
ax.errorbar(xp[:2] - bw / 2, ent[:2], yerr=ent_e[:2], fmt='none', ecolor=INK, elinewidth=0.9, capsize=2.6)
ax.errorbar(xp[:2] + bw / 2, rel[:2], yerr=rel_e[:2], fmt='none', ecolor=INK, elinewidth=0.9, capsize=2.6)
for i in range(3):
    ax.text(xp[i] - bw / 2, ent[i] + ent_e[i] + 2.0, f'{ent[i]:.1f}', ha='center', va='bottom', fontsize=FT - 1, color=BLUE)
    ax.text(xp[i] + bw / 2, rel[i] + rel_e[i] + 2.0, f'{rel[i]:.1f}', ha='center', va='bottom', fontsize=FT - 1, color=RED)
ax.set_xticks(xp)
ax.set_xticklabels(met, fontsize=FT, color=INK)
ax.set_ylim(0, 132)
ax.set_ylabel('得分 / %', fontsize=FS - 0.5)
ax.tick_params(labelsize=FT - 0.5)
for s in ('top', 'right'):
    ax.spines[s].set_visible(False)
ax.grid(axis='y')
ax.set_axisbelow(True)
ax.legend(loc='upper right', fontsize=FT - 1.5)
ax.set_title('（b）', loc='left', fontsize=FS + 0.5, fontweight='bold', pad=6)

# (c) 逐字可溯率
ax = fig.add_subplot(gs[1, 1])
lc = ['实体\n摘要', '实体\n全文', '关系\n摘要', '全文\n修前', '全文\n修后']
vc = [96.2, 95.7, 93.5, 73.8, 82.6]
cc = [BLUE, BLUE, GREEN, ORANGE, GREEN]
xc = np.arange(len(lc))
ax.bar(xc, vc, width=0.60, color=cc, edgecolor='none')
plot_spec.reference(ax, y=95.0, label='G1 门槛 95%', color=RED, ls='--', lw=1.0)
for xi, v in zip(xc, vc):
    ax.text(xi, v + 1.6, f'{v:.1f}', ha='center', va='bottom', fontsize=FT - 1, color=INK)
ax.annotate('+8.8pp', xy=(4, 88.5), xytext=(2.75, 112), ha='center', fontsize=FT - 1.5, color=ORANGE,
            arrowprops=dict(arrowstyle='->', color=ORANGE, lw=0.9, connectionstyle='arc3,rad=-0.25'))
ax.set_xticks(xc)
ax.set_xticklabels(lc, fontsize=FT - 1, color=INK)
ax.set_ylim(0, 132)
ax.set_ylabel('逐字可溯率 T / %', fontsize=FS - 0.5)
ax.tick_params(labelsize=FT - 0.5)
for s in ('top', 'right'):
    ax.spines[s].set_visible(False)
ax.grid(axis='y')
ax.set_axisbelow(True)
h = [Patch(facecolor=BLUE, label='实体层'), Patch(facecolor=GREEN, label='关系层'),
     Patch(facecolor=ORANGE, label='关系全文（修前）')]
ax.legend(handles=h, loc='upper center', bbox_to_anchor=(0.5, -0.30), fontsize=FT - 2, ncol=3,
          columnspacing=1.0, handlelength=1.4)
ax.set_title('（c）', loc='left', fontsize=FS + 0.5, fontweight='bold', pad=6)

plot_spec.save(fig, OUT / '图2-12_召回基线与误差分解.png')
plt.close(fig)
print('已输出：', [p.name for p in sorted(OUT.glob('图2-1[12]*.png'))])
