"""Rebuild review figures from saved results; never runs the simulator."""
from pathlib import Path
import os,json,lzma,io
from docx import Document
from PIL import Image
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt, font_manager
from matplotlib.patches import FancyBboxPatch
import numpy as np
R=Path(__file__).resolve().parents[1]; O=R/'图片/拟定正文图'; O.mkdir(exist_ok=True)
font=os.environ.get('THESIS_CJK_FONT')
if font:
    font_manager.fontManager.addfont(font)
    mpl.rcParams['font.family']=font_manager.FontProperties(fname=font).get_name()
else:
    mpl.rcParams['font.family']=['Noto Sans CJK SC','SimSun','DejaVu Sans']
mpl.rcParams.update({'font.size':10,'axes.unicode_minus':False,'axes.spines.top':False,'axes.spines.right':False})
blue,green,red,orange,ink='#23598b','#147865','#aa353a','#96581c','#17283e'
with lzma.open(R/'结果/IEEE30_DCOPF/ieee30_selected_run.json.xz','rt') as f: main=json.load(f)
active=main['active']; alarm=active['alarm']; start=alarm/60
lat=json.loads((R/'结果/预警执行延迟敏感性.json').read_text())['cases']['IEEE30']; rows=lat['results']; solved=[x for x in rows if x['status']=='solved']; missed=[x for x in rows if x['status']!='solved']
assert len(solved)==5 and len(missed)==2

def save(fig,n,title):
    fig.savefig(O/f'图4-{n}_{title}.png',dpi=360,facecolor='white',bbox_inches='tight',pad_inches=.12);plt.close(fig)

def card(ax,x,y,text,color,w=.26,h=.18):
    ax.add_patch(FancyBboxPatch((x-w/2,y-h/2),w,h,boxstyle='round,pad=0.012',facecolor=color+'12',edgecolor=color,linewidth=1.1));ax.text(x,y,text,ha='center',va='center',color=ink)

def arrow(ax,a,b,color=blue,ls='-'):
    ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='-|>',color=color,linestyle=ls,lw=1.35,shrinkA=0,shrinkB=0))

# In this checkout the raw chapter-3 backplate is absent. Reuse the device strip embedded in Fig. 3-2.
source=Document(next((R.parent/'chapter3/手稿').glob('第3章*.docx')))
shape=source.inline_shapes[1]; part=source.part.related_parts[shape._inline.graphic.graphicData.pic.blipFill.blip.embed]
im=Image.open(io.BytesIO(part.blob)); assert im.size==(3600,2600)
fig=plt.figure(figsize=(7.1,5.35)); gs=fig.add_gridspec(2,1,height_ratios=[1,1.25],hspace=.12)
a=fig.add_subplot(gs[0]);a.imshow(im.crop((120,940,3480,1785)));a.axis('off');a.set_title('（a）冷却水回路与机组—电网设备基底',loc='left',color=ink)
a=fig.add_subplot(gs[1]);a.set(xlim=(0,1),ylim=(0,1));a.axis('off');a.set_title('（b）冷端—网端信息交互（工程概念）',loc='left',color=ink)
card(a,.16,.70,'冷端观测\n水位等状态量',blue,w=.25);card(a,.50,.70,'厂侧预警计算\n库存触发与余量估计',blue);card(a,.84,.70,'网侧调度\n网络和机组约束',green,w=.25)
arrow(a,(.296,.70),(.358,.70));arrow(a,(.642,.70),(.704,.70),green,'--');a.text(.67,.90,'预警状态、AAT、水量预算',ha='center',color=ink)
card(a,.84,.24,'机组负荷控制\n接收有功设定值',green,w=.25);arrow(a,(.84,.595),(.84,.345),green,'--');a.text(.81,.47,'调度指令',ha='right',color=ink)
card(a,.16,.24,'本地独立保护\n按本地判据动作',red,w=.25);a.text(.50,.04,'虚线：概念性厂网链路，不模拟通信网络',ha='center',color=ink)
save(fig,1,'冷端与网端的信息交互架构')

fig=plt.figure(figsize=(7.2,6.15));gs=fig.add_gridspec(2,1,height_ratios=[1.13,1],hspace=.28)
a=fig.add_subplot(gs[0]);a.set(xlim=(0,1),ylim=(0,1));a.axis('off');a.set_title('（a）计算接口与调度反馈',loc='left',color=ink)
for x,y,t,c in [(.16,.72,'冷端物理回放\n步长 1 s',blue),(.50,.72,'读取模型状态\n库存与损失率',blue),(.84,.72,'触发预警并估计\nAAT 与水量预算',blue),(.84,.31,'水量约束调度\nDC-OPF',green),(.50,.31,'施加有功设定值\n推进物理回放',green),(.16,.31,'本地保护\n独立判定',red)]:card(a,x,y,t,c,w=.27,h=.21)
for xx in [.16,.50]:arrow(a,(xx+.147,.72),(xx+.194,.72))
arrow(a,(.84,.602),(.84,.428),green);arrow(a,(.693,.31),(.647,.31),green);arrow(a,(.50,.427),(.50,.60),green,'--');a.text(.49,.045,'SPD：求解一次    DPD：更新状态后再规划（间隔 ≤60 s）',ha='center',color=ink)
a=fig.add_subplot(gs[1]);a.set_title('（b）触发后的事件时序',loc='left',color=ink);a.set(xlim=(-3,39),ylim=(-.65,2.05),yticks=[0,1],yticklabels=['主动策略','被动基准'],xlabel='相对首次预警时刻 / min');a.spines['left'].set_visible(False);a.tick_params(axis='y',length=0)
bound=(15231-alarm)/60; trip=(15376-alarm)/60
a.hlines(1,0,trip,color=blue);a.hlines(0,0,38,color=green);a.scatter([0,bound,trip],[1,1,1],c=[blue,blue,red],zorder=3);a.scatter([0],[0],color=green,zorder=3)
a.annotate('首次预警\n13,403 s',(0,1),xytext=(0,1.52),ha='center',arrowprops=dict(arrowstyle='-',color=blue));a.annotate('低水位边界\n约 +30.46 min',(bound,1),xytext=(25,1.56),ha='center',arrowprops=dict(arrowstyle='-',color=blue));a.annotate('背压保护',(trip,1),xytext=(35,.55),ha='center',arrowprops=dict(arrowstyle='-',color=red));a.text(0,-.32,'零延迟基准：同刻启动',ha='left',color=green);a.text(19,.14,'延迟试验另行推迟首次启动',ha='center',color=ink);a.set_xticks([0,10,20,30]);a.grid(axis='x',alpha=.16)
save(fig,2,'仿真架构与事件时序')

