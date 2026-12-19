# -*- coding: utf-8 -*-
"""图表—目录—交叉引用核对（2026-12-18）

检查项：
  1. 正文图表题编号连续性（图/表，按章）、重复、缺号
  2. 正文对图表的引用：悬空引用（引了不存在的编号）、未被引用（有题无引）
  3. 图目录/表目录条目 与 实际图题/表题 是否一致（条目数、文字、缺漏）
  4. 总目录条目 与 标题（Heading 1/2/3）是否一致
  5. 公式编号与「式（x-y）」引用
用法：python 图表交叉引用核对.py <合稿.docx>
"""
import re, sys, collections
from docx import Document
from docx.oxml.ns import qn

DOCX = sys.argv[1] if len(sys.argv) > 1 else '博士学位论文/博士学位论文完整手稿_参考文献核验_20261218.docx'
doc = Document(DOCX)
ps = doc.paragraphs
N = len(ps)

CAP_FIG = re.compile(r'^图\s?(\d+)\s?[-–—]\s?(\d+)\s*[\s　]')
CAP_TAB = re.compile(r'^表\s?(\d+)\s?[-–—]\s?(\d+)\s*[\s　]')
CAP_FIG_EN = re.compile(r'^Figure\s+(\d+)-(\d+)')
CAP_TAB_EN = re.compile(r'^Table\s+(\d+)-(\d+)')
CAP_S = re.compile(r'^(图|表)\s?([SA])\s?-?\s?(\d+)\s*[\s　]')
REF_FIG = re.compile(r'(?<![附])图\s?(\d+)\s?[-–—]\s?(\d+)')
REF_TAB = re.compile(r'(?<![附])表\s?(\d+)\s?[-–—]\s?(\d+)')
EQ = re.compile(r'[（(]\s*(\d+)\s?[-–—]\s?(\d+)\s*[）)]')


def sect_after(i0):
    """返回 i0 之后第一个带分节符的段落下标（目录条目扫描在此截止）。"""
    for i in range(i0 + 1, N):
        pPr = ps[i]._p.find(qn('w:pPr'))
        if pPr is not None and pPr.find(qn('w:sectPr')) is not None:
            return i
    return N


def is_toc(p):
    return 'TOC \\' in p._p.xml or p.style.name.lower().startswith('toc')


# ---------- 分段 ----------
i_toc = [i for i, p in enumerate(ps) if 'TOC \\' in p._p.xml]
i_gd = next(i for i, p in enumerate(ps) if p.text.strip() == '图目录')
i_bd = next(i for i, p in enumerate(ps) if p.text.strip() == '表目录')
i_body = next(i for i, p in enumerate(ps) if re.match(r'^第1章', p.text.strip()) and i > 300)
i_ref = next(i for i, p in enumerate(ps) if p.text.strip() == '参考文献' and i > i_body)
i_app = next(i for i, p in enumerate(ps) if re.match(r'^附录[一二三]', p.text.strip()) and i > i_ref)

# ---------- 图表题 ----------
figs, tabs, fig_en, tab_en, cap_s = [], [], [], [], []
for i, p in enumerate(ps):
    if is_toc(p) or i < i_body:
        continue
    t = p.text.strip()
    if p.style.name != 'Caption':
        continue
    for rx, box, tag in ((CAP_FIG, figs, 'zh'), (CAP_TAB, tabs, 'zh'), (CAP_FIG_EN, fig_en, 'en'), (CAP_TAB_EN, tab_en, 'en')):
        m = rx.match(t)
        if m:
            box.append((int(m.group(1)), int(m.group(2)), t, i))
            break
    else:
        m = CAP_S.match(t)
        if m:
            cap_s.append((t, i))
        else:
            cap_s.append((t, i))

# ---------- 正文引用 ----------
refs_f, refs_t = collections.defaultdict(list), collections.defaultdict(list)
body_range = list(range(i_body, i_ref)) + list(range(i_app, N))
for i in body_range:
    p = ps[i]
    if is_toc(p) or p.style.name == 'Caption':
        continue
    t = p.text
    for m in REF_FIG.finditer(t):
        refs_f[(int(m.group(1)), int(m.group(2)))].append(i)
    for m in REF_TAB.finditer(t):
        refs_t[(int(m.group(1)), int(m.group(2)))].append(i)

