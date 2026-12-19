# -*- coding: utf-8 -*-
"""第2章网络图重绘 · 公共模块

把 `make_fig2_05..10_*.py` 里"画在 12 英寸画布上、字号 6—8 pt"的做法，改为
**按终稿实际尺寸（14.5 cm ≈ 5.75 in）出图、字号 7.5—9 pt**：
  · 拓扑面板只标 top-N 枢纽（默认 8—10 个），其余节点以统一点位呈现；
  · 统计面板移至拓扑下方一行，类别数按可读性截断；
  · 语义色板、灰度冗余线型、600 dpi + PDF 全部走 `绘图规范`。
"""
from __future__ import annotations

import csv
import math
import pathlib
import re
import sys

import matplotlib

matplotlib.use('Agg')
import networkx as nx
import numpy as np
from matplotlib import pyplot as plt

R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R.parent / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402

plot_spec.apply()

BLUE, GREEN, ORANGE, RED, GRAY, LIGHT = (plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE,
                                         plot_spec.RED, plot_spec.GRAY, plot_spec.LIGHT)
INK = '#1A202C'
EDGE_C = '#A0AEC0'
FS = plot_spec.SIZE_BASE      # 9
FT = FS - 1                   # 8
OUT = R / '03_图件'
OUT.mkdir(exist_ok=True)

CLEAN = R / '01_数据表/05_清洗归一图_L2_clean'


def load_graph():
    """读 L2_clean 图（排除 SRC 类型），返回 (nodes: dict, edges: list)。"""
    nodes = {r['l2_clean_id']: r for r in
             csv.DictReader(open(CLEAN / 'nodes_l2_clean.csv', encoding='utf-8-sig'))
             if r['type'] != 'SRC'}
    edges = [e for e in csv.DictReader(open(CLEAN / 'edges_l2_clean.csv', encoding='utf-8-sig'))
             if e['source_clean'] in nodes and e['target_clean'] in nodes]
    return nodes, edges


def zh_dict(script: str, name: str) -> dict:
    """从原脚本中抽取 ZH_NODE / ZH_PRED 中文字典（避免重复维护）。"""
    src = (R / '04_脚本' / script).read_text(encoding='utf-8')
    m = re.search(rf'^{name} = \{{.*?^\}}', src, re.S | re.M)
    if not m:
        raise KeyError(f'{script} 中找不到 {name}')
    ns: dict = {}
    exec(m.group(0), ns)
    return ns[name]


def lcc_subgraph(edges, nodes_keep):
    g = nx.Graph()
    for e in edges:
        u, v = e['source_clean'], e['target_clean']
        if u in nodes_keep and v in nodes_keep and u != v:
            g.add_edge(u, v)
    comp = max(nx.connected_components(g), key=len)
    return g.subgraph(comp).copy()


def positions(g, seed=42, k=0.46, iters=180):
    """Kamada-Kawai + spring，并归一化到 [-1, 1] × [-0.75, 0.75]。"""
    p0 = nx.kamada_kawai_layout(g)
    p = nx.spring_layout(g, pos=p0, k=k, iterations=iters, seed=seed)
    xs = np.array([p[u][0] for u in g])
    ys = np.array([p[u][1] for u in g])
    cx, cy = xs.mean(), ys.mean()
    rx, ry = max((xs.max() - xs.min()) / 2, 1e-9), max((ys.max() - ys.min()) / 2, 1e-9)
    return {u: np.array([(p[u][0] - cx) / rx * 0.92, (p[u][1] - cy) / ry * 0.80]) for u in g}


