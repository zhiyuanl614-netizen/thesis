# -*- coding: utf-8 -*-
"""S7 第1章修订（源稿）：A1—A6 + B1—B2
用法：/tmp/venv/bin/python 第1章修订_源稿_20261219.py [--dry|--write]
"""
import copy, sys
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

WRITE = '--write' in sys.argv
CH1 = 'chapter1/手稿/第1章_绪论.docx'

# (旧串, 新串, 标签)
REPL = [
    # A5 引注补漏
    ('还取决于外部投入能否持续获得。电力维持供水',
     '还取决于外部投入能否持续获得（Ouyang, 2014）。电力维持供水',
     'A5-1 1.1 基础设施依赖综述'),
    ('外部补水流量与凝汽器循环流量不是同一变量',
     '外部补水流量与凝汽器循环流量不是同一变量（Wang C et al., 2018b; Laskowski et al., 2021）',
     'A5-2 1.1 冷端设备依据'),
    ('大语言模型能够辅助从非结构化文本提取实体与关系。Zhang 和 Soh（2024）',
     '大语言模型能够辅助从非结构化文本提取实体与关系。科学文本抽取研究表明，模型可将实体、关系及属性组织为结构化记录（Dagdelen et al., 2024），材料领域也已出现由大语言模型辅助构建的领域图谱（Bai et al., 2025）。Zhang 和 Soh（2024）',
     'A5-3 1.2.2 LLM 抽取依据'),
    ('网侧指标主要回答系统失供了多少负荷及持续多久；',
     '网侧指标主要回答系统失供了多少负荷及持续多久（IEEE, 2022）；',
     'A5-4 1.2.4 可靠性指标出处'),
    ('居民活动驱动需求的研究为弥补这一信息缺口提供了基础。',
     '居民活动驱动需求的研究为弥补这一信息缺口提供了基础：时间利用数据已被用于构造住户负荷曲线与活动模式（Widén et al., 2009; Muratori et al., 2013; Torriti, 2014）。',
     'A5-5 1.2.4 时间利用方法出处'),
    # A4 著者—年后缀
    ('Wang C et al.（2018）进行了变工况下冷端动态建模与运行优化',
     'Wang C et al.（2018b）进行了变工况下冷端动态建模与运行优化',
     'A4-1 1.2.1 Wang C 补 b'),
    # A6 居民侧制度环节
    ('第三，调度减少的系统缺供电量，在什么假设下对应较少的居民活动中断。',
     '第三，调度减少的系统缺供电量，在什么假设下对应较少的居民活动中断。发电侧缺口要经一次调频、备用、低频减载与有序用电逐级落到居民，系统缺供比例与停电居民比例因而不是同一个量。',
     'A6 1.1 居民侧制度环节铺垫'),
    # A3 术语界定
    ('Hogan et al.（2021）系统讨论了用节点与有类型的边组织异构知识的方法。',
     'Hogan et al.（2021）系统讨论了用节点与有类型的边组织异构知识的方法。本文把语料、抽取条目及其来源定位合称知识库，其数据库与知识图谱两层实现见第2章。',
     'A3-1 1.2.2 知识库界定'),
    ('第2章围绕水—电信息物理系统构建知识库，并组织为',
     '第2章围绕水—电信息物理系统构建数据库与知识图谱（下称知识库），并组织为',
     'A3-2 1.5 第2章题名口径'),
    # A1 三问 ↔ 7.1 四答
    ('（3）系统侧缺供怎样转化为居民活动影响？ 在给定负荷分配及钟点下，缺供的规模、持续时间与活动构成如何共同影响中断人数和时长？未供电量的改善能否代表这些居民侧指标的改善？',
     '（3）系统侧缺供怎样转化为居民活动影响？ 在给定负荷分配及钟点下，缺供的规模、持续时间与活动构成如何共同影响中断人数和时长？未供电量的改善能否代表这些居民侧指标的改善？第5章的区域案例不单列为科学问题，它是对第3、4章模型在新算例条件下的适用性检验，对应第7章结论的第（3）条。',
     'A1 1.3.1 三问与四答对齐'),
    # B1 第6章定位
    ('第6章在区域尺度上将该轨迹与居民活动时序耦合，对照 ENS 与活动中断指标，并检验居民分配规则变化对估计的影响。',
     '第6章在区域尺度上将该轨迹与居民活动时序耦合，在 PRS、SPD、DPD 三种策略下对照 ENS 与活动中断指标，评估居家用电活动的行为影响，并检验居民分配规则变化对估计的影响。',
     'B1 1.5 第6章定位'),
    # B2 三接口 ↔ 五章
    ('后续各章分别说明这些接口如何定义、在什么条件下可计算，以及结果可以解释到何种范围。',
     '三处接口分别由第3章（设备到电网）、第4章（观测到动作）与第6章（系统缺供到居民活动）承担，第2章提供知识支撑，第5章提供适用性检验。后续各章分别说明这些接口如何定义、在什么条件下可计算，以及结果可以解释到何种范围。',
     'B2 1.6 三接口与五章映射'),
]

