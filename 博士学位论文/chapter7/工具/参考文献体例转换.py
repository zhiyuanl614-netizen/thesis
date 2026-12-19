# -*- coding: utf-8 -*-
"""参考文献体例转换：GB/T 7714 数字式版式 → 著者—出版年制（干跑）

正文 186 处引注已是著者—年式（如「（Ouyang, 2014）」），文献表条目却仍是数字式版式：
年份排在刊名/出版者之后。本脚本只做一件事——把年份移到著者之后，
其余（作者串、题名、[类型] 标识、刊名/出版者、卷期页、DOI、URL）原样保留。

用法：
    python 参考文献体例转换.py                 # 干跑：统计 + 控制台 20 条对照 + 全量 Markdown
    python 参考文献体例转换.py --limit 40      # 干跑：控制台打印前 40 条对照

输出（不改动任何源稿）：
    chapter7/工具/过程记录/参考文献体例转换_对照_<日期>.md / .json
"""
import argparse
import datetime
import json
import pathlib
import re
from collections import Counter, defaultdict

from docx import Document

ROOT = pathlib.Path(__file__).resolve().parents[2]        # 博士学位论文/
MAIN = ROOT / '博士学位论文完整手稿.docx'
OUTDIR = pathlib.Path(__file__).resolve().parent / '过程记录'

TYP_RE = r'[A-Z]{1,3}(?:/[A-Z]{1,3})?'
ONLINE = {'EB/OL', 'DS/OL', 'R/OL', 'J/OL', 'M/OL', 'C/OL', 'DB/OL'}
YEAR = r'(?:19|20)\d{2}[a-z]?'
PARSE = re.compile(
    r'^(?P<auth>.+?)\.\s(?P<title>.*?)\[(?P<typ>' + TYP_RE + r')\]\.?\s*(?P<rest>.*)$', re.S)


def read_refs(path=MAIN):
    d = Document(path)
    ps = [p.text.strip() for p in d.paragraphs]
    s = [i for i, t in enumerate(ps) if t == '参考文献'][-1]
    refs = []
    for t in ps[s + 1:]:
        if re.match(r'^(附录|致谢|作者简历|攻读)', t):
            break
        if len(t) > 25:
            refs.append(t)
    return refs


def find_year(typ, rest):
    """返回 (year, 去掉年份后的 rest, 说明)。year 为 None 表示未转换。"""
    tail = rest
    # 电子资源：优先取更新日期括号内年份，且不从正文删去年份
    if typ in ONLINE:
        m = re.search(r'\(((?:19|20)\d{2})', tail)
        if m:
            return m.group(1), rest, '取更新日期括号内的年份'
    # 1) 刊名, 年, 卷(期)
    m = re.search(r',\s*(' + YEAR + r')\s*,', tail)
    if m:
        return m.group(1), tail[:m.start()] + ',' + tail[m.end():], '刊名后、卷期前'
    # 2) 会议: …, 年: 页
    m = re.search(r',\s*(' + YEAR + r')\s*:', tail)
    if m:
        return m.group(1), tail[:m.start()] + ':' + tail[m.end():], '会议年份'
    # 3) 出版地: 出版者, 年. （其后可能有 Report No. / URL）
    m = re.search(r',\s*(' + YEAR + r')\.\s*', tail)
    if m:
        return m.group(1), (tail[:m.start()] + '. ' + tail[m.end():]).strip(), '出版者后'
    # 4) 出版者, 年[引用日期]
    m = re.search(r',\s*(' + YEAR + r')\s*(?=\[)', tail)
    if m:
        return m.group(1), (tail[:m.start()] + '. ' + tail[m.end():]).strip(), '出版者后接引用日期'
    # 5) 条首年份后接引用日期
    m = re.search(r'^\s*(' + YEAR + r')\s*(?=\[)', tail)
    if m:
        return m.group(1), tail[m.end():], '条首年份接引用日期'
    # 6) 句点后的末尾年份: 「…(NeurIPS 2020). 2020.」
    m = re.search(r'\.\s*(' + YEAR + r')\.\s*$', tail)
    if m:
        return m.group(1), tail[:m.start()] + '.', '句点后的末尾年份'
    # 7) 独立年份: 「[S]. 2013.」
    m = re.search(r'^\.?\s*(' + YEAR + r')\.?\s*$', tail)
    if m:
        return m.group(1), '', '独立年份'
    m = re.search(r'\[((?:19|20)\d{2})', tail)
    if m:
        return m.group(1), rest, '无出版年，以引用年补'
    m = re.search(r'\b(' + YEAR + r')\b', tail)
    if m:
        return None, rest, '仅在句中命中年份 ' + m.group(1) + '（未移动，待人工核）'
    return None, rest, '缺年份'


def norm(x):
    return re.sub(r'[^0-9A-Za-z\u4e00-\u9fff]', '', x)


ABBREV = {'U.S', 'U.K', 'E.U', 'Jr', 'Sr', 'Inc', 'Ltd', 'Co', 'Corp', 'al', 'eds', 'ed', 'Dr', 'St', 'Mr', 'Ms', 'vs', 'etc'}


def split_auth_title(text):
    """在 [类型] 之前选择作者/题名分界：优先第一个非缩写句点。"""
    mk = re.search(r'\[' + TYP_RE + r'\]', text)
    pos = mk.start() if mk else len(text)
    cands = [m.start() for m in re.finditer(r'\.\s', text[:pos])]
    if not cands:
        return None
    for c in cands:
        tok = text[:c].split()[-1].strip(',;') if text[:c].split() else ''
        is_abbr = (bool(re.fullmatch(r'[A-Z]', tok))
                   or bool(re.fullmatch(r'(?:[A-Za-z]\.)+[A-Za-z]?', tok))
                   or tok in ABBREV)
        if not is_abbr:
            return c
    return cands[0]


