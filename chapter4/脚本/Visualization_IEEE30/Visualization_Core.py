#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IEEE 30 单算例绘图核心：基于原共享核心，仅加载已有结果并绘制原图4和图7。"""
from __future__ import annotations
import argparse
import json
import lzma
import re
from pathlib import Path
import networkx as nx
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, FancyBboxPatch, Rectangle

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'图片'/'ch4_原稿绘图'
# One palette for every panel: case identity, strategy identity, and shared event marks.
IEEE='#203758'; OCHRE='#AD762F'; PA='#687581'; SP='#AD762F'; DP='#203758'
CASES={
 'IEEE30':{
  'run':ROOT/'结果'/'IEEE30_DCOPF'/'ieee30_selected_run.json.xz',
  'pareto':ROOT/'结果'/'IEEE30_DCOPF_Pareto'/'selection_results.json',
  'color':IEEE,'soft':'#E8EDF4'},

}
STRATEGIES=[('passive','被动',PA),('static','静态',SP),('dynamic','动态',DP)]
INK='#202C3B'; SLATE='#687581'; GRID='#E7E8EA'; SPINE='#8B9298'; RED='#B52C29'; GOLD='#D7A450'
CHORD='#8A939C'


def load_json(path):
    if path.suffix == '.xz':
        return json.load(lzma.open(path, 'rt', encoding='utf-8'))
    return json.loads(path.read_text(encoding='utf-8'))


def load_cases():
    data={}
    for name,spec in CASES.items():
        run=load_json(spec['run']); selection=load_json(spec['pareto'])
        active=run['active']; passive=active['passive']; tr=passive['trajectory']
        case_path=ROOT/'data'/'IEEE30'/'case30.m'
        gen=matpower_table(case_path,'gen'); affected_gen=gen[np.isclose(gen[:,0],2)]
        if not len(affected_gen): raise RuntimeError(f'{name}: affected generator at bus/node 2 missing')
        case_spec={**spec,'p_rated_mw':float(affected_gen[0,8])}
        level=np.asarray(tr['water_level_m'],float); t=np.asarray(tr['time_s'],float)
        boundary=float(active['trip_level_m'])
        hits=np.flatnonzero(level<=boundary)
        if not len(hits): raise RuntimeError(f'{name}: passive trajectory did not reach the low-water boundary')
        j=int(hits[0])
        if j==0: low_s=float(t[0])
        else:
            t0,t1=t[j-1:j+1];h0,h1=level[j-1:j+1]
            low_s=float(t0+(boundary-h0)*(t1-t0)/(h1-h0)) if h1!=h0 else float(t1)
        trip_s=float(passive.get('trip',tr.get('trip_s')))
        data[name]={'spec':case_spec,'run':run,'active':active,'passive':passive,'passive_tr':tr,
                    'selection':selection,'low_s':low_s,'trip_s':trip_s,
                    'pressure_lag_s':trip_s-low_s}
    return data


def set_style():
    from matplotlib import font_manager
    font_manager.fontManager.addfont('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    plt.rcParams.update({
      'font.family':'Noto Sans CJK SC',
      'mathtext.fontset':'custom','mathtext.cal':'Noto Sans CJK SC:italic','mathtext.rm':'Noto Sans CJK SC','mathtext.it':'Noto Sans CJK SC:italic','mathtext.bf':'Noto Sans CJK SC:bold','svg.fonttype':'none','pdf.fonttype':42,
      'font.size':7.5,'axes.titlesize':8,'axes.labelsize':7.5,
      'xtick.labelsize':7,'ytick.labelsize':7,'legend.fontsize':6.5,
      'axes.spines.top':False,'axes.spines.right':False,'axes.linewidth':0.8,
      'axes.edgecolor':'black','xtick.color':'black','ytick.color':'black',
      'text.color':INK,'axes.labelcolor':'black','legend.frameon':False,'axes.titleweight':'bold'})


def clean_ax(ax,grid_axis='both'):
    ax.spines['top'].set_visible(False);ax.spines['right'].set_visible(False)
    for side in ('left','bottom'):
        ax.spines[side].set_color('black');ax.spines[side].set_linewidth(.8)
    ax.tick_params(direction='out',length=2.6,width=.7,color='black',labelcolor='black',pad=2.2)
    if grid_axis: ax.grid(True,axis=grid_axis,color=GRID,linewidth=.55,zorder=0)
    ax.set_axisbelow(True)


