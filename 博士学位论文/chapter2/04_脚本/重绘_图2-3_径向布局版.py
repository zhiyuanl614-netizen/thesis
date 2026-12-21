#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Recreate Figure 2-3 in the original radial cluster/network style from source CSV data.

No screenshot pixels are used. The 1,743 entity positions, 4,249 links, degree labels,
class shares, isolate rates and inter-class bundles are recomputed from L2_clean.
"""
from collections import Counter, defaultdict
from pathlib import Path
from xml.sax.saxutils import escape
import csv, hashlib, math

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'01_数据表'/'05_清洗归一图_L2_clean'
OUT=ROOT/'03_图件'/'已替换_图2-3_径向布局版.svg'
W,H=1800,1180
ORDER=['FAC','SYS','DIS','IMP','CAS','IND','MTH','STR','THY']
ZH={'FAC':'设施设备','SYS':'系统','DIS':'故障扰动','IMP':'影响评价','CAS':'研究案例','IND':'评价指标','MTH':'方法模型','STR':'优化策略','THY':'基础理论'}
COL={'FAC':'#1656B4','SYS':'#078B99','DIS':'#E31A1C','IMP':'#E97719','CAS':'#566477','IND':'#6752B5','MTH':'#078451','STR':'#118CB9','THY':'#8B5B24'}
LAYER={'FAC':'physical','SYS':'physical','DIS':'physical','IMP':'physical','MTH':'method','IND':'method','THY':'method','STR':'method','CAS':'validation'}
LAYER_NAME={'physical':'物理与对象层','method':'方法与决策层','validation':'验证层'}
LAYER_COLOR={'physical':'#2364C3','method':'#399D74','validation':'#718096'}
CENTERS={'FAC':(520,380),'SYS':(385,635),'DIS':(495,815),'IMP':(720,890),'CAS':(1110,805),'IND':(1325,610),'MTH':(1190,370),'STR':(930,205),'THY':(715,220)}

def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
nodes={r['l2_clean_id']:r for r in rows(DATA/'nodes_l2_clean.csv') if r['type']!='SRC' and int(r['doc_count_lb'])>=2}
edges=[e for e in rows(DATA/'edges_l2_clean.csv') if e['source_clean'] in nodes and e['target_clean'] in nodes]
assert len(nodes)==1743 and len(edges)==4249,(len(nodes),len(edges))
counts=Counter(n['type'] for n in nodes.values());degree=Counter();connected=set();pair_counts=Counter()
for e in edges:
    a,b=e['source_clean'],e['target_clean'];degree[a]+=1;degree[b]+=1;connected.update((a,b))
    ta,tb=nodes[a]['type'],nodes[b]['type']
    if ta!=tb:pair_counts[tuple(sorted((ta,tb)))]+=1
assert counts=={'FAC':684,'SYS':303,'MTH':301,'DIS':168,'IND':100,'CAS':95,'THY':49,'STR':31,'IMP':12},counts
layer_counts=Counter()
for t,n in counts.items():layer_counts[LAYER[t]]+=n
isolated={t:sum(1 for k,v in nodes.items() if v['type']==t and k not in connected) for t in ORDER}
examples={'FAC':'FAC::pump','SYS':'SYS::water distribution network','DIS':'DIS::earthquake','IMP':'IMP::power outage','CAS':'CAS::cascading failure','IND':'IND::pga','MTH':'MTH::milp','STR':'STR::hardening','THY':'THY::fragility curve'}
for t,key in examples.items():assert key in nodes
# Major cross-category bundles, including the tie at rank 8.
ranked=pair_counts.most_common();cut=ranked[7][1];bundles=[(p,n) for p,n in ranked if n>=cut]
assert len(bundles)==9 and dict(bundles).get(('FAC','SYS'))==1011

# Position entity dots within their category islands, deterministically and reproducibly.
positions={};radii={}
for t in ORDER:
    cx,cy=CENTERS[t];n=counts[t];rad=22+98*math.sqrt(n/max(counts.values()));radii[t]=rad
    members=[k for k,v in nodes.items() if v['type']==t]
    live=[k for k in members if k in connected];alone=[k for k in members if k not in connected]
    for i,key in enumerate(live):
        rr=rad*.72*math.sqrt((i+.5)/max(1,len(live)));theta=i*2.399963229728653
        positions[key]=(cx+rr*math.cos(theta),cy+rr*math.sin(theta))
    for i,key in enumerate(alone):
        frac=(i+.5)/max(1,len(alone));rr=rad*(.78+.18*frac);theta=(i+.5)*2.399963229728653+.7
        positions[key]=(cx+rr*math.cos(theta),cy+rr*math.sin(theta))

S=[]
def add(x):S.append(x)
def text(x,y,value,size=16,color='#243248',weight=400,anchor='middle'):
    add(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Noto Sans CJK SC,Microsoft YaHei,sans-serif" font-size="{size}px" font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')
def box(x,y,w,h,stroke,fill='#FFFFFF',rx=9):add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>')
def line(x1,y1,x2,y2,color='#8290A3',width=1,opacity=.6):add(f'<path d="M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}" fill="none" stroke="{color}" stroke-width="{width}" stroke-opacity="{opacity}"/>')
def cubic(d,color,width,opacity):add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width:.2f}" stroke-opacity="{opacity}" stroke-linecap="round"/>')
def percentage(n,total):return f'{100*n/total:.1f}%'

add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">')
add('<rect width="100%" height="100%" fill="#FFFFFF"/>')
# Dashed semantic orbit arcs, matching the early visual grammar.
for d,c in [
 ('M 510,128 C 232,160 125,385 151,622 C 173,817 344,965 697,984',LAYER_COLOR['physical']),
 ('M 580,116 C 795,54 1100,55 1352,180 C 1502,256 1571,425 1518,632',LAYER_COLOR['method']),
 ('M 1510,680 C 1465,856 1294,988 1082,1003 C 1000,1009 925,1003 855,989',LAYER_COLOR['validation'])]:
    add(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="2.3" stroke-dasharray="10 9" stroke-opacity="0.72"/>')
# Header and layer summary boxes
text(900,35,'跨文献共识核心网（doc_lb ≥ 2；不含 SRC）',25,'#26364C',700)
for layer,x,y,w in [('physical',68,68,205),('method',1515,68,215),('validation',1515,1036,215)]:
    n=layer_counts[layer]
    box(x,y,w,57,LAYER_COLOR[layer],'#FFFFFF',7)
    text(x+w/2,y+22,LAYER_NAME[layer],16,LAYER_COLOR[layer],700)
    text(x+w/2,y+43,f'{n:,} 节点（{percentage(n,1743)}）',13,LAYER_COLOR[layer],650)
text(900,76,'1,743 节点  /  4,249 边',17,'#66758A',600)
# Every evidence edge appears as a very light curved trace; key class bundles are highlighted after.
for e in edges:
    a,b=e['source_clean'],e['target_clean'];x1,y1=positions[a];x2,y2=positions[b]
    hx=hashlib.blake2b((a+'|'+b).encode(),digest_size=2).digest();off=(int.from_bytes(hx,'big')/65535-.5)*34
    dx,dy=x2-x1,y2-y1;dist=max(1,math.hypot(dx,dy));mx=(x1+x2)/2-dy/dist*off;my=(y1+y2)/2+dx/dist*off
    cubic(f'M {x1:.1f},{y1:.1f} Q {mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}','#9AA7B7',.55,.075)
# Thick top category-pair bundles with labels; no direction is implied.
label_pos={('FAC','SYS'):(445,511),('DIS','FAC'):(523,514),('DIS','SYS'):(376,725),('FAC','MTH'):(855,327),('MTH','SYS'):(782,488),('IND','SYS'):(855,572),('CAS','SYS'):(774,694),('CAS','MTH'):(1090,555),('FAC','IND'):(932,469)}
max_pair=max(n for _,n in bundles)
for pair,n in bundles:
    a,b=pair;x1,y1=CENTERS[a];x2,y2=CENTERS[b];r1,r2=radii[a],radii[b]
    dx,dy=x2-x1,y2-y1;dist=max(1,math.hypot(dx,dy));ux,uy=dx/dist,dy/dist
    sx,sy=x1+ux*(r1+3),y1+uy*(r1+3);ex,ey=x2-ux*(r2+3),y2-uy*(r2+3)
    sign=1 if (ORDER.index(a)+ORDER.index(b))%2 else -1
    bend=sign*(25+(ORDER.index(a)*11+ORDER.index(b)*7)%38)
    mx,my=(sx+ex)/2-dy/dist*bend,(sy+ey)/2+dx/dist*bend
    width=1.5+7.0*math.sqrt(n/max_pair)
    cubic(f'M {sx:.1f},{sy:.1f} Q {mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}',COL[a],width,.58)
    lx,ly=label_pos[pair];box(lx-20,ly-13,40,24,'#C6CFDA','#FFFFFF',3);text(lx,ly+5,f'{n:,}',12,'#3B4B60',600)
# Cluster halos, nodes and central type labels.
for t in ORDER:
    cx,cy=CENTERS[t];rad=radii[t];col=COL[t]
    add(f'<circle cx="{cx}" cy="{cy}" r="{rad+3:.1f}" fill="{col}" fill-opacity="0.055" stroke="{col}" stroke-width="2.3"/>')
    for key,r in nodes.items():
        if r['type']!=t:continue
        x,y=positions[key];op=.92 if key in connected else .30
        rr=1.7+min(1.5,.26*math.sqrt(degree[key]))
        add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{rr:.2f}" fill="{col}" fill-opacity="{op:.2f}"/>')
    box(cx-24,cy-15,48,30,col,'#FFFFFF',8);text(cx,cy+6,t,13,col,750)
# Type-specific callouts around the perimeter.
callouts={
 'FAC':(45,285,270,88,'FAC · 设施设备'), 'SYS':(18,582,260,88,'SYS · 系统'),
 'DIS':(108,858,250,88,'DIS · 故障扰动'), 'IMP':(576,1020,270,86,'IMP · 影响评价'),
 'CAS':(1117,928,270,88,'CAS · 研究案例'), 'IND':(1503,567,270,88,'IND · 评价指标'),
 'MTH':(1480,205,288,88,'MTH · 方法模型'), 'STR':(804,126,255,88,'STR · 优化策略'),
 'THY':(522,126,255,88,'THY · 基础理论')}
leader_to={'FAC':(414,366),'SYS':(312,635),'DIS':(435,817),'IMP':(709,925),'CAS':(1100,858),'IND':(1376,610),'MTH':(1274,354),'STR':(949,235),'THY':(711,255)}
for t,(x,y,w,h,title) in callouts.items():
    cx,cy=CENTERS[t];tx,ty=leader_to[t]
    # nearest point on card edge toward the cluster
    bx=x+w/2;by=y+h/2
    if abs(tx-bx)>abs(ty-by): sx=x+w if tx>bx else x;sy=by
    else:sx=bx;sy=y+h if ty>by else y
    line(sx,sy,tx,ty,COL[t],1.2,.72)
    box(x,y,w,h,COL[t],'#FFFFFF',7)
    n=counts[t];iso=isolated[t];ex=nodes[examples[t]];hub=ex['canon_name'];d=degree[examples[t]]
    text(x+w/2,y+20,title,14,COL[t],700)
    text(x+w/2,y+43,f'{n:,} 节点（{percentage(n,1743)}）｜孤立 {percentage(iso,n)}',12,'#415067',500)
    text(x+w/2,y+65,f'枢纽：{hub}（d={d}）',12,'#415067',500)
# A short legend helps interpret the pale background web and the bolder class bundles.
line(480,1125,530,1125,'#9AA7B7',.8,.35);text(540,1130,'图内浅线：单条关系记录',12,'#657386',400,'start')
line(790,1125,845,1125,'#3E8094',5,.7);text(855,1130,'彩色弧线：跨类别高频边束（线宽按边数；第8位并列项均列）',12,'#657386',400,'start')
text(900,1164,'节点点径随度增大；浅色外圈为孤立节点。边线不表示经人工核验的方向或因果。',12,'#748094',400)
add('</svg>')
OUT.parent.mkdir(parents=True,exist_ok=True);OUT.write_text('\n'.join(S),encoding='utf-8')
print(f'Wrote {OUT.name}: {len(nodes)} nodes / {len(edges)} edges; layer totals={dict(layer_counts)}; bundles={bundles}')