def convert_entry(text):
    mk = re.search(r'\[' + TYP_RE + r'\]', text)
    c = split_auth_title(text)
    if not mk or c is None:
        return dict(src=text, new=text, auth=text.split('. ')[0], typ='?', year=None, status='无法解析结构')
    auth = text[:c]
    typ = mk.group(0)[1:-1]
    title = text[c + 2:mk.start()]
    rest = text[mk.end():].lstrip()
    if rest.startswith('.'):
        rest = rest[1:].lstrip()
    year, rest2, note = find_year(typ, rest)
    if not year:
        return dict(src=text, new=text, auth=auth, typ=typ, year=None, status=note)
    rest2 = rest2.strip()
    if rest2.startswith('//'):
        new = auth + '. ' + year + '. ' + title + '[' + typ + ']' + rest2
    else:
        new = auth + '. ' + year + '. ' + title + '[' + typ + '].'
        if rest2:
            new += '' if rest2.startswith('.') else ' '
            new += rest2
    a, b = norm(text), norm(new)
    same_body = a.replace(year, '') == b.replace(year, '')
    ok = same_body and b.count(year) in (a.count(year), a.count(year) + 1)
    return dict(src=text, new=new, auth=auth, typ=typ, year=year,
                status='已转换' if ok else '已转换（字符自检不平，须人工核）', note=note)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--limit', type=int, default=20)
    args = ap.parse_args()

    rows = [convert_entry(t) for t in read_refs()]
    types = Counter(r['typ'] for r in rows)
    status = Counter(r['status'] for r in rows)
    groups = defaultdict(list)
    for r in rows:
        groups[(r['auth'], r['year'])].append(r)
    dup = {k: v for k, v in groups.items() if k[1] and len(v) > 1}
    changed = sum(1 for r in rows if r['src'] != r['new'])

    print('条目 {}；类型 {}'.format(len(rows), dict(types)))
    print('状态 {}；实际改动 {}'.format(dict(status), changed))
    print('同作者同年 {} 组'.format(len(dup)))
    for (a, y), items in dup.items():
        print('   ', a, y, len(items))
    print('\n=== 对照（前 {} 条）==='.format(args.limit))
    for i, r in enumerate(rows[:args.limit]):
        print('\n[{}] 原：{}'.format(i, r['src']))
        print('    新：{}'.format(r['new']))

    stamp = datetime.date.today().strftime('%Y%m%d')
    OUTDIR.mkdir(parents=True, exist_ok=True)
    md = OUTDIR / ('参考文献体例转换_对照_' + stamp + '.md')
    L = ['# 参考文献体例转换（干跑对照）', '',
         '生成：' + stamp + '　源：`博士学位论文完整手稿.docx`　条目 ' + str(len(rows)) + '　实际改动 ' + str(changed), '',
         '## 转换规则', '',
         '- 期刊：`作者. 题名[J]. 刊名, 年, 卷(期): 页.` → `作者. 年. 题名[J]. 刊名, 卷(期): 页.`',
         '- 报告/学位论文/图书：`作者. 题名[R]. 地: 出版者, 年.` → `作者. 年. 题名[R]. 地: 出版者.`',
         '- 会议：`作者. 题名[C]//会议. 地: 出版者, 年: 页.` → 年份前移，`[C]//` 及其后原样保留',
         '- 标准：`机构. 标准名: 号[S]. 年.` → `机构. 年. 标准名: 号[S].`',
         '- 电子资源：年份取更新日期括号内四位年，`(更新日期)[引用日期]. URL` 原样保留',
         '- 作者串、题名、`[类型]` 标识、卷期页、DOI、URL 一律不动；不删条目、不改内容', '',
         '## 统计', '',
         '- 类型分布：' + str(dict(types)),
         '- 状态分布：' + str(dict(status)),
         '- 实际改动条目：' + str(changed) + ' / ' + str(len(rows)),
         '- 同作者同年：' + str(len(dup)) + ' 组（著者—年制需 a/b 后缀，合稿脚本已具备该能力）', '']
    if dup:
        L += ['| 作者 | 年 | 条数 | 代表条目 |', '| --- | --- | --- | --- |']
        for (a, y), items in dup.items():
            L.append('| {} | {} | {} | {} |'.format(a, y, len(items), items[0]['src'][:80]))
        L.append('')
    if status.get('已转换') != len(rows):
        L += ['## 未自动转换（需人工处理）', '']
        for r in rows:
            if r['status'] != '已转换':
                L.append('- `' + r['status'] + '`　' + r['src'])
        L.append('')
    L += ['## 全部条目对照', '', '| # | 原文 | 转换后 | 状态 |', '| --- | --- | --- | --- |']

    def esc(x):
        return x.replace('|', '\\|')

    for i, r in enumerate(rows, 1):
        L.append('| {} | {} | {} | {} |'.format(i, esc(r['src']), esc(r['new']), r['status']))
    md.write_text('\n'.join(L) + '\n', encoding='utf-8')
    (OUTDIR / ('参考文献体例转换_对照_' + stamp + '.json')).write_text(
        json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    print('\n报告：' + str(md))


if __name__ == '__main__':
    main()
