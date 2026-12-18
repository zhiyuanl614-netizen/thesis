#!/usr/bin/env python3
"""图3-3：在完整用户底图上组织退出事件与电网再调度机制。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math, os, sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'脚本/vivid_图件/data'))
from 学术图文字 import AcademicText, VerticalLayoutDraw
OUT=Path(os.environ.get('CHAPTER3_FIGURE_OUTPUT_DIR', ROOT/'图片/vivid_图件'))/'图3-3_电网侧级联运行机理链_300dpi.png'
W,H=3600,3150
BLUE='#174994';GREEN='#006C3B';RED='#C00000'
OUTPUT_HEIGHT=2860
im=Image.new('RGB',(W,OUTPUT_HEIGHT),'white');raw_draw=ImageDraw.Draw(im)
draw=VerticalLayoutDraw(raw_draw,[0, 790, 1768, 2110, 2840, 3150],[0, 700, 1678, 1990, 2620, 2860])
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

# Full, uncropped original equipment illustration as physical context.
draw.rounded_rectangle((40,40,3560,3110),radius=24,outline=tint(BLUE,.19),width=4)
base=Image.open(ROOT/'data/figure2_assets/图3-2_用户提供机制底图.png').convert('RGBA')
base=base.resize((3400,round(3400*base.height/base.width)),Image.Resampling.LANCZOS)
im.paste(base,(100,round(draw.y(790))),base)

# Solid non-directional leaders: descriptions of the illustrated components.
line([(625,660),(625,1160),(1000,1160),(1000,1340)],BLUE,6,.65)
line([(1800,660),(1800,725),(2240,725),(2240,1230)],RED,6,.65)
line([(2975,660),(2975,1000),(2760,1000),(2760,1420)],GREEN,6,.65)
endpoint(1000,1340,BLUE);endpoint(2240,1230,RED);endpoint(2760,1420,GREEN)
label(625,100,'上游扰动传导',['补水—冷端—机组','提供退出时刻与状态'],BLUE)
label(1800,100,'受影响机组退出',['节点2机组出力置零','形成发电注入缺额'],RED)
label(2975,100,'电网功率承接',['健康机组受约束增发','必要时允许切负荷'],GREEN)

# Names remain outside the equipment silhouettes.
txt(870,1710,'供水与冷端',92,BLUE)
txt(2610,1600,'节点2机组',92,RED)
txt(3250,1600,'电网与负荷',92,BLUE)

# The dashed event interface is not a physical pipe or information-control feedback.
arrow([(2240,1510),(2240,1930),(625,1930),(625,2110)],RED,8,.9,True)
txt(1520,1815,'机组退出事件',92,RED)

label(625,2110,'事件与时间组织',['事件节点：健康初值','60 s主间隔，含终点','1 s插值与左端点统计'],BLUE,730)
label(1800,2110,'多时段DC-OPF',['节点平衡与支路限额','出力上限与仅上爬坡','ENS与成本代理加权'],BLUE,730)
label(2975,2110,'供电后果与核验',['出力 / 潮流 / 切负荷','ENS / 峰值 / 利用率','平衡/限额/爬坡核验'],GREEN,730)
arrow([(1160,2480),(1265,2480)],BLUE,8,.9)
arrow([(2335,2480),(2440,2480)],BLUE,8,.9)

# One legend gives every added line type a unique meaning.
line([(160,3000),(330,3000)],BLUE,6,.65)
txt(390,3000,'设备对应',92,BLUE,anchor='lm')
arrow([(1190,3000),(1360,3000)],BLUE,8,.9)
txt(1420,3000,'计算传递',92,BLUE,anchor='lm')
arrow([(2240,3000),(2410,3000)],RED,8,.9,True)
txt(2470,3000,'退出事件输入',92,RED,anchor='lm')

# Check the authored text bounds and inter-label collisions.
for i,(text,a) in enumerate(records):
    for other,b in records[i+1:]:
        ox=min(a[2],b[2])-max(a[0],b[0]);oy=min(a[3],b[3])-max(a[1],b[1])
        assert ox<=0 or oy<=0,('text overlap',text,other)
OUT.parent.mkdir(parents=True,exist_ok=True)
typography.check('图3-3')
im.save(OUT,dpi=(300,300))
print('Saved',OUT,im.size,'SimSun + Times New Roman; all text 10.5 pt, black')
