# -*- coding: utf-8 -*-
"""第1章口径核对（S7）：11 项
用法：/tmp/venv/bin/python 第1章口径核对.py <合稿.docx>
"""
import re, sys, pathlib
from docx import Document

ROOT = pathlib.Path(__file__).resolve().parents[2]
DOCX = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / '博士学位论文完整手稿_第1章口径_20261219.docx'
doc = Document(str(DOCX))
ps = doc.paragraphs
h1 = [(i, p.text.strip()) for i, p in enumerate(ps) if p.style.name == 'Heading 1']
i1 = next(i for i, t in h1 if t.startswith('第1章'))
i2 = next(i for i, t in h1 if t.startswith('第2章'))
ch1 = ps[i1:i2]
body = '\n'.join(p.text for p in ch1)
iref = next(i for i, t in h1 if t.strip() == '参考文献')
nref = next(k for k in range(iref + 1, len(ps)) if ps[k].style.name.startswith('Heading'))
bib = '\n'.join(p.text for p in ps[iref + 1:nref]).lower()

ok = fail = 0


def check(tag, cond, detail=''):
    global ok, fail
    if cond:
        ok += 1
        print(f'  ✓ {tag}' + (f'（{detail}）' if detail else ''))
    else:
        fail += 1
        print(f'  ✗ {tag}' + (f'（{detail}）' if detail else ''))


# 1 引注处数
RX = re.compile(r'[（(]([^（）()]{0,90}?)((?:19|20)\d\d[a-z]?)([^（）()]{0,25})[）)]')
ncit = len(RX.findall(body))
check('1 第1章引注处数 ≥ 50', ncit >= 50, f'现 {ncit} 处')

# 2 新增引注落位
need = ['Ouyang, 2014', 'Laskowski et al., 2021', 'Dagdelen et al., 2024', 'Bai et al., 2025',
        'IEEE, 2022', 'Widén et al., 2009', 'Muratori et al., 2013', 'Torriti, 2014',
        'Do et al., 2023', 'Flores et al., 2023', 'ORNL, 2026', 'Vosoughkhosravi et al., 2023']
miss = [n for n in need if n not in body]
check('2 新增引注全部落位', not miss, '缺: ' + '; '.join(miss) if miss else '12 类均已出现')

# 3 著者—年后缀
tab = '\n'.join(c.text for t in doc.tables[:6] for r in t.rows for c in r.cells)
check('3 表1-1 与正文同年同作者后缀',
      'Panteli et al.（2017a）' in tab and 'Wang C et al.（2018b）' in tab
      and 'Wang C et al.（2018）' not in tab and 'Panteli et al.（2017）' not in tab
      and 'Wang C et al.（2018b）进行了变工况' in body)

# 4 知识库界定
check('4 1.2.2 知识库/数据库/知识图谱界定句', '其数据库与知识图谱两层实现见第2章' in body)

# 5 1.5 第2章题名口径
check('5 1.5 使用第2章题名措辞', '构建数据库与知识图谱（下称知识库）' in body)

# 6 三问↔四答
check('6 1.3.1 三问与 7.1 四答对齐', '对应第7章结论的第（3）条' in body)

# 7 三接口↔五章
check('7 1.6 三接口与五章映射', '第2章提供知识支撑，第5章提供适用性检验' in body)

# 8 区域案例与可迁移性小节
check('8 1.2.5 区域案例与可迁移性段', '区域案例与可迁移性。区域尺度的应用需回答两个问题' in body)

# 9 不提前报后续章结果
later = ['62.267', '58,954', '11,203', '3,810', '605', '93.5%', '99.0%', '1,535.46', '1,827.66']
hit = [x for x in later if x in body]
check('9 第1章不含后续章结果数值', not hit, '出现: ' + '; '.join(hit) if hit else '无')

# 10 体例残留
check('10 无方括号数字引注、无半角「水-电」',
      not re.search(r'\[\d+[,\d–\-]*\]', body) and '水-电' not in body)

# 11 引注无悬空（按姓氏粗筛）
def head_name(s):
    s = re.sub(r'^(国内|国外|见|如|参见|另见)', '', s.strip())
    s = re.split(r'[和&，,、(（]', s)[0].strip()
    m = re.match(r'^([A-Za-z\u00c0-\u024f\-]+)', s)
    if m:
        return m.group(1).lower()
    m = re.match(r'^([\u4e00-\u9fff]{2,4})', s)
    return m.group(1).rstrip('等') if m else ''


names = set()
for m in RX.finditer(body):
    g = m.group(1).strip()
    nm = head_name(g)
    if not nm:
        pre = body[max(0, m.start() - 40):m.start()]
        nm = head_name(re.split(r'[，。；]', pre)[-1])
    if nm:
        names.add(nm)
missing = [n for n in sorted(names) if n not in bib]
check('11 引注姓氏均在书目中', not missing, f'{len(names)} 个姓氏；缺 {missing if missing else "无"}')

print(f'\n汇总：OK {ok}、不符 {fail}')
sys.exit(1 if fail else 0)
