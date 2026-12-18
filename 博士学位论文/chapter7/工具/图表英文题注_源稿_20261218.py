# -*- coding: utf-8 -*-
"""图表英文题注补录与题注分隔符统一（源稿层，2026-12-18）

依据《全文修订规范与第4章优化衔接指南》4.2「正文保留中英文题注，编号按章连续」：

  E1  英文题注编号后的分隔符统一为 1 个全角空格「　」（与中文题注一致）
  E2  第2章 12 图 + 11 表、第6章 8 图 + 6 表在源稿层缺英文题注（第2/6章原由
      合稿脚本用硬编码译文插入图题，表题则整章缺），现统一补入源稿，
      全卷英文图题 42 条、英文表题 35 条，与中文题注一一对应
  E3  第5章 图5-4 英文题注误编为「Figure 5-6」，改为「Figure 5-4」

用法：python 图表英文题注_源稿_20261218.py [--write]
默认干跑；--write 落盘，首次写盘前备份到 同步前备份_英文题注_20261218/。
"""
import re, sys, pathlib, shutil, copy
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

ROOT = pathlib.Path(__file__).resolve().parents[2]
BAK = pathlib.Path(__file__).resolve().parent / '同步前备份_英文题注_20261218'
WRITE = '--write' in sys.argv

FILES = [
    'chapter1/手稿/第1章_绪论.docx',
    'chapter2/02_关键文档/第2章_基于大语言模型的水-电级联数据库与知识图谱构建.docx',
    'chapter3/手稿/第3章 城市水—电信息物理系统级联模型构建与仿真分析.docx',
    'chapter3/手稿/第三章_补充材料.docx',
    'chapter4/手稿/第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究.docx',
    'chapter4/手稿/补充材料_第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究_IEEE30.docx',
    'chapter5/手稿/第5章.docx',
    'chapter6/report/Chapter6_CN.docx',
    'chapter6/report/Chapter6_Appendix_CN.docx',
    'chapter7/手稿/第7章_结论与展望.docx',
]

CH2 = 'chapter2/02_关键文档/第2章_基于大语言模型的水-电级联数据库与知识图谱构建.docx'
CH6 = 'chapter6/report/Chapter6_CN.docx'

NEW = {  # 中文表题前缀 → 英文题注
    CH2: [
        ('图2-1', 'Figure 2-1　Framework for building the water–electricity cascade database and knowledge graph'),
        ('图2-2', 'Figure 2-2　Literature screening (PRISMA 2020) and corpus construction'),
        ('图2-3', 'Figure 2-3　Ontology of the water–electricity cascade knowledge graph (v1.1)'),
        ('图2-4', 'Figure 2-4　Entity-type clusters in the cross-document consensus core of the water–electricity cascade knowledge graph'),
        ('图2-5', 'Figure 2-5　Core topology and frequent nodes in theory and methods (THY and MTH)'),
        ('图2-6', 'Figure 2-6　Empirical cascade subgraph: cross-domain links between electricity and water facilities'),
        ('图2-7', 'Figure 2-7　Simplified cyber–physical topology of the cooling-water circuit (CHAIN-1)'),
        ('图2-8', 'Figure 2-8　Disaster–impact subgraph and gaps in research coverage'),
        ('图2-9', 'Figure 2-9　Case-study adjacency subgraph and neighbor types'),
        ('图2-10', 'Figure 2-10　Core topology of resilience strategies and optimization methods'),
        ('图2-11', 'Figure 2-11　Resilience strategy categories and gaps in domain coverage (GAP-1)'),
        ('图2-12', 'Figure 2-12　Recall benchmark and error breakdown'),
        ('表2-1', 'Table 2-1　Model selection and parameter configuration for the full pipeline'),
        ('表2-2', 'Table 2-2　Vector database and hybrid retrieval configuration'),
        ('表2-3', 'Table 2-3　Evaluation metrics and acceptance criteria'),
        ('表2-4', 'Table 2-4　Three-level funnel and composition of the cleaned nine-class domain knowledge graph (excluding SRC)'),
        ('表2-5', 'Table 2-5　Overview of the nine-class domain knowledge graph and five thematic subgraphs (L2_clean / doc_lb ≥ 2)'),
        ('表2-6', 'Table 2-6　Representative hub nodes and frequency characteristics of the theory-and-method subgraph'),
        ('表2-7', 'Table 2-7　Distribution of research lenses and coverage of the impact side (GAP-2)'),
        ('表2-8', 'Table 2-8　Distribution of high-frequency case labels and nature screening of case concentration (GAP-3)'),
        ('表2-9', 'Table 2-9　Domain distribution of major resilience strategies (GAP-1)'),
        ('表2-10', 'Table 2-10　Extraction quality evaluation results'),
        ('表2-11', 'Table 2-11　Handover list of cross-chapter knowledge views'),
    ],
    CH6: [
        ('图6-1', 'Figure 6-1　Study area'),
        ('图6-2', 'Figure 6-2　Framework for estimating impacts on residential activities'),
        ('图6-3', 'Figure 6-3　From cooling-water shortage to activity interruption under passive response'),
        ('图6-4', 'Figure 6-4　Activity-driven residential electricity use and participation'),
        ('图6-5', 'Figure 6-5　Activity interruptions by warning clock time'),
        ('图6-6', 'Figure 6-6　Activity interruption intensity by population group'),
        ('图6-7', 'Figure 6-7　Simulated passive response compared with historical outages'),
        ('图6-8', 'Figure 6-8　Electricity supply and residential activity outcomes of warning-driven dispatch'),
        ('表6-1', 'Table 6-1　Data sources'),
        ('表6-2', 'Table 6-2　Activity classification (rules apply to at-home segments unless otherwise stated)'),
        ('表6-3', 'Table 6-3　Residential activity impacts of passive-response (PR) faults'),
        ('表6-4', 'Table 6-4　Interrupted activity duration and affected population by activity category under PR faults (expected values)'),
        ('表6-5', 'Table 6-5　Power-system response and residential activity impacts of PR, SPD and DPD by warning clock hour (expected values)'),
        ('表6-6', 'Table 6-6　Main findings, related evidence and implications'),
    ],
}

