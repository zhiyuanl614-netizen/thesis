#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rebuild fig2_12_quality_baselines.png (Section 2.3.7) — strictly aligned with fig2_05..11 standard:
  - NO main title, NO subtitle, NO bottom footnote inside the image
  - Subplots labeled ONLY with (a), (b), (c)
  - Harmonized thesis palette (#174994 / #006C3B / #C00000 / #B45309 / #CBD5E1)
  - Standardized framed legends (zero unexplained colors)
  - Removes bar-blocking pink overlay box in (c) so all 5 bars read cleanly
  - Fixes 5/197 rounding: 2.5% (exact 2.538%, not 2.6%)
"""
import math
import os
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from PIL import Image

mpl.rcParams["font.family"] = "sans-serif"
mpl.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "WenQuanYi Zen Hei", "DejaVu Sans"]
mpl.rcParams["axes.unicode_minus"] = False

OUT_PATH = "/home/user/第2章/03_图件/fig2_12_quality_baselines.png"

BLUE    = "#174994"
BLUE_MD = "#3B6EB5"
BLUE_LT = "#7BA2D4"
GREEN   = "#006C3B"
CRIMSON = "#C00000"
AMBER   = "#B45309"
GRAY_BG = "#CBD5E1"
GRAY_LT = "#CBD5E1"
INK     = "#1E293B"
SLATE   = "#475569"

def binom_se(k, n):
    p = k / n
    return math.sqrt(p * (1 - p) / n) * 100

fig = plt.figure(figsize=(12.2, 4.95), dpi=300, facecolor="white")
LEG_KW = dict(
    frameon=True, facecolor="white", edgecolor=GRAY_LT, framealpha=0.96,
    fontsize=6.5, borderpad=0.42, handletextpad=0.44, labelspacing=0.30,
)

# ------------------------------------------------------------------
# Panel (a): Entity recall baseline comparison (±1 SE)
# ------------------------------------------------------------------
fig.text(0.018, 0.928, "(a)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK)
ax1 = fig.add_axes([0.105, 0.145, 0.255, 0.725])

labels_a = ["字面规则\n匹配", "Qwen\n单模型", "DeepSeek\n单模型", "双模型并集\n（Q∪D）", "人工穷举\n（基准）"]
vals_a = [5/197*100, 70/155*100, 90/155*100, 103/155*100, 100.0]
ses_a  = [binom_se(5, 197), binom_se(70, 155), binom_se(90, 155), binom_se(103, 155), 0.0]
cols_a = [AMBER, BLUE_LT, BLUE_MD, BLUE, GRAY_BG]

yp = np.arange(len(labels_a))
ax1.barh(yp, vals_a, height=0.58, color=cols_a, edgecolor="none", zorder=3)
ax1.errorbar(
    vals_a[:4], yp[:4], xerr=ses_a[:4],
    fmt="none", ecolor=INK, elinewidth=0.95, capsize=3.0, capthick=0.95, zorder=4,
)
ax1.set_yticks(yp)
ax1.set_yticklabels(labels_a, fontsize=7.6, color=INK)
ax1.set_xlim(0, 128)
ax1.set_xlabel("召回率 / 匹配率（%）", fontsize=7.9, color=SLATE, labelpad=5)
ax1.tick_params(axis="x", labelsize=7.1, colors=SLATE)

for yi, v, se, is_bm in zip(yp, vals_a, ses_a, [False, False, False, False, True]):
    txt = f"{v:.1f}%" if is_bm else f"{v:.1f}%（±{se:.1f}pp）"
    xpos = v + se + 2.4
    ax1.text(xpos, yi, txt, va="center", ha="left", fontsize=6.5, color=INK,
             fontweight="bold" if yi == 3 else "normal")

ax1.text(
    0.97, 0.05,
    "并集增益：\n+21.3pp 较 Qwen\n+8.4pp 较 DeepSeek\nJaccard = 0.031",
    transform=ax1.transAxes, ha="right", va="bottom", fontsize=6.1, color=INK,
    linespacing=1.42,
    bbox=dict(boxstyle="round,pad=0.38", fc="#F8FAFC", ec=GRAY_LT, lw=0.8),
)

ax1.spines["top"].set_visible(False)
ax1.spines["right"].set_visible(False)
ax1.spines["left"].set_color(GRAY_LT)
ax1.spines["bottom"].set_color(GRAY_LT)
ax1.grid(axis="x", color="#E2E8F0", lw=0.6, zorder=0)
ax1.set_axisbelow(True)

# ------------------------------------------------------------------
# Panel (b): Entity vs Relation "High P, Low R" (±1 SE)
# ------------------------------------------------------------------
fig.text(0.385, 0.928, "(b)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK)
ax2 = fig.add_axes([0.425, 0.145, 0.235, 0.725])

metrics = ["精确率 P", "召回率 R", "F1 分数"]
ent_v = [784/825*100, 103/155*100, 78.2]
rel_v = [33/46*100, 33/69*100, 57.4]
ent_se = [binom_se(784, 825), binom_se(103, 155), 0.0]
rel_se = [binom_se(33, 46), binom_se(33, 69), 0.0]

xp = np.arange(len(metrics))
bw = 0.34
ax2.bar(xp - bw/2, ent_v, width=bw, color=BLUE, zorder=3, label="实体层（n = 825 / 155）")
ax2.bar(xp + bw/2, rel_v, width=bw, color=CRIMSON, zorder=3, label="关系层（n = 46 / 69）")
ax2.errorbar(xp[:2] - bw/2, ent_v[:2], yerr=ent_se[:2], fmt="none", ecolor=INK, lw=0.9, capsize=2.8, zorder=4)
ax2.errorbar(xp[:2] + bw/2, rel_v[:2], yerr=rel_se[:2], fmt="none", ecolor=INK, lw=0.9, capsize=2.8, zorder=4)

for i in range(3):
    ax2.text(xp[i] - bw/2, ent_v[i] + ent_se[i] + 2.2, f"{ent_v[i]:.1f}%",
             ha="center", va="bottom", fontsize=6.6, color=BLUE, fontweight="bold")
    ax2.text(xp[i] + bw/2, rel_v[i] + rel_se[i] + 2.2, f"{rel_v[i]:.1f}%",
             ha="center", va="bottom", fontsize=6.6, color=CRIMSON, fontweight="bold")

ax2.set_xticks(xp)
ax2.set_xticklabels(metrics, fontsize=7.9, color=INK)
ax2.set_ylim(0, 126)
ax2.set_ylabel("得分（%）", fontsize=7.9, color=SLATE, labelpad=4)
ax2.tick_params(axis="y", labelsize=7.1, colors=SLATE)
ax2.spines["top"].set_visible(False)
ax2.spines["right"].set_visible(False)
ax2.spines["left"].set_color(GRAY_LT)
ax2.spines["bottom"].set_color(GRAY_LT)
ax2.grid(axis="y", color="#E2E8F0", lw=0.6, zorder=0)
ax2.set_axisbelow(True)

leg2 = ax2.legend(loc="upper right", bbox_to_anchor=(0.99, 0.995), **LEG_KW)
leg2.get_frame().set_linewidth(0.8)

# ------------------------------------------------------------------
# Panel (c): Verbatim evidence traceability & soft-hyphen cleanup
# ------------------------------------------------------------------
fig.text(0.688, 0.928, "(c)", ha="left", va="center", fontsize=10.8, fontweight="bold", color=INK)
ax3 = fig.add_axes([0.730, 0.145, 0.252, 0.725])

labels_c = ["实体\n摘要层", "实体\n全文层", "关系\n摘要层", "关系全文\n（修前）", "关系全文\n（修后）"]
vals_c = [96.2, 95.7, 93.5, 73.8, 82.6]
cols_c = [BLUE, BLUE, GREEN, AMBER, GREEN]

xc = np.arange(len(labels_c))
ax3.bar(xc, vals_c, width=0.58, color=cols_c, edgecolor="none", zorder=3)
ax3.axhline(95.0, color=CRIMSON, linestyle="--", linewidth=1.1, zorder=4)

for xi, v, col in zip(xc, vals_c, cols_c):
    ax3.text(xi, v + 1.8, f"{v:.1f}%", ha="center", va="bottom",
             fontsize=6.7, color=INK, fontweight="bold")

# Annotate soft-hyphen recovery lift gracefully above bar labels
ax3.annotate(
    "+8.8pp", xy=(4.0, 89.2), xytext=(3.0, 89.6),
    ha="center", va="bottom", fontsize=6.4, fontweight="bold", color=AMBER,
    arrowprops=dict(arrowstyle="->", color=AMBER, lw=0.9, connectionstyle="arc3,rad=-0.22"),
)

ax3.set_xticks(xc)
ax3.set_xticklabels(labels_c, fontsize=7.2, color=INK)
ax3.set_ylim(0, 126)
ax3.set_ylabel("原文逐字可溯率 T（%）", fontsize=7.9, color=SLATE, labelpad=4)
ax3.tick_params(axis="y", labelsize=7.1, colors=SLATE)
ax3.spines["top"].set_visible(False)
ax3.spines["right"].set_visible(False)
ax3.spines["left"].set_color(GRAY_LT)
ax3.spines["bottom"].set_color(GRAY_LT)
ax3.grid(axis="y", color="#E2E8F0", lw=0.6, zorder=0)
ax3.set_axisbelow(True)

handles_c = [
    Patch(facecolor=BLUE, edgecolor="none", label="实体层"),
    Patch(facecolor=GREEN, edgecolor="none", label="关系层"),
    Patch(facecolor=AMBER, edgecolor="none", label="关系全文（修前）"),
    Line2D([0], [0], color=CRIMSON, lw=1.1, ls="--", label="G1 门槛（95%）"),
]
leg3 = ax3.legend(handles=handles_c, loc="upper center", bbox_to_anchor=(0.50, 0.995),
                  ncol=2, columnspacing=0.95, **LEG_KW)
leg3.get_frame().set_linewidth(0.8)

fig.savefig(OUT_PATH, dpi=300, facecolor="white")
plt.close(fig)
im_out = Image.open(OUT_PATH)
print(f"Saved {OUT_PATH} ({os.path.getsize(OUT_PATH):,} B) | size={im_out.size} px")
