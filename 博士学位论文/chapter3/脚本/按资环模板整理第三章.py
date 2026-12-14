#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""以用户的资环模板为基底，另存第三章模板排版版；内容中间稿临时生成后自动删除。"""
from pathlib import Path
from copy import deepcopy
from io import BytesIO
import json,re,os,unicodedata
from 文稿中间源 import load_content_document
from docx import Document
from docx.shared import Pt,Cm,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH,WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
R=Path(__file__).resolve().parents[1];D=R/'data/参考文献'
T=R.parent/'chapter1/规范与框架'/'限学术型硕博研究生使用-资环学科群论文word模板.docx'
OUT=Path(os.environ.get('CHAPTER3_TEMPLATE_OUTPUT',str(R/'手稿/第3章 城市水—电信息物理系统级联故障建模与仿真分析.docx')))
source=load_content_document();doc=Document(T)
BIB=json.loads((D/'作者年份制书目.json').read_text());BYID={x['id']:x for x in BIB}
chapter='城市水—电信息物理系统级联故障建模与仿真分析'
thesis_title=os.environ.get('THESIS_TITLE', '城市水-电信息物理系统机理模型构建与韧性优化研究')
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
# Preserve only the template's main-text page setup and style/numbering definitions.
section_template=deepcopy(doc.sections[5]._sectPr)
for e in list(section_template):
 if e.tag in [qn('w:headerReference'),qn('w:footerReference'),qn('w:titlePg')]:section_template.remove(e)
for e in list(doc.element.body):doc.element.body.remove(e)
for rid,rel in list(doc.part.rels.items()):
 if any(rel.reltype.endswith('/'+t) for t in ['image','header','footer','hyperlink','comments','footnotes','endnotes']):doc.part.drop_rel(rid)
# Remove legacy embedded XML data and update all Word fields when opened.
for e in doc.settings.element.xpath('./w:attachedTemplate | ./w:documentProtection | ./w:trackRevisions | ./w:updateFields'):
 doc.settings.element.remove(e)
u=OxmlElement('w:updateFields');u.set(qn('w:val'),'true');doc.settings.element.append(u)
doc.settings.odd_and_even_pages_header_footer=True
# Source images retain their exact bytes; remap relationship identifiers into the template package.
image_rel={}
for shape in source.inline_shapes:
 rid=shape._inline.graphic.graphicData.pic.blipFill.blip.embed
 if rid not in image_rel:image_rel[rid]=doc.part.get_or_add_image(BytesIO(source.part.related_parts[rid].blob))[0]
for e in source.element.body:
 if e.tag==qn('w:sectPr'):continue
 ne=deepcopy(e)
 for blip in ne.xpath('.//a:blip'):
  old=blip.get(qn('r:embed'))
  if old in image_rel:blip.set(qn('r:embed'),image_rel[old])
 doc.element.body.append(ne)
doc.element.body.append(deepcopy(section_template))
# Isolate chapter and bibliography so that their running headers can differ.
refhead=next(p for p in doc.paragraphs if p.text=='参考文献')
sectp=refhead.insert_paragraph_before();sectp._p.get_or_add_pPr().append(deepcopy(section_template))
# No page-number restart in bibliography.
last=doc.element.body[-1]
for e in last.xpath('./w:pgNumType'):e.attrib.pop(qn('w:start'),None)
# Keep template heading styles for navigation and TOC, but retain the verified visible section numbers.
# Override template example list numbering so chapter 3 does not become chapter 1 or duplicate prefixes.
def set_num_off(p):
 pr=p._p.get_or_add_pPr();old=pr.find(qn('w:numPr'))
 if old is not None:pr.remove(old)
 n=OxmlElement('w:numPr');nid=OxmlElement('w:numId');nid.set(qn('w:val'),'0');n.append(nid);pr.append(n)