def panel_tag(ax, tag):
    ax.set_title(tag, loc='left', fontweight='bold', color=INK, pad=2.5, fontsize=8)


def column_title(fig, ax, name):
    # Case identity is conveyed by panel letters and manuscript captions.
    pass


def legend_kw(**extra):
    style=dict(frameon=False, fontsize=8, handlelength=1.6, handletextpad=.8, labelspacing=.25, borderaxespad=.3)
    style.update(extra)
    return style


def save_pair(fig, stem):
    OUT.mkdir(parents=True,exist_ok=True)
    png=OUT/f'{stem}.png'
    # Improve text readability at the manuscript's reduced figure widths.
    from matplotlib.text import Text
    if stem != 'Figure4_warning_AAT_protection_sequence':
        for obj in fig.findobj(match=Text):
            if obj.get_text(): obj.set_fontsize(obj.get_fontsize()*(0.88 if stem == 'Figure7_parameter_sensitivity_comparison' else 1.22))
    fig.savefig(png,dpi=400,bbox_inches=None if stem in ('Figure7_parameter_sensitivity_comparison',) else 'tight',facecolor='white')
    plt.close(fig)
    print('Wrote',png.relative_to(ROOT))


def matpower_table(path, table):
    text=path.read_text(encoding='utf-8')
    m=re.search(r'mpc\.'+table+r'\s*=\s*\[(.*?)\];',text,re.S)
    if not m: raise ValueError(f'MATPOWER table missing: {table}')
    rows=[]
    for line in m.group(1).splitlines():
        line=line.split('%',1)[0].strip().rstrip(';')
        if line: rows.append([float(x) for x in line.split()])
    return np.asarray(rows,float)


def redraw_fig5(data):
    set_style()
    fig,ax=plt.subplots(figsize=(9.0,2.5));fig.subplots_adjust(left=.035,right=.965,top=.93,bottom=.10)
    ax.set_xlim(0,1);ax.set_ylim(0,1);ax.axis('off')
    x_nodes=[.07,.36,.65,.94]
    y_rows=[.62]
    segment_colors=[PA, DP, RED]
    labels=['补水中断','首次预警','低水位边界','保护跳机']
    node_colors=[PA, DP, SP, RED]
    for row,(name,d) in enumerate(data.items()):
        y=y_rows[row];alarm=float(d['active']['alarm'])/60;low=d['low_s']/60;trip=d['trip_s']/60
        aet=float(d['active']['aet'])/60;observed=max(0.,low-alarm);lag=max(0.,trip-low)
        ax.text(.005,y,'(a)' if row == 0 else '(b)',ha='left',va='center',fontsize=11,fontweight='bold',color=INK)
        for i,(x0,x1) in enumerate(zip(x_nodes[:-1],x_nodes[1:])):
            ax.annotate('',xy=(x1,y),xytext=(x0,y),
                arrowprops=dict(arrowstyle='-|>',lw=1.7,color=segment_colors[i],mutation_scale=9))
        ax.scatter(x_nodes,[y]*4,s=24,c=node_colors,zorder=4,edgecolors='white',linewidths=.55)
        segment_text=[f'预警\n{alarm:.1f} min',
                      f'AAT估计 {aet:.1f} min\n模拟间隔 {observed:.1f} min',
                      f'保护滞后\n{lag:.1f} min']
        for i,(x0,x1,txt) in enumerate(zip(x_nodes[:-1],x_nodes[1:],segment_text)):
            ax.text((x0+x1)/2,y+.055,txt,ha='center',va='bottom',fontsize=10.3,color=INK,linespacing=1.08,
                    bbox=dict(boxstyle='round,pad=.12',facecolor='white',edgecolor='none',alpha=.98))
    for x,lab in zip(x_nodes,labels):
        ax.text(x,.30,lab,ha='center',va='bottom',fontsize=10,color=INK)
    save_pair(fig,'Figure4_warning_AAT_protection_sequence')


