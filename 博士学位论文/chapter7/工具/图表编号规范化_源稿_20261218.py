# -*- coding: utf-8 -*-
"""图表编号与题注规范化（源稿层，2026-12-18）

P0-2 首轮核对发现的全卷体例不一致，逐项在本脚本里确定并只在源稿改一次；
合稿脚本按源稿文字重排题注样式并生成 TC 域，因此改源稿即可同时修好
正文引用、题注和图目录/表目录。

  N1  「图 2-1」「表 3-4」→「图2-1」「表3-4」（图/表与章号之间不留空格）
  N2  「图2–1」「图2－1」→「图2-1」（编号内连接符统一为半角连字符）
  N3  题注编号后的分隔符统一为 1 个全角空格「　」
  N4  正文「图3-6 侧重」→「图3-6侧重」（正文编号后不留半角空格；题注不适用）
  N5  题名末尾多余句号删除；题注内「题名。说明」拆为题注 +「注：…」
      （第5章 图5-2、附录二 图 S1–S4，共 5 处）
  N6  补引 表3-4（第3章 18,000 s 累计 ENS 段）
  N8  「题注—注—英文题注」顺序改为「题注—英文题注—注」（第5章 图5-2）
  N9  「注：」段取消加粗（拆题注时深拷贝了题注的加粗属性）

说明句（编号后接「汇总/记录/报告/给出/列出/说明」）不是题注，本脚本不动它，
合稿脚本的题注判定亦按同一规则排除。

用法：python 图表编号规范化_源稿_20261218.py [--write]
默认干跑；--write 落盘，首次写盘前备份到 同步前备份_图表规范化_20261218/。
"""
import re, sys, pathlib, shutil, copy
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

ROOT = pathlib.Path(__file__).resolve().parents[2]
BAK = pathlib.Path(__file__).resolve().parent / '同步前备份_图表规范化_20261218'
WRITE = '--write' in sys.argv

FILES = [
    'chapter1/手稿/第1章_绪论.docx',
    'chapter2/02_关键文档/第2章_基于大语言模型的水-电级联数据库与知识图谱构建.docx',
    'chapter3/手稿/第3章 城市水—电信息物理系统级联模型构建与仿真分析.docx',
    'chapter3/手稿/第三章_补充材料.docx',
    'chapter4/手稿/第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究.docx',
    'chapter4/手稿/补充材料_第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究_IEEE30.docx',
    'chapter5/手稿/第5章.docx',
    'chapter6/report/Chapter6_CN.docx',
    'chapter6/report/Chapter6_Appendix_CN.docx',
    'chapter7/手稿/第7章_结论与展望.docx',
]

NUM = r'(?:[1-7]-\d+|[SA]-?\d+)'
R1 = re.compile(r'([图表])[ \t]+(?=[1-7](?:[-–—－]\s?\d))')                 # N1
R2 = re.compile(r'([图表])([1-7])[ \t]*[-–—－][ \t]*(\d+)')                  # N2
CAP = re.compile(r'^(附?[图表])\s*' + NUM + r'[ \t　]+(?=\S)')
VERB = re.compile(r'^(?:附?[图表])\s*' + NUM + r'[ \t　]*(汇总|记录|报告|给出|列出|说明)')
R3 = re.compile(r'^(附?[图表])\s*(' + NUM + r')[ \t　]+')                    # N3
R4 = re.compile(r'([图表](?:[1-7]-\d+))[ \t]+(?=[\u4e00-\u9fff（(])')          # N4

SPLIT = {
    '第5章.docx': ['图5-2　Shelby County案例被动冷端响应'],   # 原「图5-2  …。曲线…」
    '补充材料_第4章_早期预警驱动的水-电信息物理系统主动韧性优化研究_IEEE30.docx':
        ['图 S1  IEEE 30 节点系统共同预警状态下的规定卸载轨迹回放',
         '图 S2  共同 27,000 s 窗口内的单因素冷端敏感性',
         '图 S3  单次初次预警至控制启动延迟下的 ENS',
         '图 S4  以 60 s 优化节点间距表示 PRS、SPD 和 DPD 的发电轨迹'],
}
EXACT = {
    '第3章 城市水—电信息物理系统级联模型构建与仿真分析.docx': [
        ('18,000 s窗口内累计ENS为18.886 MWh。', '18,000 s窗口内累计ENS为18.886 MWh（表3-4）。')],
}


def win(a, b, w=14):
    """返回两段文字的最小差异窗口，便于人工核对。"""
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    j = 0
    while j < min(len(a) - i, len(b) - i) and a[len(a) - 1 - j] == b[len(b) - 1 - j]:
        j += 1
    return (a[max(0, i - w):len(a) - j + w], b[max(0, i - w):len(b) - j + w])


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


def norm_ws(s):
    return re.sub(r'[ \t　]+', '　', s)