def fonts(run,size=None,bold=None,ea='宋体'):
 run.font.name='Times New Roman'
 rp=run._r.get_or_add_rPr();rf=rp.find(qn('w:rFonts'))
 if rf is None:rf=OxmlElement('w:rFonts');rp.insert(0,rf)
 for k,v in [('ascii','Times New Roman'),('hAnsi','Times New Roman'),('eastAsia',ea),('cs','Times New Roman')]:rf.set(qn('w:'+k),v)
 if size is not None:run.font.size=Pt(size)
 if bold is not None:run.bold=bold
 run.font.color.rgb=None

def reset_p(p,style='Normal',indent=True):
 old=p._p.pPr
 if old is not None:p._p.remove(old)
 p.style=doc.styles[style]
 if not indent:
  f=p.paragraph_format;f.first_line_indent=Pt(0);f.left_indent=Pt(0);f.right_indent=Pt(0)
  ind=p._p.get_or_add_pPr().find(qn('w:ind'))
  if ind is not None:ind.set(qn('w:firstLineChars'),'0')

def body_p(p):
 reset_p(p);p.paragraph_format.first_line_indent=Pt(24)
 p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0)
 p.paragraph_format.line_spacing=1.25;p.paragraph_format.widow_control=True
 p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
 p._p.get_or_add_pPr().find(qn('w:ind')).set(qn('w:firstLineChars'),'200')
 for r in p.runs:fonts(r,12,False)

for name in ['图表英文题注','图表说明','参考文献条目','公式段落']:
 if name not in doc.styles:doc.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
 st=doc.styles[name];st.base_style=doc.styles['Normal'];st.paragraph_format.first_line_indent=Pt(0)
 st.font.name='Times New Roman';st.font.size=Pt(10.5 if name.startswith('图表') else 12)
 st.element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'宋体')
# Journal bibliography data remains editable text, arranged Chinese-first then alphabetically.
refparas=[];seen=False
for p in list(doc.paragraphs):
 if p.text=='参考文献':seen=True;continue
 if seen:refparas.append(p)
for p in refparas:p._element.getparent().remove(p._element)

citations=[];text_changes=[]
TBLMAP={str(i):str(i) for i in range(1,8)}
CITE=re.compile(r'\[([0-9]+(?:\s*[-–,，]\s*[0-9]+)*)\]')
NARRATIVE={32:'Wang等',66:'Van den Bergh与Delarue',58:'Stott等',64:'Endsley',22:'Rodriguez-Garcia等',19:'Ouyang',67:'Sargent'}
def numbers(s):
 ids=[]
 for q in re.split('[,，]',s):
  r=re.split('[-–]',q.strip())
  ids.extend(range(int(r[0]),int(r[1])+1) if len(r)==2 else [int(r[0])])
 return ids

def transform(text):
 text=re.sub(r'表\s*3-([1-7])(?![0-9])',lambda m:'表3-'+TBLMAP[m[1]],text)
 def rep(m):
  ids=numbers(m[1]);assert all(i in BYID for i in ids),ids
  before=text[:m.start()]
  narrative=len(ids)==1 and before.endswith(NARRATIVE.get(ids[0],'\0'))
  result='（'+(BYID[ids[0]]['year'] if narrative else '; '.join(BYID[i]['citation'] for i in ids))+'）'
  citations.append({'old_citation':m[0],'old_ids':ids,'new_citation':result,'narrative':narrative})
  return result
 return CITE.sub(rep,text)

for p in doc.paragraphs:
 if p._p.xpath('.//m:oMath | .//w:drawing'):continue
 old=p.text
 if old=='参考文献':continue
 new=transform(old)
 if new!=old:p.text=new;text_changes.append({'before':old,'after':new})
# The table bodies may contain citations, too.
for table in doc.tables:
 for row in table.rows:
  for cell in row.cells:
   for p in cell.paragraphs:
    old=p.text;new=transform(old)
    if old!=new:p.text=new;text_changes.append({'before':old,'after':new})

