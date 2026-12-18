#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第三章图3-5—图3-9：只读原始结果绘图；默认仅输出300dpi PNG，--vectors按需另输出PDF/SVG。"""
from pathlib import Path
import json,lzma,hashlib,argparse,os,re
os.environ.setdefault("MPLCONFIGDIR","/tmp/ch36_matplotlib")
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch,Rectangle,ConnectionPatch

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(os.environ.get('CHAPTER3_FIGURE_OUTPUT_DIR',ROOT/'图片/vivid_图件'));VEC=ROOT/'图片/3.6_结果图矢量版'
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
fm.fontManager.addfont(FONT);FAMILY=fm.FontProperties(fname=FONT).get_name()
plt.rcParams.update({'font.family':FAMILY,'font.size':22,'axes.labelsize':22,'axes.titlesize':24,
 'axes.titleweight':'bold','axes.titlepad':13,'xtick.labelsize':22,'ytick.labelsize':22,
 'axes.edgecolor':'#657684','axes.labelcolor':'#243746','text.color':'#243746','xtick.color':'#435665','ytick.color':'#435665',
 'axes.linewidth':.85,'lines.linewidth':2.4,'legend.fontsize':22,'legend.frameon':False,
 'axes.spines.top':False,'axes.spines.right':False,'axes.unicode_minus':False,'savefig.facecolor':'white',
 'pdf.fonttype':42,'svg.fonttype':'path','path.simplify':False})
BLUE='#0072B2';ORANGE='#D55E00';TEAL='#009E73';GOLD='#CC9D00';PURPLE='#9A70AA';NAVY='#243746';GRAY='#687887';LIGHT='#E8EEF2'
NAMES={5:'图3-5_被动冷端热水力演化',6:'图3-6_级联事件时序',7:'图3-7_电网侧级联影响',8:'图3-8_物理信息双时间线',9:'图3-9_敏感性概览'}
SOURCES=[ROOT/'结果/IEEE30_DCOPF/ieee30_selected_run.json.xz',ROOT/'结果/信息侧级联/信息侧仿真结果.json',ROOT/'结果/冷端参数敏感性/汇总.json',ROOT/'data/IEEE30/case30.m']
def read(p):return json.loads(lzma.open(p,'rt').read()) if str(p).endswith('.xz') else json.loads(p.read_text())
main=read(SOURCES[0]);pd=main['passive_dc'];tr=pd['trajectory'];info=read(SOURCES[1]);sens=read(SOURCES[2])['cases']['IEEE30']
t=np.asarray(tr['time_s']);pt=np.asarray(tr['power_time_s']);pg=np.asarray(tr['p_all_mw']);shed=np.asarray(tr['load_shed_mw']);trip=pd['trip_s'];T=main['T_s'];F=tr['affected_index'];P0=pg[0]
h=np.asarray(tr['water_level_m']);x=np.asarray(tr['qcw_frac']);tin=np.asarray(tr['tin_c']);tsat=np.asarray(tr['tsat_c']);pb=np.asarray(tr['pb_kpa']);power=np.asarray(tr['p_mw']);cap=np.asarray(tr['p_cap_mw'])
def cross(y,thr,low=True):
 g=thr-y if low else y-thr;i=np.flatnonzero((g[:-1]<0)&(g[1:]>=0))[0]
 return float(t[i]-g[i]/(g[i+1]-g[i])*(t[i+1]-t[i]))
bound=cross(h,1);a1=cross(h,1.5);a3=cross(pb,13,False);a4=cross(pb,15,False)
clear=float(pt[np.flatnonzero((pt>trip)&(shed<=0))[0]])
metrics={'boundary_s':bound,'trip_s':trip,'A1_s':a1,'A3_s':a3,'A4_s':a4,'clear_s':clear,'ENS_mwh':pd['ens_mwh'],'max_branch_utilization':pd['max_line_utilization']}

def clean(ax,grid='y'):
 ax.set_axisbelow(True);ax.grid(axis=grid,color='#DFE6EB',lw=.65,alpha=.9)
 ax.tick_params(length=3.5,width=.8,pad=6)
 ax.margins(x=0)
def title(ax,letter,text):ax.set_title(f'({letter})  {text}',loc='left')
def wrap_note(text,width=34):
 # Wrap CJK by measured width while keeping numbers and their units together.
 from PIL import ImageFont
 font=ImageFont.truetype(FONT,31);lines=[];current=''
 tokens=re.findall(r'[A-Za-z0-9κΔ][A-Za-z0-9κΔ_.,:/%−—+\-]*(?: +(?:MWh|MW|kPa\(a\)|kPa|min|s|m³|m|°C))?|.',text)
 for token in tokens:
  if current and font.getlength(current+token)>1030:
   lines.append(current.rstrip());current=token.lstrip()
  else:current+=token
 if current:lines.append(current.rstrip())
 return '\n'.join(lines)
