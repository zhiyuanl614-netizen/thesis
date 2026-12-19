# -*- coding: utf-8 -*-
"""模板合规核对（2026-12-18）

依据：《中国科学院大学资源与环境学位评定分委员会研究生学位论文撰写具体要求》
（限学术型硕博研究生使用-资环分委员会论文撰写要求.doc；版式以同目录 word 模板为准）
逐项核对已合稿 docx 是否满足版式与结构要求。

用法：python 模板合规核对.py <合稿.docx>
输出：检查项 / 模板要求 / 现状 / 结论（OK / 不符 / 待作者）
"""
import re, sys, collections
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt

DOCX = sys.argv[1] if len(sys.argv) > 1 else '博士学位论文/博士学位论文完整手稿_模板合规_20261218.docx'
doc = Document(DOCX)
ps = doc.paragraphs
N = len(ps)
rows = []


def add(item, req, now, ok):
    rows.append((item, req, now, ok))


def sect_paras():
    return len(doc.sections)


# 1 页面设置
s0 = doc.sections[0]
ok = (abs(s0.page_width.cm - 21) < .1 and abs(s0.page_height.cm - 29.7) < .1 and
      abs(s0.top_margin.cm - 2.54) < .05 and abs(s0.bottom_margin.cm - 2.54) < .05 and
      abs(s0.left_margin.cm - 3.17) < .05 and abs(s0.right_margin.cm - 3.17) < .05 and
      abs(s0.header_distance.cm - 1.5) < .05)
add('纸张与页边距', 'A4；上下 2.54 cm、左右 3.17 cm；页眉页脚距边界 1.5 cm',
    f'{s0.page_width.cm:.1f}×{s0.page_height.cm:.1f} cm；{s0.top_margin.cm:.2f}/{s0.bottom_margin.cm:.2f}/'
    f'{s0.left_margin.cm:.2f}/{s0.right_margin.cm:.2f} cm；页眉 {s0.header_distance.cm:.2f} cm',
    'OK' if ok else '不符')

# 2 各部分另页右页 + 页码格式
parts = ['摘　要', 'Abstract', '目　录', '图目录', '符号与缩略词说明', '参考文献', '致谢']
start_odd, pg_fmt = [], []
for i, s in enumerate(doc.sections):
    se = s._sectPr
    pg = se.find(qn('w:pgNumType'))
    fmt = pg.get(qn('w:fmt')) if pg is not None else None
    pg_fmt.append(fmt)
    start_odd.append(str(s.start_type).split('.')[0])
front_roman = all(pg_fmt[i] == 'upperRoman' for i in range(1, 6))
body_dec = pg_fmt[6] == 'decimal'
odd_cnt = sum(1 for x in start_odd[1:] if x in ('ODD_PAGE', 'NEW_PAGE'))
add('分节与页码', '摘要起各部分另页右页（奇数页）开始；正文前大写罗马、正文起阿拉伯数字连续编',
    f'共 {len(doc.sections)} 节；前 5 节 Roman={"是" if front_roman else "否"}，第1章起 decimal={"是" if body_dec else "否"}',
    'OK' if (front_roman and body_dec) else '不符')

# 3 页眉
zh_title = '城市水-电信息物理系统机理模型构建与韧性优化研究'
en_title = 'Mechanism Model Construction'
hdr_ok = 0
for i, s in enumerate(doc.sections):
    h = s.header.paragraphs[0].text.strip()
    eh = s.even_page_header.paragraphs[0].text.strip()
    if i == 0:
        continue
    if (h and (eh.startswith(zh_title[:10]) or eh.startswith(en_title[:10]))):
        hdr_ok += 1
add('页眉', '奇数页：部分名/章名；偶数页：论文题目（英文摘要为英文题目）；居中',
    f'{hdr_ok}/{len(doc.sections)-1} 节符合（偶数页一律为论文题目）', 'OK' if hdr_ok >= len(doc.sections) - 2 else '不符')

# 4 页脚页码对齐
foot_ok = True
for i, s in enumerate(doc.sections):
    if i == 0:
        continue
    a1, a2 = s.footer.paragraphs[0].alignment, s.even_page_footer.paragraphs[0].alignment
    if i <= 5:
        foot_ok &= (str(a1).startswith('CENTER') and str(a2).startswith('CENTER'))
    else:
        foot_ok &= (str(a1).startswith('RIGHT') and str(a2).startswith('LEFT'))
add('页码位置', '正文前居中；正文起奇数页右下、偶数页左下',
    '全部节符合' if foot_ok else '存在不符', 'OK' if foot_ok else '不符')

