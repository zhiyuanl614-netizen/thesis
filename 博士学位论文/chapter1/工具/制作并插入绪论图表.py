"""Generate the three Chapter 1 diagrams and insert them and a literature table.
Usage: python 制作并插入绪论图表.py /path/to/NotoSansCJKsc-Regular.otf
Requires matplotlib and python-docx. Replaces only its own marked blocks.
"""
from pathlib import Path
import sys
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.shared import Cm, Pt
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'图片'
FONT=FontProperties(fname=sys.argv[1])
INK='#172d43'; BLUE='#205881'; TEAL='#267267'; ORANGE='#a05228'; GRAY='#516476'

def canvas(h):
    f,ax=plt.subplots(figsize=(7.4,h));f.subplots_adjust(0,0,1,1)
    ax.set(xlim=(0,100),ylim=(0,100));ax.axis('off');return f,ax

def text(ax,x,y,s,size=11,color=INK,align='center'):
    ax.text(x,y,s,fontproperties=FONT,fontsize=size,color=color,ha=align,va='center',linespacing=1.35,zorder=4)

def box(ax,x,y,w,h,label,color,size=11):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.35,rounding_size=1.5',fc='#f3f7fa',ec=color,lw=1.15,zorder=2))
    text(ax,x+w/2,y+h/2,label,size,color)

def arrow(ax,a,b,color=BLUE,dashed=False,head='-|>'):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle=head,mutation_scale=12,color=color,lw=1.4,linestyle='--' if dashed else '-',shrinkA=0,shrinkB=0,zorder=3))

def save(f,n):
    p=OUT/f'图1-{n}.png';f.savefig(p,dpi=340,facecolor='white');plt.close(f);return p

def boundary():
    f,ax=canvas(2.45)
    labels=['外部补水边界\n补水中断','湿冷机组\n存水缓冲\n换热与保护','区域电网\n注入变化\n再调度与缺供','居民活动\n给定分配下的\n中断估计']
    for i,(s,c) in enumerate(zip(labels,[TEAL,TEAL,BLUE,ORANGE])):
        x=2+25*i;box(ax,x,32,20.5,42,s,c,11.5)
        if i<3:arrow(ax,(x+20.9,53),(x+24.6,53),c)
    text(ax,12.3,18,'不解析供水管网',10,GRAY)
    text(ax,62.3,18,'不替代交流校核',10,GRAY)
    text(ax,87.3,18,'不是实测停电',10,GRAY)
    return save(f,1)

def timing():
    f,ax=canvas(3.0)
    ax.axvspan(36,70,ymin=.20,ymax=.85,color='#e6f2ee',zorder=0)
    for x in [16,36,50,70,90]:ax.plot([x,x],[22,73],ls=':',lw=.9,color='#98a8b5',zorder=1)
    arrow(ax,(12,66),(96,66));arrow(ax,(12,33),(96,33),TEAL)
    text(ax,3,66,'物理',11,BLUE);text(ax,3,33,'调度',11,TEAL)
    for x,s in [(16,'补水中断'),(70,'可用水边界'),(90,'被动保护退出')]:
        ax.scatter([x],[66],s=21,color=BLUE,zorder=5);text(ax,x,80,s,10,BLUE)
    for x,s in [(36,'预警触发'),(50,'主动调度启动')]:
        ax.scatter([x],[33],s=21,color=TEAL,zorder=5);text(ax,x,17,s,10,TEAL)
    arrow(ax,(36,50),(70,50),TEAL,head='<->');text(ax,53,57,'估算的可用调整窗口',10,TEAL)
    text(ax,82,56,'边界后热响应',9,GRAY)
    text(ax,95,8,'时间 →',9,GRAY)
    return save(f,2)