fig,ax=plt.subplots(3,1,sharex=True,figsize=(7.05,6.2),layout='constrained');styles=[('passive','PRS',red,'-'),('static','SPD',blue,'--'),('dynamic','DPD',green,'-.')]
for key,label,c,ls in styles:
    t=active[key]['trajectory']; gens=np.asarray(t['p_all_mw']); ix=t['affected_index']; power=(np.array(t['power_time_s'])-alarm)/60; shed=(np.array(t['shed_time_s'])-alarm)/60
    others=np.delete(gens,ix,axis=1).sum(axis=1); ax[0].plot(power,gens[:,ix],color=c,ls=ls,label=label,lw=1.45);ax[1].plot(power,others-others[alarm],color=c,ls=ls,lw=1.45);ax[2].plot(shed,np.array(t['load_shed_mw']),color=c,ls=ls,lw=1.45)
    if active[key]['trip'] is not None and key!='dynamic':
        idx=active[key]['trip'];ax[0].scatter([(idx-alarm)/60],[gens[idx,ix]],marker='D' if key=='passive' else 's',s=24,color=c,zorder=4)
for a,y in zip(ax,['受水机组网侧出力 / MW','健康机组总增发 / MW','未供功率 / MW']):a.set_ylabel(y);a.grid(alpha=.17);a.axvline(0,color='.45',lw=.9,ls=':');a.set_xlim(-3,(main['T_s']-alarm)/60)
ax[0].legend(ncol=3,loc='upper right');ax[0].text(.99,.68,'◆ 保护跳机    ■ 计划停机',transform=ax[0].transAxes,ha='right',fontsize=9);ax[-1].set_xlabel('相对首次预警时刻 / min');save(fig,3,'机组出力与供电缺口')

fig,ax=plt.subplots(3,1,figsize=(7.05,5.5),sharex=True,gridspec_kw={'height_ratios':[2,2,0.75]},layout='constrained');xs=[r['delay_s']/60 for r in solved]
ax[0].plot(xs,[r['AET_at_start_s']/60 for r in solved],'o-',color=blue);ax[0].set_ylabel('启动时估计的 AAT / min')
for key,label,c,marker,ls in [('static','SPD',blue,'o','-'),('dynamic','DPD',green,'s','--')]:ax[1].plot(xs,[r[key]['ens'] for r in solved],marker=marker,ls=ls,color=c,label=label)
ax[1].axhline(lat['passive']['ens_mwh'],ls=':',color=red,label='PRS 基准');ax[1].set_ylabel('未供电量 / MWh');ax[1].legend(ncol=3,loc='best')
ax[2].scatter([r['delay_s']/60 for r in missed],[0]*len(missed),marker='x',color=red,zorder=4);ax[2].set(yticks=[0],yticklabels=['无有水启动窗口'],ylim=(-.35,.35),xlabel='首次预警至启动的延迟 / min');ax[2].spines['left'].set_visible(False);ax[2].tick_params(axis='y',length=0)
for a in ax[:2]:a.grid(alpha=.18)
save(fig,4,'首次执行延迟对调整窗口与ENS的影响')

p=json.loads((R/'结果/IEEE30_DCOPF_Pareto/selection_results.json').read_text());fig,ax=plt.subplots(1,2,figsize=(7.15,3.1),layout='constrained')
for a,rows,xkey,ykey,xlabel,ylabel in [(ax[0],p['alpha_candidates'],'aet_s','mean_active_ens','预警时估计的 AAT / min','两主动策略平均 ENS / MWh'),(ax[1],p['rho_candidates'],'unweighted_cost_index','mean_active_ens','未加权发电成本代理','两主动策略平均 ENS / MWh')]:
    for r in rows:
        x=r[xkey]/(60 if xkey=='aet_s' else 1);a.scatter(x,r[ykey],color=orange if r['selected'] else blue,s=80 if r['selected'] else 23,marker='*' if r['selected'] else 'o',zorder=3 if r['selected'] else 2)
    a.set(xlabel=xlabel,ylabel=ylabel);a.grid(alpha=.18)
ax[0].set_title('（a）预警比例候选集');ax[1].set_title('（b）成本权重候选集');fig.suptitle(f'星标：选定 α = {p["selected_alpha"]:.2f}，ρ = {p["selected_rho"]:.2f}',color=ink);save(fig,5,'有限网格参数选择')
