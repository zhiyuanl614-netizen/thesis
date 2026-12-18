# -*- coding: utf-8 -*-
"""第2章定位与跨章口径补丁（2026-12-18）

作者对第2章的定位定稿：**知识基础章**，承担"从原始知识到结构化知识"的转化，
围绕"数据 → 提取 → 融合 → 建图 → 评估"方法链构建知识图谱，形成支撑全文的知识底座。

本脚本把该定位落到源稿，并统一第1、3章对第2章的引用口径（原稿两处与事实相反）。
全部改动幂等：已存在目标文本则跳过。默认干跑，`--write` 落盘并先备份。

用法：python 第2章定位与跨章口径_源稿_20261218.py [--write]
"""
import sys, shutil, pathlib
from docx import Document
from docx.oxml.ns import qn

ROOT = pathlib.Path(__file__).resolve().parents[2]
CH1 = ROOT / 'chapter1/手稿/第1章_绪论.docx'
CH2 = ROOT / 'chapter2/02_关键文档/第2章_基于大语言模型的水-电级联数据库与知识图谱构建.docx'
CH3 = ROOT / 'chapter3/手稿/第3章 城市水—电信息物理系统级联模型构建与仿真分析.docx'
BAK = ROOT / 'chapter7/工具/同步前备份_第2章定位_20261218'
WRITE = '--write' in sys.argv
LOG = []

# ---------------------------------------------------------------- 文本工具
def para_text(p):
    return ''.join(t.text or '' for t in p._p.iter(qn('w:t')))

def set_para_text(p, text):
    """整段改写：保留首个 run 的格式，清空其余 run。"""
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    # 段落内可能残留 w:br / w:tab（源稿第2章标题含软换行）
    for br in p._p.xpath('.//w:br | .//w:cr'):
        br.getparent().remove(br)

def replace_in_para(p, old, new):
    """段内子串替换：优先在单个 run 内完成，避免破坏引注/斜体格式。"""
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new, 1)
            return True
    # 跨 run 情形：合并、改写、写回首 run
    joined = ''.join(r.text for r in p.runs)
    if old not in joined:
        return False
    set_para_text(p, joined.replace(old, new, 1))
    return True

def new_para_like(anchor, text):
    """按 anchor 段落复制格式，插入到 anchor 之后。"""
    import copy
    el = copy.deepcopy(anchor._p)
    anchor._p.addnext(el)
    from docx.text.paragraph import Paragraph
    p = Paragraph(el, anchor._parent)
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    if p.runs:
        p.runs[0].text = text
        for br in p._p.xpath('.//w:br | .//w:cr'):
            br.getparent().remove(br)
    else:
        p.add_run(text)
    return p


def insert_body_para(ref_para, template_para, text, before=False):
    """以 template_para（正文段）为格式模板，在 ref_para 前/后插入一个正文段。"""
    import copy
    from docx.text.paragraph import Paragraph
    el = copy.deepcopy(template_para._p)
    if before:
        ref_para._p.addprevious(el)
    else:
        ref_para._p.addnext(el)
    p = Paragraph(el, ref_para._parent)
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    if p.runs:
        p.runs[0].text = text
        for br in p._p.xpath('.//w:br | .//w:cr'):
            br.getparent().remove(br)
    else:
        p.add_run(text)
    return p

def first_body_para(doc):
    for x in doc.paragraphs:
        if x.style.name == 'Normal' and len(x.text.strip()) > 40 and x.runs:
            return x
    return doc.paragraphs[0]


def fix_cn_quotes(p):
    """把 ASCII 双引号按出现顺序改为中文引号“”。仅用于本脚本新增的段落。"""
    joined=''.join(r.text for r in p.runs)
    if '"' not in joined: return False
    out=[]; open_=True
    for ch in joined:
        if ch=='"':
            out.append('“' if open_ else '”'); open_=not open_
        else:
            out.append(ch)
    set_para_text(p,''.join(out)); return True

def find(doc, prefix=None, contains=None, style=None, start=0):
    for i, p in enumerate(doc.paragraphs):
        if i < start:
            continue
        t = p.text.strip()
        ok = True
        if prefix is not None:
            ok = ok and t.startswith(prefix)
        if contains is not None:
            ok = ok and contains in t
        if style is not None:
            ok = ok and p.style.name == style
        if ok:
            return i, p
    return -1, None

# ---------------------------------------------------------------- 第2章
NEW_TITLE = '第2章\u3000基于大语言模型的水-电信息物理系统数据库与知识图谱构建'

