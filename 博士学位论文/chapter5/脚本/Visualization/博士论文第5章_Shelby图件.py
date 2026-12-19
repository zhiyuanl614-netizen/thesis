import json,lzma,csv
from pathlib import Path
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
R=Path(__file__).resolve().parents[2];O=R/'图片';z=json.load(lzma.open(R/'结果/Shelby_County_DCOPF/shelby_county_selected_run.json.xz','rt'));A=z['active'];sel=json.load(open(R/'结果/Shelby_County_DCOPF_Pareto/selection_results.json'));tr=A['passive']['trajectory'];import sys
sys.path.insert(0,str(R.parent/'chapter7'/'工具'))
import 绘图规范 as plot_spec
plot_spec.apply()
blue,green,gold,red=plot_spec.BLUE,plot_spec.GREEN,plot_spec.ORANGE,plot_spec.RED
GRAY,LIGHT=plot_spec.GRAY,plot_spec.LIGHT
SLOT={1:'图5-1',2:'图5-2',6:'图5-4'}
def save(i):
 fig=plt.gcf();name=SLOT.get(i,f'备用_图5-{i}');target=O/f'{name}.png'
 plot_spec.save(fig,target);plt.close(fig)
nodes=list(csv.DictReader(open(R/'data/Shelby/Power Network Node Shelby Data.csv')));links=list(csv.DictReader(open(R/'data/Shelby/Power Network Link Shelby Data.csv')));pos={int(x['Nodenum']):(float(x['X_Lon']),float(x['Y_Lat'])) for x in nodes};fig,ax=plt.subplots(figsize=(7,5));seen=set()
for l in links:
 a,b=int(l['fromnode']),int(l['tonode']);edge=tuple(sorted((a,b)))
 if edge in seen:continue
 seen.add(edge);x,y=pos[a],pos[b];ax.plot([x[0],y[0]],[x[1],y[1]],c='#8aa1ac',lw=1,zorder=1)
for n in nodes:
 i=int(n['Nodenum']);x,y=pos[i];gate=n['type']=='gate_stations';ax.scatter(x,y,s=76 if gate else 14,marker='*' if gate else 'o',c=blue,zorder=3)
 if gate:ax.annotate('G'+str(i),(x,y),xytext=(5,5),textcoords='offset points',fontsize=9)
x,y=pos[2];ax.scatter(x,y,s=180,facecolors='none',edgecolors=red,linewidths=1.5,zorder=4);ax.set(xlabel='经度 / (°)',ylabel='纬度 / (°)');ax.set_aspect('equal',adjustable='datalim');ax.grid(alpha=.15);ax.text(.02,.02,'★ 发电节点    ● 其他节点    ○ 受扰节点 G2',transform=ax.transAxes,fontsize=9);save(1)
t=np.asarray(tr['time_s']); water=np.asarray(tr['water_level_m']); crossing=float(t[np.where(water<=1)[0][0]-1]+(water[np.where(water<=1)[0][0]-1]-1)/(water[np.where(water<=1)[0][0]-1]-water[np.where(water<=1)[0][0]]));trip=A['passive']['trip'];fields=[('water_level_m','水位 / m'),('qcw_frac','循环水流量 / 设计值'),('tin_c','凝汽器入口水温 / ℃'),('tsat_c','饱和温度 / ℃'),('pb_kpa','背压（绝压） / kPa'),('p_mw','机组出力 / MW')];fig,axs=plt.subplots(3,2,figsize=(9,8),sharex=True,layout='constrained')
for ax,(key,label) in zip(axs.flat,fields):
 v=np.asarray(tr[key]);ax.plot(t[:len(v)]/3600,v,color=blue,lw=1.5);ax.axvline(crossing/3600,color=gold,ls='--',lw=1);ax.axvline(trip/3600,color=red,ls='--',lw=1);ax.set_ylabel(label);ax.grid(alpha=.18)
