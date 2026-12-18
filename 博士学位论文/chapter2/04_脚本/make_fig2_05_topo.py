#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild fig2_05_sub_theory_method.png (Section 2.3.2) — unified clean Chinese journal format:
  - NO main title, NO subtitle, NO bottom footnote inside the image
  - Subplots labeled ONLY with (a), (b), (c)
  - Panel (a): unified single node type (no THY/MTH color/shape split); straight, uniform-color,
    uniform-width undirected edges (no curves, no arrows, no relation highlighting)
  - Panel (b): unified single bar color (#006C3B) with ★ warning for low-doc high-density hub
  - Panel (c): unified light/dark blue (#174994) for full L2_clean vs doc_lb>=2 consensus core
  - ALL labels, predicate names, legends, and axis labels in Chinese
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
OUT_PATH = "/home/user/第2章/03_图件/fig2_05_sub_theory_method.png"

# Clean anchor palette
GREEN   = "#006C3B"   # Unified theory & method nodes / panel (b) bars
BLUE    = "#174994"   # Panel (c) relation counts (light=full, dark=core)
RED     = "#C00000"   # ★ Low-doc high-density alert only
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

full_deg = Counter()
for e in all_edges:
    full_deg[e["source_clean"]] += 1
    full_deg[e["target_clean"]] += 1

core = {k for k, r in all_nodes.items() if r["type"] in ("THY", "MTH")}
ind_e = [e for e in all_edges if e["source_clean"] in core and e["target_clean"] in core]

d2_ids = {k for k in core if int(all_nodes[k]["doc_count_lb"]) >= 2}
d2_edges = [e for e in ind_e if e["source_clean"] in d2_ids and e["target_clean"] in d2_ids]

G_d2 = nx.Graph()
for e in d2_edges:
    u, v = e["source_clean"], e["target_clean"]
    if u != v:
        G_d2.add_edge(u, v)
lcc_nodes = max(nx.connected_components(G_d2), key=len)
G = G_d2.subgraph(lcc_nodes).copy()
n_nodes = G.number_of_nodes()
n_pairs = G.number_of_edges()
assert n_nodes == 112 and n_pairs == 124, (n_nodes, n_pairs)

lcc_deg = dict(G.degree())

# ------------------------------------------------------------------
# 2. Layout (Kamada-Kawai + spring + light overlap relaxation)
# ------------------------------------------------------------------
pos0 = nx.kamada_kawai_layout(G)
pos = nx.spring_layout(G, pos=pos0, k=0.46, iterations=180, seed=42)

xs = np.array([pos[u][0] for u in G.nodes()])
ys = np.array([pos[u][1] for u in G.nodes()])
cx, cy = (xs.max() + xs.min()) / 2, (ys.max() + ys.min()) / 2
rx = max((xs.max() - xs.min()) / 2, 1e-6)
ry = max((ys.max() - ys.min()) / 2, 1e-6)
P = {u: np.array([(pos[u][0] - cx) / rx * 0.90, (pos[u][1] - cy) / ry * 0.76]) for u in G.nodes()}

node_list = list(G.nodes())
node_rad = {u: 0.022 + 0.014 * math.sqrt(lcc_deg[u]) for u in node_list}
for _ in range(28):
    moved = False
    for i in range(len(node_list)):
        u = node_list[i]
        for j in range(i + 1, len(node_list)):
            v = node_list[j]
            diff = P[u] - P[v]
            dist = float(np.linalg.norm(diff))
            min_d = node_rad[u] + node_rad[v] + 0.032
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
    (P[u][0] - xs.min()) / max(xs.max() - xs.min(), 1e-6) * 1.80 - 0.90,
    (P[u][1] - ys.min()) / max(ys.max() - ys.min(), 1e-6) * 1.28 - 0.56,
]) for u in node_list}

# ------------------------------------------------------------------
# 3. Chinese translation maps (100% consistent across a / b / c)
# ------------------------------------------------------------------
ZH_NODE = {
    "genetic algorithm": "遗传算法",
    "milp": "混合整数线性规划",
    "epanet": "EPANET 模型",
    "resilience": "韧性理论",
    "monte carlo simulation": "蒙特卡洛模拟",
    "fragility curve": "脆弱性曲线",
    "4r resilience framework": "4R 韧性框架",
    "pownet": "PowNet 模型",
    "dynamic bayesian network": "动态贝叶斯网络",
    "optimization simulation model": "优化-仿真模型",
    "optimization model": "优化模型",
    "bayesian network": "贝叶斯网络",
    "hazen williams equation": "海曾-威廉方程",
    "distributionally robust optimization": "分布鲁棒优化",
    "latin hypercube sampling method": "拉丁超立方采样",
    "markov chain": "马尔可夫链",
    "graph theory": "图论",
    "cascading failure": "级联失效",
    "big m method": "大 M 法",
    "matlab": "MATLAB 软件",
    "gurobi": "Gurobi 求解器",
    "power system model": "电力系统模型",
    "co optimization model": "协同优化模型",
    "wwsm": "WWSM 自建模型",
    "continuity equation": "连续性方程",
}

