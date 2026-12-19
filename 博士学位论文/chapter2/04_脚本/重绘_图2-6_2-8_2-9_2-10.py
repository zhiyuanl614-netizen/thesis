# -*- coding: utf-8 -*-
"""重绘 图2-6、图2-8、图2-9、图2-10（第2章 网络图第二批）

四张图共用 `重绘_网络图_公共` 的取图、布局与标注逻辑；判据与原脚本逐条一致，并保留原断言：
  图2-6  SYS+FAC 跨域骨干        → LCC 78 节点 / 105 对 / 129 条有向记录
  图2-8  DIS+IMP 一度邻接        → LCC 78 / 97 / 112
  图2-9  CAS 一度邻接（≥2 篇）   → LCC 148 / 175 / 196
  图2-10 STR+IND+MTH（≥2 篇）    → LCC 105 / 116 / 135
版式：拓扑独占一行（约 3.1 in 高），统计面板下移一行；字号 7—9 pt，画布宽 5.75 in。
"""
import json
import pathlib
import sys

import numpy as np
from matplotlib import pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
import networkx as nx

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import 重绘_网络图_公共 as K  # noqa: E402

nodes, edges = K.load_graph()
GAP = json.loads((K.R / '01_数据表/03_缺口与级联判定/v85_gap_aggregates.json').read_text(encoding='utf-8-sig'))


def fig_topology_panels(height, topo_ratio=1.55, npanel_cols=2, hspace=0.30, wspace=0.42):
    fig = plt.figure(figsize=(5.75, height))
    gs = fig.add_gridspec(2, npanel_cols, height_ratios=[topo_ratio, 1.0], hspace=hspace, wspace=wspace)
    ax = fig.add_subplot(gs[0, :])
    return fig, gs, ax


def legend_topology(ax, node_label, edge_label):
    ax.legend(handles=[Line2D([], [], marker='o', ls='', markerfacecolor=K.BLUE, markeredgecolor='white',
                              markersize=6, label=node_label),
                       Line2D([], [], color=K.EDGE_C, lw=1.2, label=edge_label)],
              loc='lower center', bbox_to_anchor=(0.5, -0.06), ncol=2, fontsize=7.5,
              handletextpad=0.5, columnspacing=1.4)


