# -*- coding: utf-8 -*-
"""引注—书目对应核对（S8）：逐条列出正文著者—年引注与书目的不符项
用法：/tmp/venv/bin/python 引注书目核对.py <合稿.docx>
"""
import re, sys, pathlib, collections
from docx import Document

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCX = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '博士学位论文完整手稿_第1章口径_20261219.docx'
ps = Document(str(DOCX)).paragraphs
h1 = [(i, p.text.strip()) for i, p in enumerate(ps) if p.style.name == 'Heading 1']
iref = next(i for i, t in h1 if t.strip() == '参考文献')
nref = next(k for k in range(iref + 1, len(ps)) if ps[k].style.name.startswith('Heading'))

# ---------- 书目索引 ----------
bib = [p.text.strip() for p in ps[iref + 1:nref] if p.text.strip()]

index = collections.defaultdict(set)     # surname_lower -> {(entry_text, displayed_surname)}
for e in bib:
    m = re.match(r'([^,，\.]+)', e)
    if not m:
        continue
    raw = m.group(1).strip()
    surname = raw.split()[0] if raw.split() else raw
    disp = surname.capitalize() if surname.isupper() else surname
    index[surname.lower()].add((e, disp, raw.isupper()))


def norm(s):
    s = s.strip()
    s = re.sub(r'[（(].*$', '', s).strip()
    return s


def split_cites(span):
    """把括号内文字切成单条引注。"""
    return [s.strip() for s in re.split(r'[;；]', span) if s.strip()]

# ---------- 正文引注 ----------
CITE_IN = re.compile(r'[（(]([^（）()]{0,120}?(?:19|20)\d\d[^（）()]{0,20}?)[）)]')
CITE_OUT = re.compile(r'([A-Za-zÀ-ÿ][\wÀ-ÿ\.\-]*(?:\s+(?:et\s+al\.|等))?|[A-Za-zÀ-ÿ][\wÀ-ÿ\.\-]*\s*[和&]\s*[A-Za-zÀ-ÿ][\wÀ-ÿ\.\-]*)\s*[（(]((?:19|20)\d\d[a-z]?)[）)]')
SEG = re.compile(r"^([A-Za-zÀ-ÿ][\wÀ-ÿ\.\-']*(?:\s+[A-Z][\wÀ-ÿ\.\-']*)?)\s*(?:et\s+al\.|等)?\s*[,，]?\s*((?:19|20)\d\d[a-z]?)")

issues = []
ch = None
for i, p in enumerate(ps[:iref]):
    if p.style.name == 'Heading 1':
        ch = p.text.strip()[:12]
    t = p.text
    # 括号内
    for m in CITE_IN.finditer(t):
        for seg in split_cites(m.group(1)):
            mm = SEG.match(seg.strip())
            if not mm:
                continue
            nm, y = mm.group(1), mm.group(2)
            if nm.lower().startswith(('prisma', 'fips', 'ieee std', 'us ', 'u.s')):
                continue
            key = nm.split()[0].lower()
            if key not in index:
                continue
                # 可能是机构作者，跳过中文/机构
                if re.match(r'^[A-Z][a-z]', nm) or key in ('ornl', 'ferc', 'nerc', 'eia', 'epa', 'bls', 'nws'):
                    issues.append((ch, '姓氏不在书目', nm, y, t[max(0, m.start() - 30):m.start() + 30]))
                continue
            entries = [e for e, _, _ in index[key]]
            bare = y.rstrip('ab')
            if not any(bare in e for e in entries):
                yrs = sorted({m for e in entries for m in re.findall(r'(?:19|20)\d\d', e)})
                issues.append((ch, '年份不符', f'{nm} {y}', yrs, t[max(0, m.start() - 30):m.start() + 30]))
                continue
            # 书目原文全大写属著录惯例：正文驼峰不算不符；书目为混排时才比对大小写
            mixed = {d for _, d, up in index[key] if not up}
            starts = any(e.lower().startswith(nm.lower()) for e in entries)
            if mixed and not starts and nm.split()[0] not in mixed and nm.split()[0].lower() in {d.lower() for d in mixed}:
                issues.append((ch, '大小写', f'{nm.split()[0]} → {"/".join(sorted(disp))}', y, t[max(0, m.start() - 30):m.start() + 30]))

print(f'书目 {len(bib)} 条；正文引注异常 {len(issues)} 处\n')
for x in issues:
    print(f'  [{x[0]}] {x[1]}: {x[2]} | 书目 {x[3]} | …{x[4]}…')
sys.exit(0)
