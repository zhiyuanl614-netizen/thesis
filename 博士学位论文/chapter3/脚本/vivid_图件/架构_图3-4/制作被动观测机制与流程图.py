#!/usr/bin/env python3
"""图3-4：冷端与网端监测控制设备、参数及信息关联示意。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math, os, sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'脚本/vivid_图件/data'))
from 学术图文字 import AcademicText, VerticalLayoutDraw
OUT=Path(os.environ.get('CHAPTER3_FIGURE_OUTPUT_DIR',ROOT/'图片/vivid_图件'))/'图3-4_信息层闭环结构_300dpi.png'
W,H=4400,4460
BLUE='#174994';GREEN='#006C3B';RED='#C00000'
OUTPUT_HEIGHT=3940
im=Image.new('RGB',(W,OUTPUT_HEIGHT),'white');raw_draw=ImageDraw.Draw(im)
draw=VerticalLayoutDraw(raw_draw,[0, 1420, 2628, 2970, 3950, 4460],[0, 1190, 2398, 2680, 3500, 3940])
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
def box(rect,color=BLUE):
    draw.rounded_rectangle(rect,radius=22,fill=tint(color,.035),outline=tint(color,.72),width=5)
def dot(x,y,color=BLUE,r=12):
    draw.ellipse((x-r,y-r,x+r,y+r),fill=tint(color,.95),outline='white',width=3)
def node(rect,color=BLUE):
    draw.rounded_rectangle(rect,radius=15,fill='white',outline=color,width=7)

# Full physical illustration at the centre; every callout has its own target.
base=Image.open(ROOT/'data/figure2_assets/图3-2_用户提供机制底图.png').convert('RGBA')
base=base.resize((4200,round(4200*base.height/base.width)),Image.Resampling.LANCZOS)
im.paste(base,(100,round(draw.y(1420))),base)

def port(x,y,color):
    draw.ellipse((x-24,y-24,x+24,y+24),fill='white',outline=color,width=7)
    dot(x,y,color,7)
def leader(points,color=BLUE,dash=True):
    # White underlay keeps the leader legible across the original illustration.
    line(points,'#FFFFFF',18)
    a,b=points[-2:];dx,dy=b[0]-a[0],b[1]-a[1];d=math.hypot(dx,dy)
    tip=(b[0]-36*dx/d,b[1]-36*dy/d)
    arrow(points[:-1]+[tip],color,7,.85,dash)
    port(*b,color)

# Cold-end leaders: order follows the main equipment from left to right.
# A shared callout for intake and basin deliberately branches to TWO physical objects.
leader([(500, 1130), (500, 1220), (570, 1220), (570, 2070)],BLUE)
leader([(570, 1220), (1180, 1220), (1180, 2315), (1410, 2315)],BLUE)
leader([(1350, 1130), (1350, 1310), (1600, 1310), (1600, 2465)],BLUE)
leader([(2200, 1130), (2200, 1220), (1840, 1220), (1840, 1820)],BLUE)
leader([(3050, 1130), (3050, 1310), (2175, 1310), (2175, 1850)],BLUE)
leader([(3900, 1130), (3900, 1380), (2450, 1380), (2450, 2465), (2245, 2465)],BLUE)

# Grid leaders are routed BELOW the artwork to avoid the cold-end callouts.
leader([(600, 2970), (600, 2650), (2780, 2650), (2780, 2225)],GREEN)
leader([(1665, 2970), (1665, 2730), (3260, 2730), (3260, 2295)],GREEN)
leader([(2730, 2970), (2730, 2810), (3535, 2810), (3535, 2080)],GREEN)
leader([(3795, 2970), (3795, 2890), (4050, 2890), (4050, 1970)],GREEN)

txt(2200,90,'冷端：监测和控制设备及参数',112,BLUE,True,maxw=4000)
cold=[
 ('补水与\n集水池',['水池水位 h','补水流量']),
 ('循环水泵',['启停 / 转速','电流 / 振动']),
 ('冷却塔',['进出口水温','环境\n湿球温度']),
 ('循环水管路',['流量 / 压力','凝汽器\n进出口水温']),
 ('凝汽器',['背压 / 真空','传热端差']),
]
for i,(title,params) in enumerate(cold):
    x=100+i*850;cx=x+400
    box((x,180,x+800,1130),BLUE)
    txt(cx,350,title,100,BLUE,True,maxw=750)
    line([(x+40,520),(x+760,520)],BLUE,3,.24)
    txt(cx,690,params[0],92,BLUE,maxw=745)
    txt(cx,950,params[1],92,BLUE,maxw=745)

# Grid heading is below its device cards; routes are staggered without crossing.
txt(2200,4080,'网端：监测和控制设备及参数',112,GREEN,True,maxw=2800)
grid=[
 ('发电机组\n与并网点',['有功 P / 无功 Q','电压 U\n并网状态']),
 ('升压站设备',['母线电压 / 频率','主变负载\n开关状态']),
 ('输电线路\n与断面',['有功 / 无功潮流','电流 / 传输限额']),
 ('负荷节点\n与供电区',['有功 / 无功负荷','供电状态\n缺供功率']),
]
for i,(title,params) in enumerate(grid):
    x=100+i*1065;cx=x+500
    box((x,2970,x+1000,3950),GREEN)
    txt(cx,3155,title,100,GREEN,True,maxw=950)
    line([(x+40,3310),(x+960,3310)],GREEN,3,.24)
    txt(cx,3460,params[0],92,GREEN,maxw=940)
    txt(cx,3790,params[1],92,GREEN,maxw=940)

# Compact legend replaces explanatory paragraphs and both model-subset boxes.
line([(100,4210),(4300,4210)],BLUE,4,.20)
arrow([(170,4320),(440,4320)],BLUE,8,.85,True)
txt(510,4320,'冷端信息传输',92,BLUE,anchor='lm')
arrow([(1740,4320),(2010,4320)],GREEN,8,.85,True)
txt(2080,4320,'网端信息传输',92,GREEN,anchor='lm')
port(3380,4320,BLUE)
txt(3450,4320,'设备关联点',92,BLUE,anchor='lm')

for i,(text,a) in enumerate(records):
    for other,b in records[i+1:]:
        ox=min(a[2],b[2])-max(a[0],b[0]);oy=min(a[3],b[3])-max(a[1],b[1])
        assert ox<=0 or oy<=0,('text overlap',text,other)
draw.rounded_rectangle((40,20,W-40,H-10),radius=24,outline=tint(BLUE,.19),width=4)
OUT.parent.mkdir(parents=True,exist_ok=True)
typography.check('图3-4')
im.save(OUT,dpi=(300,300))
print('Saved',OUT,im.size,'SimSun + Times New Roman; all text 10.5 pt, black')
