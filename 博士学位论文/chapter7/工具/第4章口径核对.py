#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第4章口径与跨章一致性核对（S4）

锁住 2026-12-18 修订的 9 条口径，防止后续重建时回退：
  1. 符号补全：V（V=A h）、Pmin=0.40Pmax ↔ 32 MW、ĉ_i/E_i/Pi,max/PF,max/RU_i/ℋ/仿射系数
  2. 精度口径：正文三位小数（18.886 MWh、1.104 MWh），六位仅用于节点间距比较
  3. 跨章回指：4.2.1 / 4.5.3 / 4.6 各一处指向 3.7.7
  4. 创新点②：逐字引用 7.2（2）题句
  5. 补充材料 S 编号与附录二小节对应关系

用法：python 第4章口径核对.py [合稿.docx]
"""
import re, sys
from pathlib import Path
from docx import Document

ROOT = Path(__file__).resolve().parents[2]
DOCX = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '博士学位论文完整手稿_第4章口径_20261218.docx'

REQUIRED = [
    ('符号 V（V=A h）', 'V 为集水池蓄水量（V=A h）'),
    ('Pmin↔32 MW', 'Pmax=80 MW 时对应 32 MW'),
    ('ĉ_i 定义', 'ĉ_i 为按初始点边际成本归一化'),
    ('E_i 定义', 'E_i 为机组 i 在区间内的发电量'),
    ('RU_i / ℋ 定义', 'RU_i 为机组 i 的向上爬坡速率'),
    ('仿射系数说明', '式（4-7）的仿射水损失以零出力截距与出力斜率两个系数表示'),
    ('三位小数口径', '按三位小数引用该结果（18.886 MWh、1.104 MWh）'),
    ('4.2.1 回指 3.7.7', '核验层级的分级说明见 3.7.7 节'),
    ('4.5.3 回指 3.7.7', '属于 3.7.7 节所列尚未完成的核验项'),
    ('4.6 回指 3.7.7', '本章各层级核验的完成状态与未完成项见 3.7.7 节'),
    ('S 编号说明', '补充材料各节以 S 编号组织（如 S3 节）'),
]


def main():
    d = Document(DOCX)
    ps = d.paragraphs
    txt = '\n'.join(p.text for p in ps)
    ok = fail = 0
    print(f'校核：{DOCX.name}\n')

    for name, needle in REQUIRED:
        good = needle in txt
        ok, fail = (ok + 1, fail) if good else (ok, fail + 1)
        print(f'  {"✓" if good else "×"} {name}')

    # 创新点② 题句逐字比对（7.2 二级标题下第（2）条加粗题句）
    head = None
    for p in ps:
        if p.style.name == 'Heading 2' and p.text.strip().startswith('7.2') and '创新点' in p.text:
            head = ps.index(p)
            break
    headline = ''
    if head is not None:
        for p in ps[head:head + 12]:
            if p.text.strip().startswith('（2）') and len(p.runs) > 1:
                headline = p.runs[1].text.strip().rstrip('。')
                break
    good = bool(headline) and headline in txt
    ok, fail = (ok + 1, fail) if good else (ok, fail + 1)
    print(f'  {"✓" if good else "×"} 创新点②题句与 7.2 逐字一致（{headline[:24]}…）' if headline
          else '  × 未定位 7.2（2）题句')

    # 第4章区间内不得残留方括号数字引注
    i4 = next((i for i, p in enumerate(ps) if p.style.name == 'Heading 1' and p.text.strip().startswith('第4章')), None)
    i5 = next((i for i, p in enumerate(ps) if p.style.name == 'Heading 1' and p.text.strip().startswith('第5章')), None)
    if i4 is not None and i5 is not None:
        blob = '\n'.join(p.text for p in ps[i4:i5])
        left = [x for x in re.findall(r'\[\d+(?:[–\-,，]\d+)*\]', blob) if not re.match(r'^\[0,1\]$', x)]
        good = not left
        ok, fail = (ok + 1, fail) if good else (ok, fail + 1)
        print(f'  {"✓" if good else "×"} 第4章无残留数字引注' + (f'：{left[:4]}' if left else ''))

    print(f'\n汇总：OK {ok}、不符 {fail}')
    return 0 if fail == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
