#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全卷术语与格式统一（S5 前半，2026-12-18）

按作者决定执行三项全卷统一：
  1. 「水-电」→「水—电」（破折号），排除参考文献题名与附录三成果题名（原发表形式不改）；
  2. 节标题编号后的分隔符统一为全角「　」（模板：第1章　绪论；节：1.1　研究背景），
     覆盖「1.1 研究背景」这类半角写法与双空格；
  3. 策略名 PR → PRS（含第6章正文与附录、第5章、第4章补充材料说明），
     保留工作簿字段名 PR 的映射说明（改写为「字段名 PR 对应正文 PRS」）。

排除项：
  · 参考文献条目（style=参考文献条目 / 形如「严奕陆, …[J]」）中的「电-水」「水-电」；
  · 附录三「Subtitle」段落（原发表论文题名）。

用法：
    python 全卷术语与格式统一_源稿_20261218.py            # 干跑
    python 全卷术语与格式统一_源稿_20261218.py --write    # 落盘（逐文件备份）
"""
import re, shutil, sys, datetime
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[2]
WRITE = '--write' in sys.argv
STAMP = f'{datetime.date.today():%Y%m%d}'
BACKUP = ROOT / f'同步前备份_全卷术语统一_{STAMP}'

TARGETS = [
    ROOT / 'chapter1/手稿/第1章_绪论.docx',
    ROOT / 'chapter2/02_关键文档/第2章_基于大语言模型的水-电级联数据库与知识图谱构建.docx',
    ROOT / 'chapter3/手稿/第3章 城市水—电信息物理系统级联模型构建与仿真分析.docx',
    ROOT / 'chapter4/手稿/第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究.docx',
    ROOT / 'chapter5/手稿/第5章.docx',
    ROOT / 'chapter6/report/Chapter6_CN.docx',
    ROOT / 'chapter6/report/Chapter6_Appendix_CN.docx',
    ROOT / 'chapter7/手稿/第7章_结论与展望.docx',
    ROOT / 'chapter3/手稿/第三章_补充材料.docx',
    ROOT / 'chapter4/手稿/补充材料_第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究_IEEE30.docx',
]
LOG = []

# PR 的特例句（先改写，避免被统一替换破坏语义）
PR_SPECIAL = [
    ('工作簿的 PR 对应本文 PRS', '工作簿字段名 PR 对应正文的 PRS'),
    ('工作簿的 PR 对应第5章的 PRS', '工作簿字段名 PR 对应第5章的 PRS'),
    ('PR 对应 PRS', '字段名 PR 对应正文 PRS'),
    ('PR 对应第5章的 PRS', '字段名 PR 对应第5章的 PRS'),
    ('在本补充材料及其图件中，PR 表示正文中的被动响应策略（PRS）',
     '本附录及其图件中的被动响应策略统一记为 PRS'),
]
PR_RX = re.compile(r'(?<![A-Za-z])PR(?![A-Za-z])')
# 排除精确率—召回率等数学语境（如 F1 = 2PR / (P + R)）
PR_MATH = re.compile(r'2\s*PR|P\s*\+\s*R|PR\s*/|/\s*PR')
PR_KEEP = re.compile(r'字段名 PR|(?:工作簿)?字段名 PR 对应')
HEAD_RX = re.compile(r'^((?:\d+(?:\.\d+)*)|(?:[A-Z]\d+(?:\.\d+)*))\s+(.*)$')
REF_LIKE = re.compile(r'\[[JDRMCS]\]|\[DS/OL\]|^\s*[A-Z][a-z]+ [A-Z]{1,3},|doi\.org', re.I)


def is_excluded(p):
    if p.style.name in ('参考文献条目', 'Subtitle'):
        return True
    t = p.text.strip()
    return bool(REF_LIKE.search(t))


def rewrite(p, fn):
    """优先单 run 内替换；跨 run 时整段重写（保留首 run 格式）。"""
    touched = False
    for r in p.runs:
        new = fn(r.text)
        if new != r.text:
            r.text = new
            touched = True
    if not touched:
        whole = fn(p.text)
        if whole != p.text and p.runs:
            p.runs[0].text = whole
            for r in p.runs[1:]:
                r._r.getparent().remove(r._r)
            touched = True
    return touched


def main():
    for f in TARGETS:
        if not f.exists():
            LOG.append(('×', f'缺失：{f.relative_to(ROOT)}'))
            continue
        doc = Document(f)
        stat = {'water': 0, 'head': 0, 'pr': 0}

        # 1) 水-电 → 水—电
        def fix_water(t):
            return t.replace('水-电', '水—电')

        for p in doc.paragraphs:
            if is_excluded(p):
                continue
            if '水-电' in p.text and rewrite(p, fix_water):
                stat['water'] += 1
        for tbl in doc.tables:
            for row in tbl.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        if '水-电' in p.text and rewrite(p, fix_water):
                            stat['water'] += 1

        # 2) 节标题分隔符 → 全角
        def fix_head(t):
            m = HEAD_RX.match(t)
            return f'{m.group(1)}　{m.group(2)}' if m else t

        for p in doc.paragraphs:
            if p.style.name.startswith('Heading') and HEAD_RX.match(p.text):
                if fix_head(p.text) != p.text and rewrite(p, fix_head):
                    stat['head'] += 1

        # 3) PR → PRS（先处理特例句）
        def fix_pr(t):
            for old, new in PR_SPECIAL:
                t = t.replace(old, new)
            return PR_RX.sub('PRS', t)

        def fix_pr_keep_field(t):
            if PR_MATH.search(t):
                return t                      # 数学语境不动
            for old, new in PR_SPECIAL:
                t = t.replace(old, new)
            t = t.replace('字段名 PR', '\x01')   # 保护字段名（占位符不含字母）
            t = PR_RX.sub('PRS', t)
            return t.replace('\x01', '字段名 PR')

        for p in doc.paragraphs:
            if (PR_RX.search(p.text) or any(o in p.text for o, _ in PR_SPECIAL)) and not PR_MATH.search(p.text):
                if rewrite(p, fix_pr_keep_field):
                    stat['pr'] += 1
        for tbl in doc.tables:
            for row in tbl.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        if PR_RX.search(p.text) and not PR_MATH.search(p.text):
                            if rewrite(p, fix_pr_keep_field):
                                stat['pr'] += 1

        LOG.append(('✓' if any(stat.values()) else '=', f'{f.name[:52]:54} 水-电 {stat["water"]:2}｜标题 {stat["head"]:2}｜PR {stat["pr"]:2}'))
        if WRITE and any(stat.values()):
            BACKUP.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, BACKUP / f.name)
            doc.save(f)

    for flag, msg in LOG:
        print(f'  [{flag}] {msg}')
    print('\n（干跑：未落盘。加 --write 落盘。）' if not WRITE else f'\n已落盘；备份目录：{BACKUP.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
