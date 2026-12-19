# -*- coding: utf-8 -*-
"""目录与域预检：在桌面 Word 按 F9 更新目录之前，先查一遍会不会「更新出错误」。

检查项：
1. 域清单：TOC / PAGEREF / SEQ / TC / PAGE / HYPERLINK 各多少个；
2. 目录层级：缓存目录条目只用到 TOC1–TOC3（超三级不合模板要求）；
3. 书签对账：每个 PAGEREF 指向的书签是否真实存在（缺书签，F9 后即「错误！未找到引用源」）；
4. 现有错误串：正文中是否已存在「错误！未找到引用源」「Error! Reference source not found」；
5. 页码状态：目录条目当前页码是否仍为「—」（未更新）；
6. 图目录／表目录：是否各自存在、是否先图后表。

用法：python 目录与域预检.py
"""
import re
import pathlib
from docx import Document
from docx.oxml.ns import qn

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / '博士学位论文完整手稿.docx'
FIELDS = ('TOC', 'PAGEREF', 'SEQ', 'TC', 'PAGE', 'HYPERLINK', 'REF', 'STYLEREF')


def collect_instr(doc):
    """返回 [(域类型, 指令或书签名, 段落文本)]。"""
    out = []
    body = doc.element.body
    for p in body.iter(qn('w:p')):
        text = ''.join(t.text or '' for t in p.iter(qn('w:t')))
        instr = ''.join(n.text or '' for n in p.iter(qn('w:instrText')))
        for f in p.iter(qn('w:fldSimple')):
            instr += ' ' + (f.get(qn('w:instr')) or '')
        for m in re.finditer(r'\b(TOC|PAGEREF|SEQ|TC|PAGE|HYPERLINK|REF|STYLEREF)\b\s*([^"]{0,80})', instr):
            out.append((m.group(1), m.group(2).strip(), text))
    return out


def main():
    doc = Document(DOC)
    instr = collect_instr(doc)
    ps = doc.paragraphs
    ok = bad = 0

    print('== 1. 域清单')
    for name in FIELDS:
        n = sum(1 for t, _, _ in instr if t == name)
        print('  {:<10}{}'.format(name, n))

    print('\n== 2. 目录层级')
    styles = {}
    for p in ps:
        st = p.style.name or ''
        if st.upper().startswith('TOC'):
            styles[st] = styles.get(st, 0) + 1
    for st, n in sorted(styles.items()):
        print('  {:<10}{}'.format(st, n))
    deep = [st for st in styles if re.search(r'TOC\s*([4-9])', st, re.I)]
    if deep or not styles:
        bad += 1
        print('  ✗ 目录层级'+('超三级：' + str(deep) if deep else '未识别到 TOC 样式'))
    else:
        ok += 1
        print('  ✓ 目录层级不超过三级')

    print('\n== 3. 书签对账（PAGEREF）')
    marks = {b.name for b in doc.bookmarks} if hasattr(doc, 'bookmarks') else set()
    if not marks:
        marks = {e.get(qn('w:name')) for e in doc.element.body.iter(qn('w:bookmarkStart')) if e.get(qn('w:name'))}
    refs = [arg.split()[0] for t, arg, _ in instr if t == 'PAGEREF' and arg]
    missing = sorted({r for r in refs if r not in marks})
    print('  书签 {} 个；PAGEREF {} 处；悬空 {}'.format(len(marks), len(refs), len(missing)))
    if missing:
        bad += 1
        print('  ✗ 悬空书签：' + '、'.join(missing[:8]))
    else:
        ok += 1
        print('  ✓ 全部 PAGEREF 都有对应书签（F9 不会报「未找到引用源」）')

    print('\n== 4. 既有错误串')
    body_text = '\n'.join(p.text for p in ps)
    errs = len(re.findall(r'错误！未找到引用源|Error! Reference source not found', body_text))
    if errs:
        bad += 1
        print('  ✗ 已存在错误串 {} 处'.format(errs))
    else:
        ok += 1
        print('  ✓ 无「错误！未找到引用源」')

    print('\n== 5. 目录页码状态')
    toc_pages = [p.text for p in ps if (p.style.name or '').upper().startswith('TOC')]
    dash = sum(1 for t in toc_pages if re.search(r'[\t\s]—\s*$', t))
    print('  目录条目 {} 条；页码仍为「—」{} 条'.format(len(toc_pages), dash))
    if toc_pages and dash == len(toc_pages):
        print('  · 现状：目录尚未更新域（F9 后才会出现真实页码），符合预期，按 F9 即可')
        ok += 1
    elif dash:
        print('  ! 部分条目页码未更新：{}'.format(dash))
        bad += 1

    print('\n== 6. 图目录与表目录')
    idx_fig = next((i for i, p in enumerate(ps) if p.text.strip() == '图目录'), None)
    idx_tab = next((i for i, p in enumerate(ps) if p.text.strip() == '表目录'), None)
    print('  图目录段 {}；表目录段 {}'.format(idx_fig, idx_tab))
    if idx_fig is not None and idx_tab is not None and idx_fig < idx_tab:
        ok += 1
        print('  ✓ 图目录在表目录之前')
    else:
        bad += 1
        print('  ✗ 图目录／表目录缺失或顺序不符')

    print('\n汇总：OK {}、不符 {}'.format(ok, bad))
    return 0 if bad == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
