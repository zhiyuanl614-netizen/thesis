# -*- coding: utf-8 -*-
"""S6 第6章修订（源稿）：C-1…C-8 + G-2
用法：/tmp/venv/bin/python 第6章修订_源稿_20261219.py [--dry|--write]
"""
import copy, sys, unicodedata
from docx import Document
from docx.oxml.ns import qn

WRITE = '--write' in sys.argv
CH6 = 'chapter6/report/Chapter6_CN.docx'
APP = 'chapter6/report/Chapter6_Appendix_CN.docx'

REPL = [
    # (文件, 旧串, 新串, 标签)
    (CH6, 'ENS 为 62.27 MWh', 'ENS 为 62.267 MWh', 'C-1a 6.4.1 ENS 三位小数'),
    (CH6, 'ENS 由 PRS 的 62.27 MWh 降至', 'ENS 由 PRS 的 62.267 MWh 降至', 'C-1b 6.5.2 ENS 三位小数'),
    (CH6, '第5章说明本案例的构建和参数。',
     '第5章说明本案例的构建和参数。同一情景下 PRS、SPD 与 DPD 的未供电量分别为 62.267、0.811 和 0.104 MWh，本章以这三条轨迹为输入，不重新求解调度。',
     'C-2 6.3.1 第5章定量接口'),
    (CH6, 'γ 在 0.8–1.25 之间变化（6.3.1 节）。',
     'γ 在 0.8–1.25 之间的取值作为暴露比例敏感性处理（6.4.7 节）。',
     'C-3 6.3.3 γ 交叉引用'),
    (CH6, '用于检验行为模型；以下分析检验影响指标。',
     '用于检验行为模型；以下分析检验影响指标：居民分配系数 γ、日志样本与活动加权。',
     'C-4 6.3.5 敏感性清单'),
    (CH6, '该情形打断 23,042 人·h 的活动，涉及 116,832 名居民。',
     '该情形打断 23,042 人·h 的活动，涉及 116,832 名居民。19:00 是单点钟示例，也是受影响人数最多的钟点之一；按 288 个钟点加权平均的期望值见 6.4.3 节。',
     'C-5 6.4.1 单点钟与期望值衔接'),
    (CH6, '6.4.7 节报告敏感性与稳健性。',
     '6.4.7 节报告敏感性与稳健性。本章人数取整数，电量与功率保留三位小数，百分比保留一位小数。',
     'C-6 6.4 导语数值口径'),
    (CH6, '配电网本身故障和实际馈线分配也不在本章范围。',
     '配电网本身故障和实际馈线分配也不在本章范围。冷端模板与保护模型的参数来源和核验层级见 3.7.7 节，本章不重复评估。',
     'C-7 6.6.4 回指 3.7.7'),
    (APP, '附表3-10 汇总第6章所用符号，汇编学位论文时并入全文符号表。',
     '附表3-10 汇总第6章所用符号；其中 ENS、AAT、PRS、SPD、DPD、γ、Tloss、Hint 与 D 已列入本文前置的符号与缩略词说明。',
     'G-2 附录 A.3 内部指示语改写'),
]

NEW67 = ('与全文创新点③「在同一扰动与策略对照下连接供电损失与居民活动中断」相对应，本章提供的证据是：'
         '把第5章的逐秒缺供轨迹在给定居民分配规则下换算为逐分钟的居民受影响比例，用经人口与电量校准的时间利用曲线'
         '确定每一分钟正在从事何种用电活动，从而在同一扰动、同一评价条件下同时得到活动被打断人数、被打断活动时长'
         '与相邻供电指标；据此显示未供电量下降 98.7% 时活动被打断人数只下降 93.5%，并检验去重人数与人均中断时长'
         '对分配顺序的敏感性。这些证据限于模型内的情景估计：γ 的取值、分配顺序与日志样本的不确定性按 6.3.5 和 '
         '6.4.7 节处理，历史停电只作量级一致性对照。')

def set_text(p, old, new):
    """单 run 内替换；跨 run 时改写首个匹配 run 并清空其余同名片段。"""
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return True
    # 跨 run：拼接定位
    joined = ''.join(r.text for r in p.runs)
    if old not in joined:
        return False
    new_joined = joined.replace(old, new)
    for r in p.runs[1:]:
        r.text = ''
    p.runs[0].text = new_joined
    return True

def append_sentence(p, sent):
    """在段末追加句子，复制末个 run 的字体属性。"""
    last = p.runs[-1]
    r = copy.deepcopy(last._element)
    r.text = sent
    last._element.addnext(r)

def main():
    docs = {}
    for f in (CH6, APP):
        docs[f] = Document(f)
    ok, fail = 0, 0
    for f, old, new, tag in REPL:
        hit = False
        for p in docs[f].paragraphs:
            if old in p.text:
                hit = set_text(p, old, new)
                break
        print(('  ✔ ' if hit else '  ✘ ') + tag)
        ok += hit; fail += (not hit)
    # C-8：6.7 小结末插入创新点③ 自陈段
    ps = docs[CH6].paragraphs
    third = next(p for p in ps if p.text.strip().startswith('（5）改变居民分配顺序后'))
    tail = next(p for p in ps if p.text.strip().startswith('日志重抽样与区域日志对照支持主要定性格局'))
    newp = copy.deepcopy(tail._element)
    for r in newp.findall(qn('w:r')):
        newp.remove(r)
    tail._element.addnext(newp)
    from docx.text.paragraph import Paragraph
    np = Paragraph(newp, tail._parent)
    r = copy.deepcopy(tail.runs[0]._element)
    r.text = NEW67
    np._element.append(r)
    print(f'  ✔ C-8 6.7 创新点③ 自陈（{len(NEW67)} 字）')
    ok += 1
    # 字数抽查
    txt = ''.join(p.text for p in docs[CH6].paragraphs)
    han = sum(1 for ch in txt if '一' <= ch <= '鿿')
    print(f'\n第6章汉字数（改后）：{han}')
    print(f'命中 {ok} / 未命中 {fail}')
    if WRITE:
        docs[CH6].save(CH6); docs[APP].save(APP)
        print('已写入源稿。')
    else:
        print('（干跑，未写入）')

main()
