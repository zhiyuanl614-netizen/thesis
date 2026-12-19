"""Plot the archived Shelby results; does not run the simulator."""
import json,lzma,os
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt,font_manager
r=Path(__file__).resolve().parents[1];out=r/'图片';out.mkdir(exist_ok=True)
import sys
sys.path.insert(0,str(r.parent/'chapter7'/'工具'))
import 绘图规范 as plot_spec
plot_spec.apply()
colors=[plot_spec.RED,plot_spec.BLUE,plot_spec.GREEN]
GRAY=plot_spec.GRAY
def save(fig,n):
    plot_spec.save(fig,out/f'图5-{n}.png');plt.close(fig)
with lzma.open(r/'结果/Shelby_County_DCOPF/shelby_county_selected_run.json.xz','rt') as f: main=json.load(f)
a=main['active'];alarm=a['alarm']
fig,axes=plt.subplots(3,1,sharex=True,figsize=(7,6),layout='constrained')
for key,label,col,ls,marker in zip(['passive','static','dynamic'],['PRS','SPD','DPD'],colors,['-','--','-.'],['D','s','^']):
    v=a[key]['trajectory'];g=np.asarray(v['p_all_mw']);idx=v['affected_index'];h=np.delete(g,idx,axis=1).sum(1);t=(np.array(v['power_time_s'])-alarm)/60;ts=(np.array(v['shed_time_s'])-alarm)/60
    axes[0].plot(t,g[:,idx],label=label,color=col,ls=ls);axes[1].plot(t,h-h[alarm],color=col,ls=ls);axes[2].plot(ts,v['load_shed_mw'],color=col,ls=ls)
    event=a[key]['trip'];axes[0].scatter((event-alarm)/60,g[event,idx],color=col,marker=marker,zorder=4)
for ax,y in zip(axes,['受水机组网侧出力 / MW','健康机组总增发 / MW','未供功率 / MW']):
    ax.set_ylabel(y);ax.axvline(0,color=GRAY,ls=':',lw=.9);ax.grid(alpha=.18);ax.set_xlim(-3,(main['duration_s']-alarm)/60)
axes[0].legend(ncol=3);axes[0].text(.98,.66,'◆ 保护跳机　■ / ▲ 计划停机',transform=axes[0].transAxes,ha='right',fontsize=9);axes[-1].set_xlabel('相对首次预警时刻 / min');save(fig,3)

cases=json.loads((r/'结果/预警执行延迟敏感性.json').read_text())['cases'];case=next(v for k,v in cases.items() if 'shelby' in k.lower());rows=case['results']; ok=[x for x in rows if x['status']=='solved']; fail=[x for x in rows if x['status']!='solved']; xx=[v['delay_s']/60 for v in ok]
fig,axes=plt.subplots(3,1,sharex=True,figsize=(7,5.7),gridspec_kw={'height_ratios':[2,2,.7]},layout='constrained');axes[0].plot(xx,[v['AET_at_start_s']/60 for v in ok],'o-',color=colors[1]);axes[0].set_ylabel('启动时估计的 AAT / min')
for k,label,c,ls,m in [('static','SPD',colors[1],'-','o'),('dynamic','DPD',colors[2],'--','s')]:axes[1].plot(xx,[v[k]['ens'] for v in ok],color=c,ls=ls,marker=m,label=label)
axes[1].axhline(case['passive']['ens_mwh'],color=colors[0],ls=':',label='PRS 基准');axes[1].legend(ncol=3);axes[1].set_ylabel('未供电量 / MWh');axes[2].scatter([v['delay_s']/60 for v in fail],[0]*len(fail),marker='x',color=colors[0]);axes[2].set(yticks=[0],yticklabels=['未生成主动方案'],ylim=(-.4,.4),xlabel='首次预警至启动的延迟 / min');axes[2].spines['left'].set_visible(False);axes[2].tick_params(axis='y',length=0)
for ax in axes[:2]:ax.grid(alpha=.18)
save(fig,5)
