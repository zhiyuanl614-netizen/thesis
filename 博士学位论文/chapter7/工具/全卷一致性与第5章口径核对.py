#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全卷一致性与第5章口径核对（S5）

A. 全卷一致性
   A1 「水-电」残留（允许：参考文献题名、附录三原发表论文题名各 1 处以内）
   A2 节标题编号后一律用全角「　」（不得出现 ASCII 空格）
   A3 策略名 PR 残留（允许：附录三原补充材料说明、F1=2PR/(P+R) 数学式）
B. 第5章口径
   B1 池面积 1,103.57 m² / 循环流量 10.88 m³/s
   B2 三位小数口径声明
   B3 补充材料＝附录二（S 编号）
   B4 两算例差异解释
   B5 表5-5 低阈值时长口径一致
   B6 回指 3.7.7
   B7 小结定位自陈 + 两问作答
   B8 工作簿字段名 PR 与正文 PRS 的映射保留

用法：python 全卷一致性与第5章口径核对.py [合稿.docx]
"""
import re, sys
from pathlib import Path
from docx import Document

ROOT = Path(__file__).resolve().parents[2]
DOCX = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '博士学位论文完整手稿_第5章口径_20261218.docx'

REQ5 = [
    ('B1 池面积/循环流量', '对应池面积约1,103.57 m²'),
    ('B1 设计循环流量', '设计循环水流量约10.88 m³/s'),
    ('B2 三位小数口径', '按三位小数引用（62.267、0.811、0.104 MWh）'),
    ('B3 补充材料＝附录二', '补充材料（即附录二，各节按S编号）'),
    ('B4 两算例差异解释', '使水量缓冲与缺供基数同时放大'),
    ('B5 表5-5 口径', '口径相同'),
    ('B6 回指 3.7.7', '上述分层与第3章 3.7.7 节的核验层级一致'),
    ('B7 定位自陈', '本章不提出新的方法，承担两项职能'),
    ('B7 第一问作答', '就5.1节的第一问而言'),
    ('B7 第二问作答', '就第二问而言，两个算例的策略排序一致'),
]


def main():
    d = Document(DOCX)
    ps = d.paragraphs
    txt = '\n'.join(p.text for p in ps)
    toc_like = {p.text.strip() for p in ps if p.style.name.startswith('toc')}
    ok = fail = 0

    def rep(name, good, detail=''):
        nonlocal ok, fail
        ok, fail = (ok + 1, fail) if good else (ok, fail + 1)
        print(f'  {"✓" if good else "×"} {name}{detail}')

    print(f'校核：{DOCX.name}\n## A 全卷一致性')
    # A1 水-电 残留
    left = [p.text.strip() for p in ps if '水-电' in p.text and p.text.strip() not in toc_like]
    allowed = [t for t in left if '严奕陆' in t or 'IEEE 30 节点标准系统' in t]
    rep('A1 水-电 残留', len(left) == len(allowed),
        f'（{len(left)} 处，其中允许 {len(allowed)} 处：文献题名/原发表题名）' if left else '（无残留）')

    # A2 节标题分隔符
    half = [p.text.strip() for p in ps
            if p.style.name in ('Heading 2', 'Heading 3') and re.match(r'^\d+(\.\d+)+ ', p.text)]
    full = [p for p in ps if p.style.name in ('Heading 2', 'Heading 3') and '\u3000' in p.text]
    rep('A2 节标题全角分隔', not half and len(full) > 100,
        f'（全角 {len(full)} 条，ASCII 空格 {len(half)} 条）')

    # A3 PR 残留
    pr = [p.text.strip() for p in ps if re.search(r'(?<![A-Za-z])PR(?![A-Za-z])', p.text)]
    allowed_pr = [t for t in pr if '字段名 PR' in t or '2PR' in t]
    rep('A3 PR 残留', len(pr) == len(allowed_pr),
        f'（{len(pr)} 处，其中字段名映射/数学式 {len(allowed_pr)} 处）' if pr else '（无残留）')

    print('\n## B 第5章口径')
    for name, needle in REQ5:
        rep(name, needle in txt)

    # B8 字段名映射
    rep('B8 字段名 PR↔PRS 映射', '工作簿字段名 PR 对应正文的 PRS' in txt)

    print(f'\n汇总：OK {ok}、不符 {fail}')
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