FIG_EN={
'1':'Topology of the IEEE 30-bus test system',
'2':'Composition and operating mechanisms of the cooling-water and cold-end system',
'3':'Mechanism and framework of emergency redispatch following generator tripping',
'4':'Monitoring and control equipment, parameters and information links of cold-end and grid-side information systems',
'5':'Thermal–hydraulic evolution of the cold end following makeup-water interruption',
'6':'Event chronology across multiple time scales in the baseline case',
'7':'Post-trip redispatch and electricity supply losses',
'8':'Passive presentation of continuous telemetry and event notifications',
'9':'One-at-a-time comparison of event times for cold-end parameters'}
TABLE_EN={'1':'Modeling relationships and their computational representations in this chapter','2':'Test-case configuration and simulation settings','3':'Key events and phase durations in the baseline case','4':'Main power-system results in the baseline case','5':'Timing of physical events, designated notifications and information presentation','6':'One-at-a-time comparisons of cold-end parameters within the 18,000 s horizon','7':'Cold-end water inventory responses under prescribed power-output trajectories'}

def add_after(p,text,style):
 from docx.text.paragraph import Paragraph
 e=OxmlElement('w:p');p._p.addnext(e);np=Paragraph(e,p._parent);np.add_run(text);np.style=doc.styles[style];return np

def field(p,instr,cached):
 for typ in ['begin','instr','separate','result','end']:
  r=OxmlElement('w:r')
  if typ in ['begin','separate','end']:
   e=OxmlElement('w:fldChar');e.set(qn('w:fldCharType'),typ)
  else:
   e=OxmlElement('w:instrText' if typ=='instr' else 'w:t');e.text=instr if typ=='instr' else str(cached)
   if typ=='instr':e.set(qn('xml:space'),'preserve')
  r.append(e);p._p.append(r)

def caption_p(p,kind,number,title):
 p.clear();reset_p(p,'Caption',False);p.paragraph_format.keep_with_next=True;p.paragraph_format.keep_together=True
 p.paragraph_format.line_spacing=1.25
 p.add_run(f'{kind}3-');field(p,f' SEQ {kind} \\* ARABIC \\s 1 ',number);p.add_run('　'+title)
 for r in p.runs:fonts(r,10.5,True)

def eng_p(p):
 reset_p(p,'图表英文题注',False);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 p.paragraph_format.space_after=Pt(12);p.paragraph_format.line_spacing=1.25
 p.paragraph_format.keep_with_next=True;p.paragraph_format.keep_together=True
 for r in p.runs:fonts(r,10.5,True)

def note_p(p):
 reset_p(p,'图表说明',False);p.alignment=WD_ALIGN_PARAGRAPH.LEFT
 p.paragraph_format.space_before=Pt(6);p.paragraph_format.space_after=Pt(6);p.paragraph_format.line_spacing=1.25
 p.paragraph_format.keep_together=True
 # Hanging two-character continuation: the label starts at the text margin.
 f=p.paragraph_format;f.left_indent=Pt(21);f.first_line_indent=Pt(-21)
 ind=p._p.get_or_add_pPr().find(qn('w:ind'))
 ind.set(qn('w:leftChars'),'200');ind.set(qn('w:firstLineChars'),'0');ind.set(qn('w:hangingChars'),'200')
 text=p.text
 if text.startswith('注'):
  p.clear();p.add_run('注');p.add_run(text[1:])
 for j,r in enumerate(p.runs):fonts(r,10.5,j==0 and text.startswith('注'))