def header(fig,title_,subtitle):
 fig.text(.07,.979,title_,fontsize=28,weight='bold',ha='left',va='top')
 fig.text(.07,.938,wrap_note(subtitle),fontsize=22,color=GRAY,ha='left',va='top',linespacing=1.3)
def note(fig,text,y=.025):
 fig.text(.07,y,wrap_note(text),fontsize=22,color=GRAY,ha='left',va='bottom',linespacing=1.35)
def save(fig,n):
 OUT.mkdir(exist_ok=True,parents=True)
 stem=NAMES[n]
 audit=os.environ.get('CHAPTER3_FIGURE_AUDIT_DIR')
 if audit:
  fig.canvas.draw();renderer=fig.canvas.get_renderer();records=[]
  from matplotlib.text import Text
  for item in fig.findobj(Text):
   if item.get_visible() and item.get_text():
    records.append({'text':item.get_text(),'size_pt':item.get_fontsize(),'bbox':list(item.get_window_extent(renderer).bounds)})
  Path(audit).mkdir(parents=True,exist_ok=True)
  (Path(audit)/(stem+'.json')).write_text(json.dumps({'width_px':fig.bbox.width,'height_px':fig.bbox.height,'texts':records},ensure_ascii=False))
 fig.savefig(OUT/(stem+'_300dpi.png'),dpi=300)
 if OUTPUT_VECTORS:
  VEC.mkdir(exist_ok=True,parents=True);fig.savefig(VEC/(stem+'.pdf'));fig.savefig(VEC/(stem+'.svg'))
 plt.close(fig);print('Saved',stem,flush=True)
def local(ax):
 ax.axvspan(0,trip-bound,color='#FCF1E6',zorder=0)
 ax.axvline(0,color=GRAY,ls=':',lw=1.2);ax.axvline(trip-bound,color=ORANGE,ls='--',lw=1.2)
 ax.set_xlim(-30,150);ax.set_xticks([-30,0,30,60,90,120,150]);ax.set_xlabel('相对低水位边界时间 / s');clean(ax)


def fig5():
 # Keep the established --figure 5 entry; Figure 3-5 now uses the selected heatmap design.
 import runpy
 runpy.run_path(str(Path(__file__).with_name('绘制图3_5状态热图.py')),
                init_globals={'OUTPUT_VECTORS':OUTPUT_VECTORS},run_name='__main__')


def fig6():
 # Figure 3-6 has an independent layout; do not alter the other result figures.
 import runpy
 runpy.run_path(str(Path(__file__).with_name('绘制图3_6事件时序.py')),
                init_globals={'OUTPUT_VECTORS':OUTPUT_VECTORS},run_name='__main__')


def fig7():
 # Independent result layout; preserve all original series and ENS accounting.
 import runpy
 runpy.run_path(str(Path(__file__).with_name('绘制图3_7电网响应.py')),
                init_globals={'OUTPUT_VECTORS':OUTPUT_VECTORS},run_name='__main__')


def fig8():
 # Separate A1 waiting from same-event presentation; no duplicate power curve.
 import runpy
 runpy.run_path(str(Path(__file__).with_name('绘制图3_8信息呈现.py')),
                init_globals={'OUTPUT_VECTORS':OUTPUT_VECTORS},run_name='__main__')


def fig9():
 # Preserve all OAT cases and their original grouping; no event-time imputation.
 import runpy
 runpy.run_path(str(Path(__file__).with_name('绘制图3_9参数对照.py')),
                init_globals={'OUTPUT_VECTORS':OUTPUT_VECTORS},run_name='__main__')


OUTPUT_VECTORS=False

def main_entry():
 global OUTPUT_VECTORS
 ap=argparse.ArgumentParser();ap.add_argument('--figure',type=int,choices=[5,6,7,8,9]);ap.add_argument('--vectors',action='store_true',help='另行输出PDF/SVG；默认仅PNG，避免重复图件');args=ap.parse_args()
 OUTPUT_VECTORS=args.vectors
 funcs={5:fig5,6:fig6,7:fig7,8:fig8,9:fig9}
 for n in ([args.figure] if args.figure else funcs):funcs[n]()
if __name__=='__main__':main_entry()
