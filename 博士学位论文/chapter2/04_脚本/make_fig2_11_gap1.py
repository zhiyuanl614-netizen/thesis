#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild fig2_11_gap1_strategy_heatmap.png (Section 2.3.6, GAP-1):
  - Strictly aligned with fig2_05..10 publication standard:
    NO main title, NO subtitle, NO bottom footnote inside the image; subplot labels (a), (b) only
  - Panel (a): Top 10 identifiable STR strategies x 5 domains heatmap computed directly from
    v85_gap_aggregates.json via transparent explicit synonym rules (excludes unknown 229, typo
    uknown 3, bare label str 8); pure Chinese labels; exact verified column sums
    (水电 113 / 多能 115 / 电力 46 / 供水 7 / 气电 6, total 287); white -> #174994 colormap
  - Panel (b): Stacked horizontal bar of all 1,097 STR node-doc pairs (#006C3B non-unknown 868
    [incl. bare str 8 & uknown 3] vs #C00000 unknown 229), exact 1-decimal % labels, framed legend
"""
import json
import os
from collections import Counter, defaultdict
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch
from PIL import Image

mpl.rcParams["font.family"] = "sans-serif"
mpl.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "WenQuanYi Zen Hei", "DejaVu Sans"]
mpl.rcParams["axes.unicode_minus"] = False

GAP_JSON = "/home/user/第2章/01_数据表/03_缺口与级联判定/v85_gap_aggregates.json"
OUT_PATH = "/home/user/第2章/03_图件/fig2_11_gap1_strategy_heatmap.png"

BLUE    = "#174994"
GREEN   = "#006C3B"
CRIMSON = "#C00000"
GRAY_LT = "#CBD5E1"
INK     = "#1E293B"
SLATE   = "#475569"

agg = json.load(open(GAP_JSON, encoding="utf-8-sig"))
g1 = agg["gap1"]

DOMS = ["water_power", "multi_energy", "power", "water", "gas_power"]
DOM_ZH = ["水电", "多能", "电力", "供水", "气电"]

# Verify domain totals & unknown counts directly from JSON
dom_tot = [sum(v.get(d, 0) for v in g1.values()) for d in DOMS]
dom_unk = [g1["unknown"].get(d, 0) for d in DOMS]
dom_rest = [t - u for t, u in zip(dom_tot, dom_unk)]
assert sum(dom_tot) == 1097 and sum(dom_unk) == 229 and sum(dom_rest) == 868

# Transparent, auditable synonym merging (singular/plural, underscore, CN/EN equivalents)
SYN = {
    "infrastructure hardening": "基础设施加固",
    "infrastructure_hardening": "基础设施加固",
    "infrastructure hardening strategy": "基础设施加固",
    "防灾加固": "基础设施加固",
    "防灾加固策略": "基础设施加固",
    "hardening": "基础设施加固",
    "hardening strategy": "基础设施加固",
    "hardening_strategy": "基础设施加固",
    "hardening measures": "基础设施加固",
    "hardening strategies": "基础设施加固",
    "physical hardening": "基础设施加固",
    "structural hardening": "基础设施加固",
    "restoration strategy": "恢复策略",
    "restoration_strategy": "恢复策略",
    "restoration strategies": "恢复策略",
    "restoration": "恢复策略",
    "recovery strategy": "恢复策略",
    "service restoration": "恢复策略",
    "service restoration strategy": "恢复策略",
    "resilience enhancement": "韧性提升",
    "resilience enhancement strategy": "韧性提升",
    "resilience enhancement strategies": "韧性提升",
    "resilience strategy": "韧性提升",
    "韧性优化/提升策略": "韧性提升",
    "韧性提升策略": "韧性提升",
    "韧性优化策略": "韧性提升",
    "韧性策略": "韧性提升",
    "demand response": "需求响应",
    "demand response strategy": "需求响应",
    "demand response strategies": "需求响应",
    "demand response programs": "需求响应",
    "需求响应": "需求响应",
    "network reconfiguration": "网络重构",
    "network_reconfiguration": "网络重构",
    "network reconfiguration strategy": "网络重构",
    "network reconfiguration strategies": "网络重构",
    "reconfiguration": "网络重构",
    "reconfiguration strategy": "网络重构",
    "reconfiguration measure": "网络重构",
    "topology reconfiguration": "网络重构",
    "operational strategy": "运行策略",
    "operational_strategy": "运行策略",
    "operational strategies": "运行策略",
    "emergency response strategy": "应急响应策略",
    "emergency response strategies": "应急响应策略",
    "emergency_response_strategy": "应急响应策略",
    "emergency response": "应急响应策略",
    "应急响应策略": "应急响应策略",
    "load shedding": "切负荷",
    "load shedding strategy": "切负荷",
    "load shedding strategies": "切负荷",
    "operational constraint": "运行约束",
    "operational constraints": "运行约束",
    "operational_constraint": "运行约束",
    "protection strategy": "防护策略",
    "protection strategies": "防护策略",
    "protection_strategies": "防护策略",
}

EXCLUDE = {"unknown", "uknown", "str"}
gm = defaultdict(Counter)
for k, d in g1.items():
    if k in EXCLUDE:
        continue
    canon = SYN.get(k, k)
    for dom, v in d.items():
        gm[canon][dom] += v

top10 = sorted(gm.items(), key=lambda x: (-sum(x[1].values()), x[0]))[:10]
row_labels = [name for name, _ in top10]
mat = np.array([[c[d] for d in DOMS] for _, c in top10], dtype=int)
row_sums = mat.sum(axis=1)
col_sums = mat.sum(axis=0)
print("Verified Top-10 rows:")
for nm, row, rs in zip(row_labels, mat.tolist(), row_sums.tolist()):
    print(f"  {nm:8s}: {row} -> {rs}")
print("Col sums:", dict(zip(DOM_ZH, col_sums.tolist())), "grand=", int(mat.sum()))

# Save audit JSON for 表 2-9 synchronization
audit_out = "/home/user/第2章/01_数据表/03_缺口与级联判定/gap1_top10_syn_merged.json"
with open(audit_out, "w", encoding="utf-8") as f:
    json.dump({
        "domains": DOM_ZH,
        "rows": [{"label": nm, "counts": row, "total": int(rs)} for nm, row, rs in zip(row_labels, mat.tolist(), row_sums.tolist())],
        "col_sums": col_sums.tolist(),
        "grand_total": int(mat.sum()),
        "excluded": {"unknown": 229, "uknown": 3, "str": 8},
    }, f, ensure_ascii=False, indent=2)

fig = plt.figure(figsize=(12.0, 5.45), dpi=300, facecolor="white")
LEG_KW = dict(
    frameon=True, facecolor="white", edgecolor=GRAY_LT, framealpha=0.96,
    fontsize=6.8, borderpad=0.45, handletextpad=0.48, labelspacing=0.35,
)

# ------------------------------------------------------------------
# Panel (a): Top 10 identifiable strategies x 5 domains heatmap
# ------------------------------------------------------------------
fig.text(0.022, 0.935, "(a)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK)
ax1 = fig.add_axes([0.118, 0.145, 0.388, 0.745])

cmap = LinearSegmentedColormap.from_list("thesis_blue", ["#F8FAFC", "#D9E5F4", "#6B95CC", BLUE])
im = ax1.imshow(mat, cmap=cmap, aspect="auto", vmin=0, vmax=int(mat.max()))

ax1.set_xticks(range(len(DOM_ZH)))
ax1.set_xticklabels([f"{d}\n（{s}）" for d, s in zip(DOM_ZH, col_sums)], fontsize=8.0, color=INK)
ax1.set_yticks(range(len(row_labels)))
ax1.set_yticklabels(row_labels, fontsize=8.0, color=INK)
ax1.tick_params(length=0, pad=5)

for i in range(mat.shape[0]):
    for j in range(mat.shape[1]):
        v = int(mat[i, j])
        col = "white" if v >= mat.max() * 0.48 else (INK if v > 0 else "#94A3B8")
        fw = "bold" if v >= 10 else "normal"
        ax1.text(j, i, str(v), ha="center", va="center", fontsize=8.2, color=col, fontweight=fw)

ax1.set_xticks(np.arange(-0.5, mat.shape[1], 1), minor=True)
ax1.set_yticks(np.arange(-0.5, mat.shape[0], 1), minor=True)
ax1.grid(which="minor", color="white", linestyle="-", linewidth=1.2)
ax1.tick_params(which="minor", bottom=False, left=False)
for sp in ax1.spines.values():
    sp.set_color(GRAY_LT)
    sp.set_linewidth(0.85)

# Right-hand row-sum column (placed safely via fig coords for exact alignment)
sum_x = 0.532
top_y = 0.145 + 0.745
fig.text(sum_x, top_y + 0.025, "合计", ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=INK)
for i, rs in enumerate(row_sums):
    y_fig = 0.145 + 0.745 * (1.0 - (i + 0.5) / len(row_sums))
    fig.text(sum_x, y_fig, str(int(rs)), ha="center", va="center", fontsize=8.1, fontweight="bold", color=INK)

# Colorbar cleanly to the right of "合计"
cax = fig.add_axes([0.562, 0.145, 0.015, 0.745])
cb = fig.colorbar(im, cax=cax)
cb.outline.set_edgecolor(GRAY_LT)
cb.outline.set_linewidth(0.8)
cb.ax.tick_params(labelsize=7.3, colors=SLATE)
cb.set_label("策略节点—文献对计数", fontsize=7.9, color=SLATE, labelpad=6)

# ------------------------------------------------------------------
# Panel (b): Stacked horizontal bar of unknown vs non-unknown (n=1,097)
# ------------------------------------------------------------------
fig.text(0.630, 0.935, "(b)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK)
ax2 = fig.add_axes([0.688, 0.145, 0.292, 0.745])

yp = np.arange(len(DOM_ZH))[::-1]
ax2.barh(yp, dom_rest, height=0.56, color=GREEN, edgecolor="none", zorder=3)
ax2.barh(yp, dom_unk, left=dom_rest, height=0.56, color=CRIMSON, edgecolor="none", zorder=3)

ax2.set_yticks(yp)
ax2.set_yticklabels(DOM_ZH, fontsize=8.3, color=INK)
ax2.set_xlim(0, 525)
ax2.set_xlabel("策略节点—文献对数（总计 1,097 对）", fontsize=8.0, color=SLATE, labelpad=6)
ax2.tick_params(axis="x", labelsize=7.4, colors=SLATE)

for yi, tot, unk in zip(yp, dom_tot, dom_unk):
    pct = unk / tot * 100
    col = CRIMSON if pct >= 30 else INK
    ax2.text(
        tot + 7, yi, f"{unk}（{pct:.1f}%）",
        va="center", ha="left", fontsize=7.2,
        color=col, fontweight="bold" if pct >= 30 else "normal",
    )

ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.spines["left"].set_color(GRAY_LT)
ax2.spines["bottom"].set_color(GRAY_LT)
ax2.grid(axis="x", color="#E2E8F0", lw=0.65, zorder=0)
ax2.set_axisbelow(True)

handles_b = [
    Patch(facecolor=GREEN, edgecolor="none", label="其余类目（868，含裸标签 str 8、uknown 3）"),
    Patch(facecolor=CRIMSON, edgecolor="none", label="未归一 unknown（229）"),
]
leg_b = ax2.legend(handles=handles_b, loc="lower right", bbox_to_anchor=(0.99, 0.025), **LEG_KW)
leg_b.get_frame().set_linewidth(0.85)

fig.savefig(OUT_PATH, dpi=300, facecolor="white")
plt.close(fig)
im_out = Image.open(OUT_PATH)
print(f"Saved {OUT_PATH} ({os.path.getsize(OUT_PATH):,} B) | size={im_out.size} px")
