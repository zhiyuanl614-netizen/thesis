#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild fig2_10_sub_strategy.png (Section 2.3.6) — strictly aligned with fig2_05/06/08/09 standard:
  - NO main title, NO subtitle, NO bottom footnote inside the image
  - Subplots labeled ONLY with (a), (b)
  - Panel (a): True force-directed topology of STR+IND+MTH induced subgraph (both endpoints
    doc_lb >= 2, LCC: 105 nodes, 116 undirected pairs / 135 directed records); unified node style
    (#B45309 deep amber circles, size scaled by LCC degree), uniform-width straight gray edges
    (#94A3B8), 18 crisp Chinese hub labels (LCC deg >= 4 + resilience index) with leader-box
    collision avoidance
  - Panel (b): Top 8 relation types in STR+IND+MTH induced subgraph (n = 3,239), pure Chinese
    Y-axis labels, 3-anchor semantic colors (#174994 / #C00000 / #006C3B) matching a standardized
    framed legend
"""
import csv
import math
import os
from collections import Counter
import numpy as np
import networkx as nx
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.lines import Line2D
from PIL import Image

mpl.rcParams["font.family"] = "sans-serif"
mpl.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "WenQuanYi Zen Hei", "DejaVu Sans"]
mpl.rcParams["axes.unicode_minus"] = False

CLEAN_DIR = "/home/user/第2章/01_数据表/05_清洗归一图_L2_clean"
OUT_PATH = "/home/user/第2章/03_图件/fig2_10_sub_strategy.png"

AMBER   = "#B45309"   # Unified STR+IND+MTH nodes in (a) — harmonizes w/ blue/green/crimson/teal
BLUE    = "#174994"   # Method application & coupling relations in (b)
GREEN   = "#006C3B"   # Strategy evaluation & phase mitigation relations in (b)
CRIMSON = "#C00000"   # Metric measurement relation in (b)
EDGE_C  = "#94A3B8"
GRAY_LT = "#CBD5E1"
INK     = "#1E293B"
SLATE   = "#475569"
BG      = "#F8FAFC"

# ------------------------------------------------------------------
# 1. Load L2_clean (excl. SRC) & build STR+IND+MTH induced subgraph
# ------------------------------------------------------------------
all_nodes = {
    r["l2_clean_id"]: r
    for r in csv.DictReader(open(f"{CLEAN_DIR}/nodes_l2_clean.csv", encoding="utf-8-sig"))
    if r["type"] != "SRC"
}
all_edges = [
    e for e in csv.DictReader(open(f"{CLEAN_DIR}/edges_l2_clean.csv", encoding="utf-8-sig"))
    if e["source_clean"] in all_nodes and e["target_clean"] in all_nodes
]
sub_types = {"STR", "IND", "MTH"}
sub_n = {k for k, r in all_nodes.items() if r["type"] in sub_types}
sub_e = [e for e in all_edges if e["source_clean"] in sub_n and e["target_clean"] in sub_n]
rel_cnt = Counter(e["relation"] for e in sub_e)
assert len(sub_n) == 6324 and len(sub_e) == 3239, (len(sub_n), len(sub_e))

# Both-endpoints doc_lb >= 2 cut (193 connected nodes / 201 edges) -> LCC (105N / 116 pairs / 135 dir)
d2 = {k for k in sub_n if int(all_nodes[k]["doc_count_lb"]) >= 2}
fe_d2 = [
    e for e in sub_e
    if e["source_clean"] in d2 and e["target_clean"] in d2 and e["source_clean"] != e["target_clean"]
]
Gu = nx.Graph()
for e in fe_d2:
    Gu.add_edge(e["source_clean"], e["target_clean"])
lcc_nodes = max(nx.connected_components(Gu), key=len)
G = Gu.subgraph(lcc_nodes).copy()
n_nodes = G.number_of_nodes()
n_pairs = G.number_of_edges()
n_dir_recs = sum(1 for e in fe_d2 if e["source_clean"] in lcc_nodes and e["target_clean"] in lcc_nodes)
assert (n_nodes, n_pairs, n_dir_recs) == (105, 116, 135), (n_nodes, n_pairs, n_dir_recs)
lcc_deg = dict(G.degree())
print(f"Verified STR+IND+MTH doc_lb>=2 LCC: {n_nodes}N / {n_pairs} pairs / {n_dir_recs} dir recs")
print("LCC types:", Counter(all_nodes[u]["type"] for u in lcc_nodes))

# ------------------------------------------------------------------
# 2. Layout for (a): Kamada-Kawai + spring + overlap relaxation
# ------------------------------------------------------------------
pos0 = nx.kamada_kawai_layout(G)
pos = nx.spring_layout(G, pos=pos0, k=0.46, iterations=280, seed=41)

node_list = list(G.nodes())
xs = np.array([pos[u][0] for u in node_list])
ys = np.array([pos[u][1] for u in node_list])
cx, cy = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
rx = max((xs.max() - xs.min()) / 2, 1e-6)
ry = max((ys.max() - ys.min()) / 2, 1e-6)
P = {u: np.array([(pos[u][0] - cx) / rx * 0.90, (pos[u][1] - cy) / ry * 0.68]) for u in node_list}

node_rad = {u: 0.019 + 0.014 * math.sqrt(lcc_deg[u]) for u in node_list}
for _ in range(44):
    moved = False
    for i in range(len(node_list)):
        u = node_list[i]
        for j in range(i + 1, len(node_list)):
            v = node_list[j]
            diff = P[u] - P[v]
            dist = float(np.linalg.norm(diff))
            min_d = node_rad[u] + node_rad[v] + 0.036
            if dist < min_d:
                dir_v = diff / max(dist, 1e-5)
                push = 0.30 * (min_d - dist)
                P[u] += dir_v * push
                P[v] -= dir_v * push
                moved = True
    if not moved:
        break

xs = np.array([P[u][0] for u in node_list])
ys = np.array([P[u][1] for u in node_list])
cx, cy = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
rx = max((xs.max() - xs.min()) / 2, 1e-6)
ry = max((ys.max() - ys.min()) / 2, 1e-6)
P = {u: np.array([(P[u][0] - cx) / rx * 0.91, (P[u][1] - cy) / ry * 0.61 + 0.044]) for u in node_list}

# ------------------------------------------------------------------
# 3. Canvas matching fig2_06, fig2_08 & fig2_09 exact geometry
# ------------------------------------------------------------------
fig = plt.figure(figsize=(12.0, 5.55), dpi=300, facecolor="white")

LEG_KW = dict(
    frameon=True, facecolor="white", edgecolor=GRAY_LT, framealpha=0.96,
    fontsize=6.7, borderpad=0.46, handletextpad=0.46, columnspacing=1.12, labelspacing=0.34,
)

frame_a = FancyBboxPatch(
    (0.014, 0.032), 0.596, 0.936,
    boxstyle="round,pad=0.004,rounding_size=0.016",
    fc=BG, ec=GRAY_LT, lw=0.95, transform=fig.transFigure, zorder=-1,
)
fig.patches.append(frame_a)
fig.text(0.030, 0.933, "(a)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK, zorder=5)

ax1 = fig.add_axes([0.022, 0.046, 0.580, 0.862], facecolor="none", zorder=2)
ax1.patch.set_visible(False)
ax1.set_xlim(-1.08, 1.08)
ax1.set_ylim(-0.79, 0.80)
ax1.set_axis_off()

# Uniform straight gray edges
for u, v in G.edges():
    ax1.plot([P[u][0], P[v][0]], [P[u][1], P[v][1]],
             color=EDGE_C, lw=0.68, alpha=0.58, solid_capstyle="round", zorder=1)

# Unified deep-amber nodes scaled by LCC degree
sizes = [24 + 22.0 * lcc_deg[u] for u in node_list]
ax1.scatter(
    [P[u][0] for u in node_list],
    [P[u][1] for u in node_list],
    s=sizes, c=AMBER, edgecolors="white", linewidths=0.62, alpha=0.93, zorder=4,
)

ZH_NODE = {
    "genetic algorithm":                  "遗传算法",
    "milp":                               "MILP",
    "resilience":                         "韧性（指标）",
    "monte carlo simulation":             "蒙特卡洛模拟",
    "epanet":                             "EPANET",
    "pga":                                "PGA",
    "line hardening":                     "线路加固（策略）",
    "bayesian network":                   "贝叶斯网络",
    "tri level optimization model":       "三层优化模型",
    "pownet":                             "PowNet",
    "dynamic bayesian network":           "动态贝叶斯网络",
    "optimization model":                 "优化模型",
    "minlp":                              "MINLP",
    "plexos":                             "PLEXOS",
    "distributionally robust optimization": "分布鲁棒优化",
    "latin hypercube sampling method":    "拉丁超立方采样",
    "optimization simulation model":      "优化—仿真模型",
    "resilience index":                   "韧性指数（指标）",
}

label_ids = sorted(
    [u for u in node_list if lcc_deg[u] >= 4 or u == "IND::resilience index"],
    key=lambda u: (-lcc_deg[u], -int(all_nodes[u]["doc_count_lb"])),
)
print(f"Labeling {len(label_ids)} hubs in (a):")
for u in label_ids:
    nm = all_nodes[u]["canon_name"]
    assert nm in ZH_NODE, f"Missing translation for {nm!r}"
    print(f"  {u:44s} -> {ZH_NODE[nm]} (d={lcc_deg[u]})")

def est_width(txt):
    w = 0.0
    for ch in txt:
        w += 0.036 if ord(ch) > 127 else 0.020
    return max(0.115, w + 0.044)

placed_boxes = []
def box_hits(x0, y0, x1, y1):
    for a0, b0, a1, b1 in placed_boxes:
        if x0 < a1 and x1 > a0 and y0 < b1 and y1 > b0:
            return True
    return False

def node_hits_label(u_skip, x0, y0, x1, y1):
    for v in node_list:
        pad = (0.038 if v == u_skip else 0.027) + 0.011 * math.sqrt(lcc_deg[v])
        if x0 - pad < P[v][0] < x1 + pad and y0 - pad < P[v][1] < y1 + pad:
            return True
    return False

def seg_hits_node(u_skip, px, py, lx, ly):
    vx, vy = lx - px, ly - py
    vv = vx * vx + vy * vy
    if vv < 1e-9:
        return False
    for v in node_list:
        if v == u_skip:
            continue
        t = ((P[v][0] - px) * vx + (P[v][1] - py) * vy) / vv
        if 0.05 < t < 0.95:
            qx, qy = px + t * vx, py + t * vy
            if math.hypot(P[v][0] - qx, P[v][1] - qy) < (0.023 + 0.009 * math.sqrt(lcc_deg[v])):
                return True
    return False

def seg_hits_box(px, py, lx, ly):
    for a0, b0, a1, b1 in placed_boxes:
        for t in np.linspace(0.04, 0.96, 25):
            qx = px + t * (lx - px)
            qy = py + t * (ly - py)
            if a0 - 0.008 < qx < a1 + 0.008 and b0 - 0.008 < qy < b1 + 0.008:
                return True
    return False

def seg_hits_any_leader(px, py, lx, ly):
    return False

for u in label_ids:
    nm = all_nodes[u]["canon_name"]
    disp = ZH_NODE[nm]
    d_lcc = lcc_deg[u]
    w = est_width(disp)
    h = 0.072
    px, py = P[u][0], P[u][1]
    ang_base = math.atan2(py, px)
    angles = [ang_base + k * math.pi / 12 for k in range(24)]
    best = None
    best_score = 1e9
    for dist_mult in (0.11, 0.16, 0.215, 0.275, 0.345, 0.425, 0.51, 0.60, 0.70):
        for ang in angles:
            lx = px + dist_mult * math.cos(ang) * 1.24
            ly = py + dist_mult * math.sin(ang) * 0.92
            x0, x1 = lx - w / 2, lx + w / 2
            y0, y1 = ly - h / 2, ly + h / 2
            if x0 < -1.045 or x1 > 1.045 or y0 < -0.59 or y1 > 0.74:
                continue
            if not box_hits(x0, y0, x1, y1) and not node_hits_label(u, x0, y0, x1, y1):
                pen = (0.10 if seg_hits_node(u, px, py, lx, ly) else 0.0) + (2.0 if seg_hits_box(px, py, lx, ly) else 0.0)
                sc = math.hypot(lx - px, ly - py) + pen
                if sc < best_score:
                    best_score = sc
                    best = (lx, ly, x0, y0, x1, y1)
        if best is not None and best_score < 0.27:
            break
    if best is None:
        lx, ly = px, min(0.70, py + 0.18)
        best = (lx, ly, lx - w / 2, ly - h / 2, lx + w / 2, ly + h / 2)
    lx, ly, x0, y0, x1, y1 = best
    placed_boxes.append((x0 - 0.012, y0 - 0.015, x1 + 0.012, y1 + 0.015))
    if math.hypot(lx - px, ly - py) > 0.082:
        ax1.plot([px, lx], [py, ly], color=AMBER, lw=0.64, alpha=0.58, zorder=6)
    ax1.text(
        lx, ly, disp, ha="center", va="center",
        fontsize=6.1 if d_lcc >= 6 else 5.65,
        fontweight="bold" if (d_lcc >= 6 or u in ("STR::line hardening", "IND::resilience index")) else "normal",
        color=INK,
        bbox=dict(boxstyle="round,pad=0.145", fc="white", ec=AMBER, lw=0.64, alpha=0.96),
        zorder=8,
    )

handles_a = [
    Line2D([0], [0], marker="o", color="none", markerfacecolor=AMBER, markeredgecolor="white",
           markeredgewidth=0.6, markersize=7.2, label=f"策略/指标/方法节点（{n_nodes} 个，大小随连通度增大）"),
    Line2D([0], [0], color=EDGE_C, lw=1.2, label=f"关联边（{n_pairs} 对）"),
]
leg_a = ax1.legend(handles=handles_a, loc="lower center", bbox_to_anchor=(0.5, 0.022),
                   ncol=2, **LEG_KW)
leg_a.get_frame().set_linewidth(0.85)

# ------------------------------------------------------------------
# 4. Panel (b): Top 8 relation types (pure Chinese, 3-anchor legend)
# ------------------------------------------------------------------
fig.text(0.630, 0.933, "(b)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK)

TOP8 = rel_cnt.most_common(8)[::-1]
ZH_REL = {
    "APPLIES_MODEL":      "应用模型",
    "USES_MODEL_APP":     "调用模型应用",
    "DERIVED_FROM":       "衍生源自",
    "MEASURED_BY_METRIC": "指标度量",
    "IMPLEMENTS_MODEL":   "实现模型",
    "EVALUATES_STRATEGY": "评估策略",
    "MODEL_COUPLED_WITH": "模型耦合",
    "MITIGATES_PHASE":    "缓解韧性阶段",
}
COLOR_REL = {
    "MEASURED_BY_METRIC": CRIMSON,
    "EVALUATES_STRATEGY": GREEN,
    "MITIGATES_PHASE":    GREEN,
}
labels_b = [ZH_REL[k] for k, _ in TOP8]
vals_b = [v for _, v in TOP8]
colors_b = [COLOR_REL.get(k, BLUE) for k, _ in TOP8]

ax2 = fig.add_axes([0.708, 0.132, 0.270, 0.772])
yp = np.arange(len(TOP8))
ax2.barh(yp, vals_b, height=0.58, color=colors_b, edgecolor="none", zorder=3)
ax2.set_yticks(yp)
ax2.set_yticklabels(labels_b, fontsize=7.9, color=INK)
ax2.set_xlim(0, max(vals_b) * 1.33)
ax2.set_xlabel("关系边数（总计 3,239 条）", fontsize=8.0, color=SLATE, labelpad=5)
ax2.tick_params(axis="x", labelsize=7.2, colors=SLATE)

for yi, v, (k, _) in zip(yp, vals_b, TOP8):
    col = COLOR_REL.get(k, INK)
    ax2.text(
        v + 9.0, yi, f"{v:,}（{v/3239*100:.1f}%）",
        va="center", ha="left", fontsize=6.7,
        color=col, fontweight="bold" if k in COLOR_REL else "normal",
    )

ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.spines["left"].set_color(GRAY_LT)
ax2.spines["bottom"].set_color(GRAY_LT)
ax2.grid(axis="x", color="#E2E8F0", lw=0.65, zorder=0)
ax2.set_axisbelow(True)

handles_b = [
    Patch(facecolor=BLUE, edgecolor="none", label="方法应用与耦合"),
    Patch(facecolor=CRIMSON, edgecolor="none", label="指标度量"),
    Patch(facecolor=GREEN, edgecolor="none", label="策略评估与阶段缓解"),
]
leg_b = ax2.legend(handles=handles_b, loc="lower right", bbox_to_anchor=(0.99, 0.025), **LEG_KW)
leg_b.get_frame().set_linewidth(0.85)

fig.savefig(OUT_PATH, dpi=300, facecolor="white")
plt.close(fig)
im = Image.open(OUT_PATH)
print(f"Saved {OUT_PATH} ({os.path.getsize(OUT_PATH):,} B) | size={im.size} px")