captionlog=[]
for i,p in enumerate(list(doc.paragraphs)):
 if p._p.xpath('./w:pPr/w:sectPr'):continue
 text=p.text
 if text=='参考文献':
  reset_p(p,'Heading 1',False);set_num_off(p);continue
 if i==0:
  p.text='第3章　'+chapter;reset_p(p,'Heading 1',False);set_num_off(p)
  for r in p.runs:fonts(r,14,True,'黑体')
  continue
 if re.match(r'^3\.\d+\s{2,}',text):
  p.text=re.sub(r'^(3\.\d+)\s+',r'\1　',text);reset_p(p,'Heading 2',False);set_num_off(p)
  for r in p.runs:fonts(r,12,False,'黑体')
  continue
 if re.match(r'^3\.\d+\.\d+\s{2,}',text):
  p.text=re.sub(r'^(3\.\d+\.\d+)\s+',r'\1　',text);reset_p(p,'Heading 3',False);set_num_off(p)
  for r in p.runs:fonts(r,12,False,'黑体')
  continue
 if p._p.xpath('.//m:oMath'):
  reset_p(p,'公式段落',False);f=p.paragraph_format
  f.space_before=Pt(6);f.space_after=Pt(6);f.keep_together=True;f.line_spacing=1.25
  p.alignment=WD_ALIGN_PARAGRAPH.LEFT
  tabs=OxmlElement('w:tabs')
  for kind,pos in [('center',4156),('right',8312)]:
   e=OxmlElement('w:tab');e.set(qn('w:val'),kind);e.set(qn('w:pos'),str(pos));tabs.append(e)
  p._p.get_or_add_pPr().append(tabs)
  for r in p.runs:fonts(r,10.5,False)
  continue
 if p._p.xpath('.//w:drawing'):
  reset_p(p,'Normal',False);p.alignment=WD_ALIGN_PARAGRAPH.CENTER
  p.paragraph_format.keep_with_next=True;p.paragraph_format.space_before=Pt(6)
  p.paragraph_format.line_spacing=1.0
  continue
 # Only the source's short, standalone caption paragraphs match the two-space separator.
 m=re.match(r'^(图|表)\s*3-([1-9])\s{2,}(.+)$',text)
 if m:
  kind,n,rest=m.groups();full=rest;title,sep,detail=rest.partition('。')
  caption_p(p,kind,n,title)
  english=add_after(p,('Figure' if kind=='图' else 'Table')+f' 3-{n}　'+(FIG_EN if kind=='图' else TABLE_EN)[n],'图表英文题注');eng_p(english)
  if detail:
   np=add_after(english,'注：'+detail,'图表说明');note_p(np);english.paragraph_format.keep_with_next=True;np.paragraph_format.keep_with_next=(kind=='表')
  else:english.paragraph_format.keep_with_next=(kind=='表')
  captionlog.append({'kind':kind,'number':n,'title':title,'detail':detail,'english':english.text})
  continue
 if text.startswith('注：'):
  note_p(p);continue
 body_p(p)
# Re-size images only if needed to fit the template text column; retain original aspect ratios.
width=doc.sections[0].page_width-doc.sections[0].left_margin-doc.sections[0].right_margin
for si,sh in enumerate(doc.inline_shapes):
 # Preserve the user's Fig.3-1 dimensions. Use the full text width for result plots.
 target=width if si>=4 or sh.width>width else sh.width
 if sh.width!=target:
  ratio=target/sh.width;sh.width=int(target);sh.height=int(sh.height*ratio)
# Content-aware, editable three-line tables; match the supplement's five-size typography.
TABLE_WIDTHS={1:[3.0,9.05,2.61],2:[3.1,5.6,5.96],3:[7.06,3.8,3.8],4:[7.0,7.66],
              5:[3.25,2.55,2.35,2.0,4.51],6:[3.2,1.9,3.2,3.2,3.16],7:[3.4,2.5,4.5,4.26]}
NUMERIC_COLS={3:{1,2},5:{1,2,3},6:{2,3,4},7:{1,3}}
CENTER_COLS={1:{2},6:{1}}

def table_text(p,text,bold=False):
 # Use explicit font runs and native superscripts, including glyphs absent in old Times.
 superscripts=dict(zip('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾','0123456789+−=()'))
 prepared=str(text).replace('℃','°C')
 prepared=re.sub(r'(?<=\d) (?=(?:MW|MWh|MJ|m(?:²|³)?|kPa|s|min|K|°C|Pmax)(?:\b|/))','\u00a0',prepared)
 groups=[]
 for char in prepared:
  sup=char in superscripts;glyph=superscripts.get(char,char)
  face='宋体' if unicodedata.east_asian_width(glyph) in ('F','W') else 'Times New Roman'
  key=(face,sup)
  if groups and groups[-1][0]==key:groups[-1]=(key,groups[-1][1]+glyph)
  else:groups.append((key,glyph))
 for (face,sup),value in groups:
  run=p.add_run(value);fonts(run,10.5,bold,face);run.font.color.rgb=RGBColor(0,0,0)
  if sup:run.font.superscript=True

