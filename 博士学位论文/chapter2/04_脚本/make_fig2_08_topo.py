#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild fig2_08_sub_hazard.png (Section 2.3.4) — strictly aligned with fig2_05/fig2_06 standard:
  - NO main title, NO subtitle, NO bottom footnote inside the image
  - Subplots labeled ONLY with (a), (b)
  - Panel (a): True force-directed topology of DIS+IMP 1-hop subgraph (support_rows>=2, LCC:
    78 nodes, 97 undirected pairs / 112 directed records); unified node style (#C00000 circles,
    size scaled by LCC degree), uniform-width straight gray edges (#94A3B8), crisp Chinese labels
  - Panel (b): GAP-2 research-lens coverage comparison (3 verified series from v85_gap_aggregates.json),
    all bar percentages cleanly labeled, standardized framed legend, zero overlap
"""
import csv
import json
import math
from collections import Counter
import numpy as np
import networkx as nx
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.lines import Line2D
from PIL import Image

mpl.rcParams["font.family"] = "sans-serif"
mpl.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "WenQuanYi Zen Hei", "DejaVu Sans"]
mpl.rcParams["axes.unicode_minus"] = False

CLEAN_DIR = "/home/user/第2章/01_数据表/05_清洗归一图_L2_clean"
GAP_JSON = "/home/user/第2章/01_数据表/03_缺口与级联判定/v85_gap_aggregates.json"
OUT_PATH = "/home/user/第2章/03_图件/fig2_08_sub_hazard.png"

CRIMSON = "#C00000"   # Unified DIS+IMP nodes (3rd thesis anchor color, matching fig2_05 blue & fig2_06 green)
BLUE    = "#174994"   # IMP-supporting docs series
SLATE_B = "#94A3B8"   # All-corpus baseline series
EDGE_C  = "#94A3B8"   # Uniform straight edge color in (a)
GRAY_LT = "#CBD5E1"
INK     = "#1E293B"
SLATE   = "#475569"
BG      = "#F8FAFC"

# ------------------------------------------------------------------
# 1. Load L2_clean (9-class excl. SRC) & build DIS+IMP 1-hop LCC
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

core = {k for k, r in all_nodes.items() if r["type"] in ("DIS", "IMP")}
sub_e = [e for e in all_edges if e["source_clean"] in core or e["target_clean"] in core]
sr2_e = [e for e in sub_e if int(e["support_rows"]) >= 2 and e["source_clean"] != e["target_clean"]]

G_sr2 = nx.Graph()
for e in sr2_e:
    G_sr2.add_edge(e["source_clean"], e["target_clean"])

lcc_nodes = max(nx.connected_components(G_sr2), key=len)
G = G_sr2.subgraph(lcc_nodes).copy()
n_nodes = G.number_of_nodes()
n_pairs = G.number_of_edges()
n_dir_recs = sum(
    1 for e in sr2_e if e["source_clean"] in lcc_nodes and e["target_clean"] in lcc_nodes
)
assert (n_nodes, n_pairs, n_dir_recs) == (78, 97, 112), (n_nodes, n_pairs, n_dir_recs)
lcc_deg = dict(G.degree())
print(f"Verified DIS+IMP 1-hop support_rows>=2 LCC: {n_nodes}N / {n_pairs} pairs / {n_dir_recs} dir recs")
print("Node types in LCC:", Counter(all_nodes[u]["type"] for u in lcc_nodes))

# Load GAP-2 verified aggregates
agg = json.load(open(GAP_JSON, encoding="utf-8-sig"))
LENS_KEYS = ["technical_physical", "economic_optimization", "policy_governance", "human_behavior"]
LENS_ZH = ["技术物理", "经济优化", "政策治理", "人类行为"]

n_all = agg["docs_total"]            # 248
n_imp_d = agg["gap2_imp_docs"]       # 103
n_imp_n = agg["gap2_imp_node_total"] # 254

pct_all = [agg["lens_all"].get(k, 0) / n_all * 100 for k in LENS_KEYS]
pct_doc = [agg["gap2_imp_doc_lens"].get(k, 0) / n_imp_d * 100 for k in LENS_KEYS]
pct_nod = [agg["gap2_imp_node_lens"].get(k, 0) / n_imp_n * 100 for k in LENS_KEYS]
print("GAP-2 verified %:")
for z, a, d, nd in zip(LENS_ZH, pct_all, pct_doc, pct_nod):
    print(f"  {z}: all={a:.1f}% doc={d:.1f}% node={nd:.1f}%")

# ------------------------------------------------------------------
# 2. Layout for (a): Kamada-Kawai + spring + light overlap relaxation
# ------------------------------------------------------------------
pos0 = nx.kamada_kawai_layout(G)
pos = nx.spring_layout(G, pos=pos0, k=0.60, iterations=260, seed=18)

node_list = list(G.nodes())
xs = np.array([pos[u][0] for u in node_list])
ys = np.array([pos[u][1] for u in node_list])
cx, cy = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
rx = max((xs.max() - xs.min()) / 2, 1e-6)
ry = max((ys.max() - ys.min()) / 2, 1e-6)
P = {u: np.array([(pos[u][0] - cx) / rx * 0.90, (pos[u][1] - cy) / ry * 0.72]) for u in node_list}

node_rad = {u: 0.024 + 0.015 * math.sqrt(lcc_deg[u]) for u in node_list}
for _ in range(42):
    moved = False
    for i in range(len(node_list)):
        u = node_list[i]
        for j in range(i + 1, len(node_list)):
            v = node_list[j]
            diff = P[u] - P[v]
            dist = float(np.linalg.norm(diff))
            min_d = node_rad[u] + node_rad[v] + 0.044
            if dist < min_d:
                dir_v = diff / max(dist, 1e-5)
                push = 0.34 * (min_d - dist)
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
P = {u: np.array([(P[u][0] - cx) / rx * 0.91, (P[u][1] - cy) / ry * 0.61 + 0.045]) for u in node_list}

# ------------------------------------------------------------------
# 3. Canvas matching fig2_06 exact dimensions & style
# ------------------------------------------------------------------
fig = plt.figure(figsize=(12.0, 5.55), dpi=300, facecolor="white")

LEG_KW = dict(
    frameon=True, facecolor="white", edgecolor=GRAY_LT, framealpha=0.96,
    fontsize=6.8, borderpad=0.48, handletextpad=0.48, columnspacing=1.15, labelspacing=0.35,
)

# Panel (a) frame + axes (keep frame strictly BEHIND ax1)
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
             color=EDGE_C, lw=0.72, alpha=0.58, solid_capstyle="round", zorder=1)

# Unified crimson nodes scaled by LCC degree
sizes = [32 + 24.0 * lcc_deg[u] for u in node_list]
ax1.scatter(
    [P[u][0] for u in node_list],
    [P[u][1] for u in node_list],
    s=sizes, c=CRIMSON, edgecolors="white", linewidths=0.72, alpha=0.92, zorder=4,
)

# Label top 17 hubs (lcc_deg >= 3, excluding redundant pair ambiguity) + sole IMP node ("缺水")
ZH_NODE = {
    "earthquake":                 "地震",
    "hurricane":                  "飓风",
    "water distribution network": "供水管网",
    "power system":               "电力系统",
    "drought":                    "干旱",
    "flood":                      "洪水",
    "power outage":               "停电",
    "tornado":                    "龙卷风",
    "cascading failure":          "级联失效",
    "water supply system":        "供水系统",
    "pumping station":            "泵站",
    "power network":              "电网",
    "thermal power plant":        "火电厂",
    "power substation":           "变电站",
    "hydropower":                 "水电",
    "power distribution network": "配电网",
    "power line":                 "电力线路",
    "hydropower plant":           "水电站",
    "el nino":                    "厄尔尼诺",
    "la nina":                    "拉尼娜",
    "water shortage":             "缺水（影响）",
}

label_ids = sorted(
    [u for u in node_list if lcc_deg[u] >= 3 and all_nodes[u]["canon_name"] in ZH_NODE],
    key=lambda u: (-lcc_deg[u], -int(all_nodes[u]["doc_count_lb"])),
)
# Ensure the sole IMP node in LCC is explicitly labeled!
imp_sole = "IMP::water shortage"
assert imp_sole in lcc_nodes
if imp_sole not in label_ids:
    label_ids.append(imp_sole)

print(f"Labeling {len(label_ids)} nodes in (a):")
for u in label_ids:
    nm = all_nodes[u]["canon_name"]
    print(f"  {u:40s} -> {ZH_NODE[nm]} (d={lcc_deg[u]})")

def est_width(txt):
    w = 0.0
    for ch in txt:
        w += 0.0365 if ord(ch) > 127 else 0.0205
    return max(0.115, w + 0.048)

placed_boxes = []
def box_hits(x0, y0, x1, y1):
    for a0, b0, a1, b1 in placed_boxes:
        if x0 < a1 and x1 > a0 and y0 < b1 and y1 > b0:
            return True
    return False

def node_hits_label(u_skip, x0, y0, x1, y1):
    for v in node_list:
        pad = (0.042 if v == u_skip else 0.034) + 0.013 * math.sqrt(lcc_deg[v])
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
            if math.hypot(P[v][0] - qx, P[v][1] - qy) < (0.026 + 0.010 * math.sqrt(lcc_deg[v])):
                return True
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
    for dist_mult in (0.09, 0.13, 0.175, 0.225, 0.285, 0.355, 0.435):
        for ang in angles:
            lx = px + dist_mult * math.cos(ang) * 1.24
            ly = py + dist_mult * math.sin(ang) * 0.92
            x0, x1 = lx - w / 2, lx + w / 2
            y0, y1 = ly - h / 2, ly + h / 2
            if x0 < -1.04 or x1 > 1.04 or y0 < -0.60 or y1 > 0.74:
                continue
            if not box_hits(x0, y0, x1, y1) and not node_hits_label(u, x0, y0, x1, y1):
                pen = 0.09 if seg_hits_node(u, px, py, lx, ly) else 0.0
                sc = math.hypot(lx - px, ly - py) + pen
                if sc < best_score:
                    best_score = sc
                    best = (lx, ly, x0, y0, x1, y1)
        if best is not None and best_score < 0.25:
            break
    if best is None:
        lx, ly = px, min(0.70, py + 0.18)
        best = (lx, ly, lx - w / 2, ly - h / 2, lx + w / 2, ly + h / 2)
    lx, ly, x0, y0, x1, y1 = best
    placed_boxes.append((x0 - 0.012, y0 - 0.016, x1 + 0.012, y1 + 0.016))
    if math.hypot(lx - px, ly - py) > 0.090:
        ax1.plot([px, lx], [py, ly], color=CRIMSON, lw=0.65, alpha=0.55, zorder=6)
    ax1.text(
        lx, ly, disp, ha="center", va="center",
        fontsize=6.2 if d_lcc >= 6 else 5.75,
        fontweight="bold" if (d_lcc >= 6 or u == imp_sole) else "normal",
        color=INK,
        bbox=dict(boxstyle="round,pad=0.14", fc="white", ec=CRIMSON, lw=0.65, alpha=0.96),
        zorder=8,
    )

handles_a = [
    Line2D([0], [0], marker="o", color="none", markerfacecolor=CRIMSON, markeredgecolor="white",
           markeredgewidth=0.6, markersize=7.2, label=f"灾害与影响子图节点（{n_nodes} 个，大小随连通度增大）"),
    Line2D([0], [0], color=EDGE_C, lw=1.2, label=f"关联边（{n_pairs} 对）"),
]
leg_a = ax1.legend(handles=handles_a, loc="lower center", bbox_to_anchor=(0.5, 0.022),
                   ncol=2, **LEG_KW)
leg_a.get_frame().set_linewidth(0.85)

# ------------------------------------------------------------------
# 4. Panel (b): GAP-2 research-lens coverage comparison (pure Chinese)
# ------------------------------------------------------------------
fig.text(0.630, 0.933, "(b)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK)

ax2 = fig.add_axes([0.674, 0.132, 0.304, 0.772])
x = np.arange(len(LENS_ZH))
bw = 0.255

b1 = ax2.bar(x - bw, pct_all, width=bw, color=SLATE_B, edgecolor="none", label=f"全部语料（n = {n_all} 份）", zorder=3)
b2 = ax2.bar(x,      pct_doc, width=bw, color=BLUE,    edgecolor="none", label=f"IMP 支撑文献（n = {n_imp_d} 篇）", zorder=3)
b3 = ax2.bar(x + bw, pct_nod, width=bw, color=CRIMSON, edgecolor="none", label=f"L1 IMP 节点级（n = {n_imp_n} 条）", zorder=3)

# Value labels on ALL 3 series cleanly staggered / centered
for bars, col in ((b1, SLATE), (b2, BLUE), (b3, CRIMSON)):
    for rect in bars:
        h = rect.get_height()
        ax2.text(
            rect.get_x() + rect.get_width() / 2, h + 0.75,
            f"{h:.1f}%",
            ha="center", va="bottom",
            fontsize=5.55, color=col, fontweight="bold" if col != SLATE else "normal",
            rotation=0,
        )

ax2.set_xticks(x)
ax2.set_xticklabels(LENS_ZH, fontsize=8.0, color=INK)
ax2.set_ylabel("占比（%）", fontsize=8.2, color=SLATE, labelpad=4)
ax2.set_ylim(0, 56.5)
ax2.set_yticks(np.arange(0, 55, 10))
ax2.tick_params(axis="y", labelsize=7.2, colors=SLATE)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.spines["left"].set_color(GRAY_LT)
ax2.spines["bottom"].set_color(GRAY_LT)
ax2.grid(axis="y", color="#E2E8F0", lw=0.65, zorder=0)
ax2.set_axisbelow(True)

# Clean crisp callout highlighting the human-behavior blank (far above 3.9%/2.4% labels!)
ax2.annotate(
    "人类行为覆盖空白\n4/103 篇（3.9%）\n6/254 条（2.4%）",
    xy=(3 + bw * 0.25, 7.6),
    xytext=(2.82, 24.5),
    ha="center", va="center",
    fontsize=6.5, color=CRIMSON, fontweight="bold",
    linespacing=1.42,
    bbox=dict(boxstyle="round,pad=0.38", fc="#FEF2F2", ec=CRIMSON, lw=0.9),
    arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.15, connectionstyle="arc3,rad=-0.12"),
    zorder=6,
)

# Standardized framed legend in top-right (zero overlap with 47.6%/46.9% bars)
leg_b = ax2.legend(loc="upper right", bbox_to_anchor=(0.995, 0.995), **LEG_KW)
leg_b.get_frame().set_linewidth(0.85)

import os
fig.savefig(OUT_PATH, dpi=300, facecolor="white")
plt.close(fig)
im = Image.open(OUT_PATH)
print(f"Saved {OUT_PATH} ({os.path.getsize(OUT_PATH):,} B) | size={im.size} px")
