#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Frequency-filtered, single-disk community layout for Figure 2-3 (candidate only).

All selected entities share one force-directed circular field. Communities are detected
from topology (Louvain), not separated by ontology type. The chart is regenerated from CSV.
Requires NetworkX 3.x and NumPy (already listed in the chapter's Python environment notes).
"""
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape
import csv, math
import networkx as nx

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'01_数据表'/'05_清洗归一图_L2_clean'
OUT=ROOT/'03_图件'/'图2-3_全圆聚类候选.svg'
W,H=1800,1320
THRESHOLD=15
COLORS=['#2769B2','#D65F5F','#2A9477','#8D63B6','#D18A27','#297E9D','#B44F91','#71823B','#596B86','#C66E3E']

def read(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
nodes={r['l2_clean_id']:r for r in read(DATA/'nodes_l2_clean.csv') if r['type']!='SRC' and int(r['doc_count_lb'])>=2 and int(r['raw_mentions'])>=THRESHOLD}
all_edges=[e for e in read(DATA/'edges_l2_clean.csv') if e['source_clean'] in nodes and e['target_clean'] in nodes and e['source_clean']!=e['target_clean']]
G=nx.Graph();G.add_nodes_from(nodes)
for e in all_edges:
 a,b=sorted((e['source_clean'],e['target_clean']))
 if G.has_edge(a,b):G[a][b]['weight']+=1
 else:G.add_edge(a,b,weight=1)
assert len(nodes)==193 and len(all_edges)==1563 and G.number_of_edges()==1067,(len(nodes),len(all_edges),G.number_of_edges())
communities=nx.community.louvain_communities(G,weight='weight',resolution=1.0,seed=42)
communities=sorted(communities,key=lambda c:(-len(c),min(c)))
community_of={k:i for i,c in enumerate(communities) for k in c}
# Force-directed spring coordinates are computed jointly for all selected nodes; a radial warp
# fills the circular viewport without partitioning nodes into type-specific sectors.
layout_weight={(a,b):1.0+math.log1p(d['weight']) for a,b,d in G.edges(data=True)}
Hgraph=nx.Graph();Hgraph.add_nodes_from(G)
for (a,b),w in layout_weight.items():Hgraph.add_edge(a,b,weight=w)
pos=nx.spring_layout(Hgraph,k=4.0,iterations=500,seed=42,weight='weight',scale=None)
mx=sum(float(p[0]) for p in pos.values())/len(pos);my=sum(float(p[1]) for p in pos.values())/len(pos)
raw={k:(float(v[0])-mx,float(v[1])-my) for k,v in pos.items()}
rmax=max(math.hypot(x,y) for x,y in raw.values()) or 1
CX,CY,R=590,660,475
coords={}
for k,(x,y) in raw.items():
 r=math.hypot(x,y)/rmax;theta=math.atan2(y,x);rr=R*.94*math.sqrt(r)
 coords[k]=(CX+rr*math.cos(theta),CY+rr*math.sin(theta))
# Node degrees and sizes, all computed on the filtered simple graph.
deg=dict(G.degree())
# monotone-chain hull for gentle community backplates

def hull(points):
 pts=sorted(set((round(x,2),round(y,2)) for x,y in points))
 if len(pts)<3:return pts
 def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
 lo=[]
 for p in pts:
  while len(lo)>=2 and cross(lo[-2],lo[-1],p)<=0:lo.pop()
  lo.append(p)
 hi=[]
 for p in reversed(pts):
  while len(hi)>=2 and cross(hi[-2],hi[-1],p)<=0:hi.pop()
  hi.append(p)
 return lo[:-1]+hi[:-1]

S=[]
def add(s):S.append(s)
def txt(x,y,s,size=14,color='#334155',weight=400,anchor='middle',extra=''):
 add(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="Noto Sans CJK SC,Microsoft YaHei,sans-serif" font-size="{size}px" font-weight="{weight}" fill="{color}" {extra}>{escape(str(s))}</text>')
def poly(points,fill,stroke,opacity=.1):
 if len(points)>=3:
  p=' '.join(f'{x:.1f},{y:.1f}' for x,y in points)
  add(f'<polygon points="{p}" fill="{fill}" fill-opacity="{opacity}" stroke="{stroke}" stroke-opacity="0.45" stroke-width="1.4"/>')
def line(x1,y1,x2,y2,color,width,opacity):add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" stroke-width="{width:.2f}" stroke-opacity="{opacity:.3f}"/>')
def ellipse(x,y,rx,ry,fill,stroke='none',sw=0,op=1):add(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}"/>')

add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="#FFFFFF"/>')
txt(900,35,'跨文献共识核心网：高频节点与拓扑聚类',27,'#24344A',700)
txt(900,65,f'doc_lb ≥ 2  ·  raw_mentions ≥ {THRESHOLD}  ·  {len(nodes)} 节点  ·  {len(all_edges):,} 条关系记录 / {G.number_of_edges():,} 个节点对',15,'#64748B',450)
# Circular boundary and light inner guide.
ellipse(CX,CY,R,R,'#FCFDFE','#9AA8B9',1.7,.62)
ellipse(CX,CY,R*.66,R*.66,'none','#DCE3EB',1,.55)
# Community hulls show topological groups across the same shared disk.
for ci,c in enumerate(communities):
 col=COLORS[ci%len(COLORS)];pts=[coords[k] for k in c];h=hull(pts)
 if len(h)>=3:poly(h,col,col,.095)
 elif pts:ellipse(pts[0][0],pts[0][1],20,20,col,col,1,.09)
# Faint all selected endpoint links, colored within community and neutral across groups.
for a,b,d in G.edges(data=True):
 ca,cb=community_of[a],community_of[b]
 col=COLORS[ca%len(COLORS)] if ca==cb else '#9CA8B7'
 line(*coords[a],*coords[b],col,.35 if ca!=cb else .52,.055 if ca!=cb else .12)
# Highlight strongest endpoint pairs without implying direction.
ranked=sorted(G.edges(data=True),key=lambda e:(-e[2]['weight'],e[0],e[1]))
for a,b,d in ranked[:36]:
 ca,cb=community_of[a],community_of[b];col=COLORS[ca%len(COLORS)] if ca==cb else '#43556D'
 line(*coords[a],*coords[b],col,1.0+min(2.2,d['weight']*.25),.45)
# Nodes: community color; size encodes source mention frequency, with high-frequency node labels.
max_mentions=max(int(v['raw_mentions']) for v in nodes.values());label_keys=set(sorted(nodes,key=lambda k:(-int(nodes[k]['raw_mentions']),-deg[k],k))[:12])
for k,v in nodes.items():
 x,y=coords[k];ci=community_of[k];col=COLORS[ci%len(COLORS)]
 mentions=int(v['raw_mentions']);rad=3.0+6.5*math.sqrt(mentions/max_mentions)
 ellipse(x,y,rad,rad,col,'#FFFFFF',.75,.94)
# Label high-frequency names with a white text halo for legibility.
for k in label_keys:
 x,y=coords[k];name=nodes[k]['canon_name'];col=COLORS[community_of[k]%len(COLORS)]
 label=name if len(name)<=25 else name[:23]+'…'
 txt(x+10,y-8,label,12,col,650,'start','paint-order="stroke" stroke="#FFFFFF" stroke-width="4px" stroke-linejoin="round"')
# Side legend: data-derived community sizes and representative nodes.
rect_x,rect_w=1110,650
add(f'<rect x="{rect_x}" y="115" width="{rect_w}" height="1035" rx="16" fill="#FFFFFF" stroke="#D9E0E8" stroke-width="1.5"/>')
txt(rect_x+28,151,'拓扑社区（Louvain，颜色区分社区）',18,'#334155',700,'start')
txt(rect_x+28,179,'代表节点按关系度排序；圆内节点颜色对应左侧社区',12,'#718096',400,'start')
row_y=218;row_h=99
for ci,c in enumerate(communities):
 col=COLORS[ci%len(COLORS)];y=row_y+ci*row_h
 add(f'<circle cx="{rect_x+32}" cy="{y+8}" r="9" fill="{col}"/>')
 txt(rect_x+54,y+13,f'C{ci+1}  ·  {len(c)} 节点',14,col,700,'start')
 # top frequent nodes within this community, sorted by raw mentions then degree
 reps=sorted(c,key=lambda k:(-int(nodes[k]['raw_mentions']),-deg[k],k))[:3]
 reptext='、'.join(nodes[k]['canon_name'][:14] for k in reps)
 txt(rect_x+54,y+40,'代表：'+reptext,12,'#4B586B',500,'start')
 type_counts=Counter(nodes[k]['type'] for k in c);top_types=' / '.join(f'{t}:{n}' for t,n in type_counts.most_common(3))
 txt(rect_x+54,y+64,'类别构成：'+top_types,11,'#7B8795',400,'start')
 if ci<len(communities)-1:line(rect_x+22,y+82,rect_x+rect_w-22,y+82,'#E5E9EF',.8,.8)
# Footer interpretation key
line(75,1204,122,1204,'#9CA8B7',.7,.3);txt(133,1209,'关系（浅线：全部端点对；深线：权重最高 36 对）',12,'#69778A',400,'start')
ellipse(650,1204,8,8,'#66788E');txt(668,1209,'节点大小 ∝ raw_mentions',12,'#69778A',400,'start')
txt(1200,1209,'显示频次筛选子图；布局不表示因果方向',12,'#69778A',400)
add('</svg>')
OUT.write_text('\n'.join(S),encoding='utf-8')
print(f'Wrote {OUT.name}: {len(nodes)} nodes, {G.number_of_edges()} pairs, {len(all_edges)} records, {len(communities)} Louvain communities; sizes={sorted(map(len,communities),reverse=True)}')
