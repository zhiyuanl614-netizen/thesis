# -*- coding: utf-8 -*-
"""重绘 图2-3 水—电级联知识图谱本体架构（v1.1）

原图 2 820×2 460 px、三栏密排，插入 14.4 cm 后图内文字约 4—5 pt；且把 22 类谓词名与
32 项属性键逐条平铺，密度过高。本版按终稿宽度 5.75 in 重排为三段：
  ① 九类领域节点骨架（三层语义组织，SRC 已剥离）
  ② 六大关系族与 22 类谓词（族内列名，† 为暂未限端）
  ③ P3 属性体系（32 键分组＋核心枚举）
谓词与属性条目数与正文口径一致（22 类谓词；P3 共 32 键：12+5+5+7+3）。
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
BLUE, GREEN, ORANGE, RED, GRAY, LIGHT = (plot_spec.BLUE, plot_spec.GREEN, plot_spec.ORANGE,
                                         plot_spec.RED, plot_spec.GRAY, plot_spec.LIGHT)
INK = '#1A202C'
FS = plot_spec.SIZE_BASE
OUT = R / '03_图件'

NODE_ROWS = [
    ('物理与对象层', BLUE, [('SYS', '系统/子系统'), ('FAC', '设施与设备'), ('DIS', '故障与扰动'), ('IMP', '影响评价')]),
    ('方法与决策层', GREEN, [('THY', '基础理论'), ('MTH', '方法与模型'), ('STR', '优化策略'), ('IND', '评价指标')]),
    ('验证层', ORANGE, [('CAS', '研究案例'), ('SRC', '溯源元数据（已剥离）')]),
]
REL_FAMILIES = [
    ('影响与传导族（7 类）', ['SUPPLIES_OR_AFFECTS', 'AFFECTS_FACILITY', 'TARGETS_FACILITY',
                        'CAUSES_FAILURE_MODE', 'PROPAGATES_TO', 'OBSERVES_CASCADE', 'TRIGGERED_BY（暂未限端）']),
    ('评估与指标族（4 类）', ['MEASURED_BY_METRIC', 'EVALUATES_STRATEGY', 'TESTS_STRATEGY', 'USES_BENCHMARK']),
    ('策略与缓解族（1 类）', ['MITIGATES_PHASE（暂未限端）']),
    ('建模与理论族（6 类）', ['MODELS_FACILITY', 'APPLIES_MODEL', 'USES_MODEL_APP', 'IMPLEMENTS_MODEL',
                        'DERIVED_FROM', 'GROUNDED_IN_THEORY']),
    ('溯源与定位族（3 类）', ['HAS_SOURCE_NODE', 'HAS_TARGET_NODE', 'LOCATED_IN_REGION（暂未限端）']),
    ('模型耦合族（1 类）', ['MODEL_COUPLED_WITH']),
]
assert sum(len(f[1]) for f in REL_FAMILIES) == 22

ATTRS = [
    ('物理工程', 12, 'capacity、power_output、flow、head、diameter、length、voltage、area、population、year_built、efficiency、energy_intensity'),
    ('规模时序', 5, 'storage、cost、lead_time、duration、frequency'),
    ('范围阈值', 5, 'coverage、temperature、magnitude、threshold、linearity'),
    ('模型语义', 7, 'assumptions、baseline、improvement、resilience_phase、decision_var、cost_level、formula'),
    ('v1.1 新增', 3, 'fuel_type、share、demand'),
]
assert sum(a[1] for a in ATTRS) == 32

fig = plt.figure(figsize=(5.75, 7.6))
ax = fig.add_axes([0, 0, 1, 1])
ax.set(xlim=(0, 10), ylim=(0, 15.0))
ax.axis('off')


def head(y, text, color):
    ax.add_patch(FancyBboxPatch((0.18, y - 0.34), 9.64, 0.68, boxstyle='round,pad=0.03',
                                facecolor=color, edgecolor='none', zorder=2))
    ax.text(5.0, y, text, ha='center', va='center', fontsize=9, color='white', zorder=3)


# ---------------- ① 节点骨架 ----------------
head(14.40, '① 九类领域节点骨架（语义三层组织；SRC 已剥离为溯源元数据）', BLUE)
rowy = [13.30, 12.10, 11.00]
for (name, col, chips), y in zip(NODE_ROWS, rowy):
    ax.add_patch(FancyBboxPatch((0.20, y - 0.42), 1.95, 0.84, boxstyle='round,pad=0.03',
                                facecolor=col, edgecolor='none', lw=0.8, zorder=2))
    ax.text(1.175, y, name, ha='center', va='center', fontsize=7.8, color='white', zorder=3)
    n = len(chips)
    w = (9.55 - 2.15) / n
    for i, (code, zh) in enumerate(chips):
        cx = 2.25 + w * (i + 0.5)
        ax.add_patch(FancyBboxPatch((cx - w / 2 + 0.05, y - 0.42), w - 0.10, 0.84,
                                    boxstyle='round,pad=0.03', facecolor='white', edgecolor=col,
                                    lw=0.9, zorder=2))
        ax.text(cx, y + 0.13, code, ha='center', va='center', fontsize=8.2, color=col, zorder=3)
        ax.text(cx, y - 0.20, zh, ha='center', va='center', fontsize=7.2, color=INK, zorder=3)

ax.annotate('', xy=(5.0, 10.44), xytext=(5.0, 10.54),
            arrowprops=dict(arrowstyle='-|>', color=GRAY, lw=1.0, shrinkA=0, shrinkB=0))
ax.text(5.0, 10.22, '连接端点构成有向语义边', ha='center', va='center', fontsize=7, color=GRAY)

# ---------------- ② 关系族 ----------------
head(9.72, '② 六大关系族与 22 类谓词（义域矩阵约束端点类型）', GREEN)
left = REL_FAMILIES[:3]
right = REL_FAMILIES[3:]


def wrap(items, width):
    lines, cur = [], ''
    for it in items:
        piece = it if not cur else '、' + it
        if len(cur) + len(piece) > width:
            lines.append(cur + '、')
            cur = it
        else:
            cur += piece
    if cur:
        lines.append(cur)
    return lines


y_left = 8.90
y_right = 8.90
for families, x0, width, start in ((left, 0.22, 46, 'L'), (right, 5.16, 48, 'R')):
    y = start and (y_left if start == 'L' else y_right)
    for name, preds in families:
        ax.text(x0, y, name, ha='left', va='center', fontsize=7.6, color=GREEN)
        y -= 0.34
        for line in wrap(preds, width):
            ax.text(x0 + 0.16, y, line, ha='left', va='center', fontsize=6.7, color=INK)
            y -= 0.32
        y -= 0.16
    if start == 'L':
        y_left = y
    else:
        y_right = y
ax.text(5.0, 4.98, '注：标注"暂未限端"者为 v1.1 中尚未设类型约束的谓词（DERIVED_FROM 源端、USES_BENCHMARK 目标端不限）',
        ha='center', va='center', fontsize=6.6, color=GRAY)

# ---------------- ③ 属性体系 ----------------
head(4.42, '③ 节点与边维度属性体系（P3 共 32 项属性键）', BLUE)
y = 3.78
for name, cnt, body in ATTRS:
    ax.text(0.30, y, f'{name}（{cnt}）', ha='left', va='center', fontsize=7.5, color=BLUE)
    lines = []
    cur = ''
    for it in body.split('、'):
        piece = it if not cur else '、' + it
        if len(cur) + len(piece) > 66:
            lines.append(cur + '、')
            cur = it
        else:
            cur += piece
    if cur:
        lines.append(cur)
    for k, line in enumerate(lines):
        ax.text(2.05, y - k * 0.30, line, ha='left', va='center', fontsize=6.7, color=INK)
    y -= 0.52 + 0.30 * (len(lines) - 1)

ax.text(0.30, y - 0.02, '核心枚举', ha='left', va='center', fontsize=7.5, color=BLUE)
ax.text(2.05, y - 0.02,
        '子系统 5（POWER/WATER/COUPLED/CYBER/UNKNOWN）；耦合方向 6；韧性阶段 5；边溯源 4 项',
        ha='left', va='center', fontsize=6.7, color=INK)

plot_spec.save(fig, OUT / '图2-3_水-电级联知识图谱本体架构.png')
plt.close(fig)
print('已输出 图2-3：22 谓词 / 32 属性键')
