import re, copy
import docx
from docx.oxml.ns import qn
from docx.oxml import parse_xml
from docx.shared import Emu
from lxml import etree

F='手稿/第4章_早期预警驱动的水-电信息物理耦合系统主动韧性优化研究.docx'
doc=docx.Document(F)
body=doc.element.body
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'

def paras():
    return [p for p in body.iter(qn('w:p'))]

def ptexts():
    out=[]
    for p in paras():
        t=''.join(n.text or '' for n in p.iter(qn('w:t')))
        out.append((p,t))
    return out

def find_para(prefix, occurrence=0):
    hits=[(p,t) for p,t in ptexts() if t.strip().startswith(prefix)]
    assert len(hits)>occurrence, f'not found: {prefix}'
    return hits[occurrence][0]

def first_run_rpr(p):
    r=p.find(qn('w:r'))
    if r is None: return None
    rpr=r.find(qn('w:rPr'))
    return copy.deepcopy(rpr) if rpr is not None else None

def make_para_from_template(tpl, text, bold=False):
    el=copy.deepcopy(tpl)
    for child in list(el):
        if child.tag != qn('w:pPr'):
            el.remove(child)
    rpr=first_run_rpr(tpl)
    r=parse_xml(
      f'<w:r xmlns:w="{W}">'
      + (('<w:rPr>' + etree.tostring(rpr).decode() + '</w:rPr>') if rpr is not None else '')
      + '</w:r>')
    # etree.tostring includes ns decl; clean by rebuilding rPr text manually
    rpr_xml = (etree.tostring(rpr).decode() if rpr is not None else '')
    rpr_xml = re.sub(r' xmlns:\w+="[^"]*"','', rpr_xml)
    if bold:
        if rpr_xml:
            rpr_xml = rpr_xml.replace('</w:rPr>','<w:b/></w:rPr>')
        else:
            rpr_xml='<w:rPr><w:b/></w:rPr>'
    t=f'<w:t xml:space="preserve" xmlns:w="{W}">{text}</w:t>'
    rpr_part = f'<w:r xmlns:w="{W}">{rpr_xml}<w:t xml:space="preserve">{text}</w:t></w:r>'
    r=parse_xml(rpr_part)
    el.append(r)
    return el

def set_para_text(p, text):
    rpr=first_run_rpr(p)
    for child in list(p):
        if child.tag != qn('w:pPr'):
            p.remove(child)
    rpr_xml = (etree.tostring(rpr).decode() if rpr is not None else '')
    rpr_xml = re.sub(r' xmlns:\w+="[^"]*"','', rpr_xml)
    xml=f'<w:r xmlns:w="{W}">{rpr_xml}<w:t xml:space="preserve">{text}</w:t></w:r>'
    p.append(parse_xml(xml))

def figure_paragraph(anchor_prev, path, cx):
    p=doc.add_paragraph()
    p.alignment=1  # center
    run=p.add_run()
    run.add_picture(path, width=Emu(cx))
    el=p._p
    anchor_prev.addprevious(el)
    return el

def caption_para(tpl, text):
    return make_para_from_template(tpl, text, bold=False)

# templates
tpl_h2   = find_para('4.2.5 触发方法的适用边界')
tpl_body = find_para('本章与第3章的核心差异')
tpl_imgcap = find_para('图4-1 冷却水补水中断及预警—调度路径')
tpl_tbcap  = find_para('表4-1 冷—网信息联动：可用信息与可选动作')

# existing image width (cx)
ext=body.find('.//'+qn('wp:extent'))
CX=int(ext.get('cx')); print('drawing extent cx =', CX)

FIG_A='图片/ch4_原稿绘图/FigureA_城市基底与冷网联动.png'
FIG_B='图片/ch4_原稿绘图/FigureB_韧性服务曲线示意.png'
FIG_C='图片/ch4_原稿绘图/FigureC_预警决策执行闭环.png'

# ============ 4.2 restructure ============
h_decision = find_para('4.2.2 决策问题、可用信息与动作集合')

