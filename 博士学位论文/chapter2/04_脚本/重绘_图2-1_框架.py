# -*- coding: utf-8 -*-
"""重绘 图2-1 水—电级联数据库与知识图谱构建框架（第2章 图表重绘 · 第1批）

动因：原图 13.8×15.8 cm 内嵌说明行仅约 4 pt；且图内"语料筛选"细节与图2-2（PRISMA 流程）
重复。本版改为**按终稿宽度 14.6 cm 重排**：字号回到 8—9 pt，压缩每级说明为一行短语，
语料筛选的检索式与纳排细节交由图2-2 承载，图2-1 只保留流程骨架与数量。
输出：chapter2/03_图件/图2-1_水-电级联数据库与知识图谱构建框架.png（600 dpi + PDF）
"""
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch

R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R.parent / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, GRAY, RED = plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE, plot_spec.GRAY, plot_spec.RED
OUT = R / '03_图件'
OUT.mkdir(exist_ok=True)
INK = '#1A202C'
FS = plot_spec.SIZE_BASE          # 9
FSB = FS + 0.5                     # 标题行 9.5

fig = plt.figure(figsize=(5.75, 7.35))
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, 10), ylim=(0, 22.2))
ax.axis('off')


def box(x, y, w, h, text, color, fs=FS, fill='white', tc=INK, bold=False):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.06',
                                facecolor=fill, edgecolor=color, lw=1.0, zorder=2))
    ax.text(x, y, text, ha='center', va='center', color=tc, fontsize=fs, zorder=3,
            linespacing=1.55, fontweight='bold' if bold else 'normal')


def vline(x, y0, y1, color=GRAY, ls='-'):
    ax.annotate('', xy=(x, y1), xytext=(x, y0),
                arrowprops=dict(arrowstyle='-|>', color=color, lw=1.1, ls=ls,
                                shrinkA=0, shrinkB=0), zorder=1)


def tag(y, text, color):
    ax.text(0.12, y, text, ha='left', va='center', fontsize=FSB, color=color, fontweight='bold')


# ① 语料
tag(21.95, '① 语料', BLUE)
box(2.75, 20.6, 4.55, 1.25, '学术期刊文献\nWeb of Science 分段检索', BLUE)
box(7.55, 20.6, 4.55, 1.25, '多体裁灰色语料\n标准·技术手册·事故报告', BLUE)
vline(2.75, 19.95, 19.05)
vline(7.55, 19.95, 19.05)
box(5.0, 18.4, 9.3, 1.2, '统一解析与元数据整理　10 477 篇（核心全文 248 篇）', BLUE, fill='#EBF4FF')
vline(5.0, 17.8, 17.05)
box(5.0, 16.4, 9.3, 1.2, '按体裁切分文本块　25 703 块（核心 13 765 ＋ 摘要 11 938）', BLUE, fill='#EBF4FF')

# ② 向量库
vline(5.0, 15.8, 15.15)
tag(15.20, '② 向量库', GRAY)
box(5.0, 13.85, 9.3, 1.2, '文本嵌入 qwen3-embedding:8b → Chroma 向量库（HNSW 索引）', GRAY, fill='#F7FAFC')

# ③ 图谱
vline(5.0, 13.25, 12.45)
tag(12.05, '③ 知识图谱抽取', GREEN)
for i, (name, sub) in enumerate([('P0', '元数据'), ('P1', '实体'), ('P2', '关系'), ('P3', '属性')]):
    x = 1.45 + i * 2.37
    box(x, 10.6, 2.05, 1.35, f'{name}\n{sub}', GREEN, fill='#F0FFF4')
    if i < 3:
        ax.annotate('', xy=(x + 1.14, 10.6), xytext=(x + 0.92, 10.6),
                    arrowprops=dict(arrowstyle='-|>', color=GREEN, lw=1.1, shrinkA=0, shrinkB=0))
ax.text(0.12, 9.30, '抽取范围：248 份核心材料（摘要只入向量库）', ha='left', va='center',
        fontsize=FS - 1.5, color=GRAY)
vline(5.0, 9.85, 9.05)
box(5.0, 8.45, 9.3, 1.1, 'L1 结构化抽取结果', GREEN, fill='#F0FFF4')
vline(5.0, 7.9, 7.15)
box(5.0, 6.55, 9.3, 1.1, 'L1→L2 清洗与融合（同义归并、冲突保留）', GREEN, fill='#F0FFF4')
vline(5.0, 6.0, 5.25)
box(5.0, 4.6, 9.3, 1.25, 'L2_clean 领域知识图谱\n9 类领域节点 · 22 类关系', GREEN, fill='#E6FFFA', bold=False)

# ④ 调用（经分配母线引出）
vline(5.0, 3.95, 3.60)
ax.plot([1.45, 7.56], [3.60, 3.60], color=ORANGE, lw=1.1, zorder=1)
tag(2.85, '④ 后续章节', ORANGE)
for i, t in enumerate(['第 3 章\n级联建模', '第 4 章\n预警优化', '第 5 章\nShelby 应用', '第 6 章\n居民活动']):
    x = 1.45 + i * 2.37
    box(x, 1.70, 2.05, 1.30, t, ORANGE, fs=FS - 0.5, fill='#FFFAF0')
    vline(x, 3.60, 2.42, ORANGE)

plot_spec.save(fig, OUT / '图2-1_水-电级联数据库与知识图谱构建框架.png')
plt.close(fig)
print('已输出 图2-1')
