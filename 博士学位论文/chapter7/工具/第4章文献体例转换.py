# -*- coding: utf-8 -*-
"""第4章参考文献体例统一：Elsevier/Vancouver → GB/T 7714-2015。

用法：
    python 第4章文献体例转换.py            # 干跑，只打印 before/after
    python 第4章文献体例转换.py --write    # 写回源稿（首次写回前自动备份）
"""
import re, sys, shutil, pathlib
from docx import Document

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE.parents[1] / 'chapter4/手稿/第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究.docx'
BAK = HERE / '同步前备份_20261218'

JOURNAL = {
    'Environ. Res. Lett.': 'Environmental Research Letters',
    'Environ. Sci. Technol.': 'Environmental Science & Technology',
    'Environ. Modell. Softw.': 'Environmental Modelling & Software',
    'J. Clean. Prod.': 'Journal of Cleaner Production',
    'Nat. Clim. Chang.': 'Nature Climate Change',
    'Energy Rep.': 'Energy Reports',
    'Nat. Sustain.': 'Nature Sustainability',
    'Nat. Water': 'Nature Water',
    'Comput. Chem. Eng.': 'Computers & Chemical Engineering',
    'Renew. Sustain. Energy Rev.': 'Renewable and Sustainable Energy Reviews',
    'Appl. Energy': 'Applied Energy',
    'Energy Econ.': 'Energy Economics',
    'IEEE Control Syst. Mag.': 'IEEE Control Systems Magazine',
    'Reliab. Eng. Syst. Saf.': 'Reliability Engineering & System Safety',
    'IEEE Trans. Power Syst.': 'IEEE Transactions on Power Systems',
    'IEEE Trans. Smart Grid': 'IEEE Transactions on Smart Grid',
    'Energy Strategy Rev.': 'Energy Strategy Reviews',
    'Electr. Power Syst. Res.': 'Electric Power Systems Research',
    'Environ. Res. Infrastruct. Sustain.': 'Environmental Research: Infrastructure and Sustainability',
    'Nat. Commun.': 'Nature Communications',
    'Appl. Therm. Eng.': 'Applied Thermal Engineering',
    'Eur. J. Oper. Res.': 'European Journal of Operational Research',
    'Mech. Syst. Signal Process.': 'Mechanical Systems and Signal Processing',
    'IEEE Trans. Evol. Comput.': 'IEEE Transactions on Evolutionary Computation',
    'Swarm Evol. Comput.': 'Swarm and Evolutionary Computation',
    'SIAM J. Optim.': 'SIAM Journal on Optimization',
    'Struct. Optim.': 'Structural Optimization',
    'IEEE Open Access J. Power Energy': 'IEEE Open Access Journal of Power and Energy',
    'Water-Energy Nexus': 'Water-Energy Nexus',
    'Energy': 'Energy',
    'ACS ES&T Water': 'ACS ES&T Water',
}

ART = re.compile(r'(?P<year>(?:19|20)\d{2});(?P<vol>\d+):(?P<pages>[0-9A-Za-z–\-]+)\.\s*(?P<tail>.*)$')
REP = re.compile(r'(?:^|\.\s)(?P<place>[^:;.]{2,45}):\s(?P<issued>[^;:]+);\s(?P<year>(?:19|20)\d{2})\.\s*(?P<tail>.*)$')


def split_head(head):
    """head = '作者. 题名. 刊名' / '作者. 题名 刊名' → (作者, 题名, 刊名|'')"""
    head = head.strip()
    key = ''
    for j in JOURNAL:
        k = j.rstrip('.')
        if head.rstrip(' .').endswith(k) and len(k) > len(key):
            key = k
    journal = JOURNAL[key] if False else (key if False else '')
    for j in JOURNAL:
        if j.rstrip('.') == key:
            journal = j
            break
    if key:
        head = head.rstrip(' .')[:-len(key)].rstrip(' .')
    m = re.match(r'^(?P<a>.+?)\.\s(?P<t>.+)$', head)
    if not m:
        return head, '', journal
    return m.group('a').strip(), m.group('t').strip(), journal


def fmt_pages(p):
    p = p.replace('-', '–')
    m = re.fullmatch(r'(\d+)–(\d+)', p)
    if m and len(m.group(2)) < len(m.group(1)):
        return f'{m.group(1)}–{m.group(1)[:len(m.group(1))-len(m.group(2))]}{m.group(2)}'
    return p


def tail_of(tail):
    tail = tail.strip().rstrip('.')
    if not tail:
        return ''
    m = re.match(r'(?:DOI:\s*)?(https?://doi\.org/\S+)', tail, re.I)
    if m:
        return ' DOI: ' + m.group(1).rstrip('.') + '.'
    m = re.match(r'DOI:\s*(10\.\d{4,9}/\S+)', tail, re.I)
    if m:
        return ' DOI: ' + m.group(1).rstrip('.') + '.'
    return ' ' + tail + '.'


def convert(text):
    s = re.sub(r'^\[\d+\]\s*', '', text.strip()).rstrip()
    m = ART.search(s)
    if m:
        a, t, j = split_head(s[:m.start()])
        j = JOURNAL.get(j, j)
        out = f'{a}. {t}[J]. {j}, {m.group("year")}, {m.group("vol")}: {fmt_pages(m.group("pages"))}.'
        return out + tail_of(m.group('tail')), 'J'
    m = REP.search(s)
    if m:
        a, t, j = split_head(s[:m.start()])
        out = f'{a}. {t}[R]. {m.group("place").strip()}: {m.group("issued").strip()}, {m.group("year")}.'
        return out + tail_of(m.group('tail')), 'R'
    return text, '?'


def main():
    doc = Document(SRC)
    ps = doc.paragraphs
    mk = next(k for k, p in enumerate(ps) if re.fullmatch(r'(?:本章)?参考文献(?:（本章暂列）)?', p.text.strip()))
    changed, unknown = [], []
    for p in ps[mk + 1:]:
        t = p.text.strip()
        if not t or t.startswith('注：'):
            continue
        new, kind = convert(t)
        if kind == '?':
            unknown.append(t)
            continue
        changed.append((t, new))
        if '--write' in sys.argv:
            keep = p.runs[0]
            for r in p.runs[1:]:
                r._r.getparent().remove(r._r)
            keep.text = new
    for old, new in changed:
        print('BEFORE:', old)
        print('AFTER :', new)
        print()
    if unknown:
        print('!! 未识别', len(unknown), '条：')
        for t in unknown:
            print('   ', t)
    print('共转换', len(changed), '条，未识别', len(unknown), '条')
    if '--write' in sys.argv:
        BAK.mkdir(parents=True, exist_ok=True)
        if not (BAK / SRC.name).exists():
            shutil.copy2(SRC, BAK / SRC.name)
        doc.save(SRC)
        print('已写回：', SRC)


if __name__ == '__main__':
    main()