new421 = [
 ('H2','4.2.1 城市水—电基底模型'),
 ('P','本章以城市化 IEEE 30 节点算例为基底载体：节点 2 机组受冷却水约束，全网共 41 条支路、6 台机组；本测试平台并非实际城市电网，全部数值均为仿真算例口径，沿用第 3 章算例。受水约束机组在被动基准下出力为 60.969 MW，规定有功出力上限为 80 MW；背压升高时，其出力上限被逐步压低。'),
 ('P','基底模型分两层。物理层沿冷却水回路展开：补水与集水池（水量 V／水位 h）经循环水泵（启停／转速）进凝汽器（背压 pb／排热），再经冷却塔（湿球温度）返回集水池，构成闭式回路；补水中断后，蒸发、排污与飘滴持续消耗集水池库存，循环流量的变化直接改变凝汽器排热与背压，并进一步传导至受水约束机组的出力限值（背压↑→PF 限值↓）；机组经升压站（主变负荷、母线电压 U／频率 f）并入 IEEE 30 节点电网，潮流与支路限额共同决定城市负荷区（节点有功 Dn、缺供功率）的供电能力。信息层与物理层并行：冷端以 h、x、Tb、pb 等可测量为输入构造监测，网端监测节点有功 Dn、支路潮流 fl 与发电机出力 PF 等量；二者经概念性厂—网接口汇聚，支撑预警计算（式（4-1）、式（4-2））与 EMS 侧水量约束 DC-OPF（式（4-3）–（4-8）），最终输出机组出力设定 PF*，DPD 以不超过 60 s 的间隔再规划。图 4-2 给出两层结构与联动路径。'),
 ('P','物理层与信息层之间的职能划分沿用第 3 章：本地保护独立于预警—调度闭环。冷端与网端的监测、链路、接口与可选动作集合，见 4.2.2 节。'),
]
for kind,text in new421:
    el = make_para_from_template(tpl_h2 if kind=='H2' else tpl_body, text)
    h_decision.addprevious(el)
figure_paragraph(h_decision, FIG_A, CX)
h_decision.addprevious(make_para_from_template(tpl_imgcap,
  '图4-2 城市水—电基底模型与冷—网信息联动。(a) 物理层：补水与集水池→循环水泵→凝汽器→冷却塔；节点 2 受水约束机组经升压站／主变接入 IEEE 30 节点电网，服务城市负荷区。(b) 信息层：冷端监测→预警计算（式（4-1）、式（4-2））→概念性 NCS→EMS 水量约束 DC-OPF（式（4-3）–（4-8））→发电机出力调整，DPD 以不超过 60 s 间隔再规划。蓝框为第 3 章沿用模型，红框为本章新增（预警—调度—回放），绿框／绿虚线为冷端信息路径，金框为概念性厂—网接口；NCS 表示信息职能，并非独立仿真的通信组件。'))
print('4.2.1 inserted')

# merge old 4.2.2 heading into 4.2.2
h_merge = find_para('4.2.2 冷—网信息联动架构与信息流')
h_merge.getparent().remove(h_merge)
h_decision2 = find_para('4.2.2 决策问题、可用信息与动作集合')
set_para_text(h_decision2, '4.2.2 冷端与网端的交互：监测、链路与接口')
intro = make_para_from_template(tpl_body,
  '本节说明基底模型之上的冷端监测、链路、接口与可选动作集合，顺序如下：先给出可用信息与动作集合（表 4-1），再描述冷—网信息联动架构（图 4-1）及其与预警—调度路径的职责边界。')
h_decision2.addnext(intro)
print('4.2.2 merged')

# reorder: move assumption segment before the 4.2.5 heading
h_assume = find_para('4.2.4 沿用与新增假设')
h_warn   = find_para('4.2.3 预警触发规则与可用调整时间')
h_boundary = find_para('4.2.5 触发方法的适用边界')
seg=[]
el=h_assume
while el is not h_warn:
    seg.append(el)
    el=el.getnext()
for el in seg:
    h_boundary.addprevious(el)
set_para_text(h_warn, '4.2.3 早期预警方法：触发规则与可用调整时间')
print('4.2 order fixed; assumption sections moved:', len(seg))

# ============ 4.3 restructure ============
h_cold = find_para('4.3.2 沿用的冷端机理模型与接口')
h_opt  = find_para('4.3.2 水量约束调度模型')
set_para_text(h_opt, '4.3.2 预警驱动的水量约束主动韧性优化模型')

new431 = [
 ('H2','4.3.1 城市水—电系统韧性：服务曲线、评价阶段与指标'),
 ('P','令 ΔP(t) 为 t 时刻全系统未供功率（节点有功需求不满足部分之和，逐秒左端点口径），ΣDn 为事故前需求有功总量（189.2 MW），定义供电服务水平 r(t)=1−ΔP(t)/ΣDn∈[0,1]，r(t)=1 表示全供。本章以 ΔP(t) 的时间轨迹刻画供电服务水平的演化过程，作为城市水—电系统韧性服务曲线（图4-3）；图中纵轴为未供功率绝对值，便于与表4-5 的供电服务结果口径直接对齐，r(t) 可由 ΔP(t)/ΣDn 换算。'),
 ('P','评价阶段划分为：扰动前（t＜0，近似稳态平衡）；预警—边界区（首次预警 13,403 s 至 1.0 m 可用水边界 15,231 s）；边界—保护区（15,231–15,376 s，背压持续上升至 15 kPa(a)，保护时刻 15,376 s，模拟滞后 2.422 min）；跳机后缺供段（15,376–17,716 s 至被动基准缺供清零）；评价时域末（18,000 s）。声明：本章模型不含修复与机组重启，停机后轨迹终止、不外推，恢复阶段不报告；因此“韧性”口径限定为缺供代价最小化，不构成恢复韧性验证（指南 5.1、9.4）。'),
]
for kind,text in new431:
    el = make_para_from_template(tpl_h2 if kind=='H2' else tpl_body, text)
    h_cold.addprevious(el)
