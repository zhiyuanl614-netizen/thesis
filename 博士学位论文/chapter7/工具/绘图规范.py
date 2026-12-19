# -*- coding: utf-8 -*-
"""全卷绘图规范（2026-12-19）

用途：所有重绘图统一调用本模块，避免各章各一套风格。
用法：
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path('/path/to/博士学位论文/chapter7/工具')))
    import 绘图规范 as spec
    spec.apply()                  # 应用 rcParams（字号、线宽、网格、字体、dpi）
    fig, axes = spec.figure(...)  # 或自行 plt.subplots
    spec.panel(ax, '(a)')         # 子图标注
    spec.save(fig, 'out.png')     # 600 dpi 导出

规范要点（与学位论文制图要求对应）
1. 字体：图内文字统一 SimHei（黑体），数学符号用 STIX；正文宋体。
2. 字号：基准 9 pt；坐标轴标目 9 pt、刻度 8 pt、图例 8 pt、子图标注 9.5 pt、正文内嵌注释 ≥ 7.5 pt。
   终稿图宽 ≤ 16 cm 时，最小字号不得低于 7.5 pt。
3. 色彩：语义色板（蓝=基准/被动响应、绿=改进、红=风险/边界、橙=对比、灰=辅助），
   并强制"颜色冗余编码"——同一含义同时用颜色+线型/标记表达，保证黑白打印可辨。
4. 线宽：数据线 1.2 pt，参考线 0.9 pt 虚线，边框 0.8 pt；网格仅浅灰主网格。
5. 输出：PNG 600 dpi（正文用），PDF 矢量（留档）。
"""
from __future__ import annotations

import pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager

# ---------- 颜色 ----------
BLUE = '#2B6CB0'    # 基准 / 被动响应
GREEN = '#2F855A'   # 改进 / 主动策略
RED = '#C53030'     # 风险 / 告警 / 边界
ORANGE = '#B7791F'  # 对比 / 中间方案
GRAY = '#718096'    # 辅助、参考线
LIGHT = '#CBD5E0'
PALETTE = [BLUE, GREEN, ORANGE, RED, GRAY]

# 线型冗余：与 PALETTE 对应的线型，保证灰度可辨
STYLES = ['-', '--', '-.', ':', (0, (3, 1, 1, 1))]

FONT_CANDIDATES = ['SimHei', 'Noto Sans CJK SC', 'Source Han Sans SC', 'WenQuanYi Zen Hei']
SIZE_BASE = 9.0


def _register_fonts() -> str:
    """注册可用的中文字体，返回首选字体名。"""
    tried = []
    try:  # chineseize-matplotlib 自带 simhei.ttf
        import chineseize_matplotlib  # noqa: F401
        p = pathlib.Path(chineseize_matplotlib.__file__).parent
        for f in list(p.rglob('simhei.ttf')) + list(p.rglob('*.ttf')):
            try:
                font_manager.fontManager.addfont(str(f))
                tried.append(font_manager.FontProperties(fname=str(f)).get_name())
            except Exception:
                pass
    except Exception:
        pass
    for name in FONT_CANDIDATES:
        try:
            font_manager.findfont(name, fallback_to_default=False)
            return name
        except Exception:
            continue
    return tried[0] if tried else 'DejaVu Sans'


def apply(base: float = SIZE_BASE) -> str:
    """应用全卷绘图 rcParams；返回实际字体名。"""
    fam = _register_fonts()
    plt.rcParams.update({
        'font.family': fam,
        'font.size': base,
        'axes.titlesize': base + 0.5,
        'axes.labelsize': base,
        'xtick.labelsize': base - 1,
        'ytick.labelsize': base - 1,
        'legend.fontsize': base - 1,
        'legend.frameon': False,
        'legend.handlelength': 2.2,
        'axes.linewidth': 0.8,
        'axes.grid': True,
        'grid.color': '#E2E8F0',
        'grid.linewidth': 0.5,
        'grid.alpha': 1.0,
        'axes.axisbelow': True,
        'lines.linewidth': 1.2,
        'lines.markersize': 3.2,
        'patch.linewidth': 0.8,
        'figure.dpi': 120,
        'savefig.dpi': 600,
        'savefig.bbox': 'tight',
        'savefig.pad_inches': 0.02,
        'mathtext.fontset': 'stix',
        'axes.unicode_minus': False,
        'figure.autolayout': False,
    })
    return fam


def panel(ax, tag: str, x: float = -0.02, y: float = 1.03) -> None:
    """子图标注 (a)(b)…：左上角、与图题同字号加粗。"""
    ax.text(x, y, tag, transform=ax.transAxes, ha='left', va='bottom',
            fontsize=plt.rcParams['font.size'] + 0.5, fontweight='bold')


def axis_label(ax, xlabel: str | None = None, ylabel: str | None = None) -> None:
    """轴标：统一写作「量 / 单位」。"""
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)


def reference(ax, x=None, y=None, label=None, color=GRAY, ls='--', lw=0.9):
    """事件参考线（低水位边界、跳机时刻等），可选图例标签。"""
    kw = dict(color=color, ls=ls, lw=lw, zorder=1)
    if x is not None:
        ax.axvline(x, label=label, **kw)
    if y is not None:
        ax.axhline(y, label=label, **kw)


def save(fig, path, also_pdf: bool = True):
    """按规范导出：PNG 600 dpi；另存同名 PDF 供矢量留档。"""
    path = pathlib.Path(path)
    plt.rcParams['pdf.fonttype'] = 42          # 嵌入 TrueType，避免 PDF 端回退缺字
    plt.rcParams['ps.fonttype'] = 42
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=600, bbox_inches='tight', pad_inches=0.02)
    if also_pdf:
        fig.savefig(path.with_suffix('.pdf'), bbox_inches='tight', pad_inches=0.02)
    return path


if __name__ == '__main__':
    fam = apply()
    print('可用字体：', fam)
    print('语义色板：BLUE=%s GREEN=%s ORANGE=%s RED=%s GRAY=%s' % (BLUE, GREEN, ORANGE, RED, GRAY))