MOTIVE = ('然而，这类系统的知识供给与建模需求并不匹配。水—电耦合涉及机组冷端、供水管网、变电与调度等多个专业环节，'
          '相关知识分散于学术文献、行业标准、设备手册与运行记录等多源资料中，体裁与术语口径各异：同一设施在不同文献中'
          '有不同称谓，同一关系在部分文献中被表述为物理连接、在另一些文献中表示功能依赖。依靠人工梳理既难以覆盖足够'
          '文献规模，也难以保证抽取口径在处理过程中前后一致，从而限制后续机理建模与韧性优化对系统认知的系统化要求。')

POSITION = ('据此，本章定位为全文的知识基础章，承担"从原始知识到结构化知识"的转化：引入大语言模型对领域文本执行受控'
            '结构化抽取，再经融合与建图形成可查询、可复用的水—电信息物理耦合知识图谱，并以解耦的二维评估体系报告其'
            '质量与边界。全章按"数据 → 提取 → 融合 → 建图 → 评估"的方法链组织：2.2.2 节建成多源语料与文本块库，'
            '2.2.3 节完成本体约束下的实体、关系与属性抽取，2.2.5 节执行 L1→L2 融合并向图存储落库，2.2.6 节给出评估'
            '方法，2.3 节报告图谱结构、五类主题视图与抽取质量。本章交付的不是一张可直接等同于现实系统的网络，而是'
            '按任务组织、可追溯且带支撑等级的知识视图（表2-11）。')

CHAIN = ('本节按"数据—提取—融合—建图—评估"的方法链展开：2.2.2 节为数据，2.2.3 与 2.2.4 节为提取（含向量索引支撑），'
         '2.2.5 节为融合与建图落库，2.2.6 节为评估；语料统计、参数配置与判据分别见表2-1—表2-3。')

BASE_TAIL = ('该知识底座的一端是 10,477 份多源语料，另一端是可查询的图谱视图：前者保证来源可追溯，后者把分散表述转化为'
             '类型受控、方向可记的节点与边，可按章调用（表2-11）并在新增文献上增量更新。')

def patch_ch2(doc):
    # 1 章标题
    p = doc.paragraphs[0]
    old = para_text(p)
    if '水-电信息物理系统数据库与知识图谱构建' in old:
        LOG.append(('第2章 标题', '已是最新，跳过'))
    elif '基于大语言模型的' in old and '知识图谱构建' in old:
        set_para_text(p, NEW_TITLE)
        LOG.append(('第2章 标题', f"{old.replace(chr(10),'⏎')} → {NEW_TITLE}"))

    # 2 2.1 动机段：插在首段之后
    if any(MOTIVE[:20] in para_text(x) for x in doc.paragraphs):
        LOG.append(('2.1 动机段', '已存在，跳过'))
    else:
        i, anchor = find(doc, prefix='水—电系统是相互依赖的关键基础设施')
        if anchor is None:
            LOG.append(('2.1 动机段', '未找到首段锚点，跳过'))
        else:
            new_para_like(anchor, MOTIVE)
            LOG.append(('2.1 动机段', '新增 1 段（约 210 字）'))

    # 3 2.1 末：定位与法链总纲，插在 "2.2  数据与方法" 之前
    p22 = None
    for x in doc.paragraphs:
        if x.text.strip().startswith('2.2') and '数据与方法' in x.text:
            p22 = x
            break
    if any(POSITION[:20] in para_text(x) for x in doc.paragraphs):
        LOG.append(('2.1 定位总纲', '已存在，跳过'))
    elif p22 is not None:
        insert_body_para(p22, first_body_para(doc), POSITION, before=True)
        LOG.append(('2.1 定位总纲', '新增 1 段（约 230 字）'))

    # 4 2.2 首段：法链映射句
    if any(CHAIN[:14] in para_text(x) for x in doc.paragraphs):
        LOG.append(('2.2 法链映射句', '已存在，跳过'))
    elif p22 is not None:
        insert_body_para(p22, first_body_para(doc), CHAIN, before=False)
        LOG.append(('2.2 法链映射句', '新增 1 段（约 90 字）'))

    # 5 2.2.5 标题：知识融合与存储 → 知识融合与建图
    i, h225 = find(doc, contains='知识融合与存储')
    if h225 is None and any('2.2.5' in x.text and '知识融合与建图' in x.text for x in doc.paragraphs):
        LOG.append(('2.2.5 标题', '已是最新，跳过'))
    elif h225 is not None:
        set_para_text(h225, h225.text.replace('知识融合与存储', '知识融合与建图'))
        LOG.append(('2.2.5 标题', h225.text.strip()))

    # 6 2.3 首段：点明"建图完成后"
    i, p23 = find(doc, prefix='围绕本章研究目标，本节基于 248 份核心材料')
    if p23 is not None and not para_text(p23).startswith('建图与融合完成后'):
        replace_in_para(p23, '结果按“总体知识图谱', '建图与融合完成后，结果按“总体知识图谱')
        LOG.append(('2.3 首段', '补"建图与融合完成后"'))
    else:
        LOG.append(('2.3 首段', '已处理或未找到，跳过'))

    # 7 2.5 首段：知识底座两端
    i, p25h = find(doc, prefix='2.5', contains='本章小结')
    ok = False
    for x in doc.paragraphs:
        if '组成的知识底座。' in para_text(x):
            if BASE_TAIL[:18] in para_text(x):
                LOG.append(('2.5 首段', '已存在，跳过'))
                ok = True
                break
            replace_in_para(x, '组成的知识底座。', '组成的知识底座。' + BASE_TAIL)
            LOG.append(('2.5 首段', '补"知识底座两端"句（约 90 字）'))
            ok = True
            break
    if not ok:
        LOG.append(('2.5 首段', '未找到锚点，跳过'))

    # 8 新增段落的中文引号规范化
    q = 0
    for x in doc.paragraphs:
        if ('知识基础章' in para_text(x) or '方法链展开' in para_text(x)) and '"' in para_text(x):
            if fix_cn_quotes(x):
                q += 1
    LOG.append(('中文引号', f'规范化 {q} 段'))