# Horizontal rules only: top, header bottom, bottom; fixed Word-twip column widths.
for ti,table in enumerate(doc.tables,1):
 table.alignment=WD_TABLE_ALIGNMENT.CENTER;table.autofit=False
 pr=table._tbl.tblPr
 for e in pr.xpath('./w:tblStyle | ./w:tblBorders | ./w:tblW | ./w:tblCellMar'):pr.remove(e)
 tw=OxmlElement('w:tblW');tw.set(qn('w:type'),'dxa');tw.set(qn('w:w'),str(round(width/635)));pr.insert(0,tw)
 borders=OxmlElement('w:tblBorders')
 for edge in ['top','left','bottom','right','insideH','insideV']:
  e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single' if edge in ['top','bottom'] else 'nil')
  e.set(qn('w:sz'),'12' if edge in ['top','bottom'] else '0');e.set(qn('w:color'),'000000');borders.append(e)
 pr.append(borders)
 margins=OxmlElement('w:tblCellMar')
 for edge,value in [('top',68),('bottom',68),('left',70),('right',70)]:
  e=OxmlElement('w:'+edge);e.set(qn('w:w'),str(value));e.set(qn('w:type'),'dxa');margins.append(e)
 pr.append(margins)
 widths=TABLE_WIDTHS[ti];total_twips=round(width/635)
 scaled_twips=[round(total_twips*w/sum(widths)) for w in widths]
 scaled_twips[-1]=total_twips-sum(scaled_twips[:-1]);scaled=[w*635 for w in scaled_twips]
 for col,w in zip(table.columns,scaled):col.width=w
 # Visual line breaks change presentation only, never data or wording.
 breaks={}
 if ti==3:breaks={(0,1):'时刻或时长\n(s)',(0,2):'时刻或时长\n(min)'}
 if ti==5:breaks={(0,1):'物理参照时刻\n(s)',(0,2):'呈现时刻\n(s)',(0,3):'时刻差\n(s)'}
 if ti==6:breaks={(0,2):'边界时刻\n(s)',(0,3):'跳机时刻\n(s)',(0,4):'本工况\n边界→跳机 (s)'}
 if ti==7:breaks={(0,1):'降至零时长\n(s)',(0,3):'终止前或窗口内\n最低水量 (m³)'}
 for ri,row in enumerate(table.rows):
  trpr=row._tr.get_or_add_trPr()
  for e in trpr.xpath('./w:cantSplit | ./w:tblHeader'):trpr.remove(e)
  trpr.append(OxmlElement('w:cantSplit'))
  if ri==0:trpr.append(OxmlElement('w:tblHeader'))
  for ci,cell in enumerate(row.cells):
   cell.width=scaled[ci]
   cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER if ri==0 or ci in NUMERIC_COLS.get(ti,set()) or ci in CENTER_COLS.get(ti,set()) else WD_CELL_VERTICAL_ALIGNMENT.TOP
   for e in cell._tc.get_or_add_tcPr().xpath('./w:shd | ./w:tcBorders'):e.getparent().remove(e)
   if ri==0:
    cb=OxmlElement('w:tcBorders');edge=OxmlElement('w:bottom')
    for name,value in [('val','single'),('sz','6'),('color','000000')]:edge.set(qn('w:'+name),value)
    cb.append(edge);cell._tc.get_or_add_tcPr().append(cb)
   for p in cell.paragraphs:
    text=breaks.get((ri,ci),p.text);p.clear();reset_p(p,'Normal',False)
    f=p.paragraph_format;f.space_before=Pt(0);f.space_after=Pt(0);f.line_spacing=1.25;f.keep_together=True
    next_element=table._tbl.getnext()
    has_note=next_element is not None and ''.join(next_element.xpath('.//w:t/text()')).startswith('注：')
    f.keep_with_next=(ri==0 or (ri==len(table.rows)-1 and has_note))
    p.alignment=WD_ALIGN_PARAGRAPH.LEFT
    if ri==0 or ci in CENTER_COLS.get(ti,set()):p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    elif ci in NUMERIC_COLS.get(ti,set()):
     p.alignment=WD_ALIGN_PARAGRAPH.RIGHT if re.fullmatch(r'[\d,.+−-]+',text) else WD_ALIGN_PARAGRAPH.CENTER
    table_text(p,text,ri==0)
 # Table 3-6 preserves all fourteen rows; merge only repeated parameter labels.
 if ti==6:
  start=1
  while start<len(table.rows):
   end=start+1;label=table.cell(start,0).text
   while end<len(table.rows) and table.cell(end,0).text==label:end+=1
   if end-start>1:
    cell=table.cell(start,0).merge(table.cell(end-1,0));p=cell.paragraphs[0]
    for extra in list(cell.paragraphs)[1:]:extra._p.getparent().remove(extra._p)
    p.clear();table_text(p,label);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   start=end

