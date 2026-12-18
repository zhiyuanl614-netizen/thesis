#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成第三章配套补充材料：只读已存结果，不重跑仿真，不产生另一份完整正文。"""
from pathlib import Path
import json
import lzma
import os
import re
import unicodedata
import numpy as np
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

R = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get('CHAPTER3_SUPPLEMENT_OUTPUT', R / '手稿/第三章_补充材料.docx'))

def read(path):
    path = R / path
    return json.loads(lzma.open(path, 'rt').read()) if path.suffix == '.xz' else json.loads(path.read_text())

main = read('结果/IEEE30_DCOPF/ieee30_selected_run.json.xz')
pd = main['passive_dc']
tr = pd['trajectory']
closure = read('结果/冷端闭合核验.json')
ref = closure['reference']
info = read('结果/信息侧级联/信息侧仿真结果.json')
sensitivity = read('结果/冷端参数敏感性/汇总.json')['cases']['IEEE30']
mechanism = read('结果/水量缓冲_降载机制对照.json.xz')['cases']['IEEE30']
assert main['T_s'] == 18000 and len(sensitivity) == 14
assert info['config']['presentation'] == 'synchronous'
assert all(info['checks'].values())

doc = Document()
template = Document(R.parent / 'chapter1/规范与框架' / '限学术型硕博研究生使用-资环学科群论文word模板.docx')
source_section = template.sections[5]
for section in doc.sections:
    for attr in ['page_width', 'page_height', 'top_margin', 'bottom_margin', 'left_margin', 'right_margin']:
        setattr(section, attr, getattr(source_section, attr))
WIDTH = doc.sections[0].page_width - doc.sections[0].left_margin - doc.sections[0].right_margin
style = doc.styles['Normal']
style.font.name = 'Times New Roman'
style.font.size = Pt(12)
style.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), '宋体')
style.paragraph_format.line_spacing = 1.25


def set_run(run, size=12, bold=False, ea='宋体'):
    run.font.name = 'Times New Roman'
    run.font.size = Pt(size)
    run.font.color.rgb = RGBColor(0, 0, 0)
    run.bold = bold
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'), ea)


def academic_text(paragraph, text, size=10.5, bold=False):
    """Explicit SimSun CJK / Times runs; native Word superscripts avoid glyph fallback."""
    superscripts = dict(zip('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾', '0123456789+−=()'))
    # Keep a number and its unit together without changing the recorded value.
    prepared = str(text).replace('℃', '°C')
    prepared = re.sub(r'(?<=\d) (?=(?:MW|MWh|MJ|m(?:²|³)?|kPa|s|min|K|°C|Pmax)(?:\b|/))', '\u00a0', prepared)
    groups = []
    for char in prepared:
        superscript = char in superscripts
        glyph = superscripts.get(char, char)
        face = '宋体' if unicodedata.east_asian_width(glyph) in ('F', 'W') else 'Times New Roman'
        key = (face, superscript)
        if groups and groups[-1][0] == key:
            groups[-1] = (key, groups[-1][1]+glyph)
        else:
            groups.append((key, glyph))
    for (face, superscript), value in groups:
        run = paragraph.add_run(value)
        set_run(run, size, bold, face)
        if superscript:
            run.font.superscript = True


def para(text='', indent=True):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(24 if indent else 0)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.widow_control = True
    set_run(p.add_run(text))
    return p


def heading(text, level=1):
    p = doc.add_paragraph(style='Heading 1' if level == 1 else 'Heading 2')
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    set_run(p.add_run(text), 14 if level == 1 else 12, True, '黑体')
    return p


