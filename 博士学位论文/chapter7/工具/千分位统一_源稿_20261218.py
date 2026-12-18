# -*- coding: utf-8 -*-
"""数字千分位统一（源稿层，2026-12-18）

全卷两种千分位写法并存：正文多数用逗号（18,000 s、1,743 个），摘要与部分章节
用空格（18 000 s、1 535 s、58 954 人）。国标与全稿多数的写法为逗号分节，
本脚本把「三位一组、前组与后组之间为半角空格」的数字统一改为逗号，
不改动年份、章号、表号、单位与 4 位以下数字。

用法：python 千分位统一_源稿_20261218.py [--write]
默认干跑；--write 落盘，首次写盘前备份到 同步前备份_千分位_20261218/。
"""
import re, sys, pathlib, shutil
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

ROOT = pathlib.Path(__file__).resolve().parents[2]
BAK = pathlib.Path(__file__).resolve().parent / '同步前备份_千分位_20261218'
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

# 1–3 位数字 + 空格 + 3 位数字；排除年份（19xx/20xx）、十九、编号与小数点相邻情形
PAT = re.compile(r'(?<![\d,.第表图式])0*(\d{1,3})[ \u00a0\u2009](\d{3})(?![\d,])(?!\s*年)')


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
        for p in paras(doc):
            s = text(p)
            if not s.strip():
                continue
            hits = [m.group(0) for m in PAT.finditer(s)]
            if not hits:
                continue
            new = PAT.sub(lambda m: m.group(1) + ',' + m.group(2), s)
            if new != s and not any(len(h) > len(h.replace(' ', '').replace('\u00a0', '')) for h in []):
                settext(p, new)
                log.append((hits[:4], s[:26]))
        total += len(log)
        if log:
            print(f'=== {f.name}  {len(log)} 段')
            for h, ctx in log[:6]:
                print(f'   {h} ... {ctx}')
        if WRITE and log:
            BAK.mkdir(parents=True, exist_ok=True)
            if not (BAK / f.name).exists():
                shutil.copy2(f, BAK / f.name)
            doc.save(str(f))
    print(f'\n合计 {total} 段；模式={"写入" if WRITE else "干跑（加 --write 落盘）"}')


main()