# 5 前置标题格式
def fmt(p):
    r = p.runs[0] if p.runs else None
    f = p.paragraph_format
    ea = None
    if r is not None:
        rf = r._r.find(qn('w:rPr'))
        if rf is not None:
            rf2 = rf.find(qn('w:rFonts'))
            ea = rf2.get(qn('w:eastAsia')) if rf2 is not None else None
    return dict(ea=ea, sz=r.font.size.pt if r and r.font.size else None,
                bold=r.font.bold if r is not None else None,
                before=f.space_before.pt if f.space_before else None,
                after=f.space_after.pt if f.space_after else None,
                center=str(p.alignment).startswith('CENTER'))


bad = []
for p in ps:
    if p.text.strip() in ('摘　要', 'Abstract', '目　录', '图目录', '表目录', '符号与缩略词说明', '参考文献', '致谢', '作者简历及攻读学位期间发表的学术论文与其他相关学术成果') and p.style.name != 'toc 1':
        d = fmt(p)
        if not (d['center'] and (d['sz'] in (14.0, None)) and (d['bold'] in (True, None))):
            bad.append(p.text.strip())
add('前置/后置标题', '黑体四号加粗居中（段前24磅、段后18磅）',
    '全部符合' if not bad else f'不符：{bad}', 'OK' if not bad else '不符')

# 6 章标题
ch = [p for p in ps if p.style.name == 'Heading 1' and re.match(r'^第[1-7]章', p.text.strip())]
bad = [p.text.strip()[:12] for p in ch if not re.match(r'^第[1-7]章　', p.text.strip())]
zs = [p.text.strip() for p in ch]
add('章标题', '章序号与章名间空一个汉字符；黑体四号加粗居中',
    f'{len(ch)} 章；分隔符均为全角空格={"是" if not bad else "否"}' + (f'（不符：{bad}）' if bad else ''),
    'OK' if not bad and len(ch) == 7 else '不符')

# 7 正文样式
i0 = next((k for k, p in enumerate(ps) if p.text.strip() == '第1章　绪论'), 0)
i1 = next((k for k, p in enumerate(ps) if p.text.strip() == '参考文献'), N)
body = [p for p in ps[i0:i1] if p.style.name == 'Normal' and len(p.text.strip()) > 80
        and not p.text.strip().startswith(('注：', '关键词', 'Key Words'))]
sz = collections.Counter(round(r.font.size.pt, 1) for p in body for r in p.runs if r.font.size)
ind = collections.Counter(round(p.paragraph_format.first_line_indent.pt, 1) for p in body
                          if p.paragraph_format.first_line_indent)
add('正文', '宋体小四（12 pt）、1.25 倍行距、首行缩进 2 字符',
    f'字号分布 {dict(sz.most_common(3))}；首行缩进分布 {dict(ind.most_common(2))}',
    'OK' if sz.most_common(1)[0][0] == 12 and ind.most_common(1)[0][0] == 24 else '不符')

# 8 图题/表题
cap = [p for p in ps if p.style.name == 'Caption']
zh_cap = [p for p in cap if re.match(r'^[图表]\s?\d+-\d+', p.text.strip())]
en_cap = [p for p in cap if re.match(r'^(Figure|Table)\s+\d+-\d+', p.text.strip())]
bad = [p.text.strip()[:14] for p in cap if p.runs and (p.runs[0].font.size is None or round(p.runs[0].font.size.pt, 1) != 10.5)]
add('图题/表题', '中文题与英文题均五号（10.5 pt）加粗居中，中文段前6磅、英文段后12磅',
    f'中文题 {len(zh_cap)}、英文题 {len(en_cap)}；非 10.5 pt 的题注 {len(bad)} 条', 'OK' if not bad else '不符')

# 9 图注/表注
notes = [p for p in ps if p.text.strip().startswith(('注：', '注:'))]
b = [p for p in notes if not (p.runs and p.runs[0].text == '注' and p.runs[0].bold)]
li = collections.Counter(round(p.paragraph_format.left_indent.pt, 1) for p in notes if p.paragraph_format.left_indent)
add('图注/表注', '「注」字加粗，左缩进 2 个汉字符，续行缩进至「注」后',
    f'{len(notes)} 条；「注」加粗 {len(notes)-len(b)} 条；左缩进分布 {dict(li.most_common(2))}',
    'OK' if not b and li.most_common(1)[0][0] == 31.5 else '不符')

