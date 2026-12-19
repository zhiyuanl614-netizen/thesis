# -*- coding: utf-8 -*-
"""参考文献体例转换（源稿）：5 个章节源稿的文献表年份前移为著者—出版年制。

用法：
    python 参考文献体例转换_源稿_20261219.py            # 干跑，只打印统计与前后对照
    python 参考文献体例转换_源稿_20261219.py --write    # 写回源稿（首次写回前自动备份）

规则见 参考文献体例转换.py（模块）：只移动年份位置，作者串/题名/[类型]/卷期页/DOI/URL 不动。
第6章保留 [n] 序号不变。
"""
import argparse
import importlib.util
import pathlib
import re
import shutil

from docx import Document

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BAK = HERE / '同步前备份_20261219'
TARGETS = [1, 2, 3, 4, 5, 6]

# 第1章 1 条早年 Vancouver 残留（缺 [J]、刊名缩写、卷期用分号），先归一为 GB/T 7714 再前移年份。
LEGACY_FIX = {
    'Illinois, U.S. Appl. Energy 2025;377:124440. https://doi.org/10.1016/j.apenergy.2024.124440.':
    'Illinois, U.S[J]. Applied Energy, 2025, 377: 124440. DOI: https://doi.org/10.1016/j.apenergy.2024.124440.',
}
PREFIX = re.compile(r'^(\[(\d+)\]\s*)(.*)$', re.S)


def load_conv():
    spec = importlib.util.spec_from_file_location('refconv', HERE / '参考文献体例转换.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def mainfile(i):
    base = ROOT / ('chapter' + str(i))
    if i == 2:
        return next((base / '02_关键文档').glob('第2章*.docx'))
    if i == 6:
        return base / 'report/Chapter6_CN.docx'
    return next(p for p in (base / '手稿').glob('第' + str(i) + '章*.docx') if '备份' not in p.name)


def set_para_text(p, text):
    keep = p.runs[0]
    for r in p.runs[1:]:
        r._element.getparent().remove(r._element)
    keep.text = text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--show', type=int, default=2, help='每章打印前后对照条数')
    args = ap.parse_args()
    conv = load_conv()

    total = 0
    bad = []
    for i in TARGETS:
        path = mainfile(i)
        doc = Document(path)
        ps = doc.paragraphs
        marks = [k for k, p in enumerate(ps) if re.fullmatch(r'(?:本章)?参考文献(?:（本章暂列）)?', p.text.strip())]
        if not marks:
            print('第{}章：无文献表，跳过'.format(i))
            continue
        marker = marks[-1]
        n = 0
        shown = 0
        for p in ps[marker + 1:]:
            s = p.text.strip()
            if not s or s.startswith('注：'):
                continue
            if len(s) <= 25:
                continue
            if re.match(r'^.+?\.\s(?:19|20)\d{2}[a-z]?\.\s', s):
                continue  # 已是著者—出版年制，跳过（保证脚本可重复运行）
            for old, new in LEGACY_FIX.items():
                if old in s:
                    s = s.replace(old, new)
                    print('  归一旧格式：' + s[:40])
            head = ''
            m = PREFIX.match(s)
            if m:
                head, s = m.group(1), m.group(3)
            r = conv.convert_entry(s)
            if not r['status'].startswith('已转换'):
                bad.append((i, r['status'], s))
                continue
            if r['new'] == s:
                continue
            n += 1
            if shown < args.show:
                print('第{}章 原：{}'.format(i, s))
                print('      新：{}'.format(r['new']))
                shown += 1
            if args.write:
                set_para_text(p, head + r['new'])
        total += n
        print('第{}章：转换 {} 条　{}'.format(i, n, path.name))
        if args.write and n:
            BAK.mkdir(parents=True, exist_ok=True)
            bak = BAK / path.name
            if not bak.exists():
                shutil.copy2(path, bak)
            doc.save(path)

    print('\n合计转换 {} 条'.format(total))
    if bad:
        print('!! 未转换 {} 条：'.format(len(bad)))
        for i, st, s in bad:
            print('   第{}章 [{}] {}'.format(i, st, s[:100]))
    print('备份目录：{}'.format(BAK))


if __name__ == '__main__':
    main()