def route():
    f,ax=canvas(3.6)
    box(ax,7,80,66,13,'第2章　领域知识库（大语言模型辅助提取与人工复核）',TEAL,12)
    xs=[1,26,51,76]
    for x,s in zip(xs,['级联故障图谱','韧性优化策略图谱','研究案例图谱']):
        box(ax,x,57,22,13,s,TEAL,10.5)
        arrow(ax,(x+11,79),(x+11,71),TEAL)
        arrow(ax,(x+11,56),(x+11,40),TEAL,True)
    for i,(x,s) in enumerate(zip(xs,['第3章 级联建模\n冷端—网端接口','第4章 预警调度\n策略对照','第5章 区域应用\nShelby County','第6章 影响评估\n居民活动中断'])):
        box(ax,x,18,22,20,s,BLUE,10.5)
        if i<3:arrow(ax,(x+22.4,28),(x+24.6,28))
    text(ax,67,9,'第5→6章：逐秒缺供轨迹',10,BLUE)
    text(ax,86,72,'虚线：知识支撑\n实线：构建或传递',9.5,GRAY)
    return save(f,3)

ROWS=[
('方向','代表研究','主要内容','与本文的关系'),
('水资源与发电','Macknick et al.（2012）；van Vliet et al.（2012）','比较发电技术取耗水；联系来水、水温与发电能力。','提供水约束背景，不直接给出单机保护时序。'),
('冷端与跨层建模','Wang C et al.（2018）；严奕陆等（2024）','模拟变工况冷端；描述城市电网向水服务的跨层传导。','借鉴设备和跨层接口表达，区分传播方向。'),
('知识组织','Hogan et al.（2021）；Zhang 和 Soh（2024）','以图表示异构关系；以大语言模型辅助抽取和归一化。','用于建立可追溯条目；不代替人工复核。'),
('韧性与调度','Panteli et al.（2017）；Wang et al.（2025）','评价性能演变阶段；将冷却取水约束纳入机组组合和调度。','将比较聚焦到短时可用水窗口及预警后的执行。'),
('用户与活动','Sullivan et al.（2015）；Richardson et al.（2010）','估算用户中断成本；以时间利用构造高分辨率需求。','结合缺供和活动时段估计中断人数与时长，不作实测。'),
]
FIGS=[
('从建模角度看，研究意义', '图1-1　外部补水扰动向电网与居民活动传导的研究边界','Figure 1-1  Scope of the cascade from makeup-water interruption to grid and residential activity impacts','本文的研究对象与传导边界见图1-1。'),
('早期预警需要区分三类时刻', '图1-2　冷端扰动传播与预警调度窗口示意','Figure 1-2  Conceptual timeline of cooling-system disruption and warning-driven dispatch','图1-2以概念时序区分水量边界、调度启动和被动保护退出，时间间隔不按比例绘制。'),
('研究以“知识组织支撑建模与案例配置', '图1-3　研究框架与技术路线','Figure 1-3  Research framework and technical workflow','全卷的知识支撑关系及模型、方法与数据衔接见图1-3。'),
]
TABLE=('总体而言，现有研究已经', '表1-1　国内外代表性研究的方法与适用边界', 'Table 1-1  Methods and scope of representative studies', '表1-1对照代表性研究及其与本文问题的关系。')

def style(run,ea='宋体',size=10.5,bold=False):
    run.font.name='Times New Roman';run.font.size=Pt(size);run.bold=bold
    run._r.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),ea)

def put_after(anchor,obj):
    node=obj._tbl if hasattr(obj,'_tbl') else obj._p
    anchor.addnext(node);return node

def marker(node,label):
    from docx.oxml import OxmlElement
    e=OxmlElement('w:bookmarkStart');num=str(8200+int(label[-1]));e.set(qn('w:id'),num);e.set(qn('w:name'),label)
    tail=OxmlElement('w:bookmarkEnd');tail.set(qn('w:id'),num);node.addprevious(e);node.addnext(tail)

def caption(d,anchor,s,keep=False):
    p=d.add_paragraph(style='Caption');p.alignment=A.CENTER;f=p.paragraph_format
    f.first_line_indent=Pt(0);f.space_before=Pt(6 if s.startswith(('表','图')) else 0);f.space_after=Pt(0 if keep else 12);f.keep_with_next=keep;f.keep_together=True;f.line_spacing=1.25
    style(p.add_run(s),bold=True);return put_after(anchor,p)

