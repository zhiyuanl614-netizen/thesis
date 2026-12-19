# -*- coding: utf-8 -*-
"""第6章口径核对（S6）：12 项
用法：/tmp/venv/bin/python 第6章口径核对.py <合稿.docx>
"""
import re, sys, pathlib
from docx import Document

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCX = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '博士学位论文完整手稿_第6章口径_20261219.docx'
ps = Document(str(DOCX)).paragraphs
h1 = [(i, p.text.strip()) for i, p in enumerate(ps) if p.style.name == 'Heading 1']


def chapter(name):
    idx = [i for i, t in h1 if t.startswith(name)]
    i0 = idx[0]
    i1 = next(i for i, t in h1 if i > i0)
    return ps[i0:i1]


ch6 = chapter('第6章')
ch7 = chapter('第7章')
front = ps[:next(i for i, t in h1 if t.startswith('第1章'))]
body6 = '\n'.join(p.text for p in ch6)
body7 = '\n'.join(p.text for p in ch7)
fronttxt = '\n'.join(p.text for p in front)
ok = fail = 0


def check(tag, cond, detail=''):
    global ok, fail
    if cond:
        ok += 1
        print(f'  ✓ {tag}' + (f'（{detail}）' if detail else ''))
    else:
        fail += 1
        print(f'  ✗ {tag}' + (f'（{detail}）' if detail else ''))


# 1 ENS 三位小数
n267 = body6.count('62.267')
nbad = len(re.findall(r'62\.27(?!\d)', body6))
check('1 ENS 三位小数（6.4.1、6.5.2 均为 62.267）', n267 >= 3 and nbad == 0,
      '62.267 ×%d，两位小数残留 %d' % (n267, nbad))

# 2 6.3.1 第5章定量接口
check('2 6.3.1 三策略未供电量接口句',
      '62.267、0.811 和 0.104 MWh' in body6, '三策略数值并列')

# 3 γ 交叉引用
check('3 γ 敏感性指向 6.4.7 节、无错位指向 6.3.1 节',
      '暴露比例敏感性处理（6.4.7 节）' in body6 and 'γ 在 0.8–1.25 之间变化（6.3.1 节）' not in body6)

# 4 6.3.5 敏感性清单
check('4 6.3.5 敏感性清单含 γ、日志样本与活动加权',
      '以下分析检验影响指标：居民分配系数 γ、日志样本与活动加权。' in body6)

# 5 6.4.1 单点钟衔接
check('5 6.4.1 单点钟示例与 6.4.3 期望值衔接句',
      '按 288 个钟点加权平均的期望值见 6.4.3 节' in body6)

# 6 6.4 导语数值口径
check('6 6.4 导语数值口径声明',
      '本章人数取整数，电量与功率保留三位小数，百分比保留一位小数。' in body6)

# 7 3.7.7 回指
n377 = body6.count('3.7.7')
check('7 第6章回指 3.7.7 核验层级', n377 == 1, '出现 %d 次' % n377)

# 8 创新点③ 自陈与 7.2(3) 逐字一致
quote = '在同一扰动与策略对照下连接供电损失与居民活动中断'
check('8 6.7 创新点③自陈（题句与 7.2 逐字一致）',
      quote in body6 and quote in body7, '题句两章一致')

# 9 符号表与附录编号一致
check('9 前置符号表指向附表3-10、无 附表A-10',
      '第6章详细符号见附表3-10' in fronttxt and '附表A-10' not in fronttxt)

# 10 附录 A.3 无内部指示语
appendix = ps[next(i for i, t in h1 if t.startswith('致')) :] if any(t.startswith('致') for _, t in h1) else []
alltxt = '\n'.join(p.text for p in ps)
check('10 附录 A.3 内部指示语已改写',
      '汇编学位论文时并入全文符号表' not in alltxt and '已列入本文前置的符号与缩略词说明' in alltxt)

# 11 残留检查
check('11 第6章无 PR 简称残留、无方括号数字引注',
      'PRS（PR）' not in body6 and not re.search(r'\[\d+[,\d–\-]*\]', body6))

# 12 结构计数
nfig = len(set(re.findall(r'图6-(\d+)', body6)))
ntab = len(set(re.findall(r'表6-(\d+)', body6)))
nfor = len(re.findall(r'[(（]6-\d+[)）]\s*$', body6, re.M))
han = sum(1 for ch in body6 if '一' <= ch <= '鿿')
check('12 第6章结构计数', nfig == 8 and ntab == 6 and nfor == 13,
      f'图 {nfig}、表 {ntab}、公式 {nfor}、汉字 {han}')

print(f'\n汇总：OK {ok}、不符 {fail}')
sys.exit(1 if fail else 0)