# ============================ 图2-6 ============================
def fig_2_6():
    ZH_NODE = K.zh_dict('make_fig2_06_topo.py', 'ZH_NODE')
    ZH_PRED = K.zh_dict('make_fig2_06_topo.py', 'ZH_PRED')
    ZH_DIR = K.zh_dict('make_fig2_06_topo.py', 'ZH_DIR')
    from collections import Counter
    core = {k for k, r in nodes.items() if r['type'] in ('SYS', 'FAC')}
    ind_e = [e for e in edges if e['source_clean'] in core and e['target_clean'] in core]
    xd_e = [e for e in ind_e if str(e.get('cross_domain', '')).lower() == 'true']
    d2 = {k for k in core if int(nodes[k]['doc_count_lb']) >= 2}
    d2_ind = [e for e in ind_e if e['source_clean'] in d2 and e['target_clean'] in d2]
    d2_xd = [e for e in xd_e if e['source_clean'] in d2 and e['target_clean'] in d2]
    xd_sr2 = [e for e in xd_e if int(e['support_rows']) >= 2]
    G = K.lcc_subgraph([{'source_clean': e['source_clean'], 'target_clean': e['target_clean']} for e in xd_sr2], core)
    assert (G.number_of_nodes(), G.number_of_edges()) == (78, 105), (G.number_of_nodes(), G.number_of_edges())
    deg = dict(G.degree())
    P = K.positions(G, seed=42, k=0.56, iters=220)

    fig, gs, ax = fig_topology_panels(5.85, topo_ratio=1.5)
    K.draw_topology(ax, G, P, deg, K.BLUE, node_scale=0.9)
    ids = sorted(G.nodes(), key=lambda u: (-deg[u], -int(nodes[u]['doc_count_lb'])))[:8]
    K.label_hubs(ax, P, deg, ids, {u: ZH_NODE.get(nodes[u]['canon_name'], nodes[u]['canon_name']) for u in ids},
                 fs=7.5, edge_color=K.BLUE)
    K.panel_title(ax, '（a）')
    legend_topology(ax, f'跨域骨干节点（{G.number_of_nodes()} 个）', f'跨域耦合连边（{G.number_of_edges()} 对）')

    ax = fig.add_subplot(gs[1, 0])
    order = ['POWER_TO_WATER', 'WATER_TO_POWER', 'INTRA_SECTOR', 'BIDIRECTIONAL', 'CO_LOCATED', 'UNKNOWN'][::-1]
    dc_all, dc_d2 = Counter(e['direction'] for e in xd_e), Counter(e['direction'] for e in d2_xd)
    lbl = [ZH_DIR[k] for k in order]
    v1 = [dc_all[k] for k in order]
    v2 = [dc_d2[k] for k in order]
    y = np.arange(len(order))
    ax.barh(y, v1, height=0.60, color=K.LIGHT, label='清洗全量')
    ax.barh(y, v2, height=0.60, color=K.BLUE, label='共识核心（≥ 2 篇）')
    ax.set_yticks(y)
    ax.set_yticklabels(lbl, fontsize=7.5, color=K.INK)
    ax.set_xlim(0, max(v1) * 1.42)
    for yi, a, b in zip(y, v1, v2):
        ax.text(a + max(v1) * 0.03, yi, f'{a:,}·{b}', va='center', fontsize=6.8, color=K.INK)
    ax.set_xlabel(f'跨域边数（全量 {len(xd_e):,} ／ 核心 {len(d2_xd):,}）', fontsize=7.5)
    ax.tick_params(labelsize=6.8)
    K.clean_axes(ax)
    K.panel_title(ax, '（b）')

    ax = fig.add_subplot(gs[1, 1])
    rc_all, rc_d2 = Counter(e['relation'] for e in ind_e), Counter(e['relation'] for e in d2_ind)
    top6 = rc_all.most_common(6)[::-1]
    y = np.arange(len(top6))
    ax.barh(y, [v for _, v in top6], height=0.60, color=K.LIGHT)
    ax.barh(y, [rc_d2[k] for k, _ in top6], height=0.60, color=K.BLUE)
    ax.set_yticks(y)
    ax.set_yticklabels([ZH_PRED[k] for k, _ in top6], fontsize=7.5, color=K.INK)
    mx = max(v for _, v in top6)
    ax.set_xlim(0, mx * 1.40)
    for yi, (k, v) in zip(y, top6):
        ax.text(v + mx * 0.03, yi, f'{v}·{rc_d2[k]}', va='center', fontsize=6.8, color=K.INK)
    ax.set_xlabel(f'诱导子图边数（全量 {len(ind_e):,} ／ 核心 {len(d2_ind):,}）', fontsize=7.5)
    ax.tick_params(labelsize=6.8)
    K.clean_axes(ax)
    K.panel_title(ax, '（c）')
    K.plot_spec.save(fig, K.OUT / '图2-6_级联传播实证核心子图.png')
    plt.close(fig)
    print('图2-6 OK', G.number_of_nodes(), G.number_of_edges())


# ============================ 图2-8 ============================
def fig_2_8():
    ZH_NODE = K.zh_dict('make_fig2_08_topo.py', 'ZH_NODE')
    core = {k for k, r in nodes.items() if r['type'] in ('DIS', 'IMP')}
    sub_e = [e for e in edges if e['source_clean'] in core or e['target_clean'] in core]
    sr2 = [e for e in sub_e if int(e['support_rows']) >= 2 and e['source_clean'] != e['target_clean']]
    G = K.lcc_subgraph([{'source_clean': e['source_clean'], 'target_clean': e['target_clean']} for e in sr2], set(nodes))
    assert (G.number_of_nodes(), G.number_of_edges()) == (78, 97), (G.number_of_nodes(), G.number_of_edges())
    deg = dict(G.degree())
    P = K.positions(G, seed=18, k=0.60, iters=260)

    fig, gs, ax = fig_topology_panels(5.6, topo_ratio=1.55)
    K.draw_topology(ax, G, P, deg, K.RED, node_scale=0.9)
    ids = sorted(G.nodes(), key=lambda u: (-deg[u], -int(nodes[u]['doc_count_lb'])))[:8]
    K.label_hubs(ax, P, deg, ids, {u: ZH_NODE.get(nodes[u]['canon_name'], nodes[u]['canon_name']) for u in ids},
                 fs=7.5, edge_color=K.RED)
    K.panel_title(ax, '（a）')
    ax.legend(handles=[Line2D([], [], marker='o', ls='', markerfacecolor=K.RED, markeredgecolor='white',
                              markersize=6, label=f'灾害—影响子图节点（{G.number_of_nodes()} 个）'),
                       Line2D([], [], color=K.EDGE_C, lw=1.2, label=f'关联连边（{G.number_of_edges()} 对）')],
              loc='lower center', bbox_to_anchor=(0.5, -0.06), ncol=2, fontsize=7.5, handletextpad=0.5)

    ax = fig.add_subplot(gs[1, :])
    keys = ['technical_physical', 'economic_optimization', 'policy_governance', 'human_behavior']
    zh = ['技术物理', '经济优化', '政策治理', '人类行为']
    n_all, n_d, n_n = GAP['docs_total'], GAP['gap2_imp_docs'], GAP['gap2_imp_node_total']
    pct_all = [GAP['lens_all'].get(k, 0) / n_all * 100 for k in keys]
    pct_doc = [GAP['gap2_imp_doc_lens'].get(k, 0) / n_d * 100 for k in keys]
    pct_nod = [GAP['gap2_imp_node_lens'].get(k, 0) / n_n * 100 for k in keys]
    x = np.arange(len(zh))
    w = 0.26
    ax.bar(x - w, pct_all, w, color=K.LIGHT, label=f'全库（{n_all} 篇）')
    ax.bar(x, pct_doc, w, color=K.BLUE, label=f'影响评价文献（{n_d} 篇）')
    ax.bar(x + w, pct_nod, w, color=K.ORANGE, label=f'影响评价节点（{n_n} 个）')
    for xi, a, b, c in zip(x, pct_all, pct_doc, pct_nod):
        for dx, v in ((-w, a), (0, b), (w, c)):
            ax.text(xi + dx, v + 0.6, f'{v:.1f}', ha='center', va='bottom', fontsize=6.5, color=K.INK)
    ax.set_xticks(x)
    ax.set_xticklabels(zh, fontsize=7.5)
    ax.set_ylim(0, max(pct_all + pct_doc + pct_nod) * 1.20)
    ax.set_ylabel('占比 / %', fontsize=7.5)
    ax.tick_params(labelsize=6.8)
    K.clean_axes(ax, 'y')
    ax.legend(fontsize=6.8, ncol=3, loc='lower center', bbox_to_anchor=(0.5, 1.02), frameon=False)
    K.panel_title(ax, '（b）')
    ax.text(0.99, 0.52, '人类行为透镜在影响评价\n文献中仅占 3.9%', transform=ax.transAxes, ha='right',
            va='top', fontsize=6.8, color=K.RED, linespacing=1.5)
    K.plot_spec.save(fig, K.OUT / '图2-8_灾害情景与影响关联子图.png')
    plt.close(fig)
    print('图2-8 OK', G.number_of_nodes(), G.number_of_edges())


