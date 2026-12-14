"""使用原 Fig.2 拓扑素材及原脚本的裁边方式；只处理 IEEE 30，不读取其他算例。"""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[2]
src=ROOT/'data/figure2_assets/IEEE_30bus_original_clarity_enhanced.png'
out=ROOT/'图片/ch4_原稿绘图/Figure2_拓扑.png'
im=Image.open(src).convert('RGB')
# 底部英文图例改为中文，不改动拓扑线段或节点。
draw=ImageDraw.Draw(im); w,h=im.size
font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',53)
draw.rectangle((int(w*.61),int(h*.955),w,h), fill='white')
y=int(h*.982); x=int(w*.65); r=26
color='#203758'; draw.ellipse((x-r,y-r,x+r,y+r),outline=color,width=5)
draw.arc((x-r*.60,y-r*.35,x+r*.08,y+r*.32),0,180,fill=color,width=4)
draw.arc((x,y-r*.32,x+r*.65,y+r*.35),180,360,fill=color,width=4)
draw.text((x+50,y-33),'发电机',font=font,fill=color)
x2=int(w*.84);draw.line((x2,y,x2+65,y),fill=color,width=8);draw.text((x2+80,y-33),'母线',font=font,fill=color)
diff=ImageChops.difference(im,Image.new('RGB',im.size,'white')).convert('L').point(lambda p:255 if p>18 else 0)
box=diff.getbbox();pad=40; box=(max(0,box[0]-pad),max(0,box[1]-pad),min(w,box[2]+pad),min(h,box[3]+pad))
im.crop(box).save(out);print(out)
