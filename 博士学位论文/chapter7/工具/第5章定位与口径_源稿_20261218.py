#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第5章（S5 后半）：定位自陈、小结按两问作答、可复现量、口径与回指

按作者 2026-12-18 决定（不凑字数，重在内容与章节逻辑清晰）：
  P1 5.2.3 补池面积 1,103.57 m² 与设计循环流量 10.88 m³/s（AAT 的直接输入）
  P2 5.4.2 声明三位小数报告口径（六/九位仅用于逐秒对账）
  P3 5.4.3 说明「补充材料」即附录二、各节按 S 编号
  P4 5.5.1 补两算例差异的方向性解释（非受控分解）
  P5 表5-5 注补低阈值时长口径一致性
  P6 5.5.2 回指第3章 3.7.7 的核验层级
  P7 5.6 小结加「定位自陈」并按 5.1 两问各作答（替换原报数段）

用法：
    python 第5章定位与口径_源稿_20261218.py            # 干跑
    python 第5章定位与口径_源稿_20261218.py --write    # 落盘（先备份）
"""
import copy, shutil, sys, datetime
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'chapter5' / '手稿' / '第5章.docx'
WRITE = '--write' in sys.argv
BACKUP = ROOT / 'chapter5' / '手稿' / f'同步前备份_第5章定位口径_{datetime.date.today():%Y%m%d}'

REPL = [
    ('P1 池面积与循环流量',
     '低水位边界水量为1,103.568 m³。',
     '低水位边界水量为1,103.568 m³。对应池面积约1,103.57 m²（500 MW 模板为1,600 m²，'
     '按344.865/500缩放）、设计循环水流量约10.88 m³/s，二者是5.4.1节估计AAT的直接输入。'),

    ('P2 三位小数口径',
     '相对降幅分别约为98.70%和99.83%。',
     '相对降幅分别约为98.70%和99.83%。本章正文及后续章节按三位小数引用（62.267、0.811、'
     '0.104 MWh）；六位与九位数值用于逐秒对账（5.5.3节）。'),

    ('P3 补充材料即附录二',
     '补充材料S7—S9对水池面积',
     '补充材料（即附录二，各节按S编号）S7—S9对水池面积'),

    ('P4 两算例差异解释',
     '不能把 AAT 或 ENS 的差异归因于单项输入。',
     '不能把 AAT 或 ENS 的差异归因于单项输入。就量级而言，Shelby 的系统负荷（约1,434 MW）与'
     '受扰机组容量（344.865 MW，负荷率约92.5%）均大于 IEEE 30 的 80 MW 机组，池面积相应更大'
     '（1,103.57 m² 对 256 m²），使水量缓冲与缺供基数同时放大；这只是对既有设定的一般说明，'
     '不是受控分解。'),

    ('P5 表5-5 注口径',
     '不是只改变网络拓扑的受控实验。',
     '不是只改变网络拓扑的受控实验。两例的低阈值正出力时长均为 1 s 采样下低于 0.40Pmax 的'
     '正出力计数，口径相同。'),

    ('P6 回指 3.7.7',
     '缺少这些数据时，现有敏感性结果只能说明模型对已测试假设的响应。',
     '缺少这些数据时，现有敏感性结果只能说明模型对已测试假设的响应。上述分层与第3章 3.7.7 节'
     '的核验层级一致，本章不重复展开。'),
]

# P7 小结：改写定位段与报数段，并在两者之间插入第一问的作答段
OLD109 = '本章基于公开区域网络数据与未现场标定的冷端模板构建 Shelby County 完全补水中断案例，并区分预警时估计的水量窗口和边界后的保护滞后。'
NEW109 = ('本章不提出新的方法，承担两项职能：检验第4章预警—调度方法在区域网络条件下的可迁移性，'
          '并为第6章提供系统侧缺供情景。案例基于公开区域网络数据与未现场标定的冷端模板构建，'
          '并区分预警时估计的水量窗口和边界后的保护滞后。')
NEW109B = ('就5.1节的第一问而言，区域应用需要机组出力、系统负荷与网络连接关系三类观测数据；'
           '派生处理包括把成对的有向记录合并为无向支路、按初始发电总量缩放负荷、按机组容量缩放'
           '冷端池面积与设计循环水流量；建模假设包括 500 MW 冷端参考模板、1.0 m 可用水边界、'
           '15 kPa(a) 保护定值，以及沿用 IEEE 30 参考设定的部分电气参数。')
OLD110 = '在18,000 s主案例中，SPD和DPD的ENS分别为0.811486 MWh和0.103592 MWh，均低于PRS的62.266927 MWh；但DPD低于诊断出力阈值的正出力持续时间长于SPD。结果说明，在所设模型和约束下，预警驱动的调度可改善供电指标，同时需要关注机组运行约束及模型误差。'
NEW110 = ('就第二问而言，两个算例的策略排序一致：两类预警驱动策略的 ENS 均低于被动响应，DPD 低于 '
          'SPD；数值则随案例设定改变——本章预警时 AAT 为 1,535.46 s（25.591 min），低于 IEEE 30 的 '
          '1,827.66 s，ENS 由 18.886 MWh 升至 62.267 MWh，低阈值正出力时长由 559 s 增至 1,755 s。'
          '差异的成因见 5.5.1 节，不宜归因于任一单项输入；在所设模型和约束下，预警驱动的调度可改善'
          '供电指标，同时需要关注机组运行约束及模型误差。')


def set_text(p, text):
    p.runs[0].text = text
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    for br in p._p.iter(qn('w:br')):
        br.getparent().remove(br)


def main():
    doc = Document(SRC)
    log = []

    for name, old, new in REPL:
        hits = [p for p in doc.paragraphs if old in p.text]
        if not hits:
            log.append(('×', f'{name}：未找到锚点 {old[:24]!r}'))
            continue
        p = hits[0]
        if new in p.text:
            log.append(('=', f'{name}：已存在'))
            continue
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new, 1)
                break
        else:
            set_text(p, p.text.replace(old, new, 1))
        log.append(('✓', f'{name}（{len(new) - len(old):+d} 字）'))

    # P7
    p109 = next((p for p in doc.paragraphs if p.text.strip() == OLD109), None)
    p110 = next((p for p in doc.paragraphs if p.text.strip().startswith('在18,000 s主案例中，SPD和DPD的ENS分别为')), None)
    if p109 is not None:
        set_text(p109, NEW109)
        log.append(('✓', 'P7a 小结定位自陈'))
    else:
        log.append(('×', 'P7a 未找到 5.6 首段'))
    if p109 is not None and not any(x.text.strip() == NEW109B for x in doc.paragraphs):
        el = copy.deepcopy(p109._p)
        p109._p.addnext(el)
        newp = doc.paragraphs[[i for i, x in enumerate(doc.paragraphs) if x._p is el][0]]
        set_text(newp, NEW109B)
        log.append(('✓', 'P7b 小结第一问作答（新增段）'))
    if p110 is not None:
        set_text(p110, NEW110)
        log.append(('✓', 'P7c 小结第二问作答（替换报数段）'))
    else:
        log.append(('×', 'P7c 未找到 5.6 报数段'))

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
