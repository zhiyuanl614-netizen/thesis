# -*- coding: utf-8 -*-
"""重绘 图1-3 研究框架与技术路线

原图 13.0 × 16.6 cm 竖排一页，稿面字号约 6.4 pt，四阶段框宽随文字长短参差，题注被挤到次页。
本版压缩为 5.75 × 6.9 in 单页：左侧四段竖标（① 语料／② 向量库／③ 知识图谱抽取／④ 后续章节），
各阶段框宽统一为版心宽；数字照抄正文（10 477 篇／核心 248 篇；25 703 块／核心 13 765＋摘要 11 938；
9 类领域节点·22 类关系）。
"""
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R.parent / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, GRAY = plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE, plot_spec.GRAY
INK = '#1A202C'
OUT = R / '图件'
OUT.mkdir(exist_ok=True)

XL, XR = 1.15, 9.60
MID = (XL + XR) / 2
H = 0.90

fig = plt.figure(figsize=(5.75, 6.90))
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, 10), ylim=(0.40, 12.30))
ax.axis('off')


def box(x0, x1, y, text, col=BLUE, fc='white', fs=8.0, h=H, tw=None):
    ax.add_patch(FancyBboxPatch((x0, y - h / 2), x1 - x0, h, boxstyle='round,pad=0.04',
                                facecolor=fc, edgecolor=col, lw=1.0, zorder=2))
    ax.text((x0 + x1) / 2, y, text, ha='center', va='center', fontsize=fs, color=tw or INK,
            zorder=3, linespacing=1.5)


def arrow(x, y0, y1, col=GRAY, dashed=False):
    ax.add_patch(FancyArrowPatch((x, y0), (x, y1), arrowstyle='-|>', mutation_scale=8, color=col,
                                 lw=1.0, ls=(0, (4, 2)) if dashed else '-', shrinkA=0, shrinkB=0,
                                 zorder=1))


def stage(y0, y1, text, col):
    ax.add_patch(FancyBboxPatch((0.30, y0), 0.52, y1 - y0, boxstyle='round,pad=0.03',
                                facecolor=col, edgecolor='none', alpha=0.85, zorder=2))
    ax.text(0.56, (y0 + y1) / 2, text, ha='center', va='center', fontsize=7.4, color='white',
            rotation=90, zorder=3)


# ① 语料
stage(8.35, 11.95, '① 语料', BLUE)
box(XL, 5.10, 11.35, '学术期刊文献\nWeb of Science 分段检索', BLUE, '#EBF4FF', fs=7.8)
box(5.70, XR, 11.35, '多体裁灰色语料\n标准·技术手册·事故报告', BLUE, '#EBF4FF', fs=7.8)
box(XL, XR, 10.10, '统一解析与元数据整理　10 477 篇（核心全文 248 篇）', BLUE)
box(XL, XR, 8.95, '按体裁切分文本块　25 703 块（核心 13 765 ＋ 摘要 11 938）', BLUE)

for x in (3.1, 7.65):
    arrow(x, 10.90, 10.57)

# ② 向量库
stage(7.25, 8.35, '② 向量库', GRAY)
box(XL, XR, 7.80, '文本嵌入 qwen3-embedding:8b → Chroma 向量库（HNSW 索引）', GRAY, '#F7FAFC')
arrow(MID, 8.50, 8.27)

# ③ 知识图谱抽取
stage(2.25, 7.05, '③ 知识图谱抽取', GREEN)
chip_w = (XR - XL - 3 * 0.18) / 4
for i, (code, zh) in enumerate([('P0', '元数据'), ('P1', '实体'), ('P2', '关系'), ('P3', '属性')]):
    cx0 = XL + i * (chip_w + 0.18)
    ax.add_patch(FancyBboxPatch((cx0, 6.15), chip_w, 0.80, boxstyle='round,pad=0.03',
                                facecolor='#F0FFF4', edgecolor=GREEN, lw=1.0, zorder=2))
    ax.text(cx0 + chip_w / 2, 6.72, code, ha='center', va='center', fontsize=8.2, color=GREEN,
            zorder=3)
    ax.text(cx0 + chip_w / 2, 6.36, zh, ha='center', va='center', fontsize=7.4, color=INK, zorder=3)
    if i < 3:
        ax.add_patch(FancyArrowPatch((cx0 + chip_w + 0.02, 6.55), (cx0 + chip_w + 0.16, 6.55),
                                     arrowstyle='-|>', mutation_scale=7, color=GREEN, lw=0.9,
                                     shrinkA=0, shrinkB=0, zorder=2))
ax.text(MID, 5.85, '抽取范围：248 份核心材料（摘要只入向量库，不参与实体关系抽取）',
        ha='center', va='center', fontsize=7.2, color=GRAY)
arrow(MID, 7.33, 6.97)

box(XL, XR, 5.05, 'L1 结构化抽取结果', GREEN, '#F0FFF4')
box(XL, XR, 3.95, 'L1 → L2 清洗与融合（同义归并、冲突保留）', GREEN, '#F0FFF4')
box(XL, XR, 2.85, 'L2_clean 领域知识图谱　9 类领域节点 · 22 类关系', GREEN, '#E6FFFA', fs=8.2)
arrow(MID, 4.58, 4.42)
arrow(MID, 3.48, 3.32)
arrow(MID, 5.52, 5.55) if False else None
ax.add_patch(FancyArrowPatch((XR - 0.55, 6.13), (XR - 0.55, 5.52), arrowstyle='-|>',
                             mutation_scale=8, color=GRAY, lw=1.0, shrinkA=0, shrinkB=0, zorder=1))

# ④ 后续章节
stage(0.85, 1.95, '④ 后续章节', ORANGE)
ax.plot([XL + 0.55, XR - 0.55], [2.05, 2.05], color=ORANGE, lw=1.0, zorder=1)
arrow(MID, 2.38, 2.07, col=ORANGE)
nodes = [('第 3 章', '级联建模'), ('第 4 章', '预警优化'), ('第 5 章', 'Shelby 应用'), ('第 6 章', '居民活动')]
nw = (XR - XL - 3 * 0.16) / 4
for i, (c, z) in enumerate(nodes):
    x0 = XL + i * (nw + 0.16)
    ax.add_patch(FancyBboxPatch((x0, 0.90), nw, 0.90, boxstyle='round,pad=0.03',
                                facecolor='#FFFAF0', edgecolor=ORANGE, lw=1.0, zorder=2))
    ax.text(x0 + nw / 2, 1.55, c, ha='center', va='center', fontsize=7.8, color=ORANGE, zorder=3)
    ax.text(x0 + nw / 2, 1.16, z, ha='center', va='center', fontsize=7.4, color=INK, zorder=3)
    arrow(x0 + nw / 2, 2.05, 1.83, col=ORANGE)

ax.text(MID, 0.58, '实线：构建或传递　　虚线：知识支撑', ha='center', va='center', fontsize=7.2,
        color=GRAY)

plot_spec.save(fig, OUT / '图1-3_研究框架与技术路线.png')
plt.close(fig)
print('已输出 图1-3')
