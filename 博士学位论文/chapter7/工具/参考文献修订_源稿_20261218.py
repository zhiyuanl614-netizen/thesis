# -*- coding: utf-8 -*-
"""参考文献修订（源稿，2026-12-18）

依据《参考文献核验_20261218.md》中用户已同意的建议执行：
  D1  附录二自带 3 条参考文献并入总书目（真缺 2 条并入，DOE BMP#10 与已有条目重复故去重）
  D2  Lin 1994 → 由合稿补丁处理（页码与年份同形，源稿层级无法区分）
  D3  n.d. → 2026（网页/软件类按引用年标注，条目补引用日期）
  D5  第4章 50 条 Elsevier 体例 → GB/T 7714（另由 第4章文献体例转换.py 完成）

运行：python 参考文献修订_源稿_20261218.py [--write]
不带 --write 时只打印将做的改动，不写文件。
"""
import sys, copy, shutil, pathlib, re
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
BAK = HERE / '同步前备份_20261218'

CH1 = ROOT / 'chapter1/手稿/第1章_绪论.docx'
CH2 = ROOT / 'chapter2/02_关键文档/第2章_基于大语言模型的水-电级联数据库与知识图谱构建.docx'
CH3 = ROOT / 'chapter3/手稿/第3章 城市水—电信息物理系统级联模型构建与仿真分析.docx'
CH4 = ROOT / 'chapter4/手稿/第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究.docx'
CH4S = ROOT / 'chapter4/手稿/补充材料_第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究_IEEE30.docx'

LOG = []


def paras(doc):
    return [Paragraph(el, doc) for el in doc.element.body.iter(qn('w:p'))]


def replace(p, old, new):
    """在段落内跨 run 替换，返回替换次数（最多处理一处）"""
    runs = p.runs
    txt = ''.join(r.text or '' for r in runs)
    i = txt.find(old)
    if i < 0:
        return 0
    end = i + len(old)
    pos = 0
    for r in runs:
        t = r.text or ''
        s, e = pos, pos + len(t)
        pos = e
        if e <= i or s >= end:
            continue
        a, b = max(s, i) - s, min(e, end) - s
        r.text = t[:a] + (new if s <= i else '') + t[b:]
    return 1


def apply(doc, tag, old, new, expect=None):
    n = 0
    for p in paras(doc):
        while replace(p, old, new):
            n += 1
    LOG.append((tag, old[:48], n))
    if expect is not None and n != expect:
        LOG.append(('  !! 次数不符（预期 %d）' % expect, '', n))


def drop_paragraph(p):
    p._p.getparent().remove(p._p)


