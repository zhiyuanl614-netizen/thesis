# -*- coding: utf-8 -*-
"""参考文献引注补丁（合稿后，2026-12-18）

合稿脚本把各章数字引注转成「作者—年份」时，以下几类标签的生成结果不可直接使用，
且只能在合稿后修改（源稿仍是数字引注，无对应文本）：

  D2  Lin et al., 1994  → 2026     （1994 是文章编号，被误判为年份）
  D4  Zhang et al.（2018a）→ Zhang C et al.（2018）（书目仅 1 条 Zhang 2018，后缀悬空）
      Wang C et al. 2018 → 2018b   （条目已标 2018b，正文缺后缀）
      Wang et al., 2018a → Wang C Y et al., 2018a（与上一条同姓并列，补作者名缩写）
      Panteli et al.（2017）→ 2017a（书目为 2017a/2017b，表1-1 缺后缀）
      Zhang 和 Soh（2024）→ Zhang & Soh（2024a）；Zhang et al., 2024 → 2024b
  写法  Nooij → de Nooij；Guerras和Martín → Guerras & Martín；Ieee → IEEE
  孤儿引文（补引）
      刘家妤 2022（第1章）、Feeley 2008 / Bauer 2014（第4章引言）、
      Zhang et al. 2023（第3章 设备级建模处）

用法：python 参考文献引注补丁_合稿_20261218.py <合稿.docx> [--out 输出.docx]
"""
import sys, re, pathlib, shutil
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

OPS = [
    # (说明, old, new)
    ('Lin 1994→2026', '（Lin et al., 1994）', '（Lin et al., 2026）'),
    ('Ieee→IEEE', 'Ieee, 2022', 'IEEE, 2022'),
    ('Zhang 2018a→2018', 'Zhang et al.（2018a）', 'Zhang C et al.（2018）'),
    ('Wang C 2018→2018b（叙述式）', 'Wang C et al.（2018）', 'Wang C et al.（2018b）'),
    ('Wang C 2018→2018b（括号式）', 'Wang C et al., 2018）', 'Wang C et al., 2018b）'),
    ('Wang 2018a→补作者缩写', '（Wang et al., 2018a）', '（Wang C Y et al., 2018a）'),
    ('Wang et al. 2018→2018b', 'Wang et al., 2018）', 'Wang C et al., 2018b）'),
    ('Panteli 2017→2017a', 'Panteli et al.（2017）', 'Panteli et al.（2017a）'),
    ('Zhang & Soh 2024a', 'Zhang 和 Soh（2024）', 'Zhang & Soh（2024a）'),
    ('Zhang et al. 2024b', 'Zhang et al., 2024）', 'Zhang et al., 2024b）'),
    ('Nooij→de Nooij', 'Nooij et al., 2007）', 'de Nooij et al., 2007）'),
    ('Nooij→de Nooij（并列）', 'Nooij et al., 2007;', 'de Nooij et al., 2007;'),
    ('Guerras 和→&', 'Guerras和Martín（2020）', 'Guerras & Martín（2020）'),
    ('补引 刘家妤 2022', '陈磊等（2022）按故障预防、响应、恢复梳理提升技术',
     '陈磊等（2022）按故障预防、响应、恢复梳理提升技术，刘家妤 等（2022）面向韧性城市配电网提出计及关键负荷功能恢复需求的恢复方法'),
    ('补引 Feeley 2008 / Bauer 2014', '（Macknick et al., 2012; Sanders, 2015; Pan et al., 2018）',
     '（Macknick et al., 2012; Feeley et al., 2008; Bauer et al., 2014; Sanders, 2015; Pan et al., 2018）'),
    ('补引 Zhang et al. 2023', '（Wang C et al., 2018; Laskowski et al., 2021）',
     '（Wang C et al., 2018b; Laskowski et al., 2021; Zhang et al., 2023）'),
]


def paras(doc):
    return [Paragraph(el, doc) for el in doc.element.body.iter(qn('w:p'))]


def replace(p, old, new):
    """把段落内所有 old 一次替换为 new（按位置倒序，避免同一段内多次替换时偏移错乱）。"""
    runs = p.runs
    txt = ''.join(r.text or '' for r in runs)
    idxs = [m.start() for m in re.finditer(re.escape(old), txt)]
    if not idxs:
        return 0
    bounds, pos = [], 0
    for r in runs:
        t = r.text or ''
        bounds.append((pos, pos + len(t), r))
        pos += len(t)
    for i in reversed(idxs):
        end = i + len(old)
        for s, e, r in bounds:
            if e <= i or s >= end:
                continue
            a, b = max(s, i) - s, min(e, end) - s
            t = r.text or ''
            r.text = t[:a] + (new if s <= i else '') + t[b:]
    return len(idxs)


def main():
    src = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else src
    doc = Document(str(src))
    ps = paras(doc)
    for tag, old, new in OPS:
        n = sum(replace(p, old, new) for p in ps)
        print(f'{tag:26} {n}')
    doc.save(str(out))
    print('已保存', out)


if __name__ == '__main__':
    main()
