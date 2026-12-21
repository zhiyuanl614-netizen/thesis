#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gephi-like force-directed candidate for Figure 2-3 (does not alter the manuscript).

All eligible entity types are laid out jointly in one network. Node colors encode
Louvain topology communities, not entity categories. The layout draws on a spring
force model with stronger within-community attraction to obtain the familiar,
compact Gephi modularity-cluster appearance.
"""
from pathlib import Path
from collections import Counter
from xml.sax.saxutils import escape
import csv, math
import networkx as nx

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'01_数据表'/'05_清洗归一图_L2_clean'
OUT=ROOT/'03_图件'/'图2-3_Gephi风格拓扑候选.svg'
THRESHOLD=10
W,H=1800,1320
COLORS=['#6578C9','#E34F2F','#55B84A','#CC439B','#6B9625','#D99A16','#31A9C8','#9A4EB3','#C43B5B','#7A8795']

def read(name):
    with (DATA/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

nodes={r['l2_clean_id']:r for r in read('nodes_l2_clean.csv') if r['type']!='SRC' and int(r['doc_count_lb'])>=2 and int(r['raw_mentions'])>=THRESHOLD}
records=[e for e in read('edges_l2_clean.csv') if e['source_clean'] in nodes and e['target_clean'] in nodes and e['source_clean']!=e['target_clean']]
G=nx.Graph();G.add_nodes_from(nodes)
for e in records:
    a,b=sorted((e['source_clean'],e['target_clean']))
    if G.has_edge(a,b):G[a][b]['weight']+=1
    else:G.add_edge(a,b,weight=1)
communities=nx.community.louvain_communities(G,weight='weight',resolution=1.0,seed=27)
communities=sorted(communities,key=lambda c:(-len(c),min(c)))
community_of={u:i for i,c in enumerate(communities) for u in c}
# Use all nodes in one joint spring model. Louvain only modifies force weights;
# entity types are intentionally not used by the layout.
L=nx.Graph();L.add_nodes_from(G)
for u,v,d in G.edges(data=True):
    same=community_of[u]==community_of[v]
    L.add_edge(u,v,weight=(1.0+math.log1p(d['weight']))*(1.8 if same else .38))
positions=nx.spring_layout(L,k=1.25/math.sqrt(max(len(nodes),1)),iterations=900,weight='weight',seed=27,scale=1.0)
# Normalize to a centered, nearly circular organic silhouette while preserving relative layout.
xs=[float(x) for x,y in positions.values()];ys=[float(y) for x,y in positions.values()]
mx=sum(xs)/len(xs);my=sum(ys)/len(ys)
scale=min(700/(max(xs)-min(xs)),570/(max(ys)-min(ys)))
CX,CY=850,675
xy={u:(CX+(float(p[0])-mx)*scale,CY+(float(p[1])-my)*scale) for u,p in positions.items()}
degree=dict(G.degree());weighted=dict(G.degree(weight='weight'))

def add(s):out.append(s)
def label(x,y,s,size=18,color='#25354b',weight=600,anchor='middle',extra=''):
    add(f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-family="Noto Sans CJK SC,Microsoft YaHei,sans-serif" font-size="{size}px" font-weight="{weight}" fill="{color}" {extra}>{escape(str(s))}</text>')

out=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">','<rect width="100%" height="100%" fill="#FFFFFF"/>']
label(W/2,39,'水—电级联知识图谱跨文献共识核心网',27,'#25364A',700)
label(W/2,70,f'拓扑社区力导向布局  ·  doc_lb ≥ 2  ·  raw_mentions ≥ {THRESHOLD}  ·  {len(nodes)} 节点 / {G.number_of_edges():,} 节点对',15,'#758196',450)
# Light, fine edges first, colored by the source community (as in Gephi modularity view).
for u,v,d in G.edges(data=True):
    x1,y1=xy[u];x2,y2=xy[v];same=community_of[u]==community_of[v]
    color=COLORS[community_of[u]%len(COLORS)] if same else '#8490A0'
    opacity=.22 if same else .10
    width=.45+min(1.15,math.log1p(d['weight'])*.24)
    add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{width:.2f}" stroke-opacity="{opacity:.2f}"/>')
# Optional stronger edge accents for high-support pairs, preserving an undirected appearance.
for u,v,d in sorted(G.edges(data=True),key=lambda x:(-x[2]['weight'],x[0],x[1]))[:40]:
    if d['weight']<3: continue
    x1,y1=xy[u];x2,y2=xy[v];color=COLORS[community_of[u]%len(COLORS)] if community_of[u]==community_of[v] else '#677487'
    add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="1.2" stroke-opacity=".42"/>')
# Node size follows degree; node hue follows community membership (not ontology class).
maxd=max(weighted.values()) or 1
for u,r in nodes.items():
    x,y=xy[u];c=COLORS[community_of[u]%len(COLORS)];radius=4.0+7.3*math.sqrt(weighted[u]/maxd)
    add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{radius:.2f}" fill="{c}" fill-opacity=".96" stroke="#FFFFFF" stroke-width="1.15"><title>{escape(r["canon_name"])} · community {community_of[u]+1} · degree {degree[u]} · mentions {r["raw_mentions"]}</title></circle>')
# Label only the highest-degree nodes, mimicking a clean Gephi preview with labels enabled selectively.
label_ids=sorted(nodes,key=lambda u:(-weighted[u],-int(nodes[u]['raw_mentions']),u))[:15]
for u in label_ids:
    x,y=xy[u];name=nodes[u]['canon_name'];shown=name if len(name)<=19 else name[:18]+'…'
    label(x+10,y-9,shown,12,COLORS[community_of[u]%len(COLORS)],650,'start','paint-order="stroke" stroke="#FFFFFF" stroke-width="4px" stroke-linejoin="round"')
# compact community legend along the bottom
legend_y=1245; span=168
for i,c in enumerate(communities):
    x=65+i*span;col=COLORS[i%len(COLORS)]
    add(f'<circle cx="{x}" cy="{legend_y-5}" r="7" fill="{col}"/>')
    label(x+14,legend_y,f'C{i+1} · {len(c)}',12,'#536175',550,'start')
label(W/2,1295,'颜色表示拓扑社区（Louvain）；点大小 ∝ 加权度；边无向展示。布局不表示因果或传播路径。',12,'#7C8795',400)
add('</svg>')
OUT.write_text('\n'.join(out),encoding='utf-8')
print(f'Wrote {OUT}: nodes={len(nodes)}, records={len(records)}, pairs={G.number_of_edges()}, communities={list(map(len,communities))}')