# ---------- 目录条目 ----------
toc_main = [x for x in ([ps[i_toc[0]].text.strip()] if ps[i_toc[0]].text.strip() else []) +
            [ps[i].text.strip() for i in range(i_toc[0] + 1, i_gd) if ps[i].text.strip()]]
toc_fig = [ps[i].text.strip() for i in range(i_gd + 1, min(i_bd, sect_after(i_gd))) if ps[i].text.strip()]
toc_tab = [ps[i].text.strip() for i in range(i_bd + 1, sect_after(i_bd)) if ps[i].text.strip()]

heads = [(p.style.name, p.text.strip()) for p in ps[i_body:] if p.style.name.startswith('Heading')]

# ---------- 检查 ----------
def dup_gap(items, label):
    print(f'\n## {label}（{len(items)} 条）')
    key = collections.Counter((a, b) for a, b, _, _ in items)
    for k, v in sorted(key.items()):
        if v > 1:
            print(f'  !! 重复 {label[0]}{k[0]}-{k[1]} ×{v}',
                  [t[:40] for a, b, t, _ in items if (a, b) == k])
    bych = collections.defaultdict(list)
    for a, b, _, _ in items:
        bych[a].append(b)
    for ch in sorted(bych):
        seq = sorted(bych[ch])
        miss = [x for x in range(1, max(seq) + 1) if x not in seq]
        print(f'  第{ch}章：{len(seq)} 个，编号 {seq} 缺号 {miss if miss else "无"}')

dup_gap(figs, '图题')
dup_gap(tabs, '表题')

print(f'\n## 英文图题 {len(fig_en)} 条、英文表题 {len(tab_en)} 条；非标准图表题 {len(cap_s)} 条')
for t, i in cap_s:
    print(f'  [{i}] {t[:80]}')

print('\n## 悬空引用（引用了不存在的编号）')
fk = {(a, b) for a, b, _, _ in figs}
tk = {(a, b) for a, b, _, _ in tabs}
for k in sorted(refs_f):
    if k not in fk:
        print(f'  图{k[0]}-{k[1]} 被引于段 {refs_f[k][:5]}')
for k in sorted(refs_t):
    if k not in tk:
        print(f'  表{k[0]}-{k[1]} 被引于段 {refs_t[k][:5]}')

print('\n## 未被正文引用的图表（有题无引）')
for a, b, t, i in figs:
    if (a, b) not in refs_f:
        print(f'  图{a}-{b} 段{i}：{t[:60]}')
for a, b, t, i in tabs:
    if (a, b) not in refs_t:
        print(f'  表{a}-{b} 段{i}：{t[:60]}')

print('\n## 图目录 / 表目录 一致性')
def norm(s):
    return re.sub(r'[\s　]+', '', s).replace('—', '').strip()
cap_app_f = [norm(x.text.strip()) for x in ps if x.style.name == 'Caption' and re.match(r'^附图', x.text.strip())]
cap_app_t = [norm(x.text.strip()) for x in ps if x.style.name == 'Caption' and re.match(r'^附表', x.text.strip())]
toc_all_f = [norm(x.rsplit('\t', 1)[0]) for x in toc_fig]
toc_all_t = [norm(x.rsplit('\t', 1)[0]) for x in toc_tab]
toc_body_f = [x for x in toc_all_f if re.match(r'^图\d', x)]
toc_app_f = [x for x in toc_all_f if x.startswith('附图')]
toc_body_t = [x for x in toc_all_t if re.match(r'^表\d', x)]
toc_app_t = [x for x in toc_all_t if x.startswith('附表')]
cap_body_f = [norm(t) for _, _, t, _ in figs]
cap_body_t = [norm(t) for _, _, t, _ in tabs]
print(f'  图目录 {len(toc_all_f)} 条（正文 {len(toc_body_f)} + 附录 {len(toc_app_f)}）'
      f' / 图题 {len(cap_body_f)} + 附录 {len(cap_app_f)}')
print(f'  表目录 {len(toc_all_t)} 条（正文 {len(toc_body_t)} + 附录 {len(toc_app_t)}）'
      f' / 表题 {len(cap_body_t)} + 附录 {len(cap_app_t)}')
