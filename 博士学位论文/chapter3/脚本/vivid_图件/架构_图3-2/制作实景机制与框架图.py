#!/usr/bin/env python3
"""图3-2：完整用户底图上的单幅冷端作用机理图。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math, os, sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'脚本/vivid_图件/data'))
from 学术图文字 import AcademicText, VerticalLayoutDraw
OUT=Path(os.environ.get('CHAPTER3_FIGURE_OUTPUT_DIR', ROOT/'图片/vivid_图件'))/'图3-2_冷端系统运行机理链_300dpi.png'
W,H=3600,2820
BLUE='#174994';GREEN='#006C3B';RED='#C00000'
OUTPUT_HEIGHT=2600
im=Image.new('RGB',(W,OUTPUT_HEIGHT),'white');raw_draw=ImageDraw.Draw(im)
draw=VerticalLayoutDraw(raw_draw,[0, 790, 1768, 2110, 2640, 2820],[0, 700, 1678, 1980, 2440, 2600])
typography=AcademicText(raw_draw,ROOT,W,OUTPUT_HEIGHT,5220000)
records=typography.records
def tint(color,alpha):
    c=tuple(int(color[i:i+2],16) for i in (1,3,5))
    return tuple(round(255*(1-alpha)+v*alpha) for v in c)
def txt(x,y,text,size=92,color=BLUE,bold=False,anchor='mm',maxw=None):
    # Legacy size/color arguments do not override the uniform 10.5 pt black text policy.
    return typography.text(x,draw.y(y),text,anchor=anchor,maxw=maxw)

def line(points,color=BLUE,width=7,alpha=1,dash=False):
    color=tint(color,alpha)
    if not dash:
        draw.line(points,fill=color,width=width,joint='curve');return
    for a,b in zip(points,points[1:]):
        dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
        for s in range(0,int(length),42):
            t=s/length;u=min(s+24,length)/length
            draw.line([(a[0]+t*dx,a[1]+t*dy),(a[0]+u*dx,a[1]+u*dy)],fill=color,width=width)
def arrow(points,color=BLUE,width=7,alpha=1,dash=False):
    line(points,color,width,alpha,dash)
    a,b=points[-2:];theta=math.atan2(b[1]-a[1],b[0]-a[0]);length=29
    draw.polygon([b,(b[0]-length*math.cos(theta-.47),b[1]-length*math.sin(theta-.47)),(b[0]-length*math.cos(theta+.47),b[1]-length*math.sin(theta+.47))],fill=tint(color,alpha))
def label(x,top,title,body,color=BLUE,height=560):
    left=x-525;right=x+525;bottom=top+height
    draw.rounded_rectangle((left,top,right,bottom),radius=22,
        fill=tint(color,.035),outline=tint(color,.72),width=5)
    txt(x,top+110,title,104,color,True,maxw=1000)
    line([(left+50,top+205),(right-50,top+205)],color,4,.23)
    for i,text in enumerate(body):
        txt(x,top+310+i*125,text,92,BLUE,maxw=990)
        bounds=records[-1][1]
        assert bounds[0]>left+25 and bounds[2]<right-25 and bounds[3]<bottom-20,('text outside annotation frame',text,bounds)

def endpoint(x,y,color):
    draw.ellipse((x-10,y-10,x+10,y+10),fill=tint(color,.8))

# One integrated scene; the frame groups the six annotations, not separate subfigures.
draw.rounded_rectangle((40,40,3560,2780),radius=24,outline=tint(BLUE,.19),width=4)
base=Image.open(ROOT/'data/figure2_assets/图3-2_用户提供机制底图.png').convert('RGBA')
base=base.resize((3400,round(3400*base.height/base.width)),Image.Resampling.LANCZOS)
im.paste(base,(100,round(draw.y(790))),base)

# Solid orthogonal leaders connect annotations to equipment. They are not causal arrows.
line([(625,660),(625,1160),(1000,1160),(1000,1340)],RED,6,.65)
line([(1800,660),(1800,725),(1510,725),(1510,870)],GREEN,6,.65)
line([(2975,660),(2975,975),(2240,975),(2240,1230)],RED,6,.65)
endpoint(1510,870,GREEN);endpoint(2240,1230,RED)

label(625,100,'外来补水中断',['补水输入降为零'],RED)
label(1800,100,'排热与水量损失',['向环境排热','蒸发 / 排污 / 飘滴'],GREEN)
label(2975,100,'机组与电网',['背压影响出力能力','保护退出→注入损失'],RED)

x,y=1000,1340
line([(x-36,y-33),(x+36,y+33)],RED,10)
line([(x-36,y+33),(x+36,y-33)],RED,10)

for x,y,text in [(350,1550,'外来补水'),(1110,1000,'冷却塔'),(800,1590,'集水池'),(1260,1780,'循环水泵'),(1700,1800,'凝汽器'),(2650,1100,'汽轮发电机'),(3250,1550,'电网')]:
    txt(x,y,text,92,BLUE,maxw=1000)

line([(1160,1530),(1050,1530),(1050,1940),(625,1940),(625,2110)],BLUE,6,.6)
line([(1400,1660),(1530,1660),(1530,1980),(1800,1980),(1800,2110)],BLUE,6,.6)
line([(1980,1690),(2130,1690),(2130,1930),(2975,1930),(2975,2110)],BLUE,6,.6)
for x,y in [(1160,1530),(1400,1660),(1980,1690)]:endpoint(x,y,BLUE)
label(625,2110,'水量缓冲',['存水消耗','水位逐步下降'],BLUE,530)
label(1800,2110,'循环供水约束',['水位约束泵目标流量','实际流量滞后响应'],BLUE,530)
label(2975,2110,'凝汽器热动态',['水侧取热减弱','蓄热推动背压升高'],BLUE,530)

# The only dashed arrow is the internal output-to-thermal-input feedback.
arrow([(2320,1470),(2320,1560),(2060,1560),(2060,1600),(1980,1600)],GREEN,8,.95,True)
txt(2780,1660,'实际出力 → 热输入',92,GREEN,maxw=1050)

# Line-style legend, separated from model descriptions.
line([(300,2700),(540,2700)],BLUE,6,.6)
txt(625,2700,'设备与说明对应',92,BLUE,anchor='lm')
arrow([(1900,2700),(2140,2700)],GREEN,8,.95,True)
txt(2225,2700,'冷端内部反馈',92,GREEN,anchor='lm')

# Check the authored text bounds and inter-label collisions.
for i,(text,a) in enumerate(records):
    for other,b in records[i+1:]:
        ox=min(a[2],b[2])-max(a[0],b[0]);oy=min(a[3],b[3])-max(a[1],b[1])
        assert ox<=0 or oy<=0,('text overlap',text,other)
OUT.parent.mkdir(parents=True,exist_ok=True)
typography.check('图3-2')
im.save(OUT,dpi=(300,300))
print('Saved',OUT,im.size,'SimSun + Times New Roman; all text 10.5 pt, black')