ZH_PRED = {
    "APPLIES_MODEL": "应用模型",
    "USES_MODEL_APP": "调用模型软件",
    "DERIVED_FROM": "推导自",
    "IMPLEMENTS_MODEL": "构建与实现模型",
    "GROUNDED_IN_THEORY": "奠基于理论",
    "MODEL_COUPLED_WITH": "模型耦合",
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

# Subplot label ONLY: (a)
ax1.text(-1.025, 0.775, "(a)", ha="left", va="center",
         fontsize=10.8, fontweight="bold", color=INK, zorder=10)

# Draw STRAIGHT, UNIFORM-COLOR, UNIFORM-WIDTH undirected edges (no curves, no arrows)
for u, v in G.edges():
    ax1.plot([P[u][0], P[v][0]], [P[u][1], P[v][1]],
             color=EDGE_C, lw=0.80, alpha=0.60, solid_capstyle="round", zorder=2)

# Draw ALL nodes with ONE unified shape (circle) & color (#006C3B)
xp = [P[u][0] for u in node_list]
yp = [P[u][1] for u in node_list]
sz = [32 + 28 * lcc_deg[u] + 2.2 * min(int(all_nodes[u]["doc_count_lb"]), 25) for u in node_list]
ax1.scatter(xp, yp, s=sz, c=GREEN, marker="o", alpha=0.90,
            edgecolors="white", linewidths=0.85, zorder=5)

# Smart non-overlapping Chinese labels for top 16 hubs by LCC degree
label_ids = sorted(node_list, key=lambda u: (-lcc_deg[u], -int(all_nodes[u]["doc_count_lb"])))[:16]
print("Labeled nodes in (a):")
for u in label_ids:
    nm = all_nodes[u]["canon_name"]
    print(f"  {nm!r} -> {ZH_NODE.get(nm, 'MISSING')}")
    assert nm in ZH_NODE, f"Missing Chinese translation for {nm!r}"

def est_width(txt):
    # Wider width estimate for CJK chars vs ASCII chars
    w = 0.0
    for ch in txt:
        w += 0.0365 if ord(ch) > 127 else 0.0205
    return max(0.145, w + 0.052)

placed_boxes = []
def box_hits(x0, y0, x1, y1):
    for a0, b0, a1, b1 in placed_boxes:
        if x0 < a1 and x1 > a0 and y0 < b1 and y1 > b0:
            return True
    return False

def node_hits_label(u_skip, x0, y0, x1, y1):
    for v in node_list:
        if v == u_skip:
            # Ensure label does not kiss its own circle either
            pad = 0.032 + 0.012 * math.sqrt(lcc_deg[v])
        else:
            pad = 0.040 if lcc_deg[v] >= 5 else 0.028
        if x0 - pad < P[v][0] < x1 + pad and y0 - pad < P[v][1] < y1 + pad:
            return True
    return False

for u in label_ids:
    nm = all_nodes[u]["canon_name"]
    disp = ZH_NODE[nm]
    d_lcc = lcc_deg[u]
    w = est_width(disp)
    h = 0.074
    px, py = P[u][0], P[u][1]
    ang_base = math.atan2(py, px)
    angles = [ang_base + k * math.pi / 12 for k in range(24)]
    best = None
    for dist_mult in (0.125, 0.175, 0.23, 0.295, 0.37, 0.45):
        for ang in angles:
            lx = px + dist_mult * math.cos(ang) * 1.24
            ly = py + dist_mult * math.sin(ang) * 0.90
            x0, x1 = lx - w / 2, lx + w / 2
            y0, y1 = ly - h / 2, ly + h / 2
            if x0 < -1.045 or x1 > 1.045 or y0 < -0.66 or y1 > 0.72:
                continue
            if not box_hits(x0, y0, x1, y1) and not node_hits_label(u, x0, y0, x1, y1):
                best = (lx, ly, x0, y0, x1, y1)
                break
        if best:
            break
    if best is None:
        lx, ly = px, py + 0.145
        best = (lx, ly, lx - w/2, ly - h/2, lx + w/2, ly + h/2)
    lx, ly, x0, y0, x1, y1 = best
    placed_boxes.append((x0 - 0.012, y0 - 0.016, x1 + 0.012, y1 + 0.016))
    if math.hypot(lx - px, ly - py) > 0.085:
        ax1.plot([px, lx], [py, ly], color=GREEN, lw=0.65, alpha=0.55, zorder=6)
    ax1.text(lx, ly, disp, ha="center", va="center",
             fontsize=6.2 if d_lcc >= 6 else 5.75,
             fontweight="bold" if d_lcc >= 6 else "normal",
             color=INK,
             bbox=dict(boxstyle="round,pad=0.14", fc="white", ec=GREEN, lw=0.62, alpha=0.95),
             zorder=8)

# Clean standardized single-row Chinese legend for (a)
handles_a = [
    Line2D([0], [0], marker="o", color="none", markerfacecolor=GREEN, markeredgecolor="white",
           markeredgewidth=0.6, markersize=7.2, label=f"理论与方法节点（{n_nodes} 个，大小随连通度增大）"),
    Line2D([0], [0], color=EDGE_C, lw=1.2, label=f"关联连边（{n_pairs} 对）"),
]
leg_a = ax1.legend(handles=handles_a, loc="lower center", bbox_to_anchor=(0.5, 0.025),
                   ncol=2, **LEG_KW)
leg_a.get_frame().set_linewidth(0.85)

# ==================================================================
# Panel (b): Top 10 hubs — unified single bar color + 100% Chinese
# ==================================================================
ax2 = fig.add_axes([0.752, 0.562, 0.230, 0.342])
top10 = sorted(core, key=lambda x: (-full_deg[x], -int(all_nodes[x]["doc_count_lb"])))[:10][::-1]

def zh_bar_label(node_id):
    r = all_nodes[node_id]
    nm = r["canon_name"]
    if nm == "fragility curve":
        return "脆弱性曲线（理论）" if r["type"] == "THY" else "脆弱性曲线（方法）"
    assert nm in ZH_NODE, f"Missing Chinese bar label for {nm!r}"
    return ZH_NODE[nm]

lbls = [zh_bar_label(x) for x in top10]
degs = [full_deg[x] for x in top10]
docs = [int(all_nodes[x]["doc_count_lb"]) for x in top10]
yp2 = np.arange(len(top10))

ax2.barh(yp2, degs, height=0.62, color=GREEN, alpha=0.90)
ax2.set_yticks(yp2)
ax2.set_yticklabels(lbls, fontsize=6.7, color=INK)
ax2.set_xlim(0, max(degs) * 1.40)
for yi, d, doc_n in zip(yp2, degs, docs):
    flag = " ★" if doc_n <= 3 else ""
    ax2.text(d + 1.6, yi, f"{d}（{doc_n} 篇{flag}）", va="center", fontsize=6.15,
             color=(RED if doc_n <= 3 else INK), fontweight=("bold" if doc_n <= 3 else "normal"))
ax2.set_xlabel("全图节点度（括号内为支撑文献下界）", fontsize=6.9, color=SLATE, labelpad=4)
ax2.tick_params(axis="x", labelsize=6.6, colors=SLATE)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.spines["left"].set_color(GRAY_LT)
ax2.spines["bottom"].set_color(GRAY_LT)
ax2.grid(axis="x", color="#E2E8F0", lw=0.6)
ax2.set_axisbelow(True)

fig.text(0.642, 0.935, "(b)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK)
handles_b = [
    Patch(fc=GREEN, alpha=0.90, label="理论与方法节点"),
    Line2D([0], [0], marker=r"$\star$", color="none", markerfacecolor=RED, markeredgecolor=RED,
           markersize=7.0, label="低文献高密度（≤ 3 篇）"),
]
leg_b = ax2.legend(handles=handles_b, loc="lower right", bbox_to_anchor=(1.02, 1.025),
                   ncol=2, **{**LEG_KW, "fontsize": 6.05, "columnspacing": 1.0, "handlelength": 1.25, "handletextpad": 0.4})
leg_b.get_frame().set_linewidth(0.85)

# ==================================================================
# Panel (c): Top 6 predicates — unified blue tint/dark + 100% Chinese
# ==================================================================
ax3 = fig.add_axes([0.752, 0.088, 0.230, 0.322])
rc_all = Counter(e["relation"] for e in ind_e)
rc_d2 = Counter(e["relation"] for e in d2_edges)
top6 = rc_all.most_common(6)[::-1]
rl = [ZH_PRED[k] for k, _ in top6]
rv = [v for _, v in top6]
rv2 = [rc_d2.get(k, 0) for k, _ in top6]
yp3 = np.arange(len(top6))

ax3.barh(yp3, rv, height=0.58, color=tint(BLUE, 0.58), edgecolor="none")
ax3.barh(yp3, rv2, height=0.58, color=BLUE, edgecolor="none")
ax3.set_yticks(yp3)
ax3.set_yticklabels(rl, fontsize=6.7, color=INK)
ax3.set_xlim(0, max(rv) * 1.56)
for yi, v, v2 in zip(yp3, rv, rv2):
    ax3.text(v + 9, yi, f"{v}（{v/len(ind_e)*100:.1f}%）· {v2}", va="center", fontsize=5.85, color=INK)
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
    Patch(fc=BLUE, label=f"共识核心（≥ 2 篇，{len(d2_edges)} 条）"),
]
leg_c = ax3.legend(handles=handles_c, loc="lower right", bbox_to_anchor=(1.02, 1.025),
                   ncol=2, **{**LEG_KW, "fontsize": 6.05, "columnspacing": 1.0, "handlelength": 1.25, "handletextpad": 0.45})
leg_c.get_frame().set_linewidth(0.85)

fig.savefig(OUT_PATH, dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.06)
plt.close(fig)
im = Image.open(OUT_PATH)
print(f"Saved {OUT_PATH} ({os.path.getsize(OUT_PATH):,} B) | size={im.size} px")