# ============================ 图2-9 ============================
def fig_2_9():
    ZH_NODE = K.zh_dict('make_fig2_09_topo.py', 'ZH_NODE')
    ZH_TYPE = K.zh_dict('make_fig2_09_topo.py', 'ZH_TYPE')
    from collections import Counter
    cas = {k for k, r in nodes.items() if r['type'] == 'CAS'}
    sub_e = [e for e in edges if e['source_clean'] in cas or e['target_clean'] in cas]
    one_hop = set()
    for e in sub_e:
        if e['source_clean'] not in cas:
            one_hop.add(e['source_clean'])
        if e['target_clean'] not in cas:
            one_hop.add(e['target_clean'])
    nbr = Counter(nodes[u]['type'] for u in one_hop)
    assert sum(nbr.values()) == 1332
    d2_all = {k for k, r in nodes.items() if int(r['doc_count_lb']) >= 2}
    fe = [e for e in sub_e if e['source_clean'] in d2_all and e['target_clean'] in d2_all
          and e['source_clean'] != e['target_clean']]
    G = K.lcc_subgraph(fe, d2_all)
    assert (G.number_of_nodes(), G.number_of_edges()) == (148, 175), (G.number_of_nodes(), G.number_of_edges())
    deg = dict(G.degree())
    P = K.positions(G, seed=29, k=0.45, iters=260)

    fig, gs, ax = fig_topology_panels(5.6, topo_ratio=1.5, wspace=0.46)
    K.draw_topology(ax, G, P, deg, K.BLUE, node_scale=0.55)
    ids = sorted(G.nodes(), key=lambda u: (-deg[u], -int(nodes[u]['doc_count_lb'])))[:8]
    K.label_hubs(ax, P, deg, ids, {u: ZH_NODE.get(nodes[u]['canon_name'], nodes[u]['canon_name']) for u in ids},
                 fs=7.5, edge_color=K.BLUE)
    K.panel_title(ax, '（a）')
    legend_topology(ax, f'案例一度邻接核心（{G.number_of_nodes()} 个）', f'连边（{G.number_of_edges()} 对）')

    ax = fig.add_subplot(gs[1, :])
    ORDER = ['FAC', 'MTH', 'SYS', 'DIS', 'IND', 'STR', 'THY', 'IMP'][::-1]
    lbl = [ZH_TYPE[k] for k in ORDER]
    val = [nbr[k] for k in ORDER]
    cols = [K.RED if k == 'IMP' else K.BLUE for k in ORDER]
    y = np.arange(len(ORDER))
    ax.barh(y, val, height=0.60, color=cols)
    ax.set_yticks(y)
    ax.set_yticklabels(lbl, fontsize=7.5)
    ax.set_xlim(0, max(val) * 1.30)
    for yi, v in zip(y, val):
        ax.text(v + max(val) * 0.02, yi, f'{v:,}（{v / 1332 * 100:.1f}%）', va='center', fontsize=6.8,
                color=(K.RED if v == min(val) else K.INK))
    ax.set_xlabel('去重邻居节点数（总计 1 332 个）', fontsize=7.5)
    ax.tick_params(labelsize=6.8)
    K.clean_axes(ax)
    K.panel_title(ax, '（b）')
    K.plot_spec.save(fig, K.OUT / '图2-9_研究案例邻接关系子图.png')
    plt.close(fig)
    print('图2-9 OK', G.number_of_nodes(), G.number_of_edges())


