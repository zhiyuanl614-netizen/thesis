#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基于既有 IEEE30 结果生成中文补充材料预览图；不运行仿真或优化。"""
from pathlib import Path
import json, lzma
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'图片'/'补充材料'; OUT.mkdir(parents=True,exist_ok=True)
font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
plt.rcParams.update({'font.family':'Noto Sans CJK SC','font.size':10,'axes.labelsize':10.5,'xtick.labelsize':9,'ytick.labelsize':9,
                     'axes.titlesize':10.5,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'black',
                     'grid.color':'#E7E8EA','grid.linewidth':.65,'text.color':'#202C3B','axes.labelcolor':'#202C3B'})
INK='#202C3B'; PA='#687581'; SP='#AD762F'; DP='#203758'; GOLD='#D7A450'; RED='#B52C29'; GRID='#E7E8EA'

def clean_ax(ax,grid='both'):
    ax.spines['top'].set_visible(False); ax.spines['right'].set_visible(False)
    for s in ('left','bottom'): ax.spines[s].set_color('black'); ax.spines[s].set_linewidth(.8)
    ax.tick_params(direction='out',length=2.6,width=.7,color='black',labelcolor='black')
    if grid: ax.grid(True,axis=grid)
    ax.set_axisbelow(True)

def save(fig,name):
    p=OUT/name; fig.savefig(p,dpi=300,facecolor='white',bbox_inches='tight',pad_inches=.12); plt.close(fig); print('Wrote',p.relative_to(ROOT))

def fig_s1():
    d=json.load(open(ROOT/'结果/水量缓冲_降载机制对照.json'))['cases']['IEEE30']
    styles={'hold':(PA,'-','保持出力'),'fast':(SP,'--','快速（0.5×AAT）'),'medium':(DP,'-','中等（1×AAT）'),'slow':('#725C46','-.','缓慢（2×AAT）')}
    fig,axs=plt.subplots(4,1,figsize=(7.2,9.6),sharex=True,squeeze=False); fig.subplots_adjust(left=.18,right=.98,top=.98,bottom=.08,hspace=.23)
    for ax in axs[:,0]: clean_ax(ax,'both')
    for key,(color,ls,label) in styles.items():
        s=d['series'][key]; t=(np.asarray(s['time_s'],float)-d['alarm_s'])/60
        end=d['trajectories'][key]['actual_stop_s']; mask=t>=0; x=t[mask]
        vals=[np.asarray(s['power_MW'],float), np.asarray(s['loss_m3_s'],float), np.asarray(s['water_m3'],float)-d['water_boundary_m3']]
        if end is not None:
            mask &= t< (end-d['alarm_s'])/60
        axs[0,0].plot(x[mask],vals[0][mask],color=color,ls=ls,lw=1.7,label=label)
        axs[1,0].plot(x[mask],vals[1][mask],color=color,ls=ls,lw=1.7)
        axs[2,0].plot(x[mask],vals[2][mask],color=color,ls=ls,lw=1.7)
        aet=np.asarray([np.nan if a is None else a/60 for a in s['AET_water_s']],float)
        axs[3,0].plot(t[mask],aet[mask],color=color,ls=ls,lw=1.7)
        if end is not None:
            for ax in axs[:,0]: ax.axvline((end-d['alarm_s'])/60,color=color,lw=.65,alpha=.35,ls=':')
    labels=[('受影响机组出力 (MW)','输出功率（MW）'),('冷却水损失率 (m³/s)','损失率（m³/s）'),('边界以上剩余水量 (m³)','边界以上水量（m³）'),('估计 AAT (min)','估计 AAT（min）')]
    for (ylab,ylabel),ax in zip(labels,axs[:,0]):
        ax.set_ylabel(ylabel)
    axs[2,0].axhline(0,color=RED,lw=.9,ls='--')
    axs[3,0].set_xlabel('预警后时间（min）')
    axs[0,0].legend(loc='upper right',frameon=True,facecolor='white',edgecolor='none',fontsize=9)
    save(fig,'图S1_预警后规定卸载轨迹.png')

