from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from zipfile import ZipFile

ROOT=Path('/home/user/第2章')
DOCX=ROOT/'02_关键文档/第2章_基于大语言模型的水-电级联数据库与知识图谱构建.docx'
FIG=ROOT/'03_图件/fig2_01_framework.png'
W,H=1800,2600
im=Image.new('RGB',(W,H),'#FFFFFF'); d=ImageDraw.Draw(im)
REG='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'; BOLD='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
def f(s,b=False): return ImageFont.truetype(BOLD if b else REG,s)
NAVY='#243447'; BLUE='#1F5597'; BLIGHT='#F1F6FC'; BLINE='#AFC4DE'; GREEN='#08764F'; GLIGHT='#EEF7F2'; GLINE='#A8CFBA'; RED='#B9242D'; GRAY='#5C6773'; BORDER='#D3DCE6'
def rr(box,fill,outline=BORDER,r=22,w=3): d.rounded_rectangle(box,radius=r,fill=fill,outline=outline,width=w)
def text_center(txt,box,font,color=NAVY,spacing=7):
    x0,y0,x1,y1=box; lines=txt.split('\n'); hs=[]
    for line in lines:
        b=d.textbbox((0,0),line,font=font); hs.append(b[3]-b[1])
    y=y0+(y1-y0-(sum(hs)+spacing*(len(hs)-1)))/2
    for line,h in zip(lines,hs):
        b=d.textbbox((0,0),line,font=font); d.text(((x0+x1-(b[2]-b[0]))/2,y-b[1]),line,font=font,fill=color); y+=h+spacing