# 10 公式
eqs = [p for p in ps if p.style.name != 'Caption' and re.search(r'[（(]\s*\d+\s?[-－]\s?\d+\s*[）)]\s*$', p.text.strip())]
bad = []
for p in eqs:
    tabs = [(str(t.alignment).split('.')[-1].split(' ')[0], round(t.position.cm, 2)) for t in p.paragraph_format.tab_stops]
    if not any('CENTER' in a for a, _ in tabs) or not any('RIGHT' in a for a, _ in tabs):
        bad.append(p.text.strip()[:12])
add('公式', '表达式居中排，序号加圆括号右顶格，宋体五号',
    f'{len(eqs)} 个编号公式；缺中心/右制表位 {len(bad)} 个' + (f'（{bad[:3]}）' if bad else ''),
    'OK' if not bad else '不符')

# 11 三线表
def has_v(t):
    x = t._tbl.tblPr.xml
    seg = x.split('insideV')[1][:40] if 'insideV' in x else ''
    return 'nil' not in seg
nv = sum(1 for t in doc.tables if has_v(t))
add('三线表', '表格尽量用三线表，避免出现竖线', f'{len(doc.tables)} 个表，仍含竖线 {nv} 个', 'OK' if nv == 0 else '不符')

# 12 参考文献
i = next((k for k, p in enumerate(ps) if p.text.strip() == '参考文献'), None)
ents = [p.text.strip() for p in ps[i + 1:] if p.text.strip() and re.search(r'\[[A-Z/]+\]', p.text.strip())] if i else []
zh = [e for e in ents if re.match(r'^[\u4e00-\u9fff]', e)]
last_zh = max((k for k, e in enumerate(ents) if re.match(r'^[\u4e00-\u9fff]', e)), default=-1)
first_other = next((k for k, e in enumerate(ents) if not re.match(r'^[\u4e00-\u9fff]', e)), len(ents))
hang = collections.Counter(round(p.paragraph_format.first_line_indent.pt, 1) for p in ps[i + 1:] if p.text.strip().startswith(zh[0][:6]) if p.paragraph_format.first_line_indent) if i else {}
add('参考文献', '著者—出版年制；不排序号；先中文、后西文；续行缩进两个汉字符；列入目录',
    f'{len(ents)} 条（中文 {len(zh)} 条在前、西文 {len(ents)-len(zh)} 条在后，分块={"是" if last_zh < first_other else "否"}）',
    'OK' if ents and last_zh < first_other else '不符')

# 13 附录图表编号
APP_CAP = re.compile(r'^(附图|附表)\s*(\d+)\s*[-－]\s*(\d+)\s*([a-c])?[\s　]')
i_app = next((k for k, p in enumerate(ps) if re.match(r'^附录[一二三]', p.text.strip()) and p.style.name == 'Heading 1'), N)
caps = collections.defaultdict(list)
for p in ps[i_app:]:
    m = APP_CAP.match(p.text.strip())
    if m and p.style.name == 'Caption':
        caps[(m.group(1), int(m.group(2)))].append(m.group(3) + (m.group(4) or ''))
flat = '；'.join(f'{k[0]}{k[1]} {len(v)} 条' for k, v in sorted(caps.items()))
old_style = sum(1 for p in ps[i_app:] if re.match(r'^(图|表)\s*S|^附表\s*A', p.text.strip()))
add('附录图表编号', '参照正文编号方式，如附图1-1或附表1-1',
    f'{flat}；旧式编号残留 {old_style} 处', 'OK' if caps and old_style == 0 else '不符')


# 13b 结论章结构（规范：主要结论、论文创新点、问题与展望）
i7 = next((k for k, p in enumerate(ps) if p.style.name == 'Heading 1'
           and re.match(r'^第[1-7]章', p.text.strip()) and '结论' in p.text), None)
h2 = []
if i7 is not None:
    for p in ps[i7 + 1:]:
        if p.style.name == 'Heading 1':
            break
        if p.style.name == 'Heading 2':
            h2.append(p.text.strip())
has = dict(结论=any('结论' in x for x in h2),
           创新点=any('创新点' in x for x in h2),
           问题展望=any(('不足' in x or '问题' in x or '展望' in x) for x in h2))
add('结论章结构', '研究结论与展望包括主要结论、论文创新点、问题与展望三部分',
    f'第7章小节 {len(h2)} 个：' + '；'.join(h2) if h2 else '未找到第7章小节',
    'OK' if all(has.values()) else '不符')