def caption(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.keep_together = True
    academic_text(p, text, bold=True)
    return p


def note(text):
    p = doc.add_paragraph()
    f = p.paragraph_format
    f.left_indent = Pt(21)
    f.first_line_indent = Pt(-21)
    f.space_before = Pt(6)
    f.space_after = Pt(6)
    f.keep_together = True
    ind = p._p.get_or_add_pPr().find(qn('w:ind'))
    ind.set(qn('w:leftChars'), '200')
    ind.set(qn('w:firstLineChars'), '0')
    ind.set(qn('w:hangingChars'), '200')
    academic_text(p, '注', bold=True)
    academic_text(p, '：' + text)
    return p


def table(headers, rows, widths, cap, note_text=None, *, numeric_cols=(),
          center_cols=(), merge_first_column=False, header_groups=None,
          nowrap_cols=()):
    """Editable three-line table: five-size type, semantic wrapping, fixed usable width."""
    caption(cap)
    header_count = 2 if header_groups else 1
    t = doc.add_table(rows=header_count + len(rows), cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    pr = t._tbl.tblPr
    tw = pr.find(qn('w:tblW'))
    tw.set(qn('w:type'), 'dxa')
    tw.set(qn('w:w'), str(round(WIDTH / 635)))
    # Three full-width rules only: top, last header row, bottom. No vertical grid.
    borders = OxmlElement('w:tblBorders')
    for edge in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        e = OxmlElement('w:' + edge)
        e.set(qn('w:val'), 'single' if edge in ['top', 'bottom'] else 'nil')
        e.set(qn('w:sz'), '12' if edge in ['top', 'bottom'] else '0')
        e.set(qn('w:color'), '000000')
        borders.append(e)
    old = pr.find(qn('w:tblBorders'))
    if old is not None:
        pr.remove(old)
    pr.append(borders)
    margins = OxmlElement('w:tblCellMar')
    for edge, value in [('top', 68), ('bottom', 68), ('left', 70), ('right', 70)]:
        item = OxmlElement('w:' + edge)
        item.set(qn('w:w'), str(value))
        item.set(qn('w:type'), 'dxa')
        margins.append(item)
    pr.append(margins)
    # Quantise in Word twips once, so table grid and cell widths agree exactly.
    total_twips = round(WIDTH / 635)
    scaled_twips = [round(total_twips*w/sum(widths)) for w in widths]
    scaled_twips[-1] = total_twips-sum(scaled_twips[:-1])
    scaled = [value*635 for value in scaled_twips]
    for col, width in zip(t.columns, scaled):
        col.width = width

    def fill(cell, value, column, header=False):
        cell.text = ''
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER if header or column in numeric_cols else WD_CELL_VERTICAL_ALIGNMENT.TOP
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if header or column in center_cols:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif column in numeric_cols:
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if re.fullmatch(r'[\d,.+−-]+', str(value)) else WD_ALIGN_PARAGRAPH.CENTER
        f = p.paragraph_format
        f.first_line_indent = Pt(0)
        f.space_before = Pt(0)
        f.space_after = Pt(0)
        f.line_spacing = 1.25
        f.keep_together = True
        f.keep_with_next = header
        academic_text(p, value, bold=header)
        if column in nowrap_cols and not header:
            cell._tc.get_or_add_tcPr().append(OxmlElement('w:noWrap'))
        return p

    for i, row in enumerate(t.rows):
        trpr = row._tr.get_or_add_trPr()
        trpr.append(OxmlElement('w:cantSplit'))
        if i < header_count:
            trpr.append(OxmlElement('w:tblHeader'))
        for j, cell in enumerate(row.cells):
            cell.width = scaled[j]
    if header_groups:
        for first, last, label in header_groups:
            cell = t.cell(0, first).merge(t.cell(0, last))
            fill(cell, label, first, True)
    for i, values in enumerate([headers]+rows, start=header_count-1):
        for j, value in enumerate(values):
            p = fill(t.cell(i, j), value, j, i < header_count)
            if i == header_count-1:
                cell_borders = OxmlElement('w:tcBorders')
                edge = OxmlElement('w:bottom')
                for name, value in [('val', 'single'), ('sz', '6'), ('color', '000000')]:
                    edge.set(qn('w:' + name), value)
                cell_borders.append(edge)
                t.cell(i, j)._tc.get_or_add_tcPr().append(cell_borders)
            if i == header_count+len(rows)-1 and note_text:
                p.paragraph_format.keep_with_next = True
    if merge_first_column:
        begin = 0
        while begin < len(rows):
            end = begin+1
            while end < len(rows) and rows[end][0] == rows[begin][0]:
                end += 1
            if end-begin > 1:
                cell = t.cell(begin+header_count, 0).merge(t.cell(end-1+header_count, 0))
                fill(cell, rows[begin][0], 0)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            begin = end
    if note_text:
        note(note_text)
    return t


p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
set_run(p.add_run('第三章  补充材料'), 16, True, '黑体')
para('本材料对应《第3章 城市水—电信息物理系统级联模型构建与仿真分析》，补充模型接口与证据边界、参数化、再调度与信息观测设定、单因素对照及实现核验。正文保留3.1—3.8节结构；本材料不构成另一份完整正文。全部结果来自已保存的IEEE 30节点算例，不新增工程标定或独立验证证据。', False)

heading('S1  模型状态、接口与证据边界')
para('冷端以补水流量为外部输入，以机组出力及保护退出事件连接电网；信息侧单向读取轨迹，不向物理过程下发控制。冷端模型对应正文式（3-1）—式（3-11），电网模型对应式（3-12）—式（3-16），信息模型对应式（3-17）—式（3-19）。表S-1概括各接口的用途与限制。与正文图3-1一致，仅节点2机组接入本章冷端模型；其他机组不施加该补水扰动。IEEE 30节点拓扑仅为测试载体。')
table(['状态/接口', '本章表达', '证据与适用边界'], [
    ['池水位与蓄水量', '固定截面积水量平衡；水位影响泵目标流量', '模板参数，未用场站水位—容积记录标定；池不单设温度状态'],
    ['循环水流量', '扬程与NPSH约束、一阶响应；低水位置零目标流量', '折减关系为降阶假设，不计算汽泡或叶轮损伤'],
    ['塔、凝汽器\n温度与背压', '塔温一阶滞后与凝汽器等效蓄热', '热惯性在单次工况内固定，不随存水量变化；非完整热质传递模型'],
    ['机组能力与退出', '指令、截顶能力及保护判据分别处理', '保护定值与背压修正均为本文设定，非通用厂家曲线'],
    ['电网接口', '机组退出后固定拓扑、多时段DC-OPF及ENS', '无损直流近似，不模拟频率、电压或线路继发跳闸'],
    ['信息呈现', '已配置量同步呈现；阈值穿越与SOE对照', '不含扫描保持、断面冻结或控制反馈；不证明独立诊断、预测预警能力'],
], [3.05, 4.9, 6.71], '表S-1  模型状态、接口与证据边界')

heading('S2  冷端参数化及观测、求解设定')
heading('S2.1  冷端参考参数', 2)
para('冷端采用本章程序中的500 MW数值模板，仅对设计循环水流量与池面积按s = 80/500 = 0.16线性缩放。模板不代表已取得某台500 MW机组的实测设计数据，容量缩放不证明严格几何相似。受影响机组的80 MW有功上限来自case30，湿冷技术类型、冷端参数和扰动位置为本文附加设定。正文3.3.6节给出其余泵水力、物性、传热与数值初始化参数。')
table(['参数', '取值', '含义及来源属性'], [
    ['有功上限\n故障前出力', f"{ref['P_rated_MW']:.0f} MW\n{tr['p_all_mw'][0][tr['affected_index']]:.3f} MW", 'case30上限与经微小平衡修正的初始出力，不是经济调度结果'],
    ['设计循环水流量', f"{ref['q_design_m3s']:.4f} m³/s", '15.77 × (80/500)，模板缩放'],
    ['池面积\n初始水位\n边界水位', '256 m²\n3.5 m\n1.0 m', '初始896 m³，至边界水量差640 m³；边界不直接触发机组跳机'],
    ['净效率\n部分负荷惩罚\n凝汽器废热份额', '0.38\n0.25\n0.92', '热负荷参数化假设，非完整汽水循环'],
    ['湿球温度\n设计逼近度\n端差', '20 ℃\n5.55 K\n3.5 K', '参考设计点，不是主算例初始水温'],
    ['设计凝汽器排热\n设计水温范围', f"{ref['Qcond_design_MWth']:.2f} MW（热功率）\n{ref['design_range_K']:.2f} K", '按80 MW设计容量导出，不是60.969 MW运行点的实际排热'],
    ['设计NTU\n设计UA', f"{ref['design_NTU']:.3f}\n{ref['UA_design_MW_per_K']:.2f} MW/K", '分别为塔参数和凝汽器传热能力'],
    ['设计W\n有效导纳G', f"{ref['W_design_MW_per_K']:.3f} MW/K\n{ref['G_design_MW_per_K']:.3f} MW/K", 'W = ρcpQ/10⁶；\nG = W[1−exp(−UA/W)]，\n二者不同'],
    ['凝汽器等效蓄热容量', f"{ref['Cc_MJ_per_K']:.3f} MJ/K", '参考G × 90 s，单次工况内固定'],
    ['泵参考时间尺度\n塔参考时间尺度\n凝汽器参考时间尺度', '10 s\n300 s\n90 s', '参数化时间尺度，不是实测响应时间'],
    ['蒸发份额\n飘滴率\nCoC', '0.82\n5×10⁻⁵\n4', '中断后CoC仅作等效排污比例参数，无盐质量动态'],
    ['背压阈值\n技术最小出力', '15 kPa(a)\n32 MW', '本文设定；后备退出同时要求能力低于32 MW且实际出力≤32.5 MW'],
], [4.25, 4.0, 6.41], '表S-2  冷端参数化与导出参考量',
      '除明确标识的电网数据及其修正值外，冷端参数属于本文模板假设或导出量，未作场站标定。低水位使泵目标流量置零，实际流量仍滞后衰减；退出终止行流量置零为记录约定，不是停泵动态。', center_cols=(1,))

heading('S2.2  电网再调度设定', 2)
para('被动基准在保护退出前固定原始出力，退出后以事件为起点一次性求解全时域线性规划；不是在线滚动控制。基准含45个优化节点，主间隔60 s并包含18,000 s终点。节点间线性插值用于逐秒统计。')
table(['项目', '设定', '解释边界'], [
    ['目标权重', 'c_shed = 1；ρ = 0.45', 'ENS与成本代理加权，不是词典序最小ENS，也不是货币总成本'],
    ['成本系数', '初始边际成本按机群最大值归一化', '系数冻结；ENS与发电量不再分别归一化'],
    ['事件节点', '受影响机组为零；健康机组保持初值', '缺供峰值60.969 MW由该准稳态接口与无损平衡共同决定'],
    ['健康机组爬坡', '仅上调，0.007 Pmax/min', '本文附加约束，非case30原始爬坡字段'],
    ['网络边界', '固定拓扑、无损DC、有功限额', 'RATE_A数值用于MW限制，不证明交流视在功率或动态安全'],
    ['电量统计', '1 s左端点，[t_trip,T)；排除终点', '与正文式（3-12）、式（3-16）一致，非连续梯形积分'],
], [2.9, 4.9, 6.86], '表S-2b  跳机后DC-OPF再调度设定')

heading('S2.3  信息层被动观测设定', 2)
para('信息侧读取同一主算例轨迹，采用不计量测噪声、传输与处理时延的同步呈现。冷端序列止于机组退出，电网序列延伸至18,000 s，不在跳机后外推冷端水位或背压。已配置连续量可见不等于已确认扰动原因；阈值提示不等于预测预警。正文图3-4列示典型工程监控范围，其中补水流量在本算例仅为物理边界输入，未配置直接遥测；图示信息关联不代表实际通信或控制闭环进入计算。')
table(['项目', '设定', '口径与限制'], [
    ['呈现方式', '同步呈现，式（3-17）', '已配置量与物理量相同为模型定义，不是实测零时延性能'],
    ['阈值穿越', '相邻1 s样本线性插值，式（3-18）', '进入严格越限侧确认穿越；仅触阈返回、阈值停留及初值越限未完整处理'],
    ['水位A1 / A2', '1.5 / 1.0 m', 'A1是下游低限提示；A2对应低水位边界'],
    ['背压A3 / A4', '13 / 15 kPa(a)', 'A4为插值阈值交点；SOE沿用离散动作时刻，二者不混同'],
    ['遥测配置', '外来补水流量未配置，其余指定6类可用', 'κ = 6/7 ≈ 0.857，仅为固定清单下的类别比例'],
    ['事件信息时差', '已覆盖事件附加时差为零，式（3-19）', '赋值与接口一致性不构成独立检测或通信能力验证'],
], [2.9, 4.9, 6.86], '表S-2c  信息观测参数及解释边界',
      '与正文及图3-8一致，“补水中断至A1提示的等待时间”仅指扰动至所设下游阈值提示的间隔，不表示连续水位完全不可见，也不是实际最早识别下界。正文表3-5的“时刻差”为呈现时刻减去物理参照时刻：首行以补水中断为参照，其余行以同一物理事件为参照；其余行的零值来自理想同步设定，并非实测通信时延。引入时延、缺失、噪声或诊断方法后，提示时刻及次序需重新评估，不能预设仅统一增加滞后而机理形态不变。')
ev = info['physical_events']
para(f"主算例A1在{ev['t_A1_cross_s']:,.1f} s提示，按未舍入插值时刻换算为203.08 min（正文图3-8）；低水位边界约为{ev['t_boundary_s']:,.1f} s，A3与A4分别约为{ev['t_A3_cross_s']:,.1f} s和{ev['t_A4_cross_s']:,.1f} s，跳机SOE为{ev['t_trip_s']:,} s。A1至边界约50.8 min、A3至跳机约23.4 s，均未扣除识别、决策与执行时间，不能直接称有效预警提前量。按未舍入交点计算，A4至离散跳机记录相差约0.694 s，是时间口径差异，不是通信时延。")

heading('S3  参数单因素与预设出力机制对照')
heading('S3.1  单因素实验设计与结果', 2)
para('单因素（OAT）设计共14组（含基线），每组重新求取故障前平衡，物理步长1 s、评估窗口18,000 s；发生跳机的工况按60 s主间隔设置网侧优化节点，并包含窗口终点。该设计辨认给定基点及所选范围内的差异，不识别交互作用，也不构成全局重要性排序。')
table(['组号', '参数', '程序字段', '设定及属性'], [
    ['00', '基线', '—', '参考设定'],
    ['01—04', '池面积', 'basin_area_m2', '0.5 / 0.8 / 1.2 / 1.5倍'],
    ['05—06', '浓缩倍数', 'cycles_of_concentration', '2 / 6，绝对值'],
    ['07—08', '泵时间常数', 'pump_tau_s', '0.5 / 1.5倍'],
    ['09—10', '凝汽器时间常数', 'condenser_tau_s', '0.5 / 1.5倍'],
    ['11—12', '冷却塔时间常数', 'tower_tau_s', '0.5 / 1.5倍'],
    ['13', '凝汽器清洁度', 'condenser_cleanliness', '0.85，绝对值'],
], [1.6, 3.1, 5.2, 4.76], '表S-3  单因素实验设计', center_cols=(0,), nowrap_cols=(0, 2))
labels = {'baseline': '基线', 'area': '池面积', 'CoC': '浓缩倍数', 'tau_p': '泵时间常数', 'tau_c': '凝汽器时间常数', 'tau_T': '冷却塔时间常数', 'cleanliness': '凝汽器清洁度'}
rows = []
for entry in sensitivity:
    f, v, phy = entry['factor'], entry['setting'], entry['physical']
    setting = '参考设定' if f == 'baseline' else (f'{v:g}' if f in ['CoC', 'cleanliness'] else f'{v:g}倍')
    tb, tt, lag = phy['boundary_s_interpolated'], phy['trip_s'], phy['boundary_to_trip_s']
    rows.append([labels[f], setting, '未发生' if tb is None else f'{tb:,.1f}', '未发生' if tt is None else f'{tt:,.0f}', '—' if lag is None else f'{lag:.1f}'])
table(['参数', '设定', '边界时刻 / s', '跳机时刻 / s', '边界后时长 / s'], rows, [3.2, 1.9, 3.2, 3.2, 3.16], '表S-4  18,000 s窗口单因素结果（对应正文表3-6）',
      '倍数相对基线：池面积256 m²，泵、凝汽器与塔参考时间尺度为10、90、300 s。未发生仅限当前窗口；“—”表示无法计算滞后，不能将事件时刻替代为18,000 s。', numeric_cols=(2, 3, 4), center_cols=(1,), merge_first_column=True)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.keep_with_next = True
p.paragraph_format.line_spacing = 1.0
p.add_run().add_picture(str(R / '图片/vivid_图件/图3-9_敏感性概览_300dpi.png'), width=WIDTH)
p = caption('图S-1  单因素事件时间对照（与正文图3-9共用图件）')
p.paragraph_format.keep_with_next = False
para('池面积主要移动边界前时长；凝汽器时间常数0.5倍与1.5倍的边界后时长约为79.7 s与211.0 s。该结果支持给定模型中的分阶段解释，不证明参数普适重要性或定值最优性。所有14组均在给定初始平衡点满足指令，回放未记录能力截顶短缺时间步。')
para('窗口ENS的比较需同时统一事件后优化与评价时域。CoC = 6工况在17,068 s才跳机，窗口仅余932 s，ENS约12.253 MWh而终点仍缺供34.590 MW，不能据此判断完整缺供损失较小。池面积0.5倍工况虽已在窗口内清零，ENS约19.901 MWh、跳机后2,880 s清零，仍与基线18.886 MWh、2,340 s不同；在退出注入、健康机组初值及网侧约束相同的条件下，全时域加权目标与仅上调约束使优化终点可能改变前段安排，不能将差异直接归为电网恢复能力变化。详见正文3.6.5节。已保存轨迹按跳机对齐的前932 s积分：基线与CoC = 6均为12.253 MWh，池面积0.5倍为12.331 MWh；这一比较不改变原优化时域。')

heading('S3.2  预设出力轨迹的机制对照', 2)
para('正文3.6.6节的快速、中速和慢速轨迹均自t = 0起外生线性降至零，以基准边界时刻约15,230.7 s为时长参照，不由A1触发，也不来自闭环优化。降载轨迹未联合平衡跳机前电网注入，未强制32 MW最低稳定出力，不模拟停机后冷却及辅机需求；可回放不代表工程可行。')
rows = []
for key, label in [('hold', '保持出力'), ('fast', '快速'), ('medium', '中速'), ('slow', '慢速')]:
    summary = mechanism['trajectories'][key]
    series = mechanism['series'][key]
    duration = summary['planned_duration_s']
    at = 3600
    volume_at = float(np.interp(at, series['time_s'], series['water_m3']))
    power_at = float(np.interp(at, series['time_s'], series['power_MW']))
    ending = '15,376 s保护跳机' if key == 'hold' else ('18,000 s内未停机' if key == 'slow' else f'{duration:,} s计划停机')
    rows.append([label, '—' if duration is None else f'{duration:,}', ending,
                 f"{summary['minimum_water_before_event_m3']:.1f}", f'{896-volume_at:.1f}', f'{power_at:.3f}'])
table(['轨迹', '降至零时长\n/ s', '窗口内终止状态', '最低水量\n/ m³', '累计水量损失\n/ m³', '出力\n/ MW'], rows, [1.9, 2.2, 3.6, 2.1, 2.7, 2.16], '表S-5  预设出力机制对照的终止与共同时间口径',
      '初始896 m³，低水位边界256 m³。最低水量统计至回放终止或窗口末；不同运行时长下的终止水量不可单独作为全程收益比较。3,600 s四组均未停机且出力高于32 MW，该共同时间比较仅支持出力—排热—水量损失的作用联系。', numeric_cols=(1, 3, 4, 5), center_cols=(0,), header_groups=[(0, 3, '终止或窗口记录'), (4, 5, '3,600 s共同运行时刻')])
para('慢速组窗口末仍出力约24.941 MW、存水约330.2 m³，既未完成计划停机也未触发保护，不能预测窗口外必然安全停机。保持出力组在低水位边界后仍推进流量衰减与热动态，退出前继续累计水量损失，因此最低水量可略低于256 m³；该水量对应泵目标流量置零边界，并非蓄水量的强制下限。快速与中速的较高终止存水量不证明策略更优；完整干预评价需在第4章新增信息、触发和控制约束，并统一全程供电代价及可行性口径。')

heading('S4  实现核验与进一步验证边界')
para(f"凝汽器区间能量残差的保存最大值为{closure['passive']['max_step_cond_energy_residual_MJ']:.2e} MJ，小于程序10⁻⁶ MJ门限；该残差仅对应凝汽器蓄热方程，不是包括塔、池及全部设备的独立总能量闭合。零流量测试令W = G = 0，100 MW热输入在1 s内使温度由40 ℃升至约{closure['zero_flow_test']['Tsat_new_C']:.8f} ℃，与蓄热解析关系一致；这是当前实现的极限工况核对，不是场站试验。")
para(f"主算例最大节点平衡残差为{pd['max_nodal_residual_mw']:.2e} MW，直流方程残差为{pd['max_dc_equation_residual_mw']:.2e} MW，有功限额最大违反量为{pd['max_line_limit_violation_mw']:.0f} MW。支路有功利用率最大为{pd['max_line_utilization']*100:.2f}%。这些结果支持本章线性方程与约束的实现一致性，不证明交流电压、无功、频率或动态安全。")
para('敏感性基线的跳机时刻及ENS均与主结果一致。信息侧checks在当前保存工况均通过，但各项含义不同：边界时刻对固定基准的比较使用0.1 s容差，ENS比较使用10⁻⁶ MWh容差；跳机SOE直接沿用输入，已覆盖事件时差按同步假设赋零。呈现误差、误告警与漏越限数为当前理想化设定值，不构成独立检测性能统计。信息程序对电网全序列求和，因主算例终点缺供为零才与排除终点的左端点统计一致；终点非零工况必须先统一积分口径。')
para('本章尚未完成时间步细化后的事件收敛试验、实际泵及换热性能标定、独立场站轨迹验证或交流模型交叉校核。水侧仅为补水边界，无显式压力供水网；补水中断后沿用等效CoC排污规则，无水质动态；单次工况的热惯性不随存水改变；退出后不延伸冷端轨迹。OAT不能替代联合参数不确定性分析。相关实现核验与用途验证应分开陈述，不能以模型行为符合预期代替其真实再现能力的证据。')
para('全文分工保持不变：第2章提供要素与关系的知识组织，第3章构建过程模型并解释条件性行为，第4章复用基准并新增预警触发与主动干预评价，第5章结合案例及独立数据开展验证。', False)

OUT.parent.mkdir(parents=True, exist_ok=True)
doc.core_properties.title = '第三章 补充材料'
doc.core_properties.subject = '第3章机理模型的配套参数、对照口径与实现核验边界'
doc.core_properties.author = ''
doc.save(OUT)
print('Saved', OUT, 'tables', len(doc.tables), 'images', len(doc.inline_shapes))
