#!/usr/bin/env python3
"""Generate a precise, portrait PRISMA-style flowchart as a vector SVG (stdlib only)."""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parents[1] / "博士学位论文" / "chapter2" / "03_图件" / "图2-2_PRISMA2020_纵向流程图.svg"
W, H = 1800, 2850
parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
 <marker id="arrow" markerWidth="12" markerHeight="10" refX="10" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#566477"/></marker>
 <marker id="arrowTeal" markerWidth="12" markerHeight="10" refX="10" refY="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#247b78"/></marker>
 <style>
 text {{ font-family:"Noto Sans CJK SC","Microsoft YaHei","PingFang SC","WenQuanYi Micro Hei",sans-serif; fill:#202b3a; }}
 .title {{font-size:38px;font-weight:700}} .sub {{font-size:22px;fill:#5b6572}} .stage {{font-size:20px;font-weight:700;fill:#315b73}}
 .body {{font-size:21px}} .small {{font-size:18px}} .tiny {{font-size:16px}}
 .box {{fill:#fff;stroke:#526577;stroke-width:2.2;rx:12}} .blue {{fill:#f3f8fc;stroke:#3a7198}} .teal {{fill:#eff8f6;stroke:#247b78;stroke-width:2.7}} .orange {{fill:#fff7f0;stroke:#c57a39}} .soft {{fill:#f7f8fa;stroke:#8993a0;stroke-dasharray:8 6}}
 .flow {{fill:none;stroke:#566477;stroke-width:2.5;marker-end:url(#arrow)}} .flowTeal {{fill:none;stroke:#247b78;stroke-width:3;marker-end:url(#arrowTeal)}}
 </style>
</defs><rect width="100%" height="100%" fill="#ffffff"/>''']

def rect(x,y,w,h,cls='box'):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" class="{cls}"/>')
def text(x,y,lines,cls='body',anchor='middle',leading=30):
    if isinstance(lines,str): lines=[lines]
    parts.append(f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">')
    for i,line in enumerate(lines):
        parts.append(f'<tspan x="{x}" dy="{0 if i==0 else leading}">{escape(line)}</tspan>')
    parts.append('</text>')
def box(x,y,w,h,lines,cls='blue',font='body',leading=31):
    rect(x,y,w,h,'box '+cls)
    total=(len(lines)-1)*leading
    y0=y+(h-total)/2+7
    text(x+w/2,y0,lines,font,'middle',leading)
def line(x1,y1,x2,y2,kind='flow'):
    parts.append(f'<path d="M{x1},{y1} L{x2},{y2}" class="{kind}"/>')
def branch(x1,y1,x2,y2):
    parts.append(f'<path d="M{x1},{y1} L{x2},{y2}" fill="none" stroke="#788594" stroke-width="2" stroke-dasharray="7 5" marker-end="url(#arrow)"/>')

text(W/2,62,'文献检索筛选与语料构建流程','title')
text(W/2,103,'PRISMA 2020 结构适应性改制 · 领域语料构建（非系统综述）','sub')
# Side-stage rails
for y,h,label in [(155,220,'识别'),(405,205,'去重'),(640,680,'筛选'),(1350,420,'全文获取'),(1810,365,'纳入')]:
    rect(42,y,96,h,'box soft')
    text(90,y+h/2-8,list(label),'stage','middle',27)
# Main flow boxes
cx,cw=205,880
box(cx,155,cw,170,['数据库检索记录 n = 32,981','Web of Science 核心合集','A类电力系统 27,852  ·  B类供水系统 3,539','C类水—电相依耦合 1,590'],'blue','body',30)
line(cx+cw/2,325,cx+cw/2,405)
box(cx,405,cw,120,['去重','移除重复记录 n = 1,421','筛选记录 n = 31,560'],'blue','body',29)
line(cx+cw/2,525,cx+cw/2,640)
box(cx,640,cw,145,['题录初筛（标题与期刊）','记录 n = 31,560','保留 n = 22,008'],'blue','body',32)
box(1190,640,555,205,['题录排除 n = 9,552','器件与材料 3,280 · 领域外主题 2,764','单一子系统本体 2,448','市场政策与通信 782 · 资源核算与纯水力 278'],'orange','small',30)
line(cx+cw,742,1190,742)
line(cx+cw/2,785,cx+cw/2,900)
box(cx,900,cw,150,['摘要筛选（标题与摘要）','记录 n = 22,008','保留 n = 10,607'],'blue','body',33)
box(1190,900,555,220,['摘要排除 n = 11,401','算法精度导向 7,507 · 器件本体 2,311','市场政策 1,001 · 资源核算 294','纯水力设计 205 · 水质工艺 83'],'orange','small',32)
line(cx+cw,975,1190,975)
line(cx+cw/2,1050,cx+cw/2,1155)
box(cx,1155,cw,140,['本地自动化规则复筛','记录 n = 10,607','保留期刊文献 n = 10,462'],'blue','body',32)
box(1190,1155,555,145,['规则排除 n = 145','纯电力算法 136 · 气—电耦合 9'],'orange','small',34)
line(cx+cw,1225,1190,1225)
line(cx+cw/2,1295,cx+cw/2,1390)
box(cx,1390,cw,135,['定稿期刊文献 n = 10,462','其中核心耦合目标 n = 245'],'teal','body',34)
line(cx+cw/2,1525,cx+cw/2,1610,'flowTeal')
box(cx,1610,cw,155,['全文获取与资格 / 解析评估','成功获取并通过评估 n = 233','评估排除 n = 0'],'teal','body',34)
# Not retrieved: visible side branch, not an exclusion
box(1190,1610,555,135,['未获全文 n = 12','降级保留至摘要层','不作为语料排除'],'soft','small',31)
branch(cx+cw,1680,1190,1680)
line(cx+cw/2,1765,cx+cw/2,1840,'flowTeal')
box(cx,1840,cw,145,['核心材料 n = 248','期刊全文 n = 233  +  灰色文献 n = 15'],'teal','body',37)
line(cx+cw/2,1985,cx+cw/2,2060,'flowTeal')
box(cx,2060,cw,150,['摘要语料池 n = 10,229','原生可得摘要 n = 10,217','未获全文降级保留 n = 12'],'teal','body',33)
# Other methods lane, contributing only to core material
box(1190,1860,555,175,['其他途径：灰色文献盘存','纳入 n = 15：标准规范 6','技术手册 1 · 运行 / 事故报告 8','候选数未单独留档；适用性排除 n = 0'],'soft','small',31)
branch(1190,1945,cx+cw,1945)
# Summary
rect(115,2260,1570,310,'box teal')
text(W/2,2305,'语料口径汇总','stage')
text(155,2355,['定稿总语料 10,477 份 = 期刊文献 10,462 篇 + 灰色文献 15 份'], 'small','start',28)
text(155,2412,['核心材料 248 份 = 期刊全文 233 篇 + 灰色文献 15 份'], 'small','start',28)
text(155,2469,['摘要语料池 10,229 篇 = 原生摘要 10,217 篇 + 未获全文降级保留 12 篇'], 'small','start',28)
text(155,2526,['摘要池为独立语料层，不与定稿期刊总集相加。'], 'tiny','start',24)
text(W/2,2625,'PRISMA 2020 结构适应性展示，仅报告领域语料识别、筛选与纳入过程；不据此宣称完成系统综述。','tiny')
text(W/2,2663,'Web of Science 核心合集；未纳入 CNKI','tiny')
parts.append('</svg>')
OUT.parent.mkdir(parents=True,exist_ok=True)
OUT.write_text('\n'.join(parts),encoding='utf-8')
print(f'Wrote {OUT}')