figure_paragraph(h_cold, FIG_B, CX)
h_cold.addprevious(make_para_from_template(tpl_imgcap,
  '图4-3 城市水—电系统供电服务轨迹（概念示意）。纵轴为未供功率 ΔP（MW）：红线 PRS（被动基准）跳机后缺供上升至 60.969 MW，至 17,716 s 清零；棕线 SPD（单次求解）逐步回落；绿线 DPD（≤60 s 再规划）不出现缺供。阴影为 PRS 缺供区，其面积为逐秒左端点积分口径的 ENS；竖线自左至右为首次预警 13,403 s、1.0 m 边界 15,231 s、背压保护跳机 15,376 s、PRS 缺供清零 17,716 s；金色阴影为干预窗口（AAT≈30.5 min）。曲线形状为示意，不可读出精确数值；定量结果见表 4-2、表 4-3 与表 4-5 及补充材料图 S4；本模型不含修复／重启，停机后轨迹不外推，恢复阶段不报告。'))
for kind,text in [
 ('P','归一化与指标：跨策略汇总采用相对 PRS 的 ENS 降幅、ENS 与需求电量之比、峰值未供功率与缺供持续时间表征韧性收益，汇总见表 4-6；供电服务、机组可操作性的完整指标及口径以表 4-5 为准，两表互指。跳机前降载改变网侧注入，健康机组、负荷与网络须联合平衡（指南 9.1）；Pmin=0.40Pmax 仅作诊断阈值，不在调度中强制施加；供电服务与机组可操作性的权衡见 4.5.2 节。'),
 ('P','指标解释限制：AAT 不是有保证的运行时间；AAT 与保护滞后之和亦不构成直接模拟的“预警至跳机”时间；PRS、SPD 与 DPD 均在相同事故起点、相同 18,000 s 评价时域与同一逐秒左端点 ENS 口径下比较；指标的适用与局限见 4.5 节及补充材料 S10–S12 节。'),
]:
    h_cold.addprevious(make_para_from_template(tpl_body, text))
print('4.3.1 content inserted')

# ============ 表4-6：韧性指标汇总（新表，插入新 4.3.1 节末）============
def make_table():
    widths=[1448,1152,1252,1520,1520,1520]
    header=['评价阶段','指标','口径 / 定义','PRS（被动基准）','SPD（单次求解）','DPD（≤60 s 再规划）']
    rows=[
     ['扰动前（t＜0）','供电服务水平 r(t)','r(t)=1−ΔP/ΣDn；ΣDn=189.2 MW','≈1.000','≈1.000','≈1.000'],
     ['预警—边界区（13,403–15,231 s）','首次预警时刻 t_warn','式（4-1）；α=0.12 有限网格选定','13,403 s（223.38 min）','与PRS共用触发','与PRS共用触发'],
     ['同上','提前可用时间 AAT','式（4-2）；至 1.0 m 边界','30.461 min（1,827.66 s）','—','—'],
     ['同上','预警提前量','本算例不单独量化；AAT≠有效提前量','不报告','—','—'],
     ['边界—保护区（15,231–15,376 s）','边界至保护滞后','1.0 m 边界至 15 kPa(a) 保护跳机','2.422 min（145.3 s）','策略动作可缩短等效缺供','同左（保护独立于策略）'],
     ['跳机后缺供段（15,376–17,716 s）','缺供持续时间','ΔP＞0 时段（逐秒左端点）','≈2,340 s','待核实','≈0 s'],
     ['同上','峰值未供功率','max ΔP(t)','60.969 MW','待核实（示意≈13.6 MW）','≈0 MW'],
     ['同上','电量不足 ENS','∫ΔP dt，逐秒左端点样本','18.886360 MWh','1.104328 MWh（−94.15％）','≈0 MWh'],
     ['同上','相对 PRS 的 ENS 降幅','1 − ENS_策略 / ENS_PRS','0（基准）','94.15％','≈100％'],
     ['同上','ENS ÷ 需求电量','ENS / ∫ΣDn dt','待核实','待核实','≈0'],
     ['恢复阶段（17,716 s 之后）','恢复时间','本模型不含修复／机组重启','本模型不含','本模型不含','本模型不含'],
     ['评价时域（≤18,000 s）','评价终点','评价时域末，非 AAT','18,000 s','18,000 s','18,000 s'],
    ]
    def cell(text,width,bold=False):
        b='<w:b/>' if bold else ''
        txt=text.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
        return (f'<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{width}"/></w:tcPr>'
                f'<w:p><w:r><w:rPr>{b}</w:rPr><w:t xml:space="preserve">{txt}</w:t></w:r></w:p></w:tc>')
    def row(cells,widths,header=False):
        trpr='<w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' if header else '<w:trPr><w:cantSplit/></w:trPr>'
        return '<w:tr>'+trpr+''.join(cell(c,w,header) for c,w in zip(cells,widths))+'</w:tr>'
    grid=''.join(f'<w:gridCol w:w="{w}"/>' for w in widths)
    xml=(f'<w:tbl xmlns:w="{W}"><w:tblPr><w:tblStyle w:val="TableGrid"/><w:tblW w:type="auto" w:w="0"/>'
         f'<w:jc w:val="center"/><w:tblLayout w:type="fixed"/>'
         f'<w:tblLook w:val="04A0" w:firstRow="1" w:lastRow="0" w:firstColumn="1" w:lastColumn="0" w:noHBand="0" w:noVBand="1"/>'
         f'</w:tblPr><w:tblGrid>{grid}</w:tblGrid>'
         + row(header,widths,True) + ''.join(row(r,widths) for r in rows) + '</w:tbl>')
    return parse_xml(xml)