def fig_s2():
    arr=json.load(open(ROOT/'结果/冷端参数敏感性_27000秒/汇总.json'))['cases']['IEEE30']
    base=next(e for e in arr if e['factor']=='baseline')
    factors=[('area','面积／基准','面积敏感性',[.5,.8,1,1.2,1.5]),('CoC','CoC 代理','CoC 敏感性',[2,4,6]),('tau_c',r'$\tau_c$／基准','凝汽器时间常数敏感性',[.5,1,1.5])]
    fig,axs=plt.subplots(1,3,figsize=(10.6,3.55)); fig.subplots_adjust(left=.085,right=.99,bottom=.19,top=.94,wspace=.34)
    for k,(fac,xlab,title,xticks) in enumerate(factors):
        ax=axs[k]; clean_ax(ax,'both')
        if fac=='tau_c':
            rows=[base]+[e for e in arr if e['factor']=='tau_c']; x=[e['setting'] for e in rows]; pr_lag=[e['physical']['boundary_to_trip_s'] for e in rows]
            ax.plot(x,pr_lag,'-o',color=PA,lw=1.5,ms=5); ax.set_ylabel('边界至保护间隔（s）' if k==2 else '')
            ax.set_xlim(.43,1.57); ax.set_xticks(xticks); ax.set_xlabel(xlab); ax.set_title(f'(a{k+1})',loc='left',fontweight='bold',color=INK); continue
        if fac=='CoC':
            entries={e['setting']: e for e in arr if e['factor']=='CoC'}
            dep=[entries[2.0], base, entries[6.0]]; x=[2.0,4.0,6.0]
            ax.plot(x,[e['passive']['ens_mwh'] for e in dep],':^',color=PA,lw=1.35,ms=5,label='PRS')
            ax.plot(x,[e['active']['static']['ens'] for e in dep],'--s',color=SP,lw=1.35,ms=5,label='SPD')
            ax.plot(x,[e['active']['dynamic']['ens'] for e in dep],'-o',color=DP,lw=1.35,ms=5,label='DPD')
            ax.set_xlabel(xlab); ax.set_xticks([2,4,6]); ax.set_xlim(1.75,6.25); ax.set_ylabel('ENS（MWh）')
            ax.set_title(f'(a{k+1})',loc='left',fontweight='bold',color=INK); continue
        dep=sorted([e for e in arr if e['factor']==fac]+[base], key=lambda e:e['setting'])
        x=[e['setting'] for e in dep]
        ax.plot(x,[e['passive']['ens_mwh'] for e in dep],':^',color=PA,lw=1.35,ms=5,label='PRS')
        ax.plot(x,[e['active']['static']['ens'] for e in dep],'--s',color=SP,lw=1.35,ms=5,label='SPD')
        ax.plot(x,[e['active']['dynamic']['ens'] for e in dep],'-o',color=DP,lw=1.35,ms=5,label='DPD')
        ax.set_xlabel(xlab); ax.set_xlim(min(x)-.08*(max(x)-min(x)),max(x)+.08*(max(x)-min(x))); ax.set_ylabel('ENS（MWh）' if k==0 else '')
        ax.set_title(f'(a{k+1})',loc='left',fontweight='bold',color=INK)
    axs[0].legend(frameon=False,loc='best'); save(fig,'图S2_27000s冷端参数敏感性.png')

def fig_s3():
    d=json.load(open(ROOT/'结果/预警执行延迟敏感性.json'))['cases']['IEEE30']
    rows=[r for r in d['results'] if r.get('static') and r.get('dynamic')]
    x=np.array([r['delay_s'] for r in rows])/60
    fig,ax=plt.subplots(figsize=(6.2,4.0)); clean_ax(ax,'both')
    ax.plot(x,[r['static']['ens'] for r in rows],'--s',color=SP,lw=1.45,ms=5,label='SPD')
    ax.plot(x,[r['dynamic']['ens'] for r in rows],'-o',color=DP,lw=1.45,ms=5,label='DPD')
    ax.axhline(d['passive']['ens_mwh'],color=PA,lw=1.2,ls='--',label='PRS 参考')
    for e in d['results']:
        if not (e.get('static') and e.get('dynamic')): ax.axvline(e['delay_s']/60,color=RED,lw=1.05,ls=':',alpha=.85)
    ax.set_xlabel('预警至控制启动延迟（min）'); ax.set_ylabel('ENS（MWh）'); ax.set_xlim(left=-.7); ax.legend(frameon=False,loc='lower right')
    save(fig,'图S3_启动延迟敏感性.png')

def fig_s4():
    run=json.load(lzma.open(ROOT/'结果/IEEE30_DCOPF/ieee30_selected_run.json.xz','rt'))['active']
    strategies=[('passive','PRS',PA),('static','SPD',SP),('dynamic','DPD',DP)]; affected=int(run['passive']['trajectory']['affected_index']); p0=float(np.asarray(run['passive']['trajectory']['p_all_mw'],float)[0,affected]); demand=float(run['passive']['trajectory']['demand_mw'])
    trajs=[]
    for key,lab,color in strategies: trajs.append((key,lab,color,run[key]['trajectory']))
    xend=max(np.asarray(tr['power_time_s'],float).max()-run['alarm'] for _,_,_,tr in trajs)/60
    fig,axs=plt.subplots(2,3,figsize=(10.6,6.25),squeeze=False); fig.subplots_adjust(left=.10,right=.99,top=.94,bottom=.12,hspace=.43,wspace=.34)
    pmin=float(run['passive']['trajectory']['pmin_mw'])/p0
    for j,(key,lab,color,tr) in enumerate(trajs):
        t=(np.asarray(tr['power_time_s'],float)-run['alarm'])/60; mask=t>=0; t=t[mask]
        p=np.asarray(tr['p_all_mw'],float)[mask]; affected_p=p[:,affected]/p0; total=p.sum(axis=1); healthy=total-p[:,affected]
        for ax in axs[:,j]: clean_ax(ax,'both'); ax.set_xlim(0,xend)
        axs[0,j].plot(t,affected_p,color=color,lw=1.7); axs[0,j].axhline(pmin,color=INK,lw=.85,ls=':'); axs[0,j].set_ylim(-.04,1.06); axs[0,j].set_ylabel(r'$P_F/P_0$' if j==0 else ''); axs[0,j].set_title(f'(a{j+1})',loc='left',fontweight='bold',color=INK)
        axs[1,j].plot(t,total,color=color,lw=1.7,label='总出力'); axs[1,j].plot(t,healthy,color=color,lw=1.25,ls='--',label='健康机组'); axs[1,j].axhline(demand,color=INK,lw=.9,ls=':',label='需求'); axs[1,j].set_xlabel('预警后时间（min）'); axs[1,j].set_ylabel('功率（MW）' if j==0 else ''); axs[1,j].set_title(f'(b{j+1})',loc='left',fontweight='bold',color=INK)
    axs[1,2].legend(frameon=True,facecolor='white',edgecolor='none',fontsize=8,loc='lower right'); save(fig,'图S4_三类策略逐秒出力轨迹.png')

if __name__=='__main__': fig_s1(); fig_s2(); fig_s3(); fig_s4()