# ---------------------------------------------------------------- 第3章
CH3_OLD1 = ('第2章提出水—电耦合知识组织与图谱核验方案，目前未形成可供本章调用的实证图谱。'
            '本章依据文献、物理约束和算例设定，将所选关系表达为可计算的状态变化与事件传导。')
CH3_NEW1 = ('第2章已在 248 份核心材料上完成受控抽取与图谱构建，其级联故障视图与冷却水回路（CHAIN-1）链路支撑'
            '可为本章的对象与关系选择提供结构参照；该参照只给出对象与关系线索，不给出函数形式、参数取值或响应时间。'
            '本章依据文献、物理约束和算例设定，将所选关系表达为可计算的状态变化与事件传导。')

CH3_OLD2 = '第2章提出的图谱核验可作为后续比照的方法，但当前图谱未作为本章建模依据或独立验证。'
CH3_NEW2 = ('本章的建模依据是文献、守恒约束与算例设定；第2章图谱用于对象范围与关系方向的比对，不充任模型参数来源，'
            '也不作为独立验证证据。')

# ---------------------------------------------------------------- 第1章
CH1_OLD = '本文第2章在同一知识库上组织五类主题视图'
CH1_NEW = '本文第2章为全文的知识基础章，在同一知识库上组织五类主题视图'

def patch_sentences(doc, pairs, tag):
    for old, new in pairs:
        done = any(new[:18] in para_text(x) for x in doc.paragraphs)
        if done:
            LOG.append((tag, '已存在，跳过'))
            continue
        hit = False
        for p in doc.paragraphs:
            if old[:24] in para_text(p):
                if replace_in_para(p, old, new):
                    LOG.append((tag, new[:34] + '…'))
                    hit = True
                break
        if not hit:
            LOG.append((tag, '未命中：' + old[:24]))

# ---------------------------------------------------------------- 主流程
def main():
    plan = [(CH2, '第2章', patch_ch2),
            (CH3, '第3章', lambda d: patch_sentences(d, [(CH3_OLD1, CH3_NEW1), (CH3_OLD2, CH3_NEW2)], '第3章口径')),
            (CH1, '第1章', lambda d: patch_sentences(d, [(CH1_OLD, CH1_NEW)], '第1章口径'))]
    docs = {}
    for path, tag, fn in plan:
        d = Document(path)
        fn(d)
        docs[path] = d
    print('=== 改动明细 ===')
    n = 0
    for tag, msg in LOG:
        print(f'  [{tag}] {msg}')
        if '跳过' not in msg and '未命中' not in msg and '未找到' not in msg:
            n += 1
    print(f'合计实际改动 {n} 处；模式={"写入" if WRITE else "干跑（加 --write 落盘）"}')
    if not WRITE:
        return
    BAK.mkdir(parents=True, exist_ok=True)
    for path, d in docs.items():
        bak = BAK / path.name
        if not bak.exists():
            shutil.copy2(path, bak)
        d.save(path)
        print('已保存', path.relative_to(ROOT))

if __name__ == '__main__':
    main()