for ax in axs[-1]:ax.set_xlabel('中断后时间 / h')
axs[0,0].legend([plt.Line2D([],[],c=gold,ls='--'),plt.Line2D([],[],c=red,ls='--')],['可用水边界','背压保护'],loc='best',fontsize=8);save(2)
fig,ax=plt.subplots(figsize=(9,2.7));xs=[0,11261, crossing,12900];xx=[0,70,150,220];ax.hlines(0,xx[0],xx[-1],colors=blue,lw=2);ax.scatter(xx,[0]*4,s=38,c=[blue,blue,gold,red],zorder=3)
for x,label,y in zip(xx,['补水中断\n0 min','预警\n187.683 min','可用水边界\n约213.275 min','背压保护\n215.000 min'],[.32,-.55,.32,-.55]):ax.annotate(label,(x,0),xytext=(0,y),textcoords='offset points' if False else 'data',ha='center',va='center',fontsize=9,arrowprops=dict(arrowstyle='-',color='gray')) if False else ax.text(x,y,label,ha='center',va='center',fontsize=9)
ax.annotate('',xy=(xx[2],.85),xytext=(xx[1],.85),arrowprops=dict(arrowstyle='<->',color=green));ax.text((xx[1]+xx[2])/2,1.05,'预警时AAT估计：25.591 min',ha='center',fontsize=9);ax.set_xlim(-25,245);ax.set_ylim(-1.1,1.5);ax.axis('off');save(3)
fig=plt.figure(figsize=(7,10));gs=fig.add_gridspec(3,1,hspace=.55);alarm=A['alarm'];
for i,(k,name) in enumerate([('passive','PRS'),('static','SPD'),('dynamic','DPD')]):
 ob=A[k];q=ob['trajectory'];p=np.asarray(q['p_all_mw']);ix=q['affected_index'];initial=p[alarm];aff=p[alarm:,ix]-initial[ix];others=p[alarm:].sum(axis=1)-p[alarm:,ix]-(initial.sum()-initial[ix]);tt=np.arange(len(aff))/60;sub=gs[i].subgridspec(2,1,height_ratios=[2.5,.9],hspace=.1);ax=fig.add_subplot(sub[0]);lo=fig.add_subplot(sub[1],sharex=ax);ax.fill_between(tt,0,others,color=blue);ax.fill_between(tt,0,aff,color=green);ax.axhline(0,c='#333',lw=.7);ax.set_ylim(-350,350);ax.set_ylabel('出力变化（MW）');ax.set_title(f'（{chr(97+i)}）{name}',loc='left',fontweight='bold');ax.tick_params(labelbottom=False);ax.grid(axis='y',alpha=.15);st=np.asarray(q['shed_time_s']);sd=np.asarray(q['load_shed_mw']);use=(st>=alarm)&(st<18000);lo.fill_between((st[use]-alarm)/60,0,sd[use],color=gold);lo.set_ylim(0,max(ob['peak']*1.25,.1));lo.set_xlim(0,(18000-alarm)/60);lo.set_ylabel('未供电（MW）');lo.set_xlabel('预警后时间（min）')
fig.legend(handles=[Patch(color=blue,label='其他机组增发'),Patch(color=green,label='受扰机组出力变化'),Patch(color=gold,label='未供电功率')],loc='lower center',ncol=3,frameon=False,bbox_to_anchor=(.5,.01));save(4)
fig,axs=plt.subplots(1,2,figsize=(9,3.4),layout='constrained');names=['PRS','SPD','DPD'];colors=[blue,gold,green]
for ax,vals,label in zip(axs,[[A[k]['peak'] for k in ('passive','static','dynamic')],[A[k]['ens'] for k in ('passive','static','dynamic')]],['峰值未供电功率（MW）','未供电量（MWh）']):
 ax.barh(names[::-1],vals[::-1],color=colors[::-1]);ax.set_xlabel(label);ax.grid(axis='x',alpha=.15);ax.set_axisbelow(True)
 for i,v in enumerate(vals[::-1]):ax.text(v+max(vals)*.012,i,f'{v:.3f}',va='center',fontsize=9)
 ax.set_xlim(0,max(vals)*1.28)
save(5)
fig,axs=plt.subplots(1,2,figsize=(9,4),layout='constrained');a=sel['alpha_candidates'];b=sel['pareto_front'];
for ax,rows,xkey,ykey,label,col in [(axs[0],a,'norm_aet','norm_ens','预警比例候选点',blue),(axs[1],b,'norm_ens','norm_cost_improvement','非支配候选点',gold)]:
 xx=np.array([v[xkey] for v in rows]);yy=np.array([v[ykey] for v in rows]);order=np.argsort(xx);ax.plot(xx[order],yy[order],'-o',color=col,ms=4,label=label);ax.plot([xx[order[0]],xx[order[-1]]],[yy[order[0]],yy[order[-1]]],'--',c='#a0aab0',label='端点连线');v=next(q for q in rows if q['selected']);ax.scatter(v[xkey],v[ykey],s=150,marker='*',c=gold,edgecolors='black',zorder=4,label='选定点');ax.grid(alpha=.15);ax.legend(fontsize=8)
axs[0].set(xlabel='归一化预警时AAT',ylabel='归一化主动策略平均ENS',title='（a）预警比例 α = 0.12');axs[1].set(xlabel='归一化主动策略平均ENS',ylabel='归一化成本代理改善',title='（b）成本权重 ρ = 0.20');save(6)
print('done; network edges',len(seen),'crossing',crossing,'trip',trip)
