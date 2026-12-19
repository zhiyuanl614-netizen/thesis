# -*- coding: utf-8 -*-
"""收口补丁（合稿后，2026-12-19）

合稿把数字引注转为著者—年份时，机构作者与全大写姓氏的生成结果不可直接使用：

  Ferc et al., 2023  → FERC & NERC, 2022   （书目为 2021/2022 两份 FERC-NERC 报告，年份与实际报告不符）
  Ferc et al., 2021  → FERC & NERC, 2021
  Mccall et al., 2016 → McCall et al., 2016（书目 MCCALL J，正文其余处为 McCall）
  STONE Jr et al., 2023 → Stone Jr et al., 2023（括号内全大写与正文驼峰不一致）

用法：python 收口补丁_合稿_20261219.py <docx> [--out 输出.docx]
幂等：重复运行不改变已修正文本。
"""
import sys, pathlib, re
from docx import Document

SRC = pathlib.Path(sys.argv[1])
OUT = pathlib.Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else SRC

MAP = [
    ('Ferc et al., 2023', 'FERC & NERC, 2022'),
    ('Ferc et al., 2021', 'FERC & NERC, 2021'),
    ('Mccall et al., 2016', 'McCall et al., 2016'),
    ('STONE Jr et al., 2023', 'Stone Jr et al., 2023'),
]


def fix_par(p):
    n = 0
    for old, new in MAP:
        if old not in p.text:
            continue
        for r in p.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                n += 1
                break
        else:
            joined = ''.join(r.text for r in p.runs)
            if old in joined:
                for r in p.runs[1:]:
                    r.text = ''
                p.runs[0].text = joined.replace(old, new)
                n += 1
    return n


doc = Document(str(SRC))
total = 0
for p in doc.paragraphs:
    total += fix_par(p)
for t in doc.tables:
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                total += fix_par(p)
print(f'{SRC.name}：修正 {total} 处')
doc.save(str(OUT))
print('已保存', OUT.name)
