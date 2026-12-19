# -*- coding: utf-8 -*-
"""创新点对账核对：三条创新点 ↔ 章节 ↔ 图表 ↔ 数值 的机器校验。

校验四件事：
1. 题句一致：三条创新点的核心题句在摘要、1.4、7.2 三处均逐字出现；
2. 图表在册：对账表引用的每个图号/表号在对应章节确有题注；
3. 数值在文：对账表声明的每个关键数值在对应章节正文中出现（并报告出现次数）；
4. 回指在章：创新点①②③是否在各章小结中被明确回指（缺回指时给出提示，不计为错误）。

用法：python 创新点对账核对.py
"""
import re
import pathlib
from docx import Document

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOC = ROOT / '博士学位论文完整手稿.docx'

# 三条题句（1.4 与 7.2 逐字一致的核心串）
THESES = {
    '①': '显式构建由补水扰动到网侧缺供的级联接口',
    '②': '利用信息传递与物理影响发展的时间差构造预警驱动调度',
    '③': '在同一扰动与策略对照下连接供电损失与居民活动中断',
}

# 对账表：创新点 → [(章, [图号...], [表号...], [数值...])]
TABLE = {
    '①': [(3, ['3-2', '3-5', '3-6', '3-7'], ['3-3', '3-4'],
           ['253.8', '2.42', '60.969', '39 min', '18.886', '79.7', '211.0'])],
    '②': [(4, ['4-2', '4-3', '4-4', '4-5'], ['4-2', '4-3', '4-4'],
           ['94.15%', '约零', '673 s', '2,321 s']),
          (3, ['3-8'], ['3-5'], ['50.8 min', '23.4 s'])],
    '③': [(6, ['6-2', '6-5', '6-8'], ['6-3', '6-5', '6-6'],
           ['58,954', '11,203', '24.8', '93.5%', '99.0%', '98.7%', '99.8%', '3.3–3.9', '第 164 位', '第 6 位']),
          (5, ['5-3'], ['5-3', '5-6'], ['62.267'])],
}


def load():
    ps = [p.text.strip() for p in Document(DOC).paragraphs]
    return ps


def chapter_range(ps):
    """返回 {章号: (起, 止)} 的正文段落下标。"""
    starts = {}
    for k, t in enumerate(ps):
        m = re.match(r'^第([1-7])章\u3000[^\t]{2,}$', t)
        if m and '\t' not in t:
            starts.setdefault(int(m[1]), k)
    keys = sorted(starts)
    out = {}
    for n, c in enumerate(keys):
        lo = starts[c]
        hi = starts[keys[n + 1]] if n + 1 < len(keys) else len(ps)
        out[c] = (lo, hi)
    return out


def main():
    ps = load()
    rng = chapter_range(ps)
    # 按标题定位各区段，避免段落编号随正文增句漂移
    def find(txt, start=0):
        return next(k for k, t in enumerate(ps) if k >= start and t.strip() == txt)

    head1 = find('第1章\u3000绪论')
    i14 = find('1.4\u3000主要创新点')
    i14_end = find('1.5\u3000章节安排')
    i72 = find('7.2\u3000论文创新点')
    i72_end = find('7.3\u3000研究不足')
    ok = bad = 0
    notes = []

    print('== 1. 题句一致（摘要 / 1.4 / 7.2）')
    for tag, s in THESES.items():
        hits = [k for k, t in enumerate(ps) if s in t]
        in_sum = any(k < head1 for k in hits)              # 摘要区（第1章正文之前）
        in_14 = any(i14 <= k <= i14_end for k in hits)     # 1.4 主要创新点
        in_72 = any(i72 <= k <= i72_end for k in hits)     # 7.2 论文创新点
        if in_sum and in_14 and in_72:
            ok += 1
            print('  ✓ 创新点{} 三处均含「{}…」'.format(tag, s[:14]))
        else:
            bad += 1
            print('  ✗ 创新点{} 缺：摘要 {} / 1.4 {} / 7.2 {}'.format(tag, in_sum, in_14, in_72))

    print('\n== 2-3. 图表在册、数值在文')
    for tag, rows in TABLE.items():
        for ch, figs, tabs, nums in rows:
            lo, hi = rng[ch]
            body = '\n'.join(ps[lo:hi])
            for ref in figs:
                cap = '图' + ref
                if re.search(r'^' + cap + r'\u3000', body, re.M) or cap + '　' in body:
                    ok += 1
                else:
                    bad += 1
                    print('  ✗ 创新点{}：第{}章缺图 {} 的题注'.format(tag, ch, ref))
            for ref in tabs:
                cap = '表' + ref
                if cap + '　' in body:
                    ok += 1
                else:
                    bad += 1
                    print('  ✗ 创新点{}：第{}章缺表 {} 的题注'.format(tag, ch, ref))
            for v in nums:
                c = body.count(v)
                if c:
                    ok += 1
                else:
                    bad += 1
                    print('  ✗ 创新点{}：第{}章正文未出现数值「{}」'.format(tag, ch, v))
            print('  · 创新点{} ← 第{}章：图{}／表{}／数值{} 项'.format(tag, ch, len(figs), len(tabs), len(nums)))

    print('\n== 4. 章节级回指（提示项，不计为错误）')
    for tag in THESES:
        hits = [k for k, t in enumerate(ps) if '创新点' + tag in t]
        where = sorted({next((c for c, (lo, hi) in rng.items() if lo <= k < hi), 0) for k in hits})
        if hits:
            print('  ✓ 创新点{}：第{}章小结有回指（段 {}）'.format(tag, '/'.join(map(str, where)), hits))
        else:
            print('  ! 创新点{}：无章节级回指句'.format(tag))
            notes.append(tag)

    print('\n== 5. 缺回指的章节')
    for ch in (3, 4, 5, 6):
        lo, hi = rng[ch]
        body = '\n'.join(ps[lo:hi])
        has = [tag for tag in THESES if '创新点' + tag in body]
        print('  第{}章：{}'.format(ch, '、'.join(has) if has else '（无）'))

    print('\n汇总：OK {}、不符 {}；回指缺口 {}'.format(ok, bad, '、'.join(notes) if notes else '无'))
    return 0 if bad == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
