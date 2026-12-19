# -*- coding: utf-8 -*-
"""重绘 图2-2 文献检索筛选（PRISMA 2020）与语料构建流程

原图 2 580×2 640 px、三栏密排，插入 14.2 cm 后图内文字约 4—5 pt。
本版按终稿宽度 5.75 in 重排为"主路径单列 + 右侧排除记录 + 灰色语料末列"，
数字与原图逐项一致（识别 32 981／1 421；初筛 9 552；摘要 11 401；规则 145；
全文 245／未获 12；合格 233／排除 0；摘要语料 10 229；核心 248＝全文 233＋灰色 15）。
"""
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R.parent / 'chapter7' / '工具'))
import 绘图规范 as plot_spec  # noqa: E402

plot_spec.apply()
BLUE, GREEN, ORANGE, RED, GRAY, LIGHT = (plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE,
                                         plot_spec.RED, plot_spec.GRAY, plot_spec.LIGHT)
INK = '#1A202C'
FS = plot_spec.SIZE_BASE
OUT = R / '03_图件'

fig = plt.figure(figsize=(5.75, 6.45))
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, 10.2), ylim=(0, 13.7))
ax.axis('off')

MX, MW = 3.35, 4.9          # 主路径
CX, CW = 8.55, 2.5          # 排除记录
H = 1.0


def box(x, y, w, h, title, num=None, color=BLUE, fc='white', fs=8.6, fs_num=8.0):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle='round,pad=0.05',
                                facecolor=fc, edgecolor=color, lw=1.0, zorder=2))
    if num is None:
        ax.text(x, y, title, ha='center', va='center', fontsize=fs, color=INK, zorder=3)
    else:
        ax.text(x, y + 0.20, title, ha='center', va='center', fontsize=fs, color=INK, zorder=3)
        ax.text(x, y - 0.24, num, ha='center', va='center', fontsize=fs_num, color=color, zorder=3)


def down(y0, y1, x=MX, color=BLUE, dashed=False):
    ax.add_patch(FancyArrowPatch((x, y0), (x, y1), arrowstyle='-|>', mutation_scale=8,
                                 color=color, lw=1.0 if not dashed else 0.9,
                                 ls=(0, (4, 2)) if dashed else '-', shrinkA=0, shrinkB=0, zorder=1))


def right(x0, x1, y, color=RED, dashed=False):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle='-|>', mutation_scale=8,
                                 color=color, lw=0.9, ls=(0, (4, 2)) if dashed else '-',
                                 shrinkA=0, shrinkB=0, zorder=1))


# 阶段标签（左侧竖排）
for y0, y1, lab in [(13.35, 10.75, '识别'), (10.35, 4.35, '筛选'), (3.95, 0.95, '纳入')]:
    ax.add_patch(FancyBboxPatch((0.28, y1), 0.60, y0 - y1, boxstyle='round,pad=0.03',
                                facecolor=GRAY, edgecolor='none', alpha=0.55, zorder=2))
    ax.text(0.58, (y0 + y1) / 2, lab, ha='center', va='center', fontsize=8, color=INK,
            rotation=90, zorder=3)

Y = dict(search=12.6, dedup=11.3, title=10.0, abst=8.7, rule=7.4, fulltext=6.1, incl=4.8)

box(MX, Y['search'], MW, H, '数据库检索（Web of Science）', 'n = 32 981')
box(MX, Y['dedup'], MW, H, '去重后候选记录', 'n = 31 560', fc='#EBF4FF')
box(MX, Y['title'], MW, H, '题录初筛后', 'n = 22 008（69.73%）')
box(MX, Y['abst'], MW, H, '摘要筛选后', 'n = 10 607（48.20%）')
box(MX, Y['rule'], MW, H, '规则复筛后', 'n = 10 462（98.63%）')
box(MX, Y['fulltext'], MW, H, '进入全文资格评估', 'n = 245（另 10 217 篇保留摘要）')
box(MX, Y['incl'], MW, H, '全文资格评估合格', 'n = 233（排除 0）', color=GREEN, fc='#F0FFF4')

for a, b in [('search', 'dedup'), ('dedup', 'title'), ('title', 'abst'), ('abst', 'rule'),
             ('rule', 'fulltext'), ('fulltext', 'incl')]:
    down(Y[a] - H / 2, Y[b] + H / 2)

# 排除记录
box(CX, Y['dedup'], CW, 0.86, '筛选前移除', 'n = 1 421', color=RED, fc='#FFF5F5', fs=7.8, fs_num=7.6)
box(CX, Y['title'], CW, 0.86, '题录排除', 'n = 9 552', color=RED, fc='#FFF5F5', fs=7.8, fs_num=7.6)
box(CX, Y['abst'], CW, 0.86, '摘要排除', 'n = 11 401', color=RED, fc='#FFF5F5', fs=7.8, fs_num=7.6)
box(CX, Y['rule'], CW, 0.86, '规则排除', 'n = 145', color=RED, fc='#FFF5F5', fs=7.8, fs_num=7.6)
box(CX, Y['fulltext'], CW, 0.86, '未获取全文', 'n = 12（降级保留）', color=RED, fc='#FFF5F5', fs=7.8, fs_num=7.6)
for k in ('dedup', 'title', 'abst', 'rule', 'fulltext'):
    right(MX + MW / 2, CX - CW / 2, Y[k], color=RED)

# 灰色语料（末列）
GREY_Y = 3.05
box(CX, GREY_Y, CW, 1.05, '多体裁灰色语料', 'n = 15 份\n（标准 6·手册 1·报告 8）', color=ORANGE,
    fc='#FFFAF0', fs=7.8, fs_num=7.2)

# 纳入层：摘要语料（左）＋ 核心语料（右）
AB_X, AB_W = 2.25, 3.7
CO_X, CO_W = 7.30, 5.6
box(AB_X, 1.25, AB_W, 1.15, '摘要语料（未获全文）', 'n = 10 229 篇', color=GRAY, fc='#F7FAFC')
box(CO_X, 1.25, CO_W, 1.15, '核心语料', 'n = 248（期刊全文 233 ＋ 灰色 15）', color=GREEN, fc='#F0FFF4', fs=8.2)

ax.add_patch(FancyArrowPatch((MX - 1.6, Y['incl'] - H / 2), (AB_X + 0.35, 1.85), arrowstyle='-|>',
                             mutation_scale=8, color=GRAY, lw=0.9, ls=(0, (4, 2)),
                             shrinkA=0, shrinkB=0, zorder=1))
ax.add_patch(FancyArrowPatch((MX + 1.8, Y['incl'] - H / 2), (CO_X - 1.0, 1.85), arrowstyle='-|>',
                             mutation_scale=8, color=GREEN, lw=1.0, shrinkA=0, shrinkB=0, zorder=1))
ax.add_patch(FancyArrowPatch((CX, GREY_Y - 0.55), (CO_X + 1.4, 1.85), arrowstyle='-|>',
                             mutation_scale=8, color=ORANGE, lw=1.0, shrinkA=0, shrinkB=0, zorder=1))
ax.text(2.0, 2.55, '10 217 篇保留摘要\n＋ 12 篇降级', ha='center', va='center', fontsize=6.8, color=GRAY,
        linespacing=1.4)

ax.text(5.0, 0.28, '注：依据 PRISMA 2020 双栏框架适应性改制；定稿总语料 10 477 份（期刊 10 462 ＋ 灰色 15）。',
        ha='center', va='center', fontsize=7, color=GRAY)

plot_spec.save(fig, OUT / '图2-2_PRISMA筛选与语料构建流程.png')
plt.close(fig)
print('已输出 图2-2')
