#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild fig2_06_sub_cascade.png (Section 2.3.3) — strictly aligned with fig2_05 standard:
  - NO main title, NO subtitle, NO bottom footnote inside the image
  - Subplots labeled ONLY with (a), (b), (c)
  - Panel (a): SYS+FAC cross-domain backbone (cross_domain=True & support_rows>=2, LCC: 78 nodes,
    105 undirected pairs / 129 directed records); unified node style (#006C3B circles), straight
    uniform-color uniform-width undirected edges (#94A3B8)
  - Panel (b): Cross-domain edge direction distribution (n=2,522 full / n=909 doc_lb>=2 core),
    unified light/dark blue (#174994)
  - Panel (c): Top 6 predicates in SYS+FAC induced subgraph (n=6,636 full / n=1,970 doc_lb>=2 core),
    unified light/dark blue (#174994)
  - ALL labels, direction names, predicate names, legends, and axis labels in Chinese
"""
import csv, math, os
from collections import Counter
import numpy as np
import networkx as nx
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.lines import Line2D
from matplotlib.colors import to_rgb
from PIL import Image

mpl.rcParams["font.family"] = "sans-serif"
mpl.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "Microsoft YaHei", "SimHei", "DejaVu Sans"]
mpl.rcParams["axes.unicode_minus"] = False

CLEAN_DIR = "/home/user/第2章/01_数据表/05_清洗归一图_L2_clean"
OUT_PATH = "/home/user/第2章/03_图件/fig2_06_sub_cascade.png"

GREEN   = "#006C3B"   # Unified SYS+FAC nodes (consistent with fig2_05)
BLUE    = "#174994"   # Edge/direction statistics (light=full, dark=core)
EDGE_C  = "#94A3B8"   # Uniform straight edge color in (a)
GRAY_LT = "#CBD5E1"
INK     = "#1E293B"
SLATE   = "#475569"
BG      = "#F8FAFC"

def tint(hx, w=0.55):
    r, g, b = to_rgb(hx)
    return (r + (1 - r) * w, g + (1 - g) * w, b + (1 - b) * w)

# ------------------------------------------------------------------
# 1. Load L2_clean (9-class excl. SRC)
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

core = {k for k, r in all_nodes.items() if r["type"] in ("SYS", "FAC")}
ind_e = [e for e in all_edges if e["source_clean"] in core and e["target_clean"] in core]
xd_e = [e for e in ind_e if str(e.get("cross_domain", "")).lower() == "true"]

d2_ids = {k for k in core if int(all_nodes[k]["doc_count_lb"]) >= 2}
d2_ind = [e for e in ind_e if e["source_clean"] in d2_ids and e["target_clean"] in d2_ids]
d2_xd = [e for e in xd_e if e["source_clean"] in d2_ids and e["target_clean"] in d2_ids]

# Cross-domain backbone for (a): cross_domain=True & support_rows>=2, LCC
xd_sr2 = [e for e in xd_e if int(e["support_rows"]) >= 2]
G_sr2 = nx.Graph()
for e in xd_sr2:
    u, v = e["source_clean"], e["target_clean"]
    if u != v:
        G_sr2.add_edge(u, v)
lcc_nodes = max(nx.connected_components(G_sr2), key=len)
G = G_sr2.subgraph(lcc_nodes).copy()
n_nodes = G.number_of_nodes()
n_pairs = G.number_of_edges()
n_dir_recs = sum(
    1 for e in xd_sr2
    if e["source_clean"] in lcc_nodes and e["target_clean"] in lcc_nodes and e["source_clean"] != e["target_clean"]
)
assert (n_nodes, n_pairs, n_dir_recs) == (78, 105, 129), (n_nodes, n_pairs, n_dir_recs)
lcc_deg = dict(G.degree())

# ------------------------------------------------------------------
# 2. Layout (Kamada-Kawai + spring + light overlap relaxation)
# ------------------------------------------------------------------
pos0 = nx.kamada_kawai_layout(G)
# Slight extra breathing room around hubs & slightly taller vertical spread
pos = nx.spring_layout(G, pos=pos0, k=0.56, iterations=220, seed=42)

xs = np.array([pos[u][0] for u in G.nodes()])
ys = np.array([pos[u][1] for u in G.nodes()])
cx, cy = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
rx = max((xs.max() - xs.min()) / 2, 1e-6)
ry = max((ys.max() - ys.min()) / 2, 1e-6)
P = {u: np.array([(pos[u][0] - cx) / rx * 0.90, (pos[u][1] - cy) / ry * 0.76]) for u in G.nodes()}

node_list = list(G.nodes())
node_rad = {u: 0.025 + 0.015 * math.sqrt(lcc_deg[u]) for u in node_list}
for _ in range(36):
    moved = False
    for i in range(len(node_list)):
        u = node_list[i]
        for j in range(i + 1, len(node_list)):
            v = node_list[j]
            diff = P[u] - P[v]
            dist = float(np.linalg.norm(diff))
            min_d = node_rad[u] + node_rad[v] + 0.048
            if dist < min_d:
                dir_v = diff / max(dist, 1e-5)
                push = 0.35 * (min_d - dist)
                P[u] += dir_v * push
                P[v] -= dir_v * push
                moved = True
    if not moved:
        break

xs = np.array([P[u][0] for u in node_list])
ys = np.array([P[u][1] for u in node_list])
P = {u: np.array([
    (P[u][0] - xs.min()) / max(xs.max() - xs.min(), 1e-6) * 1.76 - 0.88,
    (P[u][1] - ys.min()) / max(ys.max() - ys.min(), 1e-6) * 1.24 - 0.54,
]) for u in node_list}

# ------------------------------------------------------------------
# 3. Pure-Chinese translation dictionaries
# ------------------------------------------------------------------
ZH_NODE = {
    "water pump": "水泵",
    "power system": "电力系统",
    "power substation": "变电站",
    "pumping station": "泵站",
    "water distribution system": "配水系统",
    "power distribution network": "配电网",
    "power grid": "电网",
    "water treatment plant": "水处理厂",
    "pump": "泵",
    "power plant": "发电厂",
    "thermal power plant": "火电厂",
    "power distribution system": "配电系统",
    "water distribution network": "供水管网",
    "wastewater treatment plant": "污水处理厂",
    "water supply system": "供水系统",
    "reservoir": "水库",
    "power network": "电力网络",
    "epn": "EPN 电网",
    "water storage tank": "蓄水池",
    "distributed generator": "分布式电源",
    "microgrid": "微电网",
    "desalination plant": "海水淡化厂",
}

ZH_DIR = {
    "POWER_TO_WATER": "电 → 水",
    "WATER_TO_POWER": "水 → 电",
    "INTRA_SECTOR": "域内标记*",
    "BIDIRECTIONAL": "双向关联",
    "CO_LOCATED": "空间共现",
    "UNKNOWN": "方向未知",
}

ZH_PRED = {
    "SUPPLIES_OR_AFFECTS": "供给或影响",
    "AFFECTS_FACILITY": "影响设施",
    "LOCATED_IN_REGION": "位于区域",
    "MODELS_FACILITY": "建模对象设施",
    "HAS_SOURCE_NODE": "具有源节点",
    "CAUSES_FAILURE_MODE": "引发失效模式",
}

# ------------------------------------------------------------------
# 4. Figure canvas — NO title, NO subtitle, NO bottom footnote
# ------------------------------------------------------------------
fig = plt.figure(figsize=(12.2, 5.75), dpi=300, facecolor="white")

LEG_KW = dict(
    frameon=True,
    facecolor="white",
    edgecolor=GRAY_LT,
    framealpha=0.97,
    fontsize=6.5,
    borderpad=0.50,
    labelspacing=0.40,
    handlelength=1.60,
    handletextpad=0.52,
    columnspacing=1.30,
)

# ==================================================================
# Panel (a): Unified Topology Network (straight, uniform edges & nodes)
# ==================================================================
ax1 = fig.add_axes([0.014, 0.025, 0.608, 0.945])
ax1.set_xlim(-1.12, 1.12)
ax1.set_ylim(-0.88, 0.87)
ax1.axis("off")

card = FancyBboxPatch((-1.09, -0.85), 2.18, 1.69,
                      boxstyle="round,pad=0.01,rounding_size=0.04",
                      fc=BG, ec=GRAY_LT, lw=0.95, zorder=0)
ax1.add_patch(card)

ax1.text(-1.025, 0.775, "(a)", ha="left", va="center",
         fontsize=10.8, fontweight="bold", color=INK, zorder=10)

# Straight, uniform-color, uniform-width undirected edges
for u, v in G.edges():
    ax1.plot([P[u][0], P[v][0]], [P[u][1], P[v][1]],
             color=EDGE_C, lw=0.80, alpha=0.60, solid_capstyle="round", zorder=2)

# Unified node style (circle, #006C3B)
xp = [P[u][0] for u in node_list]
yp = [P[u][1] for u in node_list]
sz = [34 + 26 * lcc_deg[u] + 1.8 * min(int(all_nodes[u]["doc_count_lb"]), 45) for u in node_list]
ax1.scatter(xp, yp, s=sz, c=GREEN, marker="o", alpha=0.90,
            edgecolors="white", linewidths=0.85, zorder=5)

label_ids = sorted(node_list, key=lambda u: (-lcc_deg[u], -int(all_nodes[u]["doc_count_lb"])))[:16]
print("Labeled nodes in (a):")
for u in label_ids:
    nm = all_nodes[u]["canon_name"]
    print(f"  {nm!r} -> {ZH_NODE.get(nm, 'MISSING')} (d={lcc_deg[u]})")
    assert nm in ZH_NODE, f"Missing Chinese translation for {nm!r}"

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
        if v == u_skip:
            pad = 0.036 + 0.014 * math.sqrt(lcc_deg[v])
        else:
            pad = 0.038 + 0.013 * math.sqrt(lcc_deg[v])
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
    for dist_mult in (0.085, 0.12, 0.16, 0.205, 0.26, 0.33, 0.41):
        for ang in angles:
            lx = px + dist_mult * math.cos(ang) * 1.24
            ly = py + dist_mult * math.sin(ang) * 0.92
            x0, x1 = lx - w / 2, lx + w / 2
            y0, y1 = ly - h / 2, ly + h / 2
            if x0 < -1.045 or x1 > 1.045 or y0 < -0.66 or y1 > 0.72:
                continue
            if not box_hits(x0, y0, x1, y1) and not node_hits_label(u, x0, y0, x1, y1):
                pen = 0.09 if seg_hits_node(u, px, py, lx, ly) else 0.0
                sc = math.hypot(lx - px, ly - py) + pen
                if sc < best_score:
                    best_score = sc
                    best = (lx, ly, x0, y0, x1, y1)
        if best is not None and best_score < 0.24:
            break
    if best is None:
        lx, ly = px, min(0.68, py + 0.16)
        best = (lx, ly, lx - w/2, ly - h/2, lx + w/2, ly + h/2)
    lx, ly, x0, y0, x1, y1 = best
    placed_boxes.append((x0 - 0.012, y0 - 0.016, x1 + 0.012, y1 + 0.016))
    if math.hypot(lx - px, ly - py) > 0.085:
        ax1.plot([px, lx], [py, ly], color=GREEN, lw=0.65, alpha=0.55, zorder=6)
    ax1.text(lx, ly, disp, ha="center", va="center",
             fontsize=6.25 if d_lcc >= 8 else 5.8,
             fontweight="bold" if d_lcc >= 8 else "normal",
             color=INK,
             bbox=dict(boxstyle="round,pad=0.14", fc="white", ec=GREEN, lw=0.62, alpha=0.95),
             zorder=8)

handles_a = [
    Line2D([0], [0], marker="o", color="none", markerfacecolor=GREEN, markeredgecolor="white",
           markeredgewidth=0.6, markersize=7.2, label=f"系统与设施节点（{n_nodes} 个，大小随连通度增大）"),
    Line2D([0], [0], color=EDGE_C, lw=1.2, label=f"跨域关联边（{n_pairs} 对）"),
]
leg_a = ax1.legend(handles=handles_a, loc="lower center", bbox_to_anchor=(0.5, 0.025),
                   ncol=2, **LEG_KW)
leg_a.get_frame().set_linewidth(0.85)

# ==================================================================
# Panel (b): Cross-domain edge directions (top-right, pure Chinese)
# ==================================================================
ax2 = fig.add_axes([0.752, 0.562, 0.230, 0.342])
dir_order = ["POWER_TO_WATER", "WATER_TO_POWER", "INTRA_SECTOR", "BIDIRECTIONAL", "CO_LOCATED", "UNKNOWN"][::-1]
dc_all = Counter(e["direction"] for e in xd_e)
dc_d2 = Counter(e["direction"] for e in d2_xd)
dl = [ZH_DIR[k] for k in dir_order]
dv = [dc_all[k] for k in dir_order]
dv2 = [dc_d2[k] for k in dir_order]
yp2 = np.arange(len(dir_order))

ax2.barh(yp2, dv, height=0.58, color=tint(BLUE, 0.58), edgecolor="none")
ax2.barh(yp2, dv2, height=0.58, color=BLUE, edgecolor="none")
ax2.set_yticks(yp2)
ax2.set_yticklabels(dl, fontsize=6.7, color=INK)
ax2.set_xlim(0, max(dv) * 1.56)
for yi, v, v2 in zip(yp2, dv, dv2):
    ax2.text(v + 22, yi, f"{v:,}（{v/len(xd_e)*100:.1f}%）· {v2}", va="center", fontsize=5.85, color=INK)
ax2.set_xlabel("跨域边数（总计 / 占比 · 核心边）", fontsize=6.9, color=SLATE, labelpad=4)
ax2.tick_params(axis="x", labelsize=6.6, colors=SLATE)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.spines["left"].set_color(GRAY_LT)
ax2.spines["bottom"].set_color(GRAY_LT)
ax2.grid(axis="x", color="#E2E8F0", lw=0.6)
ax2.set_axisbelow(True)

fig.text(0.642, 0.935, "(b)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK)
handles_b = [
    Patch(fc=tint(BLUE, 0.58), label=f"清洗全量（{len(xd_e):,} 条）"),
    Patch(fc=BLUE, label=f"共识核心（≥ 2 篇，{len(d2_xd)} 条）"),
]
leg_b = ax2.legend(handles=handles_b, loc="lower right", bbox_to_anchor=(1.02, 1.025),
                   ncol=2, **{**LEG_KW, "fontsize": 6.05, "columnspacing": 1.0, "handlelength": 1.25, "handletextpad": 0.45})
leg_b.get_frame().set_linewidth(0.85)

# ==================================================================
# Panel (c): Top 6 predicates (bottom-right, pure Chinese)
# ==================================================================
ax3 = fig.add_axes([0.752, 0.088, 0.230, 0.322])
rc_all = Counter(e["relation"] for e in ind_e)
rc_d2 = Counter(e["relation"] for e in d2_ind)
top6 = rc_all.most_common(6)[::-1]
rl = [ZH_PRED[k] for k, _ in top6]
rv = [v for _, v in top6]
rv2 = [rc_d2[k] for k, _ in top6]
yp3 = np.arange(len(top6))

ax3.barh(yp3, rv, height=0.58, color=tint(BLUE, 0.58), edgecolor="none")
ax3.barh(yp3, rv2, height=0.58, color=BLUE, edgecolor="none")
ax3.set_yticks(yp3)
ax3.set_yticklabels(rl, fontsize=6.7, color=INK)
ax3.set_xlim(0, max(rv) * 1.56)
for yi, v, v2 in zip(yp3, rv, rv2):
    ax3.text(v + 58, yi, f"{v:,}（{v/len(ind_e)*100:.1f}%）· {v2:,}", va="center", fontsize=5.8, color=INK)
ax3.set_xlabel("诱导子图边数（总计 / 占比 · 核心边）", fontsize=6.9, color=SLATE, labelpad=4)
ax3.tick_params(axis="x", labelsize=6.6, colors=SLATE)
ax3.spines["top"].set_visible(False)
ax3.spines["right"].set_visible(False)
ax3.spines["left"].set_color(GRAY_LT)
ax3.spines["bottom"].set_color(GRAY_LT)
ax3.grid(axis="x", color="#E2E8F0", lw=0.6)
ax3.set_axisbelow(True)

fig.text(0.642, 0.450, "(c)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK)
handles_c = [
    Patch(fc=tint(BLUE, 0.58), label=f"清洗全量（{len(ind_e):,} 条）"),
    Patch(fc=BLUE, label=f"共识核心（≥ 2 篇，{len(d2_ind):,} 条）"),
]
leg_c = ax3.legend(handles=handles_c, loc="lower right", bbox_to_anchor=(1.02, 1.025),
                   ncol=2, **{**LEG_KW, "fontsize": 6.05, "columnspacing": 1.0, "handlelength": 1.25, "handletextpad": 0.45})
leg_c.get_frame().set_linewidth(0.85)

fig.savefig(OUT_PATH, dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.06)
plt.close(fig)
im = Image.open(OUT_PATH)
print(f"Saved {OUT_PATH} ({os.path.getsize(OUT_PATH):,} B) | size={im.size} px")