h_cold = find_para('4.3.2 沿用的冷端机理模型与接口')
h_cold.addprevious(make_para_from_template(tpl_tbcap,
  '表4-6 城市水—电系统韧性指标汇总（本算例 IEEE 30 节点；PRS／SPD／DPD）'))
h_cold.addprevious(make_table())
print('表4-6 inserted')

# ============ 拆分/并入：现 4.3.1（冷端接口）并入 4.3.2 开头 ============
# h_opt lookup by new name
h_opt  = find_para('4.3.2 预警驱动的水量约束主动韧性优化模型')
els=[]; el=h_cold.getnext()
while el is not h_opt:
    els.append(el); el=el.getnext()
for el in reversed(els):
    h_opt.addnext(el)
h_cold.getparent().remove(h_cold)
print('old 4.3.1 content moved into 4.3.2:', len(els))

# ============ 4.3.2 目标函数澄清 + 预警—优化接口 ============
p_cost = find_para('发电成本系数表示相对调度权重')
p_cost.addnext(make_para_from_template(tpl_body,
  '式（4-3）的加权目标以 cshed=1 加权切负荷、以 ρ=0.45 加权发电量，构成本章所称最小化韧性代价，即事故期间缺供电量（ENS）与发电成本代理之和的最小化；韧性代价越小，说明相同事故与约束下供电服务损失越低。韧性代价最小化不等于“韧性最大化”，也不构成恢复韧性验证；供电服务与机组可操作性的权衡见 4.5.2 节。'))
p_budget = find_para('式（4-7）以与目标函数相同')
p_budget.addnext(make_para_from_template(tpl_body,
  '预警—优化接口：决策时刻 ta（初次预警或再规划时刻）、AAT 外推（式（4-2））与剩余水量预算 V(ta)−Vprot 经式（4-7）的左端点权重耦合进 LP；预警信息仅经由 ta、AAT 与预算进入 LP，不操作阀门、水泵或保护；跳机前降载改变网侧注入，健康机组、负荷与网络须联合平衡（指南 9.1）；Pmin=0.40Pmax 仅作诊断阈值，不在调度中强制施加。'))
print('4.3.2 boosted')

# ============ 图4-4（FigureC）插入 4.3.3 末尾 ============
h_434 = find_para('4.3.4 有限网格参数选择')
figure_paragraph(h_434, FIG_C, CX)
h_434.addprevious(make_para_from_template(tpl_imgcap,
  '图4-4 预警—决策—执行闭环。决策时刻 ta 与 AAT(ta) 输入水量约束 DC-OPF（式（4-3）–（4-8）），输出发电机出力设定 PF* 与切负荷量（cshed=1；ρ=0.45）；设定值经机组负荷控制器施加于冷端模型（τp=10 s／τc=90 s／τT=300 s），以 1 s 步长回放；DPD 以不超过 60 s 间隔再规划（最多 59 次更新、60 次 LP 检查）；背压保护独立于闭环之外；评价终点为 18,000 s 时域末，而非 AAT。'))
set_para_text(h_434, '4.3.4 有限网格参数选择与 LP 间距敏感性')
print('4.3.4 renamed; FigureC inserted')

doc.save(F)
print('saved', F)
# stats
import zipfile
z=zipfile.ZipFile(F)
xml=z.read('word/document.xml').decode('utf8')
print('zip ok:', z.testzip() is None)
print('oMath:', xml.count('<m:oMath>'))
print('tables:', len(doc.tables))
print('drawings:', xml.count('<w:drawing>'))
