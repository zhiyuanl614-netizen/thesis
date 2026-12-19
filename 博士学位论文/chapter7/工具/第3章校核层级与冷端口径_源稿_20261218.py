#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第3章（S3）：冷端口径收敛 + 新增 3.7.7「模型校核的层级与本研究的验证边界」

依据作者 2026-12-18 决策：
  (a) 冷端降阶模板保留现表述（不标定即声明边界），但把「未标定/属假设」的四处声明
      收敛为「3.3.6 一处主声明 + 3.3.6 后两处回指 + 3.7.6 讨论章总括」，
      并在主声明后补一句「模板参数与方程结构分离，可按同名接口替换」。
  (b) 在 3.7 讨论章末新增 3.7.7 小节：约 800 字正文 + 表3-8 校核矩阵（11 行），
      按 Sargent（2013）三层划分归并散落在 3.3.6 / 3.4.4 / 3.5.4 / 3.6 的检查，
      并主动标出「未做」项及其对结论外推能力的影响。

不引入任何新数值：表与正文中的数值均取自现稿（2×10⁻⁵ MW、10⁻⁷ MW、80 次、
1 s 步长、附表1-2 参数清单、表3-5 时序、18.886 MWh 等）。

用法：
    python 第3章校核层级与冷端口径_源稿_20261218.py            # 干跑，只打印
    python 第3章校核层级与冷端口径_源稿_20261218.py --write    # 落盘（先备份）