# Insert sorted bibliography with template's two-character hanging indent.
for item in BIB:
 p=doc.add_paragraph(item['formatted'],style='参考文献条目');f=p.paragraph_format
 f.left_indent=Pt(24);f.first_line_indent=Pt(-24);f.space_before=Pt(0);f.space_after=Pt(0);f.line_spacing=1.25;f.keep_together=True
 ind=p._p.get_or_add_pPr().find(qn('w:ind'));ind.set(qn('w:firstLineChars'),'0');ind.set(qn('w:hangingChars'),'200')
 for r in p.runs:fonts(r,12,False)
 bookmark=OxmlElement('w:bookmarkStart');bookmark.set(qn('w:id'),str(1000+item['id']));bookmark.set(qn('w:name'),f"BIB_{item['id']:03d}")
 end=OxmlElement('w:bookmarkEnd');end.set(qn('w:id'),str(1000+item['id']));p._p.insert(1,bookmark);p._p.append(end)
# Odd headers identify the chapter or bibliography; even headers use the current thesis title.
for i,s in enumerate(doc.sections):
 s.different_first_page_header_footer=False
 for attr in ['header','even_page_header','footer','even_page_footer']:
  block=getattr(s,attr);block.is_linked_to_previous=False
  for p in list(block.paragraphs):p._p.getparent().remove(p._p)
  p=block.add_paragraph();p.style=doc.styles['Header' if 'header' in attr else 'Footer']
  p.paragraph_format.first_line_indent=Pt(0);p.paragraph_format.left_indent=Pt(0);p.paragraph_format.right_indent=Pt(0)
  if 'header' in attr:
   p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.add_run(thesis_title if attr=='even_page_header' else (('第3章　'+chapter) if i==0 else '参考文献'))
  else:
   p.alignment=WD_ALIGN_PARAGRAPH.LEFT if attr.startswith('even') else WD_ALIGN_PARAGRAPH.RIGHT;field(p,' PAGE ',1)
  for r in p.runs:fonts(r,9,False)
# Avoid obsolete example captions/bookmarks in settings; chapter start is page 1 for this standalone deliverable.
for prop in ['title','subject','author','keywords','comments','last_modified_by']:
 setattr(doc.core_properties,prop,{'title':'第三章 '+chapter,'subject':'按用户资环学科群模板整理；作者—年份制参考文献'}.get(prop,''))
doc.save(OUT)
print('Saved',OUT,'sections',len(doc.sections),'images',len(doc.inline_shapes),'tables',len(doc.tables),'captions',len(captionlog),'citation occurrences',len(citations))