NEW_SEC = ('区域案例与可迁移性。区域尺度的应用需回答两个问题：需要哪些观测数据，哪些结论随算例设定改变。'
           '县级停电记录提供了公开的事件底账：EAGLE-I 按固定间隔汇总各县停电用户数（ORNL, 2026），'
           '已被用于分析停电的时空分布及其与气象事件、社会脆弱性的关系（Do et al., 2023），'
           '以及 2021 年得州停电在空间与人群上的不均衡（Flores et al., 2023）；这类记录支持规模与历时对照，'
           '不能追踪某次假设事件的因果链。行为侧的可迁移性取决于本地活动资料：全国时间利用调查的微观数据可用于跨区域比较'
           '（U.S. Bureau of Labor Statistics, 2026），日志转负荷曲线的方法也已在不同国家检验'
           '（Widén et al., 2009; Vosoughkhosravi et al., 2023），区域差异仍需本地日志或按本地边际重新校准。'
           '因此，区域案例宜同时报告沿用的接口、重设的参数与评价假设，并区分稳定的定性结果与随案例变化的数值。')


def set_text(p, old, new):
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return True
    joined = ''.join(r.text for r in p.runs)
    if old not in joined:
        return False
    for r in p.runs[1:]:
        r.text = ''
    p.runs[0].text = joined.replace(old, new)
    return True


def main():
    doc = Document(CH1)
    ok = fail = 0
    for old, new, tag in REPL:
        hit = False
        for p in doc.paragraphs:
            if old in p.text:
                hit = set_text(p, old, new)
                break
        print(('  ✔ ' if hit else '  ✘ ') + tag)
        ok += hit
        fail += (not hit)

    # A2：表1-1 之后（段44「在案例层面…」之前）插入新段
    ps = doc.paragraphs
    anchor = next(p for p in ps if p.text.strip().startswith('在案例层面，IEEE 30 节点系统承担'))
    newp = copy.deepcopy(anchor._element)
    for r in newp.findall(qn('w:r')):
        newp.remove(r)
    anchor._element.addprevious(newp)
    np = Paragraph(newp, anchor._parent)
    r = copy.deepcopy(anchor.runs[0]._element)
    r.text = NEW_SEC
    np._element.append(r)
    print(f'  ✔ A2 1.2.5 区域案例与可迁移性（{len(NEW_SEC)} 字）')
    ok += 1

    # 表1-1 两处后缀
    t = doc.tables[0]
    fixed = 0
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                if 'Panteli et al.（2017）' in p.text:
                    set_text(p, 'Panteli et al.（2017）', 'Panteli et al.（2017a）'); fixed += 1
                if 'Wang C et al.（2018）' in p.text:
                    set_text(p, 'Wang C et al.（2018）', 'Wang C et al.（2018b）'); fixed += 1
    print(f'  ✔ A4-2 表1-1 后缀修正 {fixed} 处')
    ok += 1 if fixed == 2 else 0

    han = sum(1 for p in doc.paragraphs for ch in p.text if '\u4e00' <= ch <= '\u9fff')
    print(f'\n第1章汉字（含书目，改后）：{han}；命中 {ok}，未命中 {fail}')
    if WRITE:
        doc.save(CH1)
        print('已写入源稿。')
    else:
        print('（干跑，未写入）')


main()
