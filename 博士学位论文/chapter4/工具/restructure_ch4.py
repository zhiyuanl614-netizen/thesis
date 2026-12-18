import re, copy, docx
from docx.oxml import parse_xml
from docx.oxml.ns import qn, nsmap
from docx.shared import Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH

F='手稿/第4章_早期预警驱动的水-电信息物理耦合系统主动韧性优化研究.docx'
doc=docx.Document(F)
body=doc.element.body

def all_wt():
    return list(body.iter(qn('w:t')))

# ---------- stage 0: atomic section-number remap (pre-existing content only)
MAP={'4.2.1':'4.2.2','4.2.3':'4.2.4','4.2.4':'4.2.3','4.3.1':'4.3.2'}
PAT=re.compile(r'4\.[23]\.\d+')
n=0
for t in all_wt():
    if t.text:
        new=PAT.sub(lambda m: MAP.get(m.group(0), m.group(0)), t.text)
        if new!=t.text: t.text=new; n+=1
print('stage0 remap w:t:', n)
open('/tmp/stage0_done.flag','w').write(str(n))
doc.save(F)
print('stage0 saved')
