"""统一图中文字：中文宋体，英文/数字/单位Times New Roman；黑色、最终尺寸10.5 pt。"""
from PIL import ImageFont
import unicodedata,json,os
from pathlib import Path

class AcademicText:
    def __init__(self,draw,root,width,height,embed_width_emu):
        self.draw=draw;self.width=width;self.height=height
        self.size_pt=10.5
        self.size=self.size_pt*width/(embed_width_emu/12700)
        self.cn=ImageFont.truetype(str(root/'data/fonts/SIMSUN.TTC'),self.size,index=0)
        self.en=ImageFont.truetype(str(root/'data/fonts/Times.TTF'),self.size)
        assert self.cn.getname()[0]=='SimSun' and self.en.getname()[0]=='Times New Roman'
        self.records=[];self.audit=[]
    def font(self,c):
        return self.cn if unicodedata.east_asian_width(c) in ('F','W') else self.en
    def runs(self,s):
        out=[]
        for c in s:
            f=self.font(c)
            if out and out[-1][0] is f:out[-1]=(f,out[-1][1]+c)
            else:out.append((f,c))
        return out
    def length(self,s):return sum(f.getlength(t) for f,t in self.runs(s))
    def wrap(self,s,maxw):
        lines=[]
        for para in s.split('\n'):
            part=''
            for c in para:
                if part and self.length(part+c)>maxw:
                    lines.append(part.rstrip());part=c.lstrip()
                else:part+=c
            lines.append(part.rstrip())
        return '\n'.join(lines)
    def text(self,x,y,s,anchor='mm',maxw=None):
        lines=s.split('\n');pitch=self.size*1.20;boxes=[]
        for i,t in enumerate(lines):
            runs=self.runs(t);advance=0;bounds=[]
            for f,run in runs:
                b=f.getbbox(run,anchor='ls');bounds.append((advance+b[0],b[1],advance+b[2],b[3]));advance+=f.getlength(run)
            top=min(z[1] for z in bounds);bottom=max(z[3] for z in bounds)
            left=x-(advance/2 if anchor[0]=='m' else advance if anchor[0]=='r' else 0)
            cy=y+(i-(len(lines)-1)/2)*pitch;baseline=cy-(top+bottom)/2
            b=(left+min(z[0] for z in bounds),baseline+top,left+max(z[2] for z in bounds),baseline+bottom)
            assert b[0]>=0 and b[1]>=0 and b[2]<=self.width and b[3]<=self.height,(t,b)
            assert maxw is None or b[2]-b[0]<=maxw,(t,b,maxw)
            cursor=left
            for f,run in runs:
                self.draw.text((cursor,baseline),run,font=f,anchor='ls',fill='#000000')
                self.audit.append({'text':run,'font':f.getname()[0],'size_px':f.size,'size_pt':self.size_pt,'color':'#000000'})
                cursor+=f.getlength(run)
            boxes.append(b)
        union=(min(z[0] for z in boxes),min(z[1] for z in boxes),max(z[2] for z in boxes),max(z[3] for z in boxes))
        self.records.append((s,union));return union
    def check(self,name):
        for i,(s,a) in enumerate(self.records):
            for t,b in self.records[i+1:]:
                assert min(a[2],b[2])<=max(a[0],b[0]) or min(a[3],b[3])<=max(a[1],b[1]),('text overlap',s,t)
        dest=os.environ.get('CHAPTER3_TEXT_AUDIT_DIR')
        if dest:
            Path(dest).mkdir(parents=True,exist_ok=True)
            (Path(dest)/(name+'.json')).write_text(json.dumps({'size_px':self.size,'size_pt':self.size_pt,'runs':self.audit},ensure_ascii=False))


class VerticalLayoutDraw:
    """Map authored vertical layout coordinates, keeping text and original artwork unscaled.

    Text is drawn separately using the raw Pillow draw object at its final point size.
    Geometry may be compacted outside the complete, translated illustration band.
    """
    def __init__(self,draw,old,new):
        self.raw=draw;self.old=old;self.new=new
        assert len(old)==len(new) and all(a<b for a,b in zip(old,old[1:]))
    def y(self,value):
        from bisect import bisect_right
        i=max(0,min(len(self.old)-2,bisect_right(self.old,value)-1))
        return self.new[i]+(value-self.old[i])*(self.new[i+1]-self.new[i])/(self.old[i+1]-self.old[i])
    def points(self,xy):
        if isinstance(xy[0],(int,float)):
            return tuple(v if i%2==0 else self.y(v) for i,v in enumerate(xy))
        return [(x,self.y(y)) for x,y in xy]
    def line(self,xy,*args,**kwargs):return self.raw.line(self.points(xy),*args,**kwargs)
    def polygon(self,xy,*args,**kwargs):return self.raw.polygon(self.points(xy),*args,**kwargs)
    def rectangle(self,xy,*args,**kwargs):return self.raw.rectangle(self.points(xy),*args,**kwargs)
    def rounded_rectangle(self,xy,*args,**kwargs):return self.raw.rounded_rectangle(self.points(xy),*args,**kwargs)
    def ellipse(self,xy,*args,**kwargs):return self.raw.ellipse(self.points(xy),*args,**kwargs)
