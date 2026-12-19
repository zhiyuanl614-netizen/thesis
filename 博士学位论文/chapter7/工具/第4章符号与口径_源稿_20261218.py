#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第4章（S4）：符号补全 + 跨章回指 + 创新点口径对齐（不凑字数、不改数值、不改结论）

依据作者 2026-12-18 指示：
  · 不凑字数；目标是内容与章节之间逻辑顺序的清晰；
  · 其余按建议修订（精度口径、3.7.7 回指、创新点② 逐字对齐、Pmin 与第3章对应、S 编号说明）。

本批 8 处最小改动（净增约 320 字，全部为「消除歧义」而非「扩充篇幅」）：
  E1 4.3.2 符号约定：补 V（集水池蓄水量）与 Pmin=0.40Pmax ↔ 32 MW 的对应
  E2 4.3.2：补 ĉ_i、E_i、Pi,max、PF,max、RU_i、ℋ 与式（4-7）仿射系数
  E3 4.4.3：声明三位小数报告口径，与第3章、第7章一致（六位仅用于节点间距比较）
  E4 4.2.1：回指 3.7.7 的模型边界与核验层级
  E5 4.5.3：把「误差需单独评估」并入 3.7.7 的未完成核验项
  E6 4.6：补一句核验层级回指
  E7 4.6：创新点自述改为逐字引用 7.2（2）题句 + 本章证据
  E8 4.2.2：说明补充材料 S 编号与附录二小节的对应关系

用法：
    python 第4章符号与口径_源稿_20261218.py            # 干跑
    python 第4章符号与口径_源稿_20261218.py --write    # 落盘（先备份）
"""
import shutil, sys, datetime
from pathlib import Path
from docx import Document

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'chapter4' / '手稿' / '第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究.docx'
WRITE = '--write' in sys.argv
BACKUP = ROOT / 'chapter4' / '手稿' / f'同步前备份_第4章符号口径_{datetime.date.today():%Y%m%d}'

PATCHES = [
    ('E1 V 与 Pmin↔32 MW',
     'Pmin=0.40Pmax 仅作诊断阈值；',
     'V 为集水池蓄水量（V=A h）；Pmin=0.40Pmax 仅作诊断阈值（Pmax=80 MW 时对应 32 MW，'
     '与第3章 3.3.5 节的技术最小出力一致）；'),

    ('E2 其余符号',
     'fl,k 为支路 l 的有功潮流。',
     'fl,k 为支路 l 的有功潮流。其余符号为：ĉ_i 为按初始点边际成本归一化的相对成本系数，'
     'E_i 为机组 i 在区间内的发电量，机组 i 与受影响机组的出力上限分别记为 Pi,max 与 PF,max，'
     'RU_i 为机组 i 的向上爬坡速率，ℋ 为健康机组集合，式（4-7）的仿射水损失以零出力截距与'
     '出力斜率两个系数表示。'),

    ('E3 三位小数口径',
     'DPD 经 59 次滚动更新后，两项指标均在求解精度下约为零。',
     'DPD 经 59 次滚动更新后，两项指标均在求解精度下约为零。本章正文及后续章节按三位小数'
     '引用该结果（18.886 MWh、1.104 MWh）；六位数值仅在需要分辨小差异时保留，如 4.4.5 节的'
     '节点间距比较。'),

    ('E4 4.2.1 回指 3.7.7',
     '本章新增的是冷端预警、网侧主动调度与设定值回放，不重建供水管网，也不扩展第3章的电网物理模型。',
     '本章新增的是冷端预警、网侧主动调度与设定值回放，不重建供水管网，也不扩展第3章的电网物理模型。'
     '模型结构、参数来源与核验层级的分级说明见 3.7.7 节。'),

    ('E5 4.5.3 并入未完成核验项',
     '仿射水量预算近似、物理时间步和任何能力截断所带来的误差需要单独评估。',
     '仿射水量预算近似、物理时间步和任何能力截断所带来的误差，属于 3.7.7 节所列尚未完成的'
     '核验项，需单独评估。'),

    ('E6 4.6 核验层级回指',
     '本章结果是基于仿真的概念验证，而非经过现场验证的运行建议。',
     '本章结果是基于仿真的概念验证，而非经过现场验证的运行建议；本章各层级核验的完成状态与'
     '未完成项见 3.7.7 节。'),

    ('E7 创新点②逐字对齐',
     '本章的创新性工作体现为：冷—网信息联动的决策架构与可用信息口径、基于时间尺度差的预警规则与 '
     'AAT 估计、预警驱动的水量约束调度与 SPD/DPD 主动策略，以及统一评价边界下的公平对照。',
     '对应全文创新点②「利用信息传递与物理影响发展的时间差构造预警驱动调度」，本章提供的证据是：'
     '以到达可用水边界前的时间界定水量支撑的调整窗口，把预警与剩余水量约束下的出力调整相连接，'
     '并在相同扰动和评价条件下区分单次计划与滚动调整。'),

    ('E8 S 编号说明',
     '上述信息输入直接取模型状态的设定，不构成在线闭环已实现或可部署的证据。',
     '上述信息输入直接取模型状态的设定，不构成在线闭环已实现或可部署的证据。补充材料各节以 S '
     '编号组织（如 S3 节），与附录二相应小节标题一一对应。'),
]


def patch_para(p, old, new):
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new, 1)
            return 'run'
    if old in p.text:
        txt = p.text.replace(old, new, 1)
        p.runs[0].text = txt
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
        return 'para'
    return None


def main():
    doc = Document(SRC)
    log = []
    for name, old, new in PATCHES:
        hits = [p for p in doc.paragraphs if old in p.text]
        if not hits:
            log.append(('×', f'{name}：未找到锚点 {old[:26]!r}'))
            continue
        p = hits[0]
        if new in p.text:
            log.append(('=', f'{name}：已存在，跳过'))
            continue
        how = patch_para(p, old, new)
        log.append(('✓' if how else '×', f'{name}：{how}（{len(new) - len(old):+d} 字）'))

    print(f'源稿：{SRC.relative_to(ROOT)}')
    for f, m in log:
        print(f'  [{f}] {m}')
    if not WRITE:
        print('\n（干跑：未落盘。加 --write 落盘。）')
        return
    BACKUP.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC, BACKUP / SRC.name)
    doc.save(SRC)
    print(f'\n已落盘：{SRC.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
