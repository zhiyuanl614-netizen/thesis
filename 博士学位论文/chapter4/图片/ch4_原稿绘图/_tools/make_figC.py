import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import FancyArrowPatch
import numpy as np

for f in fm.findSystemFonts():
    if 'CJK' in f or 'ZenHei' in f:
        fm.fontManager.addfont(f)
plt.rcParams['font.sans-serif'] = ['Noto Sans CJK SC', 'WenQuanYi Zen Hei']
plt.rcParams['axes.unicode_minus'] = False

OCHRE='#AD762F'; GREEN='#006C3B'; RED='#B52C29'; BLUE='#174994'; NAVY='#203758'; INK='#202C3B'
GREEN_T='#E9F1EC'; OCHRE_T='#F6EDDF'; BLUE_T='#EAEEF5'; RED_T='#F7E6E4'

fig,ax=plt.subplots(figsize=(11.2,12.4),dpi=200)
ax.set_xlim(0,12.6); ax.set_ylim(0,12.7); ax.axis('off')

def box(x,y,w,h,text,fc,ec,fs=10.5):
    ax.add_patch(plt.Rectangle((x,y),w,h,fc=fc,ec=ec,lw=1.8,zorder=3))
    ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=fs,color=INK,
            fontweight='bold',linespacing=1.32,zorder=4)

def arrow(x1,y1,x2,y2,color=INK,lw=2.0,style='-|>',ls='solid',rad=0.0):
    ax.add_patch(FancyArrowPatch((x1,y1),(x2,y2),arrowstyle=style,
        connectionstyle=f'arc3,rad={rad}',mutation_scale=17,lw=lw,
        color=color,linestyle=ls,shrinkA=1,shrinkB=1,zorder=2))

BW=6.6; X=1.6
box(X,10.55,BW,1.15,'可用量：Vta、qloss(ta)、AAT(ta)\n预警时刻 ta（首次或再规划，见 4.2.3 节）',GREEN_T,GREEN)
box(X,8.15,BW,1.55,'水量约束 DC-OPF（式（4-3）–（4-8））\nSPD 单次求解／DPD ≤60 s 间隔再规划\n节点平衡 s≦D＋支路 Fl＋爬坡限值',OCHRE_T,OCHRE)
box(X,5.72,BW,1.35,'出力设定值 PF* 与切负荷 sn,k\ncshed=1；ρ=0.45（有限网格选定，见 4.3.4 节）',GREEN_T,GREEN)
box(X,3.45,BW,1.4,'设定值施加冷端模型\nτp=10 s ／ τc=90 s ／ τT=300 s\n停机后轨迹终止；保护独立',BLUE_T,NAVY)
box(X,1.75,BW,0.95,'状态更新：V、PF、pb',GREEN_T,GREEN)
box(X,0.12,BW,1.0,'评价：ENS（左端点×1,800 样本）／峰值未供功率\nENS／需求电量（PRS 为 1.996／0.117／≈0）\n（口径见表4-5）',OCHRE_T,OCHRE)

# 侧边注
box(0.05,4.0,1.35,1.6,'背压 ≥15\nkPa(a)\n→ 机组跳机\n（保护独立）',RED_T,RED,9)
ax.plot([1.95,5.2],[5.5,4.9],ls=':',color=RED,lw=1.6,alpha=0.8)

box(0.05,0.12,1.35,1.55,'优化终点＝\n评价时域终点\n18,000 s\n（非 AAT）',BLUE_T,NAVY,9)

# 主流程箭头
arrow(X+BW/2,10.53,X+BW/2,9.73)
arrow(X+BW/2,8.13,X+BW/2,7.10)
arrow(X+BW/2,5.70,X+BW/2,4.88)
arrow(X+BW/2,3.43,X+BW/2,2.72)
arrow(X+BW/2,1.73,X+BW/2,1.14)

# DPD 回环
arrow(X+BW+0.05,2.3,X+BW+1.0,2.3,RED,2.6)
arrow(X+BW+1.0,2.3,X+BW+1.0,8.9,RED,2.6)
arrow(X+BW+1.0,8.9,X+BW+0.05,8.9,RED,2.6)
ax.text(X+BW+0.72,5.6,'DPD：\n59 次更新\n60 次 LP 检查',fontsize=9,color=RED,fontweight='bold',ha='left',va='center',linespacing=1.5)

fig.tight_layout(pad=0.25)
fig.savefig('图片/ch4_原稿绘图/FigureC_预警决策执行闭环.png',bbox_inches='tight',facecolor='white')
plt.close(fig)
print('FigureC regenerated (4.3.4 ref)')