def box(box,title,sub=None,fill='#FFFFFF',outline=BORDER,color=NAVY,ts=30,ss=22,r=20):
    rr(box,fill,outline,r,3); x0,y0,x1,y1=box
    if sub is None: text_center(title,box,f(ts,True),color)
    else:
        text_center(title,(x0+15,y0+5,x1-15,(y0+y1)//2+2),f(ts,True),color)
        text_center(sub,(x0+18,(y0+y1)//2,x1-18,y1-6),f(ss),GRAY)
def arrow(pts,color=BLUE,width=6,head=16):
    import math
    d.line(pts,fill=color,width=width,joint='curve'); (x1,y1),(x2,y2)=pts[-2:]; a=math.atan2(y2-y1,x2-x1)
    q1=(x2-head*math.cos(a-.5),y2-head*math.sin(a-.5)); q2=(x2-head*math.cos(a+.5),y2-head*math.sin(a+.5))
    d.polygon([(x2,y2),q1,q2],fill=color)

# Title
text_center('水—电级联数据库与知识图谱构建框架',(60,24,W-60,100),f(48,True),NAVY)
# Part 1
rr((70,125,1730,530),'#F9FBFE',BLINE,28,4); d.rounded_rectangle((70,125,1730,195),radius=25,fill=BLUE); d.rectangle((70,165,1730,195),fill=BLUE)
text_center('第1部分  多源语料处理',(100,130,1700,190),f(32,True),'#FFFFFF')
box((120,215,820,315),'学术期刊文献','Web of Science 检索与分阶段筛选','#FFFFFF',BLINE,NAVY,27,20)
box((980,215,1680,315),'多体裁灰色语料','标准规范 · 技术手册 · 运行/事故报告','#FFFFFF',BLINE,NAVY,27,20)
box((250,345,1550,420),'统一解析与元数据整理','总语料 10,477 份：248 份核心材料 + 10,229 篇摘要语料','#FFFFFF',BLINE,BLUE,28,21)
arrow([(470,315),(470,330),(760,345)],BLUE,5,14); arrow([(1330,315),(1330,330),(1040,345)],BLUE,5,14)
box((250,445,1550,515),'按体裁切分文本块','共 25,703 块：核心材料 13,765 块 + 摘要层 11,938 块','#FFFFFF',BLINE,BLUE,28,21)
arrow([(900,420),(900,445)],BLUE,5,14)
# Route both modules from shared chunks; second route bypasses Part 2 to avoid implying a dependency.
arrow([(900,515),(900,550),(430,550),(430,590)],BLUE,6,17)
arrow([(900,515),(900,550),(1745,550),(1745,1015),(1610,1015)],GREEN,6,17)
# Part 2
rr((70,590,1730,950),BLIGHT,BLINE,28,4); d.rounded_rectangle((70,590,1730,660),radius=25,fill=BLUE); d.rectangle((70,630,1730,660),fill=BLUE)
text_center('第2部分  向量数据库构建',(100,595,1700,655),f(32,True),'#FFFFFF')
text_center('对全语料文本块建索引（含摘要层 11,938 块）',(120,665,1680,705),f(22),BLUE)
box((270,715,1530,795),'文本嵌入','qwen3-embedding:8b','#FFFFFF',BLINE,BLUE,27,20)
arrow([(900,795),(900,820)],BLUE,5,14)
box((270,825,1530,915),'Chroma 向量数据库','全语料文本块 · HNSW 索引 · 元数据过滤','#FFFFFF',BLINE,BLUE,27,20)
text_center('用途：扩展全语料的语义检索覆盖；不作为本章知识图谱抽取的文本筛选步骤',(470,918,1660,948),f(19),GRAY)
# Part 3
rr((70,1015,1730,1650),GLIGHT,GLINE,28,4); d.rounded_rectangle((70,1015,1730,1085),radius=25,fill=GREEN); d.rectangle((70,1055,1730,1085),fill=GREEN)
text_center('第3部分  知识图谱构建',(100,1020,1700,1080),f(32,True),'#FFFFFF')
box((210,1105,1590,1190),'P1—P3 图谱抽取范围：248 份核心材料','期刊全文 233 篇 + 灰色文献 15 份；摘要层已入库与向量索引，未纳入批量图谱抽取','#FFFFFF',GLINE,GREEN,25,19)
# P0-P3
labels=[('P0','元数据'),('P1','实体'),('P2','关系'),('P3','属性')]; x0=225; bw=300; gap=35; y0=1215; y1=1325
for i,(a,b) in enumerate(labels):
    x=x0+i*(bw+gap); box((x,y0,x+bw,y1),a,b,'#FFFFFF',GLINE,GREEN,27,21)
    if i<3: arrow([(x+bw+2,(y0+y1)//2),(x+bw+gap-5,(y0+y1)//2)],GREEN,5,13)
box((250,1350,1550,1425),'L1 结构化抽取结果','抽取模型与校验范围见 2.2.3 节','#FFFFFF',GLINE,GREEN,27,20)
arrow([(900,1325),(900,1350)],GREEN,5,14)
box((250,1445,1550,1540),'L1→L2 清洗与融合','按实际执行的词面/词典归一、修饰语保护及冲突保留规则处理','#FFFFFF',GLINE,GREEN,26,20)
arrow([(900,1425),(900,1445)],GREEN,5,14)
box((250,1560,1550,1630),'L2_clean 领域知识图谱','9 类领域节点 · 22 类关系','#FFFFFF',GLINE,GREEN,27,20)
arrow([(900,1540),(900,1560)],GREEN,5,14)
# Downstream chapter mapping vertically
text_center('后续章节关系',(100,1670,1700,1715),f(28,True),NAVY)
arrow([(900,1630),(900,1660)],GREEN,5,14)
chapters=[
('第 3 章  城市水—电信息物理系统级联模型构建与仿真分析','调用级联子图、机理先验与方法模型视图'),
('第 4 章  早期预警驱动的水—电信息物理系统主动韧性优化研究','调用韧性策略、评价指标及相关知识视图'),
('第 5 章  Shelby County水—电级联案例应用与适用性分析','调用案例子图与案例识别结果'),
('第 6 章  冷却水故障情景下居民居家用电活动行为影响评估','调用影响子图，并结合行为透镜覆盖边界')]
ys=[1730,1930,2130,2330]
for i,(title,sub) in enumerate(chapters):
    box((150,ys[i],1650,ys[i]+170),title,sub,'#FFFFFF',[BLUE,GREEN,'#A45A12','#6C5AA7'][i],[BLUE,GREEN,'#A45A12','#6C5AA7'][i],25,21)
# A shared vertical rail indicates that the downstream chapters draw on the knowledge views;
# the cards are listed in chapter order but are not shown as a serial dependency chain.
d.line([(115,1815),(115,2415)],fill=GRAY,width=4)
for yy in [1815,2015,2215,2415]: arrow([(115,yy),(150,yy)],GRAY,4,11)
text_center('说明：第2、3部分分别构建向量索引和知识图谱，共享语料切分结果；图中上下排列表示框架分区，不表示向量索引是图谱抽取的前置条件。',(100,2535,1700,2590),f(19),GRAY)

im.save(FIG,dpi=(300,300),optimize=True)
# Update Figure 2-1 in the DOCX and its note.
doc=Document(DOCX)
rid=doc.inline_shapes[0]._inline.graphic.graphicData.pic.blipFill.blip.embed
doc.part.related_parts[rid]._blob=FIG.read_bytes()
caption_note='注：摘要语料 10,229 篇已纳入统一语料处理、文本切分和全语料向量索引；当前 P1—P3 图谱抽取限于 248 份核心材料。第2、3部分分别展示向量数据库和知识图谱构建，图示上下次序为框架分区，不表示向量检索为图谱抽取的前置步骤。图中聚焦主体流程及后续章节映射；质量控制与跨库标识关联见本节及 2.2.4、2.2.5 节，不在图中展开。'
p=doc.paragraphs[18]
if len(p.runs)==1: p.runs[0].text=caption_note
else:
    for r in p.runs:r.text=''
    p.runs[0].text=caption_note
doc.save(DOCX)
with ZipFile(DOCX) as z: assert z.testzip() is None
print('Updated figure and embedded DOCX:',DOCX)
print('Figure dimensions:',im.size,'DOCX paragraphs/tables/pictures:',len(doc.paragraphs),len(doc.tables),len(doc.inline_shapes))
