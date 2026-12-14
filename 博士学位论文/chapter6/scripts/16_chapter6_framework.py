"""Render the chapter-6 input and impact-model schematic; no simulation is run."""
from pathlib import Path
import os
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
from matplotlib.patches import FancyBboxPatch
font=os.environ.get('THESIS_CJK_FONT')
if font:
    font_manager.fontManager.addfont(font)
    plt.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
else:
    plt.rcParams['font.family']=['Noto Sans CJK SC','SimSun','DejaVu Sans']
fig,ax=plt.subplots(figsize=(7.1,4.1));fig.subplots_adjust(.025,.035,.975,.97)
ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off')
ink='#17283e';blue='#23598b';green='#147865';gold='#96581c'
def box(x,y,w,h,title,text,c):
    ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=.008',facecolor=c+'13',edgecolor=c,linewidth=1.1))
    ax.text(x,y+.055,title,ha='center',va='center',fontsize=12,color=ink,weight='bold')
    ax.text(x,y-.041,text,ha='center',va='center',fontsize=11,color=ink,linespacing=1.4)
def arrow(a,b):ax.annotate('',xy=b,xytext=a,arrowprops={'arrowstyle':'-|>','lw':1.35,'color':ink})
box(.245,.85,.45,.22,'第5章：系统侧缺供情景','PR（即 PRS）、SPD、DPD\n逐秒缺供功率及事件记录',blue)
box(.755,.85,.45,.22,'居民活动与用电数据','ATUS 时间利用日志\nACS 人口校准、RECS 电量标定',green)
box(.245,.535,.45,.22,'分钟级系统缺供比例','滤除数值微量缺供；按当秒负荷归一\n每 60 个样本取平均',blue)
box(.755,.535,.45,.22,'分钟级活动及用电曲线','工作日与周末；核心活动层\n将预警时刻放置于不同钟点',green)
arrow((.245,.728),(.245,.653));arrow((.755,.728),(.755,.653));arrow((.245,.414),(.34,.321));arrow((.755,.414),(.66,.321))
box(.50,.198,.65,.23,'居民缺供分配与活动影响估计','以 γ 表示居民停电比例相对系统缺供比例的倍率\n叠加固定削减顺序，估计中断人数、时长和活动用电量',gold)
ax.text(.5,.027,'系统缺供不是居民停电观测；活动影响取决于分配假设。',ha='center',fontsize=10,color=ink)
out=Path(__file__).resolve().parents[1]/'outputs/paper_figures_cn/图6-2_缺供与居民活动评估框架.png';out.parent.mkdir(parents=True,exist_ok=True);fig.savefig(out,dpi=360,facecolor='white')
