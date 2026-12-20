#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Circular category-cluster layout experiment for current Figure 2-3.

Builds the circle from L2_clean CSV data: semantic category clusters lie on a circle,
entities occupy compact per-category discs, and observed edges/bundles are re-drawn.
No raster reference image is embedded.
"""
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape
import csv, hashlib, math

ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'01_数据表'/'05_清洗归一图_L2_clean'
OUT=ROOT/'03_图件'/'图2-3_共识核心网类别聚类拓扑.svg'; W,H=1800,1320
ORDER=['FAC','SYS','DIS','IMP','CAS','IND','MTH','STR','THY']
NAME={'FAC':'设施设备','SYS':'系统','DIS':'故障扰动','IMP':'影响评价','CAS':'研究案例','IND':'评价指标','MTH':'方法模型','STR':'优化策略','THY':'基础理论'}
COLOR={'FAC':'#1757B7','SYS':'#0B929D','DIS':'#E11A1D','IMP':'#E9781B','CAS':'#566579','IND':'#6B50B4','MTH':'#078650','STR':'#0D8EBA','THY':'#8A5A23'}
LAYER={'FAC':'physical','SYS':'physical','DIS':'physical','IMP':'physical','MTH':'method','IND':'method','THY':'method','STR':'method','CAS':'validation'}
LAYER_COLOR={'physical':'#2D66C6','method':'#3C9F75','validation':'#718096'}
CENTER=(900,690); ORBIT=360
ANGLES={'THY':250,'STR':290,'MTH':330,'IND':370,'CAS':410,'IMP':450,'DIS':490,'SYS':530,'FAC':570}
def read(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
nodes={r['l2_clean_id']:r for r in read(DATA/'nodes_l2_clean.csv') if r['type']!='SRC' and int(r['doc_count_lb'])>=2}
edges=[e for e in read(DATA/'edges_l2_clean.csv') if e['source_clean'] in nodes and e['target_clean'] in nodes]
assert len(nodes)==1743 and len(edges)==4249
count=Counter(r['type'] for r in nodes.values());degree=Counter();connected=set();pair=Counter()
for e in edges:
 a,b=e['source_clean'],e['target_clean'];degree[a]+=1;degree[b]+=1;connected.update((a,b))
 ta,tb=nodes[a]['type'],nodes[b]['type']
 if ta!=tb:pair[tuple(sorted((ta,tb)))]+=1
isolated={t:sum(1 for k,v in nodes.items() if v['type']==t and k not in connected) for t in ORDER}
examples={'FAC':'FAC::pump','SYS':'SYS::water distribution network','DIS':'DIS::earthquake','IMP':'IMP::power outage','CAS':'CAS::cascading failure','IND':'IND::pga','MTH':'MTH::milp','STR':'STR::hardening','THY':'THY::fragility curve'}
for t,k in examples.items(): assert k in nodes
layer_total=Counter()
for t,n in count.items():layer_total[LAYER[t]]+=n
ranked=pair.most_common();cut=ranked[7][1];bundles=[(p,n) for p,n in ranked if n>=cut]
# Equal angular spacing of nine category centroids; bubble area reflects class size (with a readable minimum).
centers={t:(CENTER[0]+ORBIT*math.cos(math.radians(ANGLES[t])),CENTER[1]+ORBIT*math.sin(math.radians(ANGLES[t]))) for t in ORDER}
radius={t:22+88*math.sqrt(count[t]/max(count.values())) for t in ORDER}
positions={}
for t in ORDER:
 cx,cy=centers[t];members=[k for k,v in nodes.items() if v['type']==t]
 live=[k for k in members if k in connected];alone=[k for k in members if k not in connected]
 for i,k in enumerate(live):
  rr=radius[t]*.72*math.sqrt((i+.5)/max(1,len(live)));a=i*2.399963229728653
  positions[k]=(cx+rr*math.cos(a),cy+rr*math.sin(a))
 for i,k in enumerate(alone):
  f=(i+.5)/max(1,len(alone));rr=radius[t]*(.78+.18*f);a=(i+.5)*2.399963229728653+.7
  positions[k]=(cx+rr*math.cos(a),cy+rr*math.sin(a))

S=[]
def add(s):S.append(s)
def txt(x,y,s,size=16,color='#344258',weight=400,anchor='middle'):
 add(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="Noto Sans CJK SC,Microsoft YaHei,sans-serif" font-size="{size}px" font-weight="{weight}" fill="{color}">{escape(str(s))}</text>')
def rect(x,y,w,h,stroke,fill='#FFFFFF',rx=8):add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.7"/>')
def path(d,stroke,width,opacity):add(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width:.2f}" stroke-opacity="{opacity:.3f}" stroke-linecap="round"/>')
def line(x1,y1,x2,y2,stroke,width=1,opacity=.6):path(f'M {x1:.1f},{y1:.1f} L {x2:.1f},{y2:.1f}',stroke,width,opacity)
def percent(n,d):return f'{100*n/d:.1f}%'
def arc(cx,cy,r,start,end):
 a1,a2=math.radians(start),math.radians(end);x1,y1=cx+r*math.cos(a1),cy+r*math.sin(a1);x2,y2=cx+r*math.cos(a2),cy+r*math.sin(a2)
 large=1 if end-start>180 else 0
 return f'M {x1:.1f},{y1:.1f} A {r},{r} 0 {large},1 {x2:.1f},{y2:.1f}'

add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="#FFFFFF"/>')
txt(900,32,'跨文献共识核心网（doc_lb ≥ 2；不含 SRC）',25,'#26364C',700)
# Semantic layer arcs frame the ring; radial placement itself is strictly circular.
for start,end,key in [(230,390,'method'),(390,430,'validation'),(430,590,'physical')]:
 add(f'<path d="{arc(*CENTER,500,start,end)}" fill="none" stroke="{LAYER_COLOR[key]}" stroke-width="2.4" stroke-dasharray="9 8" stroke-opacity="0.78"/>')
# Summary badges
for x,y,w,key in [(35,54,340,'physical'),(730,54,340,'validation'),(1425,54,340,'method')]:
 rect(x,y,w,62,LAYER_COLOR[key]);txt(x+w/2,y+24,{'physical':'物理与对象层','method':'方法与决策层','validation':'验证层'}[key],16,LAYER_COLOR[key],700)
 total=layer_total[key];txt(x+w/2,y+47,f'{total:,} 节点（{percent(total,1743)}）',13,LAYER_COLOR[key],600)
# Faint individual records provide the full graph texture.
for e in edges:
 a,b=e['source_clean'],e['target_clean'];x1,y1=positions[a];x2,y2=positions[b]
 h=hashlib.blake2b((a+'|'+b).encode(),digest_size=2).digest();bend=(int.from_bytes(h,'big')/65535-.5)*24
 dx,dy=x2-x1,y2-y1;d=max(1,math.hypot(dx,dy));mx=(x1+x2)/2-dy/d*bend;my=(y1+y2)/2+dx/d*bend
 path(f'M {x1:.1f},{y1:.1f} Q {mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}','#A1ACBA',.55,.065)
# Major category bundles (top 8, including the tied item) and count labels.
label={('FAC','SYS'):(525,555),('DIS','FAC'):(495,650),('DIS','SYS'):(505,792),('FAC','MTH'):(900,465),('MTH','SYS'):(812,636),('IND','SYS'):(866,747),('CAS','SYS'):(740,864),('CAS','MTH'):(1135,675),('FAC','IND'):(900,600)}
maxedge=max(n for _,n in bundles)
for (a,b),n in bundles:
 x1,y1=centers[a];x2,y2=centers[b];dx,dy=x2-x1,y2-y1;d=max(1,math.hypot(dx,dy));ux,uy=dx/d,dy/d
 sx,sy=x1+ux*(radius[a]+2),y1+uy*(radius[a]+2);ex,ey=x2-ux*(radius[b]+2),y2-uy*(radius[b]+2)
 bend=((ORDER.index(a)+ORDER.index(b))%2*2-1)*(34+(n%3)*12);mx=(sx+ex)/2-dy/d*bend;my=(sy+ey)/2+dx/d*bend
 path(f'M {sx:.1f},{sy:.1f} Q {mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}',COLOR[a],1.5+7*math.sqrt(n/maxedge),.62)
 lx,ly=label[(a,b)];rect(lx-19,ly-12,38,22,'#C9D1DC','#FFFFFF',3);txt(lx,ly+4,f'{n:,}',11,'#3D4D61',600)
# Category clusters
for t in ORDER:
 cx,cy=centers[t];r=radius[t];col=COLOR[t]
 add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r+4:.1f}" fill="{col}" fill-opacity="0.055" stroke="{col}" stroke-width="2.2"/>')
 for k,v in nodes.items():
  if v['type']!=t:continue
  x,y=positions[k];op=.91 if k in connected else .27;dr=1.65+min(1.45,.25*math.sqrt(degree[k]))
  add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{dr:.2f}" fill="{col}" fill-opacity="{op:.2f}"/>')
 rect(cx-22,cy-14,44,28,col,'#FFFFFF',8);txt(cx,cy+5,t,12,col,750)
# Perimeter callouts. Leader strokes connect label boxes to each corresponding node island.
for t in ORDER:
 cx,cy=centers[t];ux,uy=(cx-CENTER[0])/ORBIT,(cy-CENTER[1])/ORBIT
 lx,ly=CENTER[0]+520*ux,CENTER[1]+520*uy;w,h=272,88;x,y=lx-w/2,ly-h/2
 # nearest point on label box, and radial island edge
 sx,sy=lx-ux*w*.48,ly-uy*h*.42;tx,ty=cx-ux*(radius[t]+4),cy-uy*(radius[t]+4)
 line(sx,sy,tx,ty,COLOR[t],1.2,.68);rect(x,y,w,h,COLOR[t],'#FFFFFF',7)
 hub=nodes[examples[t]]['canon_name'];n=count[t];iso=isolated[t]
 txt(lx,y+19,f'{t} · {NAME[t]}',14,COLOR[t],700)
 txt(lx,y+41,f'{n} 节点（{percent(n,1743)}）｜孤立 {percent(iso,n)}',12,'#45546A',500)
 txt(lx,y+64,f'枢纽：{hub}（d={degree[examples[t]]}）',12,'#45546A',500)
# Compact interpretation line
line(390,1270,438,1270,'#A1ACBA',.8,.5);txt(447,1275,'单条记录',11,'#68778A',400,'start')
line(560,1270,610,1270,'#49899A',5,.65);txt(620,1275,'高频跨类边束（线宽与旁注为边数；含第8位并列项）',11,'#68778A',400,'start')
txt(1370,1275,'边方向未人工核验',11,'#68778A',400)
add('</svg>')
OUT.write_text('\n'.join(S),encoding='utf-8')
print('Generated circular candidate:',len(nodes),'nodes,',len(edges),'edges; cluster order=',ORDER)
