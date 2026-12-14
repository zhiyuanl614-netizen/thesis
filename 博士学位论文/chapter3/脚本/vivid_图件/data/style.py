# -*- coding: utf-8 -*-
"""vivid 数据图共享样式（与机理图 3-2/3-3/3-4 同一构图语言）.
调色板与架构图一致：蓝=水侧、金=热—汽侧、深蓝=能力/电网、红=保护/故障、
绿=恢复/反馈、紫=电网侧、青=信息层。中文 Noto Sans CJK SC。
"""
import os
from pathlib import Path
os.environ.setdefault('MPLCONFIGDIR', '/tmp/mplcache')
import matplotlib
matplotlib.use('Agg')
from matplotlib import font_manager, rcParams
import matplotlib.pyplot as plt

C = dict(
    blue='#3B6EA5', gold='#C8963E', darkb='#203758', red='#B52C29',
    green='#2E8B57', purple='#5B4E8C', cyan='#2E7D8C',
    ink='#202C3B', gray='#5B6470', eq='#8A93A0', grid='#D9DFE8',
    blue_bg='#F2F6FB', gold_bg='#FCF8EF', red_bg='#FDF2F1', green_bg='#F1F8F3',
    purple_bg='#F4F2F9', cyan_bg='#F0F6F8',
)
SEQ6 = ['#3B6EA5', '#C8963E', '#2E7D8C', '#5B4E8C', '#B52C29', '#203758']

ROOT = str(Path(__file__).resolve().parents[3])
OUT = os.path.join(ROOT, '图片', 'vivid_图件')


def setup():
    path = '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttf'
    if not os.path.exists(path):
        for f in font_manager.findSystemFonts(fontext='ttf'):
            if 'NotoSansCJK' in f and 'Regular' in f:
                path = f
                break
    font_manager.fontManager.addfont(path)
    name = font_manager.FontProperties(fname=path).get_name()
    rcParams.update({
        'font.sans-serif': [name, 'DejaVu Sans'],
        'font.family': 'sans-serif',
        'axes.unicode_minus': False,
        'axes.edgecolor': C['eq'], 'axes.linewidth': 0.9,
        'axes.labelcolor': C['ink'], 'axes.labelsize': 8.5,
        'xtick.color': C['gray'], 'ytick.color': C['gray'],
        'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5,
        'xtick.direction': 'out', 'ytick.direction': 'out',
        'axes.grid': True, 'grid.color': C['grid'],
        'grid.linewidth': 0.55, 'grid.linestyle': '--', 'grid.alpha': 0.9,
        'legend.frameon': False, 'legend.fontsize': 7.2,
        'figure.dpi': 110, 'savefig.dpi': 300,
        'mathtext.fontset': 'dejavusans',
    })
    return name


def clean_ax(ax, grid_axis='both'):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.grid(axis=grid_axis)
    ax.tick_params(length=2.6, width=0.8)


def panel_tag(ax, tag, dx=-0.02, dy=1.02):
    ax.text(dx, dy, tag, transform=ax.transAxes, fontsize=9.5,
            fontweight='bold', color=C['ink'], ha='left', va='bottom')


def save(fig, stem, out=OUT):
    os.makedirs(out, exist_ok=True)
    png = os.path.join(out, stem + '_300dpi.png')
    fig.savefig(png, dpi=300, bbox_inches='tight', facecolor='white')
    print('saved:', png)
    return png


class DiagramCanvas:
    """Print-sized two-column architecture diagrams; no hidden font shrinking."""
    def __init__(self, width, height):
        from PIL import Image, ImageDraw
        self.im=Image.new('RGB',(width,height),'white')
        self.d=ImageDraw.Draw(self.im);self.width=width;self.height=height;self.labels=[]

    def text(self,x,y,s,size=94,color='#243746',bold=False,anchor='mm',maxw=None):
        from PIL import ImageFont
        path='/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if bold else 'Regular')+'.ttc'
        f=ImageFont.truetype(path,size)
        bounds=self.d.textbbox((x,y),s,font=f,anchor=anchor)
        assert size>=92,('print font below 10.5 pt at 14.5 cm',s,size)
        assert maxw is None or bounds[2]-bounds[0]<=maxw,(s,'needs wrapping',bounds[2]-bounds[0],maxw)
        assert bounds[0]>=0 and bounds[1]>=0 and bounds[2]<=self.width and bounds[3]<=self.height,(s,'outside canvas',bounds)
        self.d.text((x,y),s,font=f,fill=color,anchor=anchor);self.labels.append((s,size,bounds))

    def line(self,points,color='#243746',width=8,dash=False):
        import math
        if not dash:self.d.line(points,fill=color,width=width,joint='curve');return
        for a,b in zip(points,points[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
            if not length:continue
            for k in range(0,int(length),40):
                p=k/length;q=min(k+23,length)/length
                self.d.line([(a[0]+dx*p,a[1]+dy*p),(a[0]+dx*q,a[1]+dy*q)],fill=color,width=width)

    def arrow(self,points,color='#243746',width=8,dash=False):
        import math
        self.line(points,color,width,dash);a,b=points[-2:];theta=math.atan2(b[1]-a[1],b[0]-a[0]);length=36
        self.d.polygon([b,(b[0]-length*math.cos(theta-.48),b[1]-length*math.sin(theta-.48)),
                           (b[0]-length*math.cos(theta+.48),b[1]-length*math.sin(theta+.48))],fill=color)

    def box(self,x,y,w,h,title,body,color,bg):
        self.d.rounded_rectangle((x,y,x+w,y+h),radius=24,fill=bg,outline=color,width=6)
        self.d.rounded_rectangle((x,y,x+w,y+138),radius=24,fill=color)
        self.d.rectangle((x,y+70,x+w,y+138),fill=color)
        self.text(x+w/2,y+69,title,100,'white',True,maxw=w-60)
        for j,s in enumerate(body):self.text(x+w/2,y+215+j*120,s,94,maxw=w-70)

    def artwork(self,path,xy,width,crop=None):
        from PIL import Image
        b=Image.open(path).convert('RGBA')
        if crop:b=b.crop(crop)
        b=b.resize((width,round(width*b.height/b.width)),Image.Resampling.LANCZOS)
        self.im.paste(b,xy,b)

    def save(self,path):
        from pathlib import Path
        Path(path).parent.mkdir(parents=True,exist_ok=True)
        self.im.save(path,dpi=(300,300))
        # Optional audit output stays outside the project; no permanent process record.
        audit=os.environ.get('CHAPTER3_FIGURE_AUDIT_DIR')
        if audit:
            import json
            p=Path(audit);p.mkdir(parents=True,exist_ok=True)
            (p/(Path(path).stem+'.json')).write_text(json.dumps(self.labels,ensure_ascii=False))
        print(path,self.im.size,'min authored label',min(x[1] for x in self.labels),'px')