# ============================ 图2-10 ============================
def fig_2_10():
    ZH_NODE = K.zh_dict('make_fig2_10_topo.py', 'ZH_NODE')
    from collections import Counter
    sub_types = {'STR', 'IND', 'MTH'}
    sub_n = {k for k, r in nodes.items() if r['type'] in sub_types}
    sub_e = [e for e in edges if e['source_clean'] in sub_n and e['target_clean'] in sub_n]
    assert len(sub_n) == 6324 and len(sub_e) == 3239
    d2 = {k for k in sub_n if int(nodes[k]['doc_count_lb']) >= 2}
    fe = [e for e in sub_e if e['source_clean'] in d2 and e['target_clean'] in d2
          and e['source_clean'] != e['target_clean']]
    G = K.lcc_subgraph(fe, d2)
    assert (G.number_of_nodes(), G.number_of_edges()) == (105, 116), (G.number_of_nodes(), G.number_of_edges())
    deg = dict(G.degree())
    P = K.positions(G, seed=41, k=0.46, iters=280)

    fig, gs, ax = fig_topology_panels(5.6, topo_ratio=1.55, wspace=0.5)
    K.draw_topology(ax, G, P, deg, K.BLUE, node_scale=0.95)
    ids = sorted(G.nodes(), key=lambda u: (-deg[u], -int(nodes[u]['doc_count_lb'])))[:8]
    K.label_hubs(ax, P, deg, ids, {u: ZH_NODE.get(nodes[u]['canon_name'], nodes[u]['canon_name']) for u in ids},
                 fs=7.5, edge_color=K.BLUE)
    K.panel_title(ax, '（a）')
    legend_topology(ax, f'策略—指标—方法节点（{G.number_of_nodes()} 个）', f'连边（{G.number_of_edges()} 对）')

    ax = fig.add_subplot(gs[1, :])
    ZH_REL = {'APPLIES_MODEL': '应用模型', 'USES_MODEL_APP': '调用模型应用', 'DERIVED_FROM': '衍生源自',
              'MEASURED_BY_METRIC': '指标度量', 'IMPLEMENTS_MODEL': '实现模型',
              'EVALUATES_STRATEGY': '评估策略', 'MODEL_COUPLED_WITH': '模型耦合',
              'MITIGATES_PHASE': '缓解韧性阶段'}
    rel = Counter(e['relation'] for e in sub_e)
    top8 = rel.most_common(8)[::-1]
    hl = {'MEASURED_BY_METRIC', 'EVALUATES_STRATEGY', 'MITIGATES_PHASE'}
    y = np.arange(len(top8))
    ax.barh(y, [v for _, v in top8], height=0.60,
            color=[K.RED if k in hl else K.BLUE for k, _ in top8])
    ax.set_yticks(y)
    ax.set_yticklabels([ZH_REL[k] for k, _ in top8], fontsize=7.5)
    mx = max(v for _, v in top8)
    ax.set_xlim(0, mx * 1.28)
    for yi, (k, v) in zip(y, top8):
        ax.text(v + mx * 0.02, yi, f'{v}', va='center', fontsize=6.8, color=K.INK)
    ax.set_xlabel('关系边数（总计 3 239 条）', fontsize=7.5)
    ax.tick_params(labelsize=6.8)
    K.clean_axes(ax)
    ax.legend(handles=[Patch(facecolor=K.BLUE, label='结构/谱系关系'),
                       Patch(facecolor=K.RED, label='指标—策略—阶段关系')],
              fontsize=6.8, loc='lower right', frameon=False)
    K.panel_title(ax, '（b）')
    K.plot_spec.save(fig, K.OUT / '图2-10_韧性策略与优化方法子图核心拓扑.png')
    plt.close(fig)
    print('图2-10 OK', G.number_of_nodes(), G.number_of_edges())


if __name__ == '__main__':
    fig_2_6()
    fig_2_8()
    fig_2_9()
    fig_2_10()
