# -*- coding: utf-8 -*-
"""附录图表编号与章标题分隔符规范化（源稿层，2026-12-18）

依据《资环分委员会研究生学位论文撰写具体要求》：
  ·「附录的图表参考正文的编号方式，如附图1-1或附表1-1」
    → 三处附录图表由 表S-1 / 表S1 / 附表A-1 三套写法统一为 附表n-m / 附图n-m
      （n 为附录序号，m 为该附录内顺序号；原有的 S-2b、S-2c 子号保留为 附表1-2b、附表1-2c）
  ·「章序号与章名间空一个汉字符」
    → 第1、4、6、7章标题中的半角空格改为全角空格（第2、3、5章原已正确）

映射
  附录一：表S-n → 附表1-n，图S-n → 附图1-n
  附录二：表Sn  → 附表2-n，图Sn  → 附图2-n（含「表 S1–S3」这类区间引用）
  附录三：附表A-n → 附表3-n
正文对附录图表的引用同步改写；附录内节号（S1…S13）不在模板规定范围内，保持原样。

用法：python 附录图表编号_源稿_20261218.py [--write]
默认干跑；--write 落盘，首次写盘前备份到 同步前备份_附录编号_20261218/。
"""
import re, sys, pathlib, shutil, collections
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

ROOT = pathlib.Path(__file__).resolve().parents[2]
BAK = pathlib.Path(__file__).resolve().parent / '同步前备份_附录编号_20261218'
WRITE = '--write' in sys.argv

APP1 = ['chapter3/手稿/第3章 城市水—电信息物理系统级联模型构建与仿真分析.docx',
        'chapter3/手稿/第三章_补充材料.docx']
APP2 = ['chapter4/手稿/第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究.docx',
        'chapter4/手稿/补充材料_第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究_IEEE30.docx']
APP3 = ['chapter6/report/Chapter6_CN.docx',
        'chapter6/report/Chapter6_Appendix_CN.docx']

TITLES = ['chapter1/手稿/第1章_绪论.docx',
          'chapter4/手稿/第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究.docx',
          'chapter6/report/Chapter6_CN.docx',
          'chapter7/手稿/第7章_结论与展望.docx']

# 附录一：连字符式（先处理区间，如 表S-1～S-5）
P1_RANGE = re.compile(r'表\s*S\s*-\s*(\d+)\s*[–—\-～~]\s*S?\s*-?\s*(\d+)')
P1_TAB = re.compile(r'附?表\s*S\s*-\s*(\d+)([a-c])?(?![A-Za-z0-9])')
P1_FIG = re.compile(r'附?图\s*S\s*-\s*(\d+)')
# 附录二：无连字符式（先处理区间）
P2_RANGE = re.compile(r'表\s*S\s*(\d+)\s*[–—\-～~]\s*S?\s*(\d+)')
P2_TAB = re.compile(r'附?表\s*S\s*(\d+)')
P2_FIG = re.compile(r'附?图\s*S\s*(\d+)')
# 附录三（先处理区间，如 附表A-1–A-9）
P3_RANGE = re.compile(r'附表\s*A\s*-?\s*(\d+)\s*[–—\-～~]\s*A?\s*-?\s*(\d+)')
P3_TAB = re.compile(r'附表\s*A\s*-?\s*(\d+)')

CAP_SEP = re.compile(r'^(附图|附表)\s*(\d+)\s*-\s*(\d+)([a-c])?[ \t　]{1,4}(?=\S)')
VERB = re.compile(r'^(?:附图|附表)\s*\d+\s*-\s*\d+[a-c]?[ \t　]*(汇总|记录|报告|给出|列出|说明)')
OPS = {}
for f in APP1:
    OPS[f] = [(P1_RANGE, lambda m: f'附表1-{m.group(1)}—1-{m.group(2)}'),
              (P1_TAB, lambda m: f'附表1-{m.group(1)}{m.group(2) or ""}'),
              (P1_FIG, lambda m: f'附图1-{m.group(1)}')]
for f in APP2:
    OPS[f] = [(P2_RANGE, lambda m: f'附表2-{m.group(1)}—2-{m.group(2)}'),
              (P2_TAB, lambda m: f'附表2-{m.group(1)}'),
              (P2_FIG, lambda m: f'附图2-{m.group(1)}')]
for f in APP3:
    OPS[f] = [(P3_RANGE, lambda m: f'附表3-{m.group(1)}—3-{m.group(2)}'),
              (P3_TAB, lambda m: f'附表3-{m.group(1)}')]


def diff_pairs(a, b):
    """列出两段文字的最小差异对（用于人工核对改号结果）。"""
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    j = 0
    while j < min(len(a) - i, len(b) - i) and a[len(a) - 1 - j] == b[len(b) - 1 - j]:
        j += 1
    return [(a[max(0, i - 8):len(a) - j + 8], b[max(0, i - 8):len(b) - j + 8])]


def paras(doc):
    return [Paragraph(el, doc) for el in doc.element.body.iter(qn('w:p'))]


def text(p):
    return ''.join(r.text or '' for r in p.runs)


def settext(p, s):
    runs = p.runs
    if not runs:
        p.add_run(s); return
    runs[0].text = s
    for r in runs[1:]:
        r.text = ''


def main():
    total = 0
    for rel in list(OPS) + TITLES:
        f = ROOT / rel
        if not f.exists():
            print('缺失', rel); continue
        doc = Document(str(f)); log = []
        ps = paras(doc)
        # 章标题分隔符
        if rel in TITLES and ps:
            t = text(ps[0])
            if re.match(r'^第[1-7]章 [^\s　]', t):
                settext(ps[0], re.sub(r'^(第[1-7]章) ', r'\1　', t, count=1))
                log.append(('章标题全角空格', t[:24], text(ps[0])[:24]))
        # 附录图表编号
        for p in ps:
            s = text(p)
            if not s.strip():
                continue
            new = s
            for rx, fn in OPS.get(rel, []):
                new = rx.sub(fn, new)
            if new != s:
                settext(p, new)
                for a, b in diff_pairs(s, new):
                    log.append(('附表/附图改号', a, b))
            s2 = text(p)
            internal = s2.count('。') > (1 if s2.endswith('。') else 0)
            if CAP_SEP.match(s2) and not VERB.match(s2) and not internal:
                new2 = CAP_SEP.sub(lambda m: f'{m.group(1)}{m.group(2)}-{m.group(3)}{m.group(4) or ""}　', s2, count=1)
                if new2 != s2:
                    settext(p, new2)
                    log.append(('附表/附图题注分隔符', s2[:26], new2[:26]))
        total += len(log)
        if log:
            print(f'\n=== {f.name}  {len(log)} 处')
            for k, a, b in log[:8]:
                print(f'  [{k}] {a!r} → {b!r}')
            if len(log) > 8:
                print(f'  …其余 {len(log)-8} 处同类')
        if WRITE and log:
            BAK.mkdir(parents=True, exist_ok=True)
            if not (BAK / f.name).exists():
                shutil.copy2(f, BAK / f.name)
            doc.save(str(f))
    print(f'\n合计 {total} 处；模式={"写入" if WRITE else "干跑（加 --write 落盘）"}')


main()