def split_caption(p, prefix):
    """题注段「题名。说明」→ 题注 + 「注：说明」（分隔符空白差异不影响匹配）"""
    s = text(p)
    if not norm_ws(s).startswith(norm_ws(prefix)) or '。' not in s[:-1]:
        return None
    head, _, rest = s.partition('。')
    q = Paragraph(copy.deepcopy(p._p), p._parent)
    p._p.addnext(q._p)
    settext(p, head)
    settext(q, '注：' + rest.strip())
    q.style = 'Normal'      # 与同稿既有「注：」段一致（第5章、附录二均为 Normal）
    return head, rest.strip()


def move_note_after_en(doc):
    """注段夹在中文题注与英文题注之间时，移到英文题注之后（与全稿体例一致）。"""
    ps = paras(doc); moved = []
    for i in range(1, len(ps) - 1):
        t = text(ps[i]).strip()
        if not t.startswith('注：'):
            continue
        prev, nxt = text(ps[i - 1]).strip(), text(ps[i + 1]).strip()
        if re.match(r'^(?:图|表)\s?\d+-\d+[\s　]', prev) and re.match(r'^(?:Figure|Table)\s+\d+-\d+', nxt):
            el = ps[i]._p
            el.getparent().remove(el)
            ps[i + 1]._p.addnext(el)
            moved.append((prev[:26], nxt[:26]))
    return moved


def main():
    total, out = 0, []
    for rel in FILES:
        f = ROOT / rel
        if not f.exists():
            print('缺失', rel); continue
        doc = Document(str(f)); log = []
        for p in paras(doc):
            s = text(p).strip()
            if not s or p._p.xpath('.//m:oMath'):
                continue
            name = f.name
            # N6 精确补引
            for old, new in EXACT.get(name, []):
                if old in s and new not in s:
                    settext(p, text(p).replace(old, new)); log.append(('N6 补引', old, new)); s = text(p)
            # 题注判定：编号后有分隔符、不是说明句、句内无句号（句内有句号的是正文句子）
            splits = SPLIT.get(name, [])
            internal = s.count('。') > (1 if s.endswith('。') else 0)
            is_cap = bool(CAP.match(s)) and not VERB.match(s)
            if is_cap and internal and not any(norm_ws(s).startswith(norm_ws(pre)) for pre in splits):
                is_cap = False
            # N5 拆分
            if is_cap:
                for pre in splits:
                    if norm_ws(s).startswith(norm_ws(pre)):
                        r = split_caption(p, pre)
                        if r:
                            log.append(('N5 拆分题注', r[0][:40] + '。' + r[1][:30], r[0][:40] + '  ||  注：' + r[1][:24]))
                        s = text(p); break
            # N1/N2
            for tag, pat, rep in (('N1 图/表与章号去空格', R1, r'\1'), ('N2 连接符规范化', R2, r'\1\2-\3')):
                before = text(p); new = pat.sub(rep, before)
                if new != before:
                    settext(p, new); log.append((tag,) + win(before, new))
            # N3 题注分隔符 / N4 正文编号后空格
            s = text(p).strip()
            if is_cap:
                before = text(p); new = R3.sub(r'\1\2　', before, count=1)
                if new != before:
                    log.append(('N3 题注分隔符',) + win(before, new)); settext(p, new)
                s = text(p).strip()
                if s.endswith('。') and s.count('。') == 1:
                    settext(p, s[:-1]); log.append(('N5 删题名句号', s[-18:], s[:-1][-18:]))
            if s.startswith('注：') and any(r.font.bold for r in p.runs):
                for r in p.runs:
                    r.font.bold = False
                log.append(('N9 注段取消加粗', s[:30], ''))
            else:
                before = text(p); new = R4.sub(r'\1', before)
                if new != before:
                    settext(p, new); log.append(('N4 正文编号后去空格',) + win(before, new))
        moved = move_note_after_en(doc)
        if moved:
            print(f'\n=== {f.name}  N8 注段移序 {len(moved)} 处')
            for a, b in moved:
                print(f'  [N8 注段移到英文题注后] {a!r} / {b!r}')
            log.extend([('N8 注段移序', a, b) for a, b in moved])
        total += len(log)
        if log:
            out.append((name, log))
        if WRITE and log:
            BAK.mkdir(parents=True, exist_ok=True)
            if not (BAK / f.name).exists():      # 保留最初一次备份，重跑不覆盖
                shutil.copy2(f, BAK / f.name)
            doc.save(str(f))
    for name, log in out:
        print(f'\n=== {name}  {len(log)} 处')
        for k, a, b in log:
            print(f'  [{k}] {a!r} {b!r}')
    print(f'\n合计 {total} 处；模式={"写入" if WRITE else "干跑（加 --write 落盘）"}')


main()