"""
import copy, shutil, sys, datetime
from pathlib import Path
from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[2]
SRC = next(p for p in (ROOT / 'chapter3' / '手稿').glob('第3章*.docx') if '补充' not in p.name)
WRITE = '--write' in sys.argv
BACKUP = ROOT / 'chapter3' / '手稿' / f'同步前备份_第3章校核层级_{datetime.date.today():%Y%m%d}'

LOG = []

# ---------- 编辑内容 ----------
E77_OLD = '容量缩放也不是对不同容量设备严格几何相似的证明。'
E77_NEW = (E77_OLD + '模板参数与方程结构相互分离：取得实测数据后可按同名接口替换取值，'
                     '不需改动本节的方程形式与求解流程。')

E78_OLD = '上述安装与性能参数用于构造本章水力约束，NPSH'
E78_NEW = '上述安装与性能参数用于构造本章水力约束，取值依据同本节的参考模板（见附表1-2）；NPSH'

E79_OLD = '不随水位或水质改变；这些简化与经验物性近似共同界定定量结果的适用范围。'
E79_NEW = '不随水位或水质改变，取值依据同前（见附表1-2）；这些简化与经验物性近似共同界定定量结果的适用范围。'

E238_OLD = '也不评价主动策略。主要结论如下：'
E238_NEW = '也不评价主动策略。3.7.7 节汇总本章各层级核验的完成状态与验证边界。主要结论如下：'

NEW_HEAD = '3.7.7　模型校核的层级与本研究的验证边界'

P1 = ('3.3.6、3.4.4、3.5.4 与 3.6 节分别给出了相应环节的数值检查，但这些检查分散在各建模小节的末尾，'
      '既不便于判断本章究竟完成了哪些核验，也不便于区分“程序实现了方程”与“模型符合实际”两类性质不同的支持。'
      '本节按 Sargent（2013）关于程序实现正确性与面向预定用途的模型有效性的区分，把上述检查归并为实现核验、'
      '子模型校核与接口及系统验证三个层级，并明确哪些核验未在本研究范围内完成。表3-8 给出各层级检验项、'
      '判据或容差、完成状态及出处。')

P2 = ('实现核验层面，本章已完成的检查包括：集水池水量收支、凝汽器区间能量残差与零流量极限；节点功率平衡残差、'
      '直流支路方程残差与支路有功限额违反量，其中功率类检查容差取 2×10⁻⁵ MW；健康机组逐秒增量的非负性与爬坡上限；'
      '初始状态的阻尼定点迭代收敛，判据为相邻迭代出力差小于 10⁻⁷ MW、迭代上限 80 次；以及事件时差与遥测配置'
      '覆盖率的赋值一致性。这些检查共同支持“程序按本章给定方程与假设运行”这一结论，其效力止于实现一致性：'
      '残差量级小说明离散方程被正确求解，不能说明方程本身与真实设备一致。')

P3 = ('子模型校核与接口及系统验证两个层面尚有三类工作未在本研究中完成：一是时间步长收敛试验，即以步长细化后'
      '关键事件时刻是否稳定来检验离散误差；二是冷端子模型的实测校核，包括泵性能与吸入条件、凝汽器换热与背压修正、'
      '保护定值与动作时间的现场或试验数据比对；三是交流潮流交叉校核，以及在需要研究继发故障时引入的电网动态与'
      '保护模型。上述工作未完成不改变本章结论的性质，但限定其外推能力：本章给出的是给定方程、参数与边界条件下的'
      '机制解释与条件性量化，事件之间的先后关系（存水缓冲先行、流量衰减与蓄热积累随后、保护退出最后）由各子过程'
      '时间尺度的差异决定，在 3.6.5 节的单因素对照中未随参数取值改变；而具体事件时刻与缺供量依赖未经标定的参考'
      '模板参数，不宜直接作为运行限值、处置排序或城市级风险评估的输入。')

P4 = ('后续章节的对应核验见各章相应小节：第4章以提前预警时间与削峰指标考察方法的相对效果，第5章以区域算例'
      '考察方法适用性，第6章评估居民活动后果。这些算例扩展都是在同一模型内改变输入与情景，不构成基于独立实测'
      '数据的现场验证，也不因各章结论相互契合而成为彼此独立的验证证据。若后续取得泵性能、换热与保护配置的实测'
      '数据，可按 3.3.6 节所述接口替换模板参数并重跑上述各层级核验，本章结论的适用范围可相应扩展。')

CAP = '表3-8　本章模型校核的层级、检验项与完成状态'
TAB_W = [Cm(2.0), Cm(5.6), Cm(3.4), Cm(1.9), Cm(1.6)]
TAB = [
    ('核验层级', '检验项', '判据或容差', '完成状态', '出处'),
    ('实现核验', '集水池水量收支、凝汽器区间能量残差、零流量极限', '水量与区段能量残差量级', '已做（局部）', '3.3.6、附表1-2'),
    ('实现核验', '节点功率平衡、直流支路方程残差与限额违反量', '2×10⁻⁵ MW', '已做', '3.4.4'),
    ('实现核验', '健康机组逐秒增量非负性与爬坡上限', '逐秒增量约束', '已做', '3.4.4'),
    ('实现核验', '初始状态阻尼定点迭代收敛', '10⁻⁷ MW、上限 80 次', '已做', '3.3.6'),
    ('实现核验', '时间步长收敛试验', '步长细化后事件时刻稳定', '未做', '3.7.6、本节'),
    ('子模型校核', '泵性能与吸入条件', '实测性能曲线与安装参数', '未做', '3.3.2、3.7.6'),
    ('子模型校核', '凝汽器换热与背压修正', '实测换热与修正曲线', '未做', '3.3.4、3.7.6'),
    ('子模型校核', '保护定值与动作时间', '现场定值单与动作记录', '未做', '3.3.5、3.7.6'),
    ('接口与系统验证', '事件时差与遥测配置覆盖率', '按同步假设赋值一致', '已做', '3.5.3、3.5.4'),
    ('接口与系统验证', '缺供电量积分端点一致性', '与 1 s 左端点统计一致', '已做', '3.4.4、3.6.3'),
    ('接口与系统验证', '交流潮流交叉校核与继发故障动态', '与交流模型对比', '未做', '3.4.4、3.7.6'),
]


def set_text(p, text):
    """保留首个 run 的格式，写入新文字并清除多余 run 与软换行。"""
    runs = p.runs
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    for br in p._p.iter(qn('w:br')):
        br.getparent().remove(br)


def main():
    doc = Document(SRC)
    ps = doc.paragraphs

    # ---- (a) 三处口径收敛 + 一处回指 ----
    for name, old, new in (('段77 主声明补接口句', E77_OLD, E77_NEW),
                           ('段78 收敛为回指', E78_OLD, E78_NEW),
                           ('段79 收敛为回指', E79_OLD, E79_NEW),
                           ('段238 小结回指 3.7.7', E238_OLD, E238_NEW)):
        hit = [p for p in ps if old in p.text]
        if not hit:
            LOG.append(('×', f'{name}：未找到锚点 {old[:24]!r}'))
            continue
        p = hit[0]
        if new in p.text:
            LOG.append(('=', f'{name}：已存在，跳过'))
            continue
        set_text(p, p.text.replace(old, new, 1))
        LOG.append(('✓', f'{name}：{old[:18]!r} → +{len(new) - len(old)} 字'))

    # ---- (b) 新增 3.7.7 ----
    if any(p.text.strip() == NEW_HEAD for p in ps):
        LOG.append(('=', '3.7.7 已存在，跳过节插入'))
    else:
        h376 = next(p for p in ps if p.text.strip().startswith('3.7.6'))
        h38 = next(p for p in ps if p.style.name == 'Heading 2' and p.text.strip().startswith('3.8'))
        body_tpl = next(p for p in ps if p.style.name == 'Normal' and len(p.runs) == 1
                        and p.text.strip().startswith('参数不确定性与模型结构不确定性'))
        cap_tpl = next(p for p in ps if p.style.name == 'Caption' and p.text.strip().startswith('表3-7'))

        head = copy.deepcopy(h376._p)
        h38._p.addprevious(head)
        set_text(doc.paragraphs[[i for i, x in enumerate(doc.paragraphs) if x._p is head][0]], NEW_HEAD)
        LOG.append(('✓', f'新增标题：{NEW_HEAD}'))

        anchor = head
        for txt, tag in ((P1, 'P1 引导+表引用'), (P2, 'P2 已做核验')):
            el = copy.deepcopy(body_tpl._p)
            anchor.addnext(el)
            anchor = el
            set_text(doc.paragraphs[[i for i, x in enumerate(doc.paragraphs) if x._p is el][0]], txt)
            LOG.append(('✓', f'新增正文段 {tag}（{len(txt)} 字）'))

        # 表题
        cap = copy.deepcopy(cap_tpl._p)
        anchor.addnext(cap)
        anchor = cap
        set_text(doc.paragraphs[[i for i, x in enumerate(doc.paragraphs) if x._p is cap][0]], CAP)
        LOG.append(('✓', f'新增表题：{CAP}'))

        # 表体
        tbl = doc.add_table(rows=len(TAB), cols=5)
        tbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
        tbl.autofit = False
        for j, w in enumerate(TAB_W):
            for row in tbl.rows:
                row.cells[j].width = w
        for i, row in enumerate(TAB):
            for j, val in enumerate(row):
                cell = tbl.rows[i].cells[j]
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if (i == 0 or j in (3,)) else WD_ALIGN_PARAGRAPH.LEFT
                pf = p.paragraph_format
                pf.first_line_indent = Pt(0); pf.space_before = Pt(0); pf.space_after = Pt(0)
                pf.line_spacing = 1.0
                r = p.add_run(val)
                r.font.size = Pt(10.5)
                r.font.bold = (i == 0)
                r.font.name = 'Times New Roman'
                r._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), '宋体')
        anchor.addnext(tbl._tbl)
        anchor = tbl._tbl
        LOG.append(('✓', f'新增表体：{len(TAB)} 行 × 5 列（{len(TAB) - 1} 条检验项）'))

        for txt, tag in ((P3, 'P3 未做项与影响'), (P4, 'P4 与后续章分工')):
            el = copy.deepcopy(body_tpl._p)
            anchor.addnext(el)
            anchor = el
            set_text(doc.paragraphs[[i for i, x in enumerate(doc.paragraphs) if x._p is el][0]], txt)
            LOG.append(('✓', f'新增正文段 {tag}（{len(txt)} 字）'))

    # ---- 输出 ----
    print(f'源稿：{SRC.relative_to(ROOT)}')
    for flag, msg in LOG:
        print(f'  [{flag}] {msg}')
    if not WRITE:
        print('\n（干跑：未落盘。加 --write 落盘。）')
        return
    BACKUP.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC, BACKUP / SRC.name)
    doc.save(SRC)
    print(f'\n已落盘：{SRC.relative_to(ROOT)}（备份：{BACKUP.relative_to(ROOT)}）')


if __name__ == '__main__':
    main()
