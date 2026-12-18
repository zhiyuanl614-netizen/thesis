#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild fig2_09_sub_case.png (Section 2.3.5) — strictly aligned with fig2_05/06/08 standard:
  - NO main title, NO subtitle, NO bottom footnote inside the image
  - Subplots labeled ONLY with (a), (b)
  - Panel (a): True force-directed topology of CAS 1-hop subgraph (both endpoints doc_lb>=2,
    LCC: 148 nodes, 175 undirected pairs / 196 directed records); unified node style (#0F766E
    deep teal circles, size scaled by LCC degree), uniform-width straight gray edges (#94A3B8),
    17 crisp Chinese hub labels (LCC deg >= 5) with zero overlap
  - Panel (b): Unique 1-hop neighbor type distribution (n = 1,332), pure Chinese labels,
    #174994 regular classes + #C00000 highlighting sparse IMP (10, 0.8%), standardized framed legend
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
OUT_PATH = "/home/user/第2章/03_图件/fig2_09_sub_case.png"

TEAL    = "#0F766E"   # Unified CAS 1-hop nodes (harmonizes w/ #174994, #006C3B, #C00000)
BLUE    = "#174994"   # Regular neighbor bars in (b)
CRIMSON = "#C00000"   # Sparse IMP highlight in (b)
EDGE_C  = "#94A3B8"   # Uniform straight edge color in (a)
GRAY_LT = "#CBD5E1"
INK     = "#1E293B"
SLATE   = "#475569"
BG      = "#F8FAFC"

# ------------------------------------------------------------------
# 1. Load L2_clean (9-class excl. SRC) & build CAS 1-hop subgraph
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

cas_all = {k for k, r in all_nodes.items() if r["type"] == "CAS"}
sub_e = [e for e in all_edges if e["source_clean"] in cas_all or e["target_clean"] in cas_all]

one_hop = set()
for e in sub_e:
    if e["source_clean"] not in cas_all:
        one_hop.add(e["source_clean"])
    if e["target_clean"] not in cas_all:
        one_hop.add(e["target_clean"])
nbr_cnt = Counter(all_nodes[u]["type"] for u in one_hop)
assert sum(nbr_cnt.values()) == 1332, nbr_cnt

# Both-endpoints doc_lb >= 2 core cut (189 nodes) -> LCC (148N / 175 pairs / 196 dir recs)
d2_all = {k for k, r in all_nodes.items() if int(r["doc_count_lb"]) >= 2}
fe_d2 = [
    e for e in sub_e
    if e["source_clean"] in d2_all and e["target_clean"] in d2_all and e["source_clean"] != e["target_clean"]
]
Gu = nx.Graph()
for e in fe_d2:
    Gu.add_edge(e["source_clean"], e["target_clean"])
lcc_nodes = max(nx.connected_components(Gu), key=len)
G = Gu.subgraph(lcc_nodes).copy()
n_nodes = G.number_of_nodes()
n_pairs = G.number_of_edges()
n_dir_recs = sum(
    1 for e in fe_d2 if e["source_clean"] in lcc_nodes and e["target_clean"] in lcc_nodes
)
assert (n_nodes, n_pairs, n_dir_recs) == (148, 175, 196), (n_nodes, n_pairs, n_dir_recs)
lcc_deg = dict(G.degree())
print(f"Verified CAS 1-hop doc_lb>=2 LCC: {n_nodes}N / {n_pairs} pairs / {n_dir_recs} dir recs")
print("LCC types:", Counter(all_nodes[u]["type"] for u in lcc_nodes))

# ------------------------------------------------------------------
# 2. Layout for (a): Kamada-Kawai + spring + light overlap relaxation
# ------------------------------------------------------------------
pos0 = nx.kamada_kawai_layout(G)
pos = nx.spring_layout(G, pos=pos0, k=0.45, iterations=260, seed=29)

node_list = list(G.nodes())
xs = np.array([pos[u][0] for u in node_list])
ys = np.array([pos[u][1] for u in node_list])
cx, cy = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
rx = max((xs.max() - xs.min()) / 2, 1e-6)
ry = max((ys.max() - ys.min()) / 2, 1e-6)
P = {u: np.array([(pos[u][0] - cx) / rx * 0.91, (pos[u][1] - cy) / ry * 0.72]) for u in node_list}

node_rad = {u: 0.017 + 0.012 * math.sqrt(lcc_deg[u]) for u in node_list}
for _ in range(44):
    moved = False
    for i in range(len(node_list)):
        u = node_list[i]
        for j in range(i + 1, len(node_list)):
            v = node_list[j]
            diff = P[u] - P[v]
            dist = float(np.linalg.norm(diff))
            min_d = node_rad[u] + node_rad[v] + 0.030
            if dist < min_d:
                dir_v = diff / max(dist, 1e-5)
                push = 0.32 * (min_d - dist)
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
P = {u: np.array([(P[u][0] - cx) / rx * 0.92, (P[u][1] - cy) / ry * 0.62 + 0.042]) for u in node_list}

# ------------------------------------------------------------------
# 3. Canvas matching fig2_06 & fig2_08 exact dimensions & style
# ------------------------------------------------------------------
fig = plt.figure(figsize=(12.0, 5.55), dpi=300, facecolor="white")

LEG_KW = dict(
    frameon=True, facecolor="white", edgecolor=GRAY_LT, framealpha=0.96,
    fontsize=6.7, borderpad=0.46, handletextpad=0.46, columnspacing=1.12, labelspacing=0.34,
)

# Panel (a) frame + axes (strictly behind ax1)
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
             color=EDGE_C, lw=0.64, alpha=0.55, solid_capstyle="round", zorder=1)