bad_tof = 0
for a, b, tag in ((toc_body_f, cap_body_f, '图'), (toc_body_t, cap_body_t, '表'),
                  (toc_app_f, cap_app_f, '附图'), (toc_app_t, cap_app_t, '附表')):
    for x in a:
        if x and x not in b:
            print(f'   !! {tag}目录条目无对应题注：', x[:60]); bad_tof += 1
    for x in b:
        if x not in a:
            print(f'   !! {tag}题注未进目录：', x[:60]); bad_tof += 1
print('  一致性：' + ('OK' if bad_tof == 0 else f'{bad_tof} 处不一致'))

print('\n## 总目录 vs 标题')
ht = [norm(t) for _, t in heads]
tt = [norm(x.rsplit('\t', 1)[0]) for x in toc_main]
print(f'  总目录 {len(toc_main)} 条 / 标题 {len(heads)} 条')
for x in ht:
    if x not in tt:
        print('   !! 标题未进总目录：', x[:60])
for x in tt:
    if x and x not in ht:
        print('   !! 总目录条目无对应标题：', x[:60])

print('\n## 公式编号')
eqs = []
for i, p in enumerate(ps):
    if i < i_body or p.style.name == 'Caption' or is_toc(p):
        continue
    if re.search(r'[（(]\s*(\d+)\s?[-–—]\s?(\d+)\s*[）)]\s*$', p.text.strip()):
        m = re.search(r'[（(]\s*(\d+)\s?[-–—]\s?(\d+)\s*[）)]\s*$', p.text.strip())
        eqs.append((int(m.group(1)), int(m.group(2)), i))
    elif p.style.name == '公式段落':
        for m in EQ.finditer(p.text):
            eqs.append((int(m.group(1)), int(m.group(2)), i))
byq = collections.defaultdict(list)
for a, b, _ in eqs:
    byq[a].append(b)
for ch in sorted(byq):
    seq = sorted(set(byq[ch]))
    miss = [x for x in range(1, max(seq) + 1) if x not in seq]
    print(f'  第{ch}章：{seq} 缺号 {miss if miss else "无"}')

# ---------- 附录图表编号体系（模板：附图n-m / 附表n-m） ----------
print('\n## 附录图表编号体系')
APP_CAP = re.compile(r'^(附图|附表)\s*(\d+)\s*[-－]\s*(\d+)\s*([a-c])?[\s　]')
APP_REF = re.compile(r'(附图|附表)\s*(\d+)\s*[-－]\s*(\d+)([a-c])?')
caps = collections.defaultdict(list)      # (kind, 附录号) → [(序号, 子号, 段号)]
for i in range(i_app, N):
    m = APP_CAP.match(ps[i].text.strip())
    if m and ps[i].style.name == 'Caption':
        caps[(m.group(1), int(m.group(2)))].append((int(m.group(3)), m.group(4) or '', i))
for key in sorted(caps):
    items = sorted(caps[key])
    keys = [(n, s2) for n, s2, _ in items]
    dup = [k for k, c in collections.Counter(keys).items() if c > 1]
    nums = [n for n, _ in keys]
    miss = [x for x in range(1, max(nums) + 1) if x not in nums]
    sub = ''.join(sorted({s2 for _, s2, _ in items if s2}))
    print(f'  {key[0]}{key[1]}：{len(items)} 条，编号 {[f"{n}{s2}" for n, s2 in sorted(keys)]}'
          + (f'（子号 {sub}）' if sub else '')
          + f'；缺号 {miss if miss else "无"}；重复 {dup if dup else "无"}')
refs, bad = collections.Counter(), []
for i in range(i_body, N):
    p2 = ps[i]
    if p2.style.name == 'Caption' or is_toc(p2):
        continue
    for m in APP_REF.finditer(p2.text):
        key = (m.group(1), int(m.group(2)))
        refs[(key, int(m.group(3)))] += 1
        if key not in caps or int(m.group(3)) not in [n for n, _, _ in caps[key]]:
            bad.append(f'{m.group(0)}（段 {i}）')
print(f'  正文/附录内互引 {sum(refs.values())} 处'
      + (f'；悬空 {len(bad)} 处：' + '、'.join(sorted(set(bad))[:6]) if bad else '；悬空 0'))
