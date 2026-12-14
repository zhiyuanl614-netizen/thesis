#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""补充材料嵌图：冷端参数单因素敏感性概览（中文）。

由已保存的敏感性结果 JSON 重绘，不重跑仿真。仅 IEEE 30 被动响应。
"""
from pathlib import Path
import json
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent / 'vivid_图件' / 'data'))
from style import C, setup  # noqa: E402  （vivid 数据图共享样式）

def set_style(base_size=10.5):
    setup()

def clean_ax(ax, grid_axis='both'):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.grid(axis=grid_axis)

def panel_tag(ax, tag):
    ax.set_title(tag, loc='left', fontweight='bold', color=C['ink'], pad=2.5, fontsize=10.5)

IEEE = C['darkb']; INK = C['ink']; SLATE = C['eq']
RED = C['red']; BLUE = C['blue']; GREEN = '#3F8F6B'; GOLD = C['gold']
QA_DIR = None  # 旧 QA 审计已随深度清理移除

FACTOR_LABEL = {
    'area': '集水池面积',
    'CoC': '浓缩倍数',
    'tau_p': '泵时间常数',
    'tau_c': '凝汽器时间常数',
    'tau_T': '冷却塔时间常数',
    'cleanliness': '凝汽器清洁度',
}
FACTOR_ORDER = ['area', 'CoC', 'tau_p', 'tau_c', 'tau_T', 'cleanliness']
COLORS = [IEEE, GOLD, GREEN, '#7a3b9c', RED, '#5a7d2a']


def _trip_min(e):
    t = e['physical'].get('trip_s')
    return t / 60 if t is not None else np.nan


def plot_overview(json_path, png_path, title_suffix=''):
    """绘制敏感性概览：(a) 跳机时刻；(b) 边界—跳机滞后。"""
    set_style(base_size=10.5)
    data = json.loads(Path(json_path).read_text(encoding='utf-8'))['cases']['IEEE30']
    groups = {f: [] for f in FACTOR_ORDER}
    for e in data:
        f = e['factor']
        if f in groups:
            groups[f].append(e)

    fig, axs = plt.subplots(1, 2, figsize=(12.2, 5.6))
    fig.subplots_adjust(left=0.08, right=0.98, top=0.90, bottom=0.22, wspace=0.28)

    handles = []
    ax = axs[0]
    for i, f in enumerate(FACTOR_ORDER):
        entries = groups[f]
        settings = sorted(e['setting'] for e in entries)
        trips = [_trip_min(next(x for x in entries if x['setting'] == s)) for s in settings]
        ln, = ax.plot(settings, trips, '-o', color=COLORS[i], label=FACTOR_LABEL[f],
                      markersize=5.5, linewidth=1.6)
        handles.append(ln)
    panel_tag(ax, '(a) 跳机时刻')
    ax.set_xlabel('参数设定（相对基线或绝对值）')
    ax.set_ylabel('跳机时刻 (min)')
    clean_ax(ax, 'both')

    ax = axs[1]
    for i, f in enumerate(FACTOR_ORDER):
        entries = groups[f]
        settings = sorted(e['setting'] for e in entries)
        lags = [next(x for x in entries if x['setting'] == s)['physical'].get('boundary_to_trip_s')
                for s in settings]
        ax.plot(settings, lags, '-o', color=COLORS[i], label=FACTOR_LABEL[f],
                markersize=5.5, linewidth=1.6)
    panel_tag(ax, '(b) 边界—跳机滞后')
    ax.set_xlabel('参数设定（相对基线或绝对值）')
    ax.set_ylabel('滞后 (s)')
    clean_ax(ax, 'both')

    # 图例置于图外，避免与曲线/网格线碰撞
    fig.legend(handles=handles, labels=[FACTOR_LABEL[f] for f in FACTOR_ORDER],
               loc='lower center', ncol=3, bbox_to_anchor=(0.5, 0.02),
               frameon=False, fontsize=9, handlelength=1.8, columnspacing=1.2)

    if title_suffix:
        fig.suptitle(f'冷端参数单因素敏感性{title_suffix}（IEEE 30，被动响应）',
                     fontweight='bold', fontsize=12, color='#202C3B')

    # 导出
    Path(png_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(png_path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close(fig)
    print('Wrote', png_path)


def main():
    plot_overview(R / '结果/冷端参数敏感性/汇总.json',
                  R / '结果/冷端参数敏感性/结果概览.png',
                  title_suffix='（18,000 s）')
    print('Updated Chinese sensitivity overview from existing JSON only.')


if __name__ == '__main__':
    main()