# Unified deep-teal nodes scaled by LCC degree
sizes = [20 + 18.0 * lcc_deg[u] for u in node_list]
ax1.scatter(
    [P[u][0] for u in node_list],
    [P[u][1] for u in node_list],
    s=sizes, c=TEAL, edgecolors="white", linewidths=0.58, alpha=0.92, zorder=4,
)

ZH_NODE = {
    "cascading failure":                 "级联失效",
    "15-node water distribution system": "15节点供水系统",
    "ieee 118-bus system":               "IEEE 118节点系统",
    "shelby county, tn":                 "谢尔比县",
    "cascading effect":                  "级联效应",
    "ieee 33-bus system":                "IEEE 33节点系统",
    "california":                        "加利福尼亚",
    "western united states":             "美国西部",
    "water distribution network":        "供水管网",
    "pacific northwest":                 "太平洋西北区",
    "ieee 33-bus distribution system":   "IEEE 33节点配电网",
    "ieee 57-bus system":                "IEEE 57节点系统",
    "wwsm":                              "WWSM",
    "water distribution system":         "供水系统",
    "wecc region":                       "WECC区域",
    "northern california":               "北加州",
    "water energy nexus":                "水—能纽带",
}

label_ids = sorted(
    [u for u in node_list if lcc_deg[u] >= 5],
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
        w += 0.0355 if ord(ch) > 127 else 0.0195
    return max(0.115, w + 0.044)

placed_boxes = []
def box_hits(x0, y0, x1, y1):
    for a0, b0, a1, b1 in placed_boxes:
        if x0 < a1 and x1 > a0 and y0 < b1 and y1 > b0:
            return True
    return False

def node_hits_label(u_skip, x0, y0, x1, y1):
    for v in node_list:
        pad = (0.036 if v == u_skip else 0.025) + 0.010 * math.sqrt(lcc_deg[v])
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
            if math.hypot(P[v][0] - qx, P[v][1] - qy) < (0.022 + 0.008 * math.sqrt(lcc_deg[v])):
                return True
    return False

def seg_hits_box(px, py, lx, ly):
    """Penalize leader line passing through any previously placed label box."""
    for a0, b0, a1, b1 in placed_boxes:
        for t in (0.15, 0.30, 0.45, 0.60, 0.75, 0.88):
            qx = px + t * (lx - px)
            qy = py + t * (ly - py)
            if a0 < qx < a1 and b0 < qy < b1:
                return True
    return False

for u in label_ids:
    nm = all_nodes[u]["canon_name"]
    disp = ZH_NODE[nm]
    d_lcc = lcc_deg[u]
    w = est_width(disp)
    h = 0.070
    px, py = P[u][0], P[u][1]
    ang_base = math.atan2(py, px)
    angles = [ang_base + k * math.pi / 12 for k in range(24)]
    best = None
    best_score = 1e9
    for dist_mult in (0.10, 0.145, 0.195, 0.255, 0.325, 0.405, 0.49, 0.58):
        for ang in angles:
            lx = px + dist_mult * math.cos(ang) * 1.24
            ly = py + dist_mult * math.sin(ang) * 0.92
            x0, x1 = lx - w / 2, lx + w / 2
            y0, y1 = ly - h / 2, ly + h / 2
            if x0 < -1.045 or x1 > 1.045 or y0 < -0.59 or y1 > 0.74:
                continue
            if not box_hits(x0, y0, x1, y1) and not node_hits_label(u, x0, y0, x1, y1):
                pen = (0.10 if seg_hits_node(u, px, py, lx, ly) else 0.0) + (0.60 if seg_hits_box(px, py, lx, ly) else 0.0)
                sc = math.hypot(lx - px, ly - py) + pen
                if sc < best_score:
                    best_score = sc
                    best = (lx, ly, x0, y0, x1, y1)
        if best is not None and best_score < 0.26:
            break
    if best is None:
        lx, ly = px, min(0.70, py + 0.18)
        best = (lx, ly, lx - w / 2, ly - h / 2, lx + w / 2, ly + h / 2)
    lx, ly, x0, y0, x1, y1 = best
    placed_boxes.append((x0 - 0.012, y0 - 0.015, x1 + 0.012, y1 + 0.015))
    if math.hypot(lx - px, ly - py) > 0.080:
        ax1.plot([px, lx], [py, ly], color=TEAL, lw=0.62, alpha=0.55, zorder=6)
    ax1.text(
        lx, ly, disp, ha="center", va="center",
        fontsize=6.05 if d_lcc >= 8 else 5.6,
        fontweight="bold" if d_lcc >= 8 else "normal",
        color=INK,
        bbox=dict(boxstyle="round,pad=0.14", fc="white", ec=TEAL, lw=0.62, alpha=0.96),
        zorder=8,
    )

handles_a = [
    Line2D([0], [0], marker="o", color="none", markerfacecolor=TEAL, markeredgecolor="white",
           markeredgewidth=0.6, markersize=7.2, label=f"案例与邻居节点（{n_nodes} 个，大小随连通度增大）"),
    Line2D([0], [0], color=EDGE_C, lw=1.2, label=f"关联边（{n_pairs} 对）"),
]
leg_a = ax1.legend(handles=handles_a, loc="lower center", bbox_to_anchor=(0.5, 0.022),
                   ncol=2, **LEG_KW)
leg_a.get_frame().set_linewidth(0.85)

# ------------------------------------------------------------------
# 4. Panel (b): Unique 1-hop neighbor type distribution (pure Chinese)
# ------------------------------------------------------------------
fig.text(0.630, 0.933, "(b)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK)

ORDER = ["FAC", "MTH", "SYS", "DIS", "IND", "STR", "THY", "IMP"][::-1]
ZH_TYPE = {
    "FAC": "设施设备",
    "MTH": "方法模型",
    "SYS": "系统",
    "DIS": "故障扰动",
    "IND": "评价指标",
    "STR": "优化策略",
    "THY": "基础理论",
    "IMP": "影响评价",
}
labels_b = [ZH_TYPE[k] for k in ORDER]
vals_b = [nbr_cnt[k] for k in ORDER]
colors_b = [CRIMSON if k == "IMP" else BLUE for k in ORDER]

ax2 = fig.add_axes([0.692, 0.132, 0.286, 0.772])
yp = np.arange(len(ORDER))
ax2.barh(yp, vals_b, height=0.58, color=colors_b, edgecolor="none", zorder=3)
ax2.set_yticks(yp)
ax2.set_yticklabels(labels_b, fontsize=7.9, color=INK)
ax2.set_xlim(0, max(vals_b) * 1.32)
ax2.set_xlabel("去重邻居节点数（总计 1,332 个）", fontsize=8.0, color=SLATE, labelpad=5)
ax2.tick_params(axis="x", labelsize=7.2, colors=SLATE)

for yi, v, k in zip(yp, vals_b, ORDER):
    col = CRIMSON if k == "IMP" else INK
    ax2.text(
        v + 8.5, yi, f"{v:,}（{v/1332*100:.1f}%）",
        va="center", ha="left", fontsize=6.8,
        color=col, fontweight="bold" if k == "IMP" else "normal",
    )

ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.spines["left"].set_color(GRAY_LT)
ax2.spines["bottom"].set_color(GRAY_LT)
ax2.grid(axis="x", color="#E2E8F0", lw=0.65, zorder=0)
ax2.set_axisbelow(True)

handles_b = [
    Patch(facecolor=BLUE, edgecolor="none", label="常规邻居类别（7 类）"),
    Patch(facecolor=CRIMSON, edgecolor="none", label="影响评价（稀疏空白）"),
]
leg_b = ax2.legend(handles=handles_b, loc="lower right", bbox_to_anchor=(0.99, 0.025), **LEG_KW)
leg_b.get_frame().set_linewidth(0.85)

fig.savefig(OUT_PATH, dpi=300, facecolor="white")
plt.close(fig)
im = Image.open(OUT_PATH)
print(f"Saved {OUT_PATH} ({os.path.getsize(OUT_PATH):,} B) | size={im.size} px")
