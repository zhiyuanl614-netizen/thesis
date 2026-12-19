#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第3章数值冻结与出处对照的机检脚本（S3-③）

对本表每一行做「数值 ↔ 出处」断言：冻结值必须能在其声明的
表（表3-3/3-4/3-6/3-8）、图题、小节正文中找到。
用于上游改动后的回检，防止第3章数值悄悄漂移。

用法：
    python 第3章数值冻结核对.py [合稿.docx]
默认校核 博士学位论文/博士学位论文完整手稿_第3章符号定义_20261218.docx
"""
import re, sys
from pathlib import Path
from docx import Document
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[2]
DOCX = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '博士学位论文完整手稿_第3章符号定义_20261218.docx'

# (指标, 冻结值, 出处类型, 出处编号)
CHECKS = [
    ('补水中断→低水位边界', '253.8',      'TBL', '表3-3'),
    ('边界→跳机',            '2.42',       'TBL', '表3-3'),
    ('边界时刻',             '15,230.7',   'TBL', '表3-3'),
    ('跳机时刻',             '15,376',     'TBL', '表3-3'),
    ('峰值未供电功率',       '60.969',     'TBL', '表3-4'),
    ('窗口 ENS',             '18.886',     'TBL', '表3-4'),
    ('最大支路利用率',       '98.46',      'TBL', '表3-4'),
    ('凝汽器 0.5 倍时长',    '79.7',       'TBL', '表3-6'),
    ('凝汽器 1.5 倍时长',    '211.0',      'TBL', '表3-6'),
    ('功率类核验容差',       '2×10⁻⁵',     'TBL', '表3-8'),
    ('定点迭代判据',         '10⁻⁷',       'TBL', '表3-8'),
    ('迭代上限',             '80 次',      'TBL', '表3-8'),
    ('跳机→缺供清零',        '39 min',     'SEC', '3.6.3'),
    ('A1 预告警提前量',      '50.8',       'SEC', '3.6.4'),
    ('A3→跳机',              '23.4',       'SEC', '3.6.4'),
    ('技术最小出力',         '32 MW',      'SEC', '3.3.5'),
    ('背压保护定值',         '15 kPa(a)',  'SEC', '3.3.5'),
    ('初始水量',             '896',        'SEC', '3.2.3'),
    ('至边界缓冲水量',       '640',        'SEC', '3.2.3'),
    ('优化节点数',           '45 个',      'SEC', '3.4.3'),
]
# 附录一 附表1-2 一致性
APP1 = [('2.5232', '附表1-2'), ('256', '附表1-2'), ('15.25', '附表1-2'), ('724.373', '附表1-2')]
# 第4章输入（同卷）
C4 = [('1,827.66', '第4章'), ('1.104', '第4章'), ('94.15', '第4章'), ('673', '第4章')]


def main():
    d = Document(DOCX)
    ps = d.paragraphs

    def nb(s):
        return s.replace('\xa0', ' ').replace('\u3000', ' ')

    # 表题 → 表体
    def table_by_caption(cap):
        for p in ps:
            if p.style.name == 'Caption' and p.text.strip().startswith(cap):
                nxt = p._p.getnext()
                while nxt is not None and not nxt.tag.endswith('}tbl'):
                    nxt = nxt.getnext()
                if nxt is not None:
                    for t in d.tables:
                        if t._tbl is nxt:
                            return t
        return None

    # 小节 → 段落与表体文本（按正文顺序，\xa0/全角空格归一）
    def section_texts(sec):
        out, on = [], False
        for e in d.element.body.iterchildren():
            if e.tag == qn('w:p'):
                p = next((x for x in ps if x._p is e), None)
                if p is None:
                    continue
                s = p.style.name
                if s in ('Heading 2', 'Heading 3', 'Heading 1'):
                    title = p.text.strip()
                    if s in ('Heading 2', 'Heading 3'):
                        on = title.startswith(sec)
                    else:
                        on = False
                    continue
                if on:
                    out.append(nb(p.text))
            elif e.tag == qn('w:tbl') and on:
                cells = [''.join(x.text or '' for x in tc.iter(qn('w:t'))) for tc in e.iter(qn('w:tc'))]
                out.append(nb(' '.join(cells)))
        return '\n'.join(out)

    ok = fail = 0
    print(f'校核：{DOCX.name}\n')
    for name, val, kind, ref in CHECKS:
        if kind == 'TBL':
            t = table_by_caption(ref)
            blob = '' if t is None else nb(' '.join(c.text for r in t.rows for c in r.cells)) if t is not None else ''
        else:
            blob = section_texts(ref)
        good = bool(blob) and nb(val) in blob
        ok, fail = (ok + 1, fail) if good else (ok, fail + 1)
        print(f'  {"✓" if good else "×"} {name:16}{val:12}{ref}' + ('' if good else '  ← 未在该出处找到'))

    print('\n  —— 附录一 附表1-2 参数一致性 ——')
    t = table_by_caption('附表1-2')
    blob = '' if t is None else ' '.join(c.text for r in t.rows for c in r.cells)
    for val, ref in APP1:
        good = nb(val) in blob
        ok, fail = (ok + 1, fail) if good else (ok, fail + 1)
        print(f'  {"✓" if good else "×"} {val:14}{ref}')

    print('\n  —— 第4章输入沿用 ——')
    for val, ref in C4:
        hit = any(nb(val) in nb(p.text) for p in ps) or any(nb(val) in nb(c.text) for t in d.tables for r in t.rows for c in r.cells)
        ok, fail = (ok + 1, fail) if hit else (ok, fail + 1)
        print(f'  {"✓" if hit else "×"} {val:14}{ref}')

    print(f'\n汇总：OK {ok}、不符 {fail}')
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
