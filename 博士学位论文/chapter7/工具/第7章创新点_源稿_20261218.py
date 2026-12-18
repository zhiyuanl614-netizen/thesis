# -*- coding: utf-8 -*-
"""第7章补「论文创新点」一节并重排小节（2026-12-18）

规范要求：研究结论与展望一般包括**主要结论、论文创新点、问题与展望**三部分。
现稿第7章为 7.1 主要研究结论 / 7.2 研究不足 / 7.3 未来研究展望，缺"论文创新点"。

本脚本：
  1. 新增 7.2 论文创新点（三条，与 1.4 节、中文摘要逐条同文，各附成立边界）；
  2. 原 7.2 研究不足 → 7.3；原 7.3 未来研究展望 → 7.4。

幂等：已存在「7.2 论文创新点」则跳过新增；已重编号则跳过改名。默认干跑，`--write` 落盘并备份。

用法：python 第7章创新点_源稿_20261218.py [--write]
"""
import sys, copy, shutil, pathlib
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

ROOT = pathlib.Path(__file__).resolve().parents[2]
CH7 = ROOT / 'chapter7/手稿/第7章_结论与展望.docx'
BAK = ROOT / 'chapter7/工具/同步前备份_第7章创新点_20261218'
WRITE = '--write' in sys.argv
LOG = []

LEAD = ('本节按 1.4 节所列三条创新点归纳本文的学术贡献，并标注各自成立的范围。三条均以第3—6章的模型内'
        '证据为限，不构成工程有效性的外部验证。')

ITEMS = [
    ('显式构建由补水扰动到网侧缺供的级联接口。',
     ' 区别于由水量约束直接折减机组可用容量的表示，本文将存水与冷端热响应分开计算，并将水量边界、保护退出和'
     '网侧负荷重新分配纳入同一事件链。创新重点是将补水—冷端—网端的跨层传导过程显式化，使机组何时退出与系统'
     '缺供如何消退可以分开解释；该接口的可解释性来自机理表达与算例设定，数值参数与保护判据仍待场站记录标定。'),
    ('利用信息传递与物理影响发展的时间差构造预警驱动调度。',
     ' 用到达可用水边界前的时间来界定水量支撑的调整窗口，将预警与剩余水量约束下的出力调整相连接；在相同扰动'
     '和评价条件下区分单次计划与滚动调整，并报告调度尚可启动、执行过晚及低阈值正出力代价等情形。这一贡献不把'
     '告警时间差直接等同于实际可执行性，准稳态调度结果亦不足以判断机组能否在该出力区间稳定运行。'),
    ('在同一扰动和策略对照下连接供电损失与居民活动中断。',
     ' 将区域网络缺供轨迹转换为分钟尺度的分配输入，结合时间利用结构估计中断人数与时长，比较其与未供电量对同一'
     '策略的评价差异。贡献在于揭示 ENS 与活动中断指标的策略评价差异，并检验去重人数和人均中断时长对居民分配'
     '顺序的敏感性，而不是预测具体用户停电；该结论成立的前提是本文给定的削减优先级与钟点加权设定。'),
]


def paras(doc):
    return [Paragraph(el, doc) for el in doc.element.body.iter(qn('w:p'))]


def no_break(p):
    for br in p._p.xpath('.//w:br | .//w:cr'):
        br.getparent().remove(br)


def main():
    doc = Document(CH7)
    ps = doc.paragraphs

    def heading(prefix):
        for p in ps:
            if p.style.name.startswith('Heading') and p.text.strip().startswith(prefix):
                return p
        return None

    # ---- 1 重编号（自下而上，避免前缀冲突）
    h_old_73 = heading('7.3')
    if h_old_73 is not None and '未来研究展望' in h_old_73.text:
        for r in h_old_73.runs:
            r.text = r.text.replace('7.3', '7.4', 1)
        LOG.append(('重编号', '7.3 未来研究展望 → 7.4 未来研究展望'))
    else:
        LOG.append(('重编号', '7.3 未来研究展望 已是 7.4 或未找到，跳过'))

    h_old_72 = heading('7.2')
    if h_old_72 is not None and '研究不足' in h_old_72.text:
        for r in h_old_72.runs:
            r.text = r.text.replace('7.2', '7.3', 1)
        LOG.append(('重编号', '7.2 研究不足 → 7.3 研究不足'))
    else:
        LOG.append(('重编号', '7.2 研究不足 已改名或未找到，跳过'))

    # ---- 2 新增 7.2 论文创新点
    if any(p.text.strip().startswith('7.2') and '论文创新点' in p.text for p in doc.paragraphs):
        LOG.append(('7.2 论文创新点', '已存在，跳过'))
    else:
        h73 = heading('7.3')                      # 现在的"研究不足"标题
        if h73 is None:
            LOG.append(('7.2 论文创新点', '未找到 7.3 锚点，跳过'))
        else:
            h1 = heading('7.1')
            # 2.1 新标题：复制 7.1 标题段格式
            el = copy.deepcopy(h1._p)
            h73._p.addprevious(el)
            hp = Paragraph(el, h73._parent)
            for r in hp.runs[1:]:
                r._r.getparent().remove(r._r)
            hp.runs[0].text = '7.2 论文创新点'
            no_break(hp)

            # 2.2 正文段：以 7.3 节第 2 个条目段（三分结构：序号 / 加粗题句 / 正文）为模板
            items = [p for p in paras(doc) if p.style.name == 'Normal' and len(p.runs) == 3
                     and p.runs[1].font.bold and p.text.strip().startswith('（')]
            tpl = items[0] if items else None
            if tpl is None:
                LOG.append(('7.2 论文创新点', '未找到条目段模板，请人工处理'))
            else:
                anchor = hp
                # 引导段
                el2 = copy.deepcopy(tpl._p)
                anchor._p.addnext(el2)
                lp = Paragraph(el2, anchor._parent)
                lp.runs[0].text = ''
                lp.runs[1].text = ''
                lp.runs[2].text = LEAD
                anchor = lp
                # 三条
                for k, (head, body) in enumerate(ITEMS, 1):
                    el3 = copy.deepcopy(tpl._p)
                    anchor._p.addnext(el3)
                    ip = Paragraph(el3, anchor._parent)
                    ip.runs[0].text = f'（{k}）'
                    ip.runs[1].text = head
                    ip.runs[2].text = body
                    for br in ip._p.xpath('.//w:br | .//w:cr'):
                        br.getparent().remove(br)
                    anchor = ip
                LOG.append(('7.2 论文创新点', '新增 1 节：引导段 + 3 条（与 1.4、摘要同文）'))

    print('=== 改动明细 ===')
    n = 0
    for tag, msg in LOG:
        print(f'  [{tag}] {msg}')
        if '跳过' not in msg and '未找到' not in msg:
            n += 1
    print(f'合计实际改动 {n} 处；模式={"写入" if WRITE else "干跑（加 --write 落盘）"}')
    if WRITE and n:
        BAK.mkdir(parents=True, exist_ok=True)
        bak = BAK / CH7.name
        if not bak.exists():
            shutil.copy2(CH7, bak)
        doc.save(CH7)
        print('已保存', CH7.relative_to(ROOT))


if __name__ == '__main__':
    main()