def main():
    from docx.oxml import OxmlElement
    paths=[boundary(),timing(),route()];f=ROOT/'手稿/第1章_绪论.docx';m=f.with_suffix('.md');d=Document(f)
    md=m.read_text().splitlines();basic=[];skip=False
    for line in md:
        if line=='<!-- intro-visual:start -->':skip=True;continue
        if line=='<!-- intro-visual:end -->':skip=False;continue
        if not skip:basic.append(line)
    from re import sub
    md=sub(r'\n{3,}', '\n\n', '\n'.join(basic))+'\n'
    for e in list(d.element.body.xpath('./w:bookmarkStart')):
        if not (e.get(qn('w:name')) or '').startswith('IntroVisual'):continue
        node=e.getnext()
        while node is not None and not (node.tag==qn('w:bookmarkEnd') and node.get(qn('w:id'))==e.get(qn('w:id'))):
            nxt=node.getnext();node.getparent().remove(node);node=nxt
        if node is not None:node.getparent().remove(node)
        e.getparent().remove(e)
    for i,(prefix,zh,en,lead) in enumerate([*FIGS,TABLE],1):
        matches=[p for p in d.paragraphs if p.text.startswith(prefix)];assert len(matches)==1,prefix
        p=matches[0];leadp=d.add_paragraph();style(leadp.add_run(lead),size=12)
        leadp.paragraph_format.first_line_indent=Pt(24);leadp.paragraph_format.keep_with_next=True
        a=first=put_after(p._p,leadp)
        if i<=3:
            img=d.add_paragraph();img.alignment=A.CENTER;img.paragraph_format.keep_with_next=True;img.paragraph_format.first_line_indent=Pt(0)
            img.add_run().add_picture(str(paths[i-1]),width=Cm(14.5));a=put_after(a,img)
            a=caption(d,a,zh,True);a=caption(d,a,en)
            block=f'{lead}\n\n![{zh}](../图片/{paths[i-1].name})\n\n{zh}\n\n{en}'
        else:
            a=caption(d,a,zh,True);a=caption(d,a,en,True);t=d.add_table(rows=0,cols=4);t.autofit=False
            widths=[1.85,3.80,4.25,4.60]
            for col,w in zip(t.columns,widths):col.width=Cm(w)
            for j,row in enumerate(ROWS):
                rr=t.add_row();pr=rr._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
                if j==0:pr.append(OxmlElement('w:tblHeader'))
                for cell,value,w in zip(rr.cells,row,widths):
                    cell.width=Cm(w);cp=cell.paragraphs[0];cp.paragraph_format.first_line_indent=Pt(0);cp.paragraph_format.space_after=Pt(1);cp.paragraph_format.line_spacing=1.25;style(cp.add_run(value),bold=j==0)
                    if j==0:
                        b=OxmlElement('w:tcBorders');e=OxmlElement('w:bottom');e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');b.append(e);cell._tc.get_or_add_tcPr().append(b)
            b=OxmlElement('w:tblBorders')
            for edge in ['top','left','bottom','right','insideH','insideV']:
                e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single' if edge in ('top','bottom') else 'nil');e.set(qn('w:sz'),'8');b.append(e)
            t._tbl.tblPr.insert_element_before(b,'w:tblLayout','w:tblLook');a=put_after(a,t)
            lines=['| '+' | '.join(ROWS[0])+' |','| '+' | '.join(['---']*4)+' |']+['| '+' | '.join(row)+' |' for row in ROWS[1:]]
            block=f'{lead}\n\n{zh}\n\n{en}\n\n'+'\n'.join(lines)
        marker(first,'IntroVisual'+str(i))
        if a!=first:
            tail=first.getnext();a.addnext(tail)
        lines=md.splitlines();pos=next(j for j,l in enumerate(lines) if l.startswith(prefix));lines[pos+1:pos+1]=['','<!-- intro-visual:start -->',block,'<!-- intro-visual:end -->'];md='\n'.join(lines)+'\n'
    d.save(f);m.write_text(md,encoding='utf-8')

if __name__=='__main__':main()