def draw_topology(ax, g, pos, deg, node_color, edge_color=EDGE_C, node_scale=1.0, edge_alpha=0.55):
    xs_all = [pos[u][0] for u in g]
    ys_all = [pos[u][1] for u in g]
    ax.set(xlim=(min(xs_all) - 0.30, max(xs_all) + 0.30),
           ylim=(min(ys_all) - 0.24, max(ys_all) + 0.14))
    ax.axis('off')
    for u, v in g.edges():
        ax.plot([pos[u][0], pos[v][0]], [pos[u][1], pos[v][1]], color=edge_color,
                lw=0.55, alpha=edge_alpha, zorder=1, solid_capstyle='round')
    xs = [pos[u][0] for u in g]
    ys = [pos[u][1] for u in g]
    sz = [(9 + 11 * deg[u]) * node_scale for u in g]
    ax.scatter(xs, ys, s=sz, c=node_color, edgecolors='white', linewidths=0.5, zorder=3)


def label_hubs(ax, pos, deg, label_ids, names, fs=7.5, color=None, edge_color=None, radius=(0.10, 0.16, 0.23)):
    """给 top-N 枢纽加中文标签：白底圆角框 + 引线，自动避让已放置标签。"""
    color = color or INK
    edge_color = edge_color or GREEN
    placed = []
    for u in label_ids:
        txt = names[u]
        w = 0.062 * len(txt) + 0.05
        h = 0.105
        px, py = pos[u]
        best = None
        for rr in radius + (0.31, 0.38):
            for ang in np.linspace(0, 2 * np.pi, 16, endpoint=False):
                lx, ly = px + rr * math.cos(ang) * 1.25, py + rr * math.sin(ang) * 0.95
                x0, x1 = lx - w / 2, lx + w / 2
                y0, y1 = ly - h / 2, ly + h / 2
                xlo, xhi = ax.get_xlim()
                ylo, yhi = ax.get_ylim()
                if x0 < xlo or x1 > xhi or y0 < ylo or y1 > yhi:
                    continue
                if any(not (x1 < a0 or x0 > a1 or y1 < b0 or y0 > b1) for a0, b0, a1, b1 in placed):
                    continue
                if any(abs(pos[v][0] - lx) < w / 2 + 0.05 and abs(pos[v][1] - ly) < h / 2 + 0.05 for v in pos):
                    continue
                best = (lx, ly, x0, y0, x1, y1)
                break
            if best:
                break
        if best is None:
            best = (px, py + 0.15, px - w / 2, py + 0.15 - h / 2, px + w / 2, py + 0.15 + h / 2)
        lx, ly, x0, y0, x1, y1 = best
        placed.append((x0 - 0.01, y0 - 0.012, x1 + 0.01, y1 + 0.012))
        if math.hypot(lx - px, ly - py) > 0.13:
            ax.plot([px, lx], [py, ly], color=GRAY, lw=0.5, zorder=4)
        ax.text(lx, ly, txt, ha='center', va='center', fontsize=fs, color=color, zorder=6,
                bbox=dict(boxstyle='round,pad=0.16', fc='white', ec=edge_color, lw=0.55))


def clean_axes(ax, grid_axis='x'):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.spines['left'].set_color(LIGHT)
    ax.spines['bottom'].set_color(LIGHT)
    ax.grid(axis=grid_axis)
    ax.set_axisbelow(True)


def panel_title(ax, tag):
    ax.set_title(tag, loc='left', fontsize=FS + 0.5, fontweight='bold', pad=5)


def hbar(ax, labels, values, color, xlabel, extra=None, fs=FT, bar_h=0.62, xlim_pad=1.42):
    y = np.arange(len(labels))[::-1]
    ax.barh(y, values, height=bar_h, color=color)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=fs, color=INK)
    ax.set_xlim(0, max(values) * xlim_pad)
    for yi, v, ex in zip(y, values, extra or [None] * len(values)):
        ax.text(v + max(values) * 0.02, yi, f'{v}' if ex is None else ex, va='center', ha='left',
                fontsize=fs - 1, color=INK)
    ax.set_xlabel(xlabel, fontsize=fs)
    ax.tick_params(labelsize=fs - 1)
    clean_axes(ax)
    return y