def main():
    write = '--write' in sys.argv

    # ---------- 第1章：ORNL 补引用日期 ----------
    d1 = Document(CH1)
    apply(d1, '第1章 ORNL 条目', 'EAGLE-I[DS/OL]. https://eagle-i.doe.gov/aviary.',
          'EAGLE-I[DS/OL]. 2026[2026-12-18]. https://eagle-i.doe.gov/aviary.', 1)
    apply(d1, '第1章 ORNL 引注', '（ORNL，EAGLE-I 数据库）', '（ORNL, 2026）', 1)

    # ---------- 第2章：Makropoulos 补年份 ----------
    d2 = Document(CH2)
    apply(d2, '第2章 Makropoulos 条目', 'Urban Water Journal, published online 2026-09-29.',
          'Urban Water Journal, 2026, published online 2026-09-29.', 1)

    # ---------- 第3章：网页/软件条目的 n.d. → 2026 ----------
    d3 = Document(CH3)
    apply(d3, '第3章 引注 KSB', '（KSB, n.d.）', '（KSB, 2026）', 2)
    apply(d3, '第3章 引注 Zimmerman', '（Zimmerman & Murillo-Sánchez, n.d.）',
          '（Zimmerman & Murillo-Sánchez, 2026）', 3)
    apply(d3, '第3章 引注 SciPy', '（SciPy Community, n.d.）', '（SciPy Community, 2026）', 1)
    apply(d3, '第3章 引注 GE', '（GE Energy, n.d.）', '（GE Energy, 2026）', 1)
    apply(d3, '第3章 引注 DOE', 'U.S. Department of Energy, n.d.', 'U.S. Department of Energy, 2026', 3)
    apply(d3, '第3章 条目 GE', 'GENe software suite[EB/OL]. [2026-12-06]',
          'GENe software suite[EB/OL]. 2026[2026-12-06]', 1)
    apply(d3, '第3章 条目 KSB', 'NPSH: Centrifugal Pump Lexicon[EB/OL]. [2026-12-06]',
          'NPSH: Centrifugal Pump Lexicon[EB/OL]. 2026[2026-12-06]', 1)
    apply(d3, '第3章 条目 SciPy', 'scipy.optimize.linprog (method=highs)[EB/OL]. [2026-12-06]',
          'scipy.optimize.linprog (method=highs)[EB/OL]. 2026[2026-12-06]', 1)
    apply(d3, '第3章 条目 Zimmerman 手册',
          'MATPOWER user’s manual: DC modeling, standard DC OPF and data file format[EB/OL]. [2026-12-06]',
          'MATPOWER user’s manual: DC modeling, standard DC OPF and data file format[EB/OL]. 2026[2026-12-06]', 1)

    # ---------- 第4章：补两条真缺文献 ----------
    d4 = Document(CH4)
    NEW = [
        'Electric Power Research Institute. Condenser in-leakage guideline[R]. Palo Alto, CA: '
        'Electric Power Research Institute, 2000. Report No.: TR-112819. '
        'https://restservice.epri.com/publicdownload/TR-112819/0/Product.',
        'Turchi C S, Akar S, Cath T, Vanneste J, Geza M. Use of low-temperature geothermal energy for '
        'desalination in the western United States[R]. Golden, CO: National Renewable Energy Laboratory, '
        '2015. Report No.: NREL/TP-5500-65277. DOI: https://doi.org/10.2172/1227955.',
    ]
    ps = paras(d4)
    mk = next(k for k, p in enumerate(ps)
              if re.fullmatch(r'(?:本章)?参考文献(?:（本章暂列）)?', p.text.strip()))
    tail = [p for p in ps[mk + 1:] if p.text.strip() and not p.text.strip().startswith('注：')]
    last = tail[-1]
    have = '\n'.join(p.text for p in tail)
    added = 0
    anchor = last._p
    for text in NEW:
        key = 'TR-112819' if 'TR-112819' in text else 'NREL/TP-5500-65277'
        if key in have:
            continue
        newp = copy.deepcopy(last._p)
        anchor.addnext(newp)
        anchor = newp
        np = Paragraph(newp, d4)
        for r in np.runs[1:]:
            r._r.getparent().remove(r._r)
        np.runs[0].text = text
        added += 1
    LOG.append(('第4章 追加条目', NEW[0][:24] + ' … / ' + NEW[1][:24] + ' …', added))

    # 体例转换会去掉条目开头的 [n]，而合稿脚本靠 [n] 建数字引注映射，故此处把序号补回（仅限参考文献区）。
    ps = paras(d4)
    mk = next(k for k, p in enumerate(ps)
              if re.fullmatch(r'(?:本章)?参考文献(?:（本章暂列）)?', p.text.strip()))
    n = 0
    for p in ps[mk + 1:]:
        t = p.text.strip()
        if not t or t.startswith('注：'):
            continue
        if 'TR-112819' in t or 'NREL/TP-5500-65277' in t:
            continue
        n += 1
        if re.match(r'^\[\d+\]', t):
            continue
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
        p.runs[0].text = f'[{n}] {t}'
    LOG.append(('第4章 条目补回序号', '[1] … [50]', n))

    # ---------- 附录二：删自带小表、改节标题与引注 ----------
    d4s = Document(CH4S)
    ps = paras(d4s)
    for p in ps:
        if p.text.strip() == '参考文献：':
            idx = ps.index(p)
            for q in ps[idx:idx + 4]:
                drop_paragraph(q)
            LOG.append(('附录二 删除自带小表', '参考文献：+3 条', 1))
            break
    apply(d4s, '附录二 节标题', 'S9. 核验、限制与参考文献', 'S9. 核验与限制', 1)
    apply(d4s, '附录二 说明句', '补充参考文献列于第 S9 节。',
          '本节引用的 Turchi et al.（2015）与 Electric Power Research Institute（2000）见全文参考文献表。', 1)
    apply(d4s, '附录二 说明句（措辞）',
          '补充引用的 Turchi et al.（2015）与 Electric Power Research Institute（2000）已并入全文参考文献表。',
          '本节引用的 Turchi et al.（2015）与 Electric Power Research Institute（2000）见全文参考文献表。', None)
    apply(d4s, '附录二 引注 DOE', '（U.S. DOE，无日期；Turchi et al., 2015）',
          '（U.S. Department of Energy, 2026; Turchi et al., 2015）', 1)

    for tag, sub, n in LOG:
        print(f'{tag:22} {n:2}  {sub}')
    print()
    if not write:
        print('（干跑，未写文件；加 --write 执行）')
        return
    BAK.mkdir(parents=True, exist_ok=True)
    for doc, path in ((d1, CH1), (d2, CH2), (d3, CH3), (d4, CH4), (d4s, CH4S)):
        target = BAK / path.name
        if not target.exists():
            shutil.copy2(path, target)
        doc.save(path)
        print('已写回', path.relative_to(ROOT))


if __name__ == '__main__':
    main()
