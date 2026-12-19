# -*- coding: utf-8 -*-
"""重绘 图2-5 理论与方法知识谱系核心拓扑网络与高频节点（THY + MTH）

原图 12.2×5.75 in、字号 5.75—6.9 pt，插入正文 14.6 cm 后等效约 2.8—3.3 pt。
本版：画布取终稿实际尺寸 5.75 in 宽，字号 7.5—9 pt；拓扑单独占一行，两张统计面板下移并截断到可读类别数。
数据与判据与原脚本一致：THY+MTH、doc_lb ≥ 2、取最大连通块（断言 112 节点 / 124 对）。
输出：chapter2/03_图件/图2-5_理论与方法知识谱系核心拓扑网络.png（600 dpi + PDF）
"""
import sys
import pathlib
from collections import Counter

import numpy as np
from matplotlib import pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import 重绘_网络图_公共 as K  # noqa: E402

nodes, edges = K.load_graph()
ZH_NODE = K.zh_dict('make_fig2_05_topo.py', 'ZH_NODE')
ZH_PRED = K.zh_dict('make_fig2_05_topo.py', 'ZH_PRED')

full_deg = Counter()
for e in edges:
    full_deg[e['source_clean']] += 1
    full_deg[e['target_clean']] += 1

core = {k for k, r in nodes.items() if r['type'] in ('THY', 'MTH')}
ind_e = [e for e in edges if e['source_clean'] in core and e['target_clean'] in core]
d2 = {k for k in core if int(nodes[k]['doc_count_lb']) >= 2}
d2_e = [e for e in ind_e if e['source_clean'] in d2 and e['target_clean'] in d2]

G = K.lcc_subgraph(d2_e, d2)
assert G.number_of_nodes() == 112 and G.number_of_edges() == 124, (G.number_of_nodes(), G.number_of_edges())
deg = dict(G.degree())
P = K.positions(G, seed=42, k=0.46, iters=180)

fig = plt.figure(figsize=(5.75, 5.55))
gs = fig.add_gridspec(2, 2, height_ratios=[1.62, 1.0], hspace=0.30, wspace=0.42)

# ---------------- (a) 拓扑 ----------------
ax = fig.add_subplot(gs[0, :])
K.draw_topology(ax, G, P, deg, K.GREEN, node_scale=0.85)
label_ids = sorted(G.nodes(), key=lambda u: (-deg[u], -int(nodes[u]['doc_count_lb'])))[:9]
K.label_hubs(ax, P, deg, label_ids, {u: ZH_NODE[nodes[u]['canon_name']] for u in label_ids},
             fs=7.5, edge_color=K.GREEN)
K.panel_title(ax, '（a）')
ax.legend(handles=[Line2D([], [], marker='o', ls='', markerfacecolor=K.GREEN, markeredgecolor='white',
                          markersize=6, label=f'理论与方法节点（{G.number_of_nodes()} 个，大小随连通度）'),
                   Line2D([], [], color=K.EDGE_C, lw=1.2, label=f'关联连边（{G.number_of_edges()} 对）')],
          loc='lower center', bbox_to_anchor=(0.5, -0.04), ncol=2, fontsize=7.5, handletextpad=0.5,
          columnspacing=1.4)

# ---------------- (b) 高频节点 ----------------
ax = fig.add_subplot(gs[1, 0])


def zh_bar_label(node_id):
    r = nodes[node_id]
    nm = r['canon_name']
    if nm == 'fragility curve':
        return '脆弱性曲线（理论）' if r['type'] == 'THY' else '脆弱性曲线（方法）'
    return ZH_NODE[nm]


top10 = sorted(core, key=lambda x: (-full_deg[x], -int(nodes[x]['doc_count_lb'])))[:10][::-1]
lbl = [zh_bar_label(x) for x in top10]
val = [full_deg[x] for x in top10]
doc = [int(nodes[x]['doc_count_lb']) for x in top10]
y = np.arange(len(top10))
ax.barh(y, val, height=0.62, color=K.GREEN)
ax.set_yticks(y)
ax.set_yticklabels(lbl, fontsize=7.5, color=K.INK)
ax.set_xlim(0, max(val) * 1.55)
for yi, v, d in zip(y, val, doc):
    ax.text(v + max(val) * 0.025, yi, f'{v}（{d}）', va='center', fontsize=6.8,
            color=(K.RED if d <= 3 else K.INK), fontweight=('bold' if d <= 3 else 'normal'))
ax.set_xlabel('全图节点度（括号：支撑文献下界；★ ≤ 3 篇）', fontsize=7.5)
ax.tick_params(labelsize=6.8)
K.clean_axes(ax)
K.panel_title(ax, '（b）')


# ---------------- (c) 关系分布 ----------------
ax = fig.add_subplot(gs[1, 1])
rc_all = Counter(e['relation'] for e in ind_e)
rc_d2 = Counter(e['relation'] for e in d2_e)
top6 = rc_all.most_common(6)[::-1]
rl = [ZH_PRED[k] for k, _ in top6]
rv = [v for _, v in top6]
rv2 = [rc_d2.get(k, 0) for k, _ in top6]
y = np.arange(len(top6))
ax.barh(y, rv, height=0.60, color=K.LIGHT, label='清洗全量')
ax.barh(y, rv2, height=0.60, color=K.BLUE, label='共识核心（≥ 2 篇）')
ax.set_yticks(y)
ax.set_yticklabels(rl, fontsize=7.5, color=K.INK)
ax.set_xlim(0, max(rv) * 1.40)
for yi, v, v2 in zip(y, rv, rv2):
    ax.text(v + max(rv) * 0.03, yi, f'{v}·{v2}', va='center', fontsize=6.8, color=K.INK)
ax.set_xlabel(f'诱导子图边数（全量 {len(ind_e)} 条 ／ 核心 {len(d2_e)} 条）', fontsize=7.5)
ax.tick_params(labelsize=6.8)
K.clean_axes(ax)
K.panel_title(ax, '（c）')

K.plot_spec.save(fig, K.OUT / '图2-5_理论与方法知识谱系核心拓扑网络.png')
plt.close(fig)
print('已输出 图2-5；LCC', G.number_of_nodes(), G.number_of_edges(), '核心边', len(d2_e))