def redraw_fig7(data):
    # Stage 1, stage 2, then the service change against passive operation.
    set_style()
    # Match Fig. 3 canvas without stretching its axes or the underlying data.
    fig,axs=plt.subplots(3,1,figsize=(5.2,9.0),squeeze=False,gridspec_kw={'height_ratios':[1.05,1.05,.78]})
    fig.subplots_adjust(left=.135,right=.985,top=.94,bottom=.055,hspace=.24,wspace=.28)
    alpha_color=IEEE; rho_color=OCHRE; select_color=GOLD; distance_color=RED
    def projection(points,xk,yk,selected):
        ordered=sorted(points,key=lambda p:p[xk]);a=np.array([ordered[0][xk],ordered[0][yk]],float);b=np.array([ordered[-1][xk],ordered[-1][yk]],float)
        p=np.array([selected[xk],selected[yk]],float);v=b-a;t=float(np.clip(np.dot(p-a,v)/max(float(np.dot(v,v)),1e-15),0,1));q=a+t*v
        return a,b,p,q,float(np.linalg.norm(p-q))
    def duplicate_groups(points):
        groups=[]
        for p in points:
            found=next((g for g in groups if abs(g['x']-p['norm_ens'])<=1e-8 and abs(g['y']-p['norm_cost_improvement'])<=1e-8),None)
            if found is None:groups.append({'x':p['norm_ens'],'y':p['norm_cost_improvement'],'selected':p['selected']})
            else:found['selected']=found['selected'] or p['selected']
        return sorted(groups,key=lambda g:(g['x'],g['y']))
    for col,(name,d) in enumerate(data.items()):
        sel=d['selection'];alpha=sorted(sel['alpha_candidates'],key=lambda r:r['norm_aet']);rho=sorted(sel['pareto_front'],key=lambda r:r['norm_ens'])
        chosen_a=next(r for r in alpha if r['selected']);chosen_r=next(r for r in rho if r['selected']);letter='a' if col==0 else 'b'
        for row,ax in enumerate(axs[:,col],1): panel_tag(ax, f'({letter}{row})')
        # Stage 1: alpha candidate chord and perpendicular distance.
        ax=axs[0,col];ax.plot([r['norm_aet'] for r in alpha],[r['norm_ens'] for r in alpha],color=alpha_color,marker='o',lw=1.65,ms=4.8,zorder=2)
        a,b,p,q,dist=projection(alpha,'norm_aet','norm_ens',chosen_a)
        stored=max(float(r['chord_distance']) for r in alpha)
        if abs(dist-stored)>1e-6:raise RuntimeError(f'{name} alpha chord mismatch: {dist} vs {stored}')
        ax.plot([a[0],b[0]],[a[1],b[1]],color=CHORD,lw=1,ls=(0,(4,2)),zorder=1);ax.plot([p[0],q[0]],[p[1],q[1]],color=distance_color,lw=1.2,ls=(0,(2,2)),zorder=4)
        ax.scatter([p[0]],[p[1]],marker='*',s=125,facecolor=select_color,edgecolor=INK,linewidth=.7,zorder=6);ax.scatter([q[0]],[q[1]],marker='x',s=24,color=distance_color,linewidth=1.1,zorder=6)
        handles=[Line2D([0],[0],color=alpha_color,lw=1.5,marker='o',ms=3.8,label='候选点'),
                 Line2D([0],[0],color=CHORD,lw=1,ls=(0,(4,2)),label='端点弦'),
                 Line2D([0],[0],color=distance_color,lw=1.15,ls=(0,(2,2)),marker='x',ms=3.5,label=r'$d_{\perp}$至弦垂距'),
                 Line2D([0],[0],color=INK,lw=0,marker='*',markersize=7,markerfacecolor=select_color,label=f"选定 α = {chosen_a['alpha']:g}\n"+r'$d_{\perp}$ = '+f'{dist:.3f}')]
        ax.legend(handles=handles,loc='upper right',frameon=True,facecolor='white',edgecolor='none',framealpha=.96,fontsize=7,handlelength=1.3,handletextpad=.5,borderpad=.25,labelspacing=.25)
        ax.set_xlabel('归一化预警时AAT');ax.set_ylabel('归一化主动策略平均ENS');ax.set_xlim(-.08,1.13);ax.set_ylim(-.08,1.13);clean_ax(ax,None);ax.set_aspect('equal',adjustable='box')
        # Stage 2: Pareto points, endpoint chord and selected-point projection.
        ax=axs[1,col];groups=duplicate_groups(rho);ax.plot([g['x'] for g in groups],[g['y'] for g in groups],color=rho_color,lw=1.5,zorder=2)
        a,b,p,q,dist=projection(rho,'norm_ens','norm_cost_improvement',chosen_r);stored=max(float(r['chord_distance']) for r in rho)
        if abs(dist-stored)>1e-6:raise RuntimeError(f'{name} rho chord mismatch: {dist} vs {stored}')
        ax.plot([a[0],b[0]],[a[1],b[1]],color=CHORD,lw=1,ls=(0,(4,2)),zorder=1);ax.plot([p[0],q[0]],[p[1],q[1]],color=distance_color,lw=1.2,ls=(0,(2,2)),zorder=4)
        for g in groups:
            ax.scatter([g['x']],[g['y']],s=34,color=rho_color,zorder=3)
            if g['selected']:ax.scatter([g['x']],[g['y']],marker='*',s=132,facecolor=select_color,edgecolor=INK,linewidth=.7,zorder=7)
        ax.scatter([q[0]],[q[1]],marker='x',s=24,color=distance_color,linewidth=1.1,zorder=6)
        handles=[Line2D([0],[0],color=rho_color,lw=1.5,marker='o',ms=3.8,label='帕累托前沿'),
                 Line2D([0],[0],color=CHORD,lw=1,ls=(0,(4,2)),label='端点弦'),
                 Line2D([0],[0],color=distance_color,lw=1.15,ls=(0,(2,2)),marker='x',ms=3.5,label=r'$d_{\perp}$至弦垂距'),
                 Line2D([0],[0],color=INK,lw=0,marker='*',markersize=7,markerfacecolor=select_color,label=f"选定 ρ = {chosen_r['rho']:g}\n"+r'$d_{\perp}$ = '+f'{dist:.3f}')]
        ax.legend(handles=handles,loc='upper left',frameon=True,facecolor='white',edgecolor='none',framealpha=.96,fontsize=7,handlelength=1.3,handletextpad=.5,borderpad=.25,labelspacing=.25)
        ax.text(.98,.04,f'{len(rho)} 个候选 / {len(groups)} 个点',transform=ax.transAxes,ha='right',va='bottom',fontsize=7,color=INK)
        ax.set_xlabel('归一化主动策略平均ENS');ax.set_ylabel('归一化成本代理改善量');ax.set_xlim(-.08,1.13);ax.set_ylim(-.08,1.13);clean_ax(ax,None);ax.set_aspect('equal',adjustable='box')
        # Stage 3: service change against PA, using each case's current outcomes.
        ax=axs[2,col];active=d['active'];pa=float(active['passive']['ens']);ens=[pa,float(active['static']['ens']),float(active['dynamic']['ens'])]
        reductions=[0.0]+[float(np.clip(100*(1-v/pa),0,100)) if pa>0 else 0.0 for v in ens[1:]];ys=np.arange(3)
        bars=ax.barh(ys,reductions,height=.57,color=[c for _,_,c in STRATEGIES],edgecolor='white',linewidth=.7)
        ax.set_yticks(ys,[label for _,label,_ in STRATEGIES]);ax.invert_yaxis();ax.set_xlim(0,112);ax.set_xticks([0,25,50,75,100]);ax.set_xlabel('相对被动策略ENS降幅（%）');ax.axvline(100,color='#C0C9CF',lw=.8,ls=':',zorder=0)
        for (_,label,_),bar,v,val in zip(STRATEGIES,bars,reductions,ens):
            y=bar.get_y()+bar.get_height()/2;text='>99.999%' if label=='动态' and val<1e-6 else (f'{v:.2f}%' if 99.9<v<100 else f'{v:.1f}%')
            if v>=88:ax.text(v-2,y,text,ha='right',va='center',fontsize=7.5,color='white',fontweight='bold')
            else:ax.text(max(v+2,2),y,text,ha='left',va='center',fontsize=7.5,color=INK,fontweight='bold')
        ax.grid(axis='x',color=GRID,lw=.65);ax.set_axisbelow(True)
        ax.spines['top'].set_visible(False);ax.spines['right'].set_visible(False)
        for side in ('left','bottom'):
            ax.spines[side].set_color('black');ax.spines[side].set_linewidth(.8)
        ax.tick_params(axis='both',direction='out',length=2.6,width=.7,color='black',labelcolor='black',pad=2.2)
        for tick in ax.get_yticklabels():tick.set_color('black');tick.set_fontweight('bold')
    fig.canvas.draw()
    for col,name in enumerate(data):
        bounds=axs[0,col].get_position()
        label='IEEE 30 节点'
        fig.text((bounds.x0+bounds.x1)/2,.99,label,ha='center',va='top',fontsize=9,fontweight='bold',color=INK)
    save_pair(fig,'Figure7_parameter_sensitivity_comparison')



if __name__ == "__main__":
 data=load_cases(); redraw_fig5(data); redraw_fig7(data)