FIX = {   # (文件, old, new)
    '第5章.docx': [('Figure 5-6　', 'Figure 5-4　'), ('Figure 5-6  ', 'Figure 5-4　')],
}

EN_CAP = re.compile(r'^((?:Figure|Table)\s+[1-7AS][-－]?\d+)[ \t　]{1,4}(?=\S)')


def paras(doc):
    return [Paragraph(el, doc) for el in doc.element.body.iter(qn('w:p'))]


def text(p):
    return ''.join(r.text or '' for r in p.runs)


def settext(p, s):
    runs = p.runs
    if not runs:
        p.add_run(s); return
    runs[0].text = s
    for r in runs[1:]:
        r.text = ''


def main():
    total = 0
    for rel in FILES:
        f = ROOT / rel
        if not f.exists():
            print('缺失', rel); continue
        doc = Document(str(f)); log = []
        ps = paras(doc)
        # E1 英文题注分隔符
        for p in ps:
            s = text(p).strip()
            if not EN_CAP.match(s):
                continue
            new = EN_CAP.sub(r'\1　', text(p), count=1)
            if new != text(p):
                log.append(('E1 英文题注分隔符', s[:34], new[:34])); settext(p, new)
        # E3 编号订正
        for old, new in FIX.get(f.name, []):
            for p in ps:
                if text(p).startswith(old):
                    before = text(p); settext(p, before.replace(old, new, 1))
                    log.append(('E3 英文题注编号订正', before[:40], text(p)[:40]))
        # E2 补录英文题注
        for pre, en in NEW.get(rel, []):
            hit = [p for p in ps if text(p).strip().startswith(pre + '　') and text(p).strip().count('。') == 0]
            if not hit:
                log.append(('E2 未找到中文表题', pre, '')); continue
            cap = hit[0]
            after = text(cap)
            # 已有英文题注则跳过
            idx = ps.index(cap)
            nxt = text(ps[idx + 1]).strip() if idx + 1 < len(ps) else ''
            want = ('Figure ' if pre[0] == '图' else 'Table ') + pre[1:]
            if nxt.startswith(want):
                continue        # 已补录，幂等
            q = Paragraph(copy.deepcopy(cap._p), cap._parent)
            cap._p.addnext(q._p)
            settext(q, en)
            ps.insert(idx + 1, q)
            log.append(('E2 补英文题注', after[:30], en[:60]))
        total += len(log)
        if log:
            print(f'\n=== {f.name}  {len(log)} 处')
            for k, a, b in log:
                print(f'  [{k}] {a!r} {b!r}')
        if WRITE and any(k.startswith(('E1', 'E2 补', 'E3')) for k, _, _ in log):
            BAK.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, BAK / f.name)
            doc.save(str(f))
    print(f'\n合计 {total} 处；模式={"写入" if WRITE else "干跑（加 --write 落盘）"}')


main()