# 16b 致谢标题（规范：二字间空一个汉字符位）
zy = [p.text.strip() for p in ps if p.style.name == 'Heading 1' and p.text.strip().startswith('致')]
add('致谢标题', '标题黑体四号加粗居中，「致谢」二字间空一个汉字符位',
    f'实际：{zy[0]!r}' if zy else '未找到致谢标题',
    'OK' if zy and zy[0] == '致　谢' else '不符')

# 16c 封面字段（规范：宋体四号加粗）
cov = [p for p in ps[:40] if re.match(r'^(作者姓名|指导教师|学位类别|学科专业|培养单位|提交年月)', p.text.strip())]
nbold = sum(1 for p in cov if p.runs and p.runs[0].font.bold)
add('封面字段', '作者姓名/指导教师/学位类别/学科专业/培养单位/完成日期：宋体四号加粗',
    f'{len(cov)} 行字段，加粗 {nbold} 行', 'OK' if cov and nbold == len(cov) else '不符')

# 16d 页码字体（规范：Times New Roman 小五）
bad_pg = []
for s_ in doc.sections[1:]:
    for foot in (s_.footer, s_.even_page_footer):
        for p_ in foot.paragraphs:
            if 'PAGE' not in p_._p.xml:
                continue
            for r_ in p_.runs:
                if 'PAGE' in r_._r.xml or True:
                    if (r_.font.name or '') != 'Times New Roman' or (r_.font.size and r_.font.size.pt != 9):
                        bad_pg.append((r_.font.name, r_.font.size.pt if r_.font.size else None))
add('页码字体', '页码 Times New Roman 体小五号',
    f'页脚 run 中非 TNR/9pt 的 {len(set(bad_pg))} 类' + (f'：{sorted(set(bad_pg))[:3]}' if bad_pg else ''),
    'OK' if not bad_pg else '不符')

# 16e 图表目录覆盖范围（模板示例含「附表1-1」）
toc_all = [p.text.strip() for p in ps if p.style.name.startswith('toc') or p.style.name.lower().startswith('table of fig')]
ntoc_f = sum(1 for t in toc_all if re.match(r'^(图|附图)', t))
ntoc_t = sum(1 for t in toc_all if re.match(r'^(表|附表)', t))
napp_f = sum(1 for p in ps if p.style.name == 'Caption' and re.match(r'^附图', p.text.strip()))
napp_t = sum(1 for p in ps if p.style.name == 'Caption' and re.match(r'^附表', p.text.strip()))
add('图表目录覆盖', '图表目录应含正文与附录的图、表（模板示例：附表1-1 ×××…………87）',
    f'图目录 {ntoc_f} 条、表目录 {ntoc_t} 条；附录题注 附图 {napp_f}、附表 {napp_t}',
    'OK' if napp_f and napp_t and ntoc_f >= napp_f + 30 and ntoc_t >= napp_t + 30 else '不符')

# 14 字数
han = sum(len(re.findall(r'[\u4e00-\u9fff]', ''.join(x.text or '' for x in p.iter(qn('w:t')))))
          for p in doc.element.body.iter(qn('w:p')))
add('正文字数', '博士学位论文正文一般不少于 5 万字', f'全稿汉字 {han:,}', 'OK' if han > 50000 else '不符')

# 15 摘要与关键词
ia = next((k for k, p in enumerate(ps) if p.text.strip() == '摘　要'), None)
if ia is not None:
    j = ia + 1
    zh_txt = []
    while j < N and not ps[j].text.strip().startswith('关键词'):
        zh_txt.append(ps[j].text); j += 1
    hz = sum(len(re.findall(r'[\u4e00-\u9fff]', t)) for t in zh_txt)
    kw = ps[j].text.strip() if j < N else ''
    n_kw = len([x for x in re.split('[，,、;；]', kw.split('：', 1)[-1]) if x.strip()])
    add('摘要与关键词', '摘要 1 500–3 000 字左右，关键词 3～6 个，另起一页、罗马页码',
        f'中文摘要 {hz} 汉字；关键词 {n_kw} 个', 'OK' if 1200 <= hz <= 3500 and 3 <= n_kw <= 6 else '不符')

print(f'\n模板合规核对：{DOCX}\n' + '=' * 108)
for item, req, now, ok in rows:
    print(f'[{ok}] {item}\n      要求：{req}\n      现状：{now}')
print('=' * 108)
print('汇总：' + '、'.join(f'{k} {sum(1 for r in rows if r[3]==k)}' for k in ('OK', '不符', '待作者')))
