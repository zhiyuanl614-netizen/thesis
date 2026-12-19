"""Assemble the seven source chapters using the UCAS resource/environment template.
Requires python-docx, docxcompose and pypinyin. Does not run or edit research data.
"""
from pathlib import Path
from copy import deepcopy
from io import BytesIO
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.text.run import Run
import re,unicodedata
from docx import Document
from docxcompose.composer import Composer
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.enum.section import WD_SECTION_START as S
from docx.shared import Pt,Cm
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[2]
FORM=ROOT/'chapter1/规范与框架'
TEMPLATE=next(FORM.glob('*模板.docx'))
TITLE='城市水—电信息物理系统机理模型构建与韧性优化研究'
EN='Mechanism Model Construction and Resilience Optimization of Urban Water-Electricity Cyber-Physical Systems'
OUT=ROOT/'博士学位论文完整手稿.docx'
W=qn('w:p')

def mainfile(i):
    base=ROOT/f'chapter{i}'
    if i==2:return next((base/'02_关键文档').glob('第2章*.docx'))
    if i==6:return base/'report/Chapter6_CN.docx'
    return next(p for p in (base/'手稿').glob(f'第{i}章*.docx') if '备份' not in p.name)

def element(tag,**attrs):
    x=OxmlElement('w:'+tag)
    for k,v in attrs.items():x.set(qn('w:'+k),str(v))
    return x

def field(p,code,placeholder=None,dirty=False):
    x=p.add_run()._r;x.append(element('fldChar',fldCharType='begin',**({'dirty':'true'} if dirty else {})))
    t=element('instrText');t.set(qn('xml:space'),'preserve');t.text=' '+code+' ';p.add_run()._r.append(t)
    p.add_run()._r.append(element('fldChar',fldCharType='separate'))
    if placeholder:p.add_run(placeholder)
    p.add_run()._r.append(element('fldChar',fldCharType='end'))

def visible(p):return ''.join(t.text or '' for t in p._p.iter(qn('w:t')))


def setxt(p,text):
    """整段重写文字，保留首个 run 的格式。"""
    rs=p.runs
    if not rs:p.add_run(text);return
    rs[0].text=text
    for r in rs[1:]:r.text=''


def bold_note_mark(p):
    """注段只把「注」字加粗，其余不加粗（模板 4.6 图注/表注要求）。"""
    rs=[r for r in p.runs if r.text]
    if not rs:return
    r0=rs[0];t=r0.text
    if not t.startswith('注'):return
    if len(t)>1:
        el=deepcopy(r0._r);r0._r.addnext(el)
        r1=Run(el,p);r1.text=t[1:];r1.font.bold=False
    r0.text='注';r0.font.bold=True
    for r in rs[1:]:r.font.bold=False

def editspan(nodes,start,end,text):
    pos=0
    for n in nodes:
        a=n.text or '';k=pos+len(a)
        if pos<end and k>start:
            n.text=a[:max(0,start-pos)]+(text if pos<=start else '')+a[max(0,end-pos):]
            if n.text and n.text.strip()!=n.text:n.set(qn('xml:space'),'preserve')
        pos=k

entries={}; numeric={}; aliases={}; refnotes=[]; indexed_titles={}
def refid(text):
    doi=re.search(r'10\.\d{4,9}/[^\s<>]+',text,re.I)
    return ('doi:'+doi[0].rstrip('.,;。)').lower()) if doi else re.sub(r'[^\w]','',unicodedata.normalize('NFKC',text).lower())

def bibliography_sort_key(text):
    """UCAS author–year order for Chinese and Western entries."""
    from pypinyin import lazy_pinyin
    lhs=re.split(r'(?<!U\.S)\. ',text,maxsplit=1)[0]
    parts=lhs.split(','); first=parts[0].strip(); chinese=bool(re.match(r'[㐀-鿿]',first))
    surname=' '.join(lazy_pinyin(first)) if chinese else first.casefold()
    m=publication_year(text)
    year=(m[1]+m[2]) if m else ''
    return (0 if chinese else 2,surname,len(parts)>1,year,unicodedata.normalize('NFKC',text).casefold())

def author_year(s):
    lhs=re.split(r'(?<!U\.S)\. ',s,maxsplit=1)[0]; chunks=[a.strip() for a in lhs.split(',')]; chinese=bool(re.match(r'[\u3400-\u9fff]',lhs));
    def surname(a):
        if chinese:return a
        tokens=a.split(); keep=[p for p in tokens if not re.fullmatch(r'[A-Z](?:[.-]?[A-Z]){0,3}\.?',p)]
        text=' '.join(keep) or tokens[0];return text.title() if text.isupper() else text
    who=chunks[0] if (chunks[0].startswith('U.S.') or chunks[0] in {'GE Energy','KSB'}) else surname(chunks[0]);many=len(chunks)>=3 or bool(re.search(r'\bet al\b|\b等\b',lhs))
    if many:who+= ' 等' if chinese else ' et al.'
    elif len(chunks)==2:who+= ('和' if chinese else ' & ')+surname(chunks[1])
    if re.match(r'Wang F,', lhs) and 'HLA-based co-simulation' in s:who='Wang F et al.'
    match=publication_year(s)
    return who,match[1] if match else 'n.d.'

# 著者—出版年制条目：年份紧跟在作者之后，优先取此年份（题名里可能另有年份）。
ENTRY=re.compile(r'^(.+?)\.\s((?:19|20)\d{2})([a-z]?)\.\s')
class _YearHit:
    __slots__=('_s','_e','_y','_x')
    def __init__(self,s,e,y,x):self._s,self._e,self._y,self._x=s,e,y,x
    def start(self):return self._s
    def end(self):return self._e
    def __getitem__(self,i):return (self._y,self._x)[i-1]
def entry_year(s):
    m=ENTRY.match(s)
    return _YearHit(m.start(2),m.end(3),m[2],m[3]) if m else None
def entry_title(s):
    m=ENTRY.match(s)
    body=s[m.end():] if m else (re.split(r'(?<!U\.S)\. ',s,maxsplit=2)+[''])[1]
    return re.split(r'\[[A-Z]+(?:/[A-Z]+)?\]',body,maxsplit=1)[0]

# Only match publication-year syntax, before URLs and identifiers.
YEAR=re.compile(r'(?<=[\s(])((?:19|20)\d{2})([a-z]?)(?=\s*[,;.:）)\[]|-(?:0[1-9]|1[0-2])(?:-\d{2})?\)\[|\s*年(?:[。.]|$)|$)',re.I)
def publication_year(s):
    hit=entry_year(s)
    if hit:return hit
    prefix=re.split(r'https?://|\bDOI\b|Report No\.|Scientific Investigations Report',s,flags=re.I,maxsplit=1)[0]
    matches=[m for m in YEAR.finditer(prefix) if not re.match(r'\.\d',prefix[m.end():])]
    if not matches and prefix!=s:
        prefix=re.split(r'https?://|\bDOI\b',s,flags=re.I,maxsplit=1)[0]
        matches=[m for m in YEAR.finditer(prefix) if not re.match(r'\.\d',prefix[m.end():])]
    return matches[-1] if matches else None

# Identify the same USGS report even when one source omits the DOI.
def canonical_id(s):
    if re.search(r'\b3002001915\b',s) and 'cooling system overview' in s.lower():return 'report:epri-3002001915'
    if re.search(r'(?:2013[–-]5188|10\.3133/sir20135188)',s,re.I):return 'doi:10.3133/sir20135188'
    if 'The water-energy nexus: challenges and opportunities' in s and re.match(r'Bauer D',s):return 'report:doe-water-energy-nexus-2014'
    return refid(s)


def load_chapters():
    docs={}
    # Preserve existing chapter-specific citation keys before merging Chapter 1's standalone bibliography.
    for i in (2,3,4,5,6,7,1):
        doc=Document(mainfile(i)); ps=doc.paragraphs; marker=next((k for k,p in enumerate(ps) if re.fullmatch(r'(?:本章)?参考文献(?:（本章暂列）)?',p.text.strip())),None)
        if i==2:
            ps[0].text=ps[0].text.replace('的\n','的').strip()
        if marker is not None:
            loc={}
            for p in ps[marker+1:]:
                s=p.text.strip()
                if not s or s.startswith('注：'):continue
                m=re.match(r'^\[(\d+)\]\s*(.*)',s)
                if m:s=m[2]
                key=canonical_id(s)
                parts=re.split(r'(?<!U\.S)\. ',s,maxsplit=2)
                if len(parts)>1:
                    title=entry_title(s)
                    title_key=re.sub(r'[^\w]','',unicodedata.normalize('NFKC',title).casefold())
                    if not key.startswith('report:') and (len(title_key)>23 or (len(title_key)>=12 and re.search(r'[㐀-鿿]',title_key))):
                        # Match exact normalized titles, including entries without DOIs.
                        signature=(title_key,author_year(s)[0].casefold())
                        key=indexed_titles.setdefault(signature,key)
                prior=entries.setdefault(key,s)
                doi=re.search(r'10\.\d{4,9}/[^\s<>]+',s,re.I)
                if key=='report:epri-3002001915' and '[R]' in s:entries[key]=s
                if doi and not re.search(r'10\.\d{4,9}/',prior):
                    entries[key]=prior.rstrip()+' DOI: '+doi[0].rstrip('.,;。')+'.'
                if m:loc[int(m[1])]=key
            numeric[i]=loc
            anchor=ps[marker]._p
            for e in list(doc.element.body)[list(doc.element.body).index(anchor):]:
                if e.tag!=qn('w:sectPr'):e.getparent().remove(e)
        for x in doc.element.body.xpath('.//w:pPr/w:sectPr'):x.getparent().remove(x)
        docs[i]=doc
    # Detect collisions in the mechanically derived author-year map for human verification.
    labels={}
    for key,s in entries.items():labels.setdefault(author_year(s),[]).append(key)
    for (author,year),keys in labels.items():
        used={m[2] for k in keys if (m:=publication_year(entries[k])) and m[2]}
        available=iter(c for c in 'abcdefghijklmnopqrstuvwxyz' if c not in used)
        for k in keys:
            m=publication_year(entries[k]); suffix=m[2] if m else ''
            if len(keys)>1 and not suffix:suffix=next(available)
            aliases[k]=f'{author}, {year}{suffix}'
        if len(keys)>1:refnotes.append(f'{author}，{year}：{len(keys)} 条同标注文献，需与原作者—年份引文核对后统一后缀。')
    return [docs[i] for i in range(1,8)]

CITE=re.compile(r'\[\s*\d+(?:\s*[,，;；–—-]\s*\d+)*\s*\]')
def convert(doc,idx):
    for p in doc.element.body.iter(W):
        ts=list(p.iter(qn('w:t')));s=''.join(n.text or '' for n in ts)
        for c in reversed(list(CITE.finditer(s))):
            if idx==2 and c[0]=='[1,743, 2,331]':continue  # interval with thousands separators
            nums=[]
            for k in re.split('[,，;；]',c[0][1:-1]):
                bounds=list(map(int,re.split(r'\s*[–—-]\s*',k.strip())))
                nums.extend(range(bounds[0],bounds[-1]+1))
            if nums and all(n in numeric.get(idx,{}) for n in nums):
                labs=list(dict.fromkeys(aliases[numeric[idx][n]] for n in nums));labs.sort(key=lambda z:(z.rsplit(', ',1)[-1],z))
                editspan(ts,c.start(),c.end(),'（'+'; '.join(labs)+'）')
            elif 0 not in nums:refnotes.append(f'第{idx}章来源：保留待核标注 {c[0]}。')


def typography(run,ea,size,bold=None):
    run.font.name='Times New Roman'; run.font.size=Pt(size);run._r.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),ea)
    if bold is not None:run.bold=bold

def typeset_omml_eq(p,s,doc):
    """OMML 公式段：居中 + 编号右顶格（模板要求）。

    第3、4章的公式主体是 m:oMath，编号为段落末尾普通文本；源稿仅整段居中，
    编号随公式一起居中。此处补中心制表位 7.33 cm 与右制表位 14.66 cm，
    使公式居中、编号右顶格；已排版（已有中心+右制表位）则跳过，保持幂等。
    """
    f=p.paragraph_format
    tabs=[str(t.alignment) for t in f.tab_stops]
    if any('CENTER' in x for x in tabs) and any('RIGHT' in x for x in tabs):
        return False
    m=re.search(r'[（(]\s*\d+\s?[-－]\s?\d+\s*[）)]',s)
    if not m:
        return False
    num=m.group(0).strip()
    if '公式段落' not in [st.name for st in doc.styles]:
        doc.styles.add_style('公式段落',WD_STYLE_TYPE.PARAGRAPH)
    p.style='公式段落'
    p.alignment=A.LEFT
    f.first_line_indent=Pt(0);f.left_indent=Pt(0)
    f.line_spacing=1.25;f.space_before=Pt(6);f.space_after=Pt(6)
    f.tab_stops.clear_all()
    f.tab_stops.add_tab_stop(Cm(7.33),WD_TAB_ALIGNMENT.CENTER)
    f.tab_stops.add_tab_stop(Cm(14.66),WD_TAB_ALIGNMENT.RIGHT)
    if p.runs:
        p.runs[-1].text='\t'+num
    om=p._p.find(qn('m:oMath'))
    if om is not None:
        r=element('r');r.append(element('tab'));om.addprevious(r)
    for run in p.runs:
        typography(run,'宋体',10.5)
    return True

def normalize(doc,idx=None,appendix=False):
    paragraphs=doc.paragraphs
    for j,p in enumerate(paragraphs):
        s=visible(p).strip();f=p.paragraph_format
        if p._p.xpath('.//w:drawing | .//w:pict'):
            p.alignment=A.CENTER; f.first_line_indent=Pt(0);f.keep_with_next=True;continue
        if not s:continue
        has_math=bool(p._p.xpath('.//m:oMath'))
        if has_math and re.fullmatch(r'[\s　]*[（(]\s*\d+\s?[-－]\s?\d+\s*[）)][\s　]*',s):
            typeset_omml_eq(p,s,doc);continue
        h=re.match(r'^([1-7](?:\.\d+){1,2})[\s　]+',s)
        # 防止把“3.3 与 3.4 节分别给出…”这类以节号开头的正文误判为标题：
        # 真正的编号标题较短，且源稿已使用 Heading 样式。
        if h and (len(s)>40 and not p.style.name.startswith('Heading')):
            h=None
        if re.match(r'^第\s*[一二三四五六七1-7]\s*章\b|^第[1-7]章[\s　]',s):level=1
        elif h:level=h[1].count('.')+1
        elif idx is None and p.style.name.startswith('Heading') and re.match(r'^[SA](?:\.\d|\d)',s):level=2 if s.count('.')<=1 else 3
        else:level=0
        caption=bool(re.match(r'^(?:图|表|Figure\s+|Table\s+|附表|附图)\s*[1-7AS][-－.]?\d+[a-c]?\s',s,re.I))
        # P0-2 图表核对：「表 S1 汇总…」「附表A-10 汇总…」这类以编号起首的说明句不是题注
        if caption and re.match(r'^(附?[图表])\s*[1-7AS]-?\d+[ 　]*(汇总|记录|报告|给出|列出|说明)',s):caption=False
        if idx==2 and re.match(r'^(图|表)\s*2-',s) and not re.match(r'^(图|表)\s*2-\d+　',s):caption=False
        if idx==3 and re.match(r'^(图|表)\s*3-',s) and p.style.name!='Caption':caption=False
        if level:
            p.style=f'Heading {level}';pr=p._p.get_or_add_pPr();n=pr.find(qn('w:numPr'))
            if n is not None:pr.remove(n)
            n=element('numPr');n.append(element('numId',val=0));pr.append(n)
            f.alignment=A.CENTER if level==1 else A.LEFT;f.first_line_indent=Pt(0);f.line_spacing=1;f.space_before=Pt(24 if level<3 else 12);f.space_after=Pt(18 if level==1 else 6);f.keep_with_next=True;f.page_break_before=False
            for run in p.runs:typography(run,'黑体',14 if level==1 else 12,level==1)
        elif caption:
            p.style='Caption'; f.alignment=A.CENTER;f.first_line_indent=Pt(0);f.line_spacing=1.25;f.space_before=Pt(6 if re.match('[图表附]',s) else 0);f.space_after=Pt(0 if re.match('[图表附]',s) else 12);f.keep_with_next=bool(re.match(r'^(图|表|附|Table)',s));f.keep_together=True
            if re.match(r'^Figure\s+3-\d+\s',s) and j+1<len(paragraphs) and visible(paragraphs[j+1]).strip().startswith('注：'):
                f.keep_with_next=True
            for run in p.runs:typography(run,'宋体',10.5,True)
            # 模板：图表目录条目示例含「附表1-1 ……」，故正文与附录题注均写 TC 域
            m=re.match(r'^(图|表)\s*([1-7])[-－]\d+',s)
            m2=re.match(r'^(附图|附表)\s*(\d+)[-－]\d+',s)
            if (idx or appendix) and (m or m2):
                kind='F' if (m and m[1]=='图') or (m2 and m2[1]=='附图') else 'T'
                field(p,f'TC "{s.split("。")[0].replace(chr(34),chr(39))}" \\f {kind}')
        elif s.startswith(('注：','注:')):
            # 模板：图注/表注「注」字加粗，左缩进两个汉字符，续行缩进至「注」后
            p.alignment=A.LEFT;f.line_spacing=1.25;f.space_before=Pt(0);f.space_after=Pt(0)
            f.left_indent=Pt(31.5);f.first_line_indent=Pt(-10.5)
            ind=p._p.get_or_add_pPr().find(qn('w:ind'))
            if ind is not None:
                ind.set(qn('w:leftChars'),'300');ind.set(qn('w:hangingChars'),'100');ind.attrib.pop(qn('w:firstLineChars'),None)
            bold_note_mark(p)
            for run in p.runs:typography(run,'宋体',10.5)
        elif not has_math and re.search(r'[（(]\s*\d+\s?[-－]\s?\d+\s*[）)]\s*$',s) and len(s)<300 and not re.match(r'^(?:附?[图表]|Figure|Table)',s):
            # 第6章的公式为纯文本段（第3、4章为 OMML，已在上方跳过），按模板排为
            # 居中 + 编号右顶格：公式段落样式、宋体/TNR 五号、中心与右制表位
            if '公式段落' in [st.name for st in doc.styles]:
                p.style='公式段落'
            f.alignment=A.LEFT;f.first_line_indent=Pt(0);f.left_indent=Pt(0);f.line_spacing=1.25;f.space_before=Pt(6);f.space_after=Pt(6)
            f.tab_stops.clear_all()
            f.tab_stops.add_tab_stop(Cm(7.33),WD_TAB_ALIGNMENT.CENTER)
            f.tab_stops.add_tab_stop(Cm(14.66),WD_TAB_ALIGNMENT.RIGHT)
            body,num=s.rsplit('\t',1) if '\t' in s else (re.sub(r'\s*[（(]\s*\d+\s?[-－]\s?\d+\s*[）)]\s*$','',s),s[len(re.sub(r'\s*[（(]\s*\d+\s?[-－]\s?\d+\s*[）)]\s*$','',s)):].strip())
            setxt(p,'\t'+body.strip()+'\t'+num.strip())
            for run in p.runs:typography(run,'宋体',10.5)
        elif not re.match(r'^\s*[（(][1-7]-\d+[）)]\s*$',s):
            p.style='Normal';f.alignment=A.JUSTIFY;f.line_spacing=1.25;f.first_line_indent=Pt(24);f.space_before=Pt(0);f.space_after=Pt(0);f.widow_control=True
            for run in p.runs:typography(run,'宋体',12)
    for shape in doc.inline_shapes:
        # Chapter 3 result figures are typeset for the 415.6 pt column.
        limit=Pt(415.6) if idx==3 else Cm(14.5)
        if shape.width>limit:shape.height=round(shape.height*limit/shape.width);shape.width=limit
    for t in doc.tables:
        if not t.rows:continue
        pr=t._tbl.tblPr
        for e in pr.xpath('./w:tblBorders | ./w:tblStyle'):e.getparent().remove(e)
        borders=element('tblBorders')
        for edge in ('top','left','bottom','right','insideH','insideV'):
            borders.append(element(edge,val='single' if edge in ('top','bottom') else 'nil',sz=8,color='000000'))
        pr.insert_element_before(borders,'w:shd','w:tblLayout','w:tblCellMar','w:tblLook')
        for j,row in enumerate(t.rows):
            trpr=row._tr.get_or_add_trPr()
            if trpr.find(qn('w:cantSplit')) is None:trpr.append(element('cantSplit'))
            if j==0 and trpr.find(qn('w:tblHeader')) is None:trpr.append(element('tblHeader'))
        seen=set()
        for j,row in enumerate(t.rows):
            for c in row.cells:
                if c._tc in seen:continue
                seen.add(c._tc)
                cp=c._tc.get_or_add_tcPr()
                for e in cp.xpath('./w:tcBorders'):e.getparent().remove(e)
                if j==0:
                    cb=element('tcBorders');cb.append(element('bottom',val='single',sz=4,color='000000'));cp.append(cb)
                for p in c.paragraphs:
                    p.paragraph_format.line_spacing=1.25;p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0);p.paragraph_format.first_line_indent=Pt(0)
                    for run in p.runs:typography(run,'宋体',10.5)


def clear(block):
    for p in list(block.paragraphs):p._p.getparent().remove(p._p)
    return block.add_paragraph()

def section(doc,label=None,num=None,start=None,odd=False):
    s=doc.add_section(S.ODD_PAGE if odd else S.NEW_PAGE)
    part=s._sectPr
    for e in part.xpath('./w:pgNumType | ./w:titlePg'):e.getparent().remove(e)
    if num:
        attrs={'fmt':num}
        if start is not None:attrs['start']=str(start)
        part.insert_element_before(element('pgNumType',**attrs),'w:cols','w:formProt','w:vAlign','w:docGrid')
    for n in ('header','even_page_header','footer','even_page_footer'):
        b=getattr(s,n);b.is_linked_to_previous=False;p=clear(b);p.paragraph_format.first_line_indent=Pt(0)
        if 'header' in n and label:
            p.alignment=A.CENTER; typography(p.add_run((EN if label=='Abstract' else TITLE) if n.startswith('even') else label),'宋体',9)
        elif 'footer' in n and num:
            p.alignment=A.CENTER if num=='upperRoman' else (A.LEFT if n.startswith('even') else A.RIGHT);field(p,'PAGE',dirty=True)
            for run in p.runs:typography(run,'Times New Roman',9)
    return s

def centered(doc,text,size=14):
    # 模板：摘要/Abstract/目录/图表目录/符号说明等标题为黑体四号加粗居中，段前24磅、段后18磅
    p=doc.add_paragraph();p.alignment=A.CENTER;f=p.paragraph_format;f.first_line_indent=Pt(0);f.space_before=Pt(24);f.space_after=Pt(18);f.line_spacing=1
    typography(p.add_run(text),'黑体',size,True);return p

def front(doc):
    template=Document(TEMPLATE)
    logo=template.paragraphs[2]._p.xpath('.//a:blip')[0]
    image=template.part.related_parts[logo.get(qn('r:embed'))].blob
    def line(text,size=14,before=0,after=0,new=False,bold=False):
        p=doc.add_paragraph();p.alignment=A.CENTER
        f=p.paragraph_format;f.first_line_indent=Pt(0);f.space_before=Pt(before);f.space_after=Pt(after);f.line_spacing=1.25
        f.keep_with_next=False;f.page_break_before=new
        typography(p.add_run(text),'宋体',size,bold)
        return p
    line('',before=30,after=24).add_run().add_picture(BytesIO(image),width=Cm(10.45))
    line('博士学位论文',26,after=38,bold=True)

    p=line(TITLE,15,after=54,bold=True);p.paragraph_format.line_spacing=1;typography(p.runs[0],'黑体',15,True)
    for text in ('作者姓名：〔待填写〕','指导教师：〔姓名、职称及单位待填写〕','学位类别：〔待确认〕','学科专业：〔待填写〕','培养单位：〔待填写〕'):
        line(text,14,after=12,bold=True)
    line('提交年月：〔待填写〕',14,before=45,bold=True)
    p=line(EN,15,before=54,after=36,new=True,bold=True);p.paragraph_format.line_spacing=1
    for text in ('A dissertation submitted to','University of Chinese Academy of Sciences','in partial fulfillment of the requirements','for the degree of Doctor of [Degree category]','in [Discipline]'):
        line(text,14,after=5)
    for text in ('By [Author]','Supervisor: [Name and title]','[Institute]','[Month and year]'):
        line(text,14,before=20)
    line('中国科学院大学',14,new=True,bold=True)
    texts=[p.text for p in Document(TEMPLATE).paragraphs]
    found=[next(x for x in texts if x.startswith(label)) for label in ('本人郑重声明','本人完全了解','涉密及延迟公开')]
    centered(doc,'研究生学位论文原创性声明');doc.add_paragraph(found[0]);doc.add_paragraph('作者签名：　　　　　　　　日期：')
    centered(doc,'学位论文使用授权声明');doc.add_paragraph(found[1]);doc.add_paragraph(found[2]);doc.add_paragraph('作者签名：　　　　　　　　导师签名：');doc.add_paragraph('日　　期：　　　　　　　　日　　期：')
    abstracts=(ROOT/'chapter7/工具/中英文摘要.md').read_text(encoding='utf-8')
    chinese,english=abstracts.removeprefix('# 中文摘要').split('# Abstract',1)
    for head,text,start,words in [('摘要',chinese,1,'水—电耦合，级联建模，早期预警，主动韧性，居民活动'),('Abstract',english,None,'Water–Electricity Coupling, Cascade Modeling, Early Warning, Proactive Resilience, Residential Activities')]:
        en=head=='Abstract'
        section(doc,head,'upperRoman',start,True);centered(doc,'Abstract' if en else '摘　要')
        for paragraph in text.strip().split('\n\n'):
            p=doc.add_paragraph();f=p.paragraph_format;f.first_line_indent=Pt(24);f.line_spacing=1.25;f.space_after=Pt(0);f.space_before=Pt(0);p.alignment=A.JUSTIFY;typography(p.add_run(paragraph),'宋体',12)
        p=doc.add_paragraph();p.paragraph_format.first_line_indent=Pt(0);p.paragraph_format.space_before=Pt(12)
        typography(p.add_run('Key Words: ' if en else '关键词：'),'宋体',12,True);typography(p.add_run(words),'宋体',12)
    section(doc,'目录','upperRoman',odd=True);centered(doc,'目　录');field(doc.add_paragraph(),r'TOC \o "1-3" \h \z','〔待排版〕')
    section(doc,'图表目录','upperRoman',odd=True);centered(doc,'图目录');field(doc.add_paragraph(),r'TOC \f F \h','〔待排版〕');centered(doc,'表目录');field(doc.add_paragraph(),r'TOC \f T \h','〔待排版〕')

    section(doc,'符号说明','upperRoman',odd=True);centered(doc,'符号与缩略词说明')
    items=[('ENS','未供电量（MWh）'),('AAT','可用调整时间：预计到达可用水边界前的时间'),('PRS','被动响应策略'),('SPD','预警后一次求解的主动调度策略'),('DPD','预警后滚动重优化的主动调度策略'),('DC-OPF','直流最优潮流'),('CoC','冷却循环水浓缩倍率'),('γ（第6章）','系统缺供分配到居民负荷的情景参数，不表示备用容量'),('Tloss（第6章）','被打断活动时长（人·h）'),('Hint（第6章）','居家用电活动被打断的人数估计'),('D（第6章）','人均被打断活动时长（min/人）')]
    for term,meaning in items:
        p=doc.add_paragraph();p.paragraph_format.first_line_indent=Pt(0);p.paragraph_format.space_after=Pt(4)
        typography(p.add_run(term+'　'),'宋体',12,True);typography(p.add_run(meaning),'宋体',12)
    doc.add_paragraph('各章专用变量及其单位以公式附近的定义为准；第6章详细符号见附表3-10。')


def populate_toc(doc):
    """Cache navigable entries with unresolved page references, never fake pagination."""
    toc={k:[] for k in 'CFT'}
    fields=[]
    for p in doc.paragraphs:
        instructions=p._p.xpath('.//w:instrText')
        if any((x.text or '').strip().startswith('TOC ') for x in instructions):
            fields.append(p);continue
        level=re.fullmatch(r'Heading ([123])',p.style.name)
        if level and p.text.strip():toc['C'].append((p,p.text.strip(),int(level[1])))
        for item in instructions:
            m=re.fullmatch(r'TC "(.*)" \\f ([FT])',(item.text or '').strip())
            if m:toc[m[2]].append((p,m[1],1))
    existing=[int(e.get(qn('w:id'))) for e in doc.element.xpath('.//w:bookmarkStart')]
    number=max(existing,default=0)+1
    for target,entries in zip(fields,toc.values(),strict=True):
        start,sep,end=target._p.xpath('./w:r/w:fldChar')
        start.set(qn('w:dirty'),'true')
        for run in target.runs:
            if run.text=='〔待排版〕':run._r.getparent().remove(run._r)
        last=end.getparent();target._p.remove(last)
        tail=target
        for index,(source,text,level) in enumerate(entries):
            name=f'ThesisEntry{number}'
            source._p.insert(1 if source._p.pPr is not None else 0,element('bookmarkStart',id=number,name=name))
            source._p.append(element('bookmarkEnd',id=number));number+=1
            if index:
                entry=doc.add_paragraph();tail._p.addnext(entry._p);tail=entry
            else:entry=target
            style=f'TOC {level}'
            if style not in doc.styles:doc.styles.add_style(style,WD_STYLE_TYPE.PARAGRAPH)
            entry.style=style
            f=entry.paragraph_format;f.first_line_indent=Pt(0);f.left_indent=Pt(14*(level-1));f.line_spacing=1.25;f.space_before=Pt(0);f.space_after=Pt(0)
            f.tab_stops.clear_all();f.tab_stops.add_tab_stop(Cm(14.5),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
            link=element('hyperlink',anchor=name);entry._p.append(link)
            run=entry.add_run(text);typography(run,'宋体',11);link.append(run._r)
            entry.add_run('\t');field(entry,f'PAGEREF {name} \\h','—',dirty=True)
        tail._p.append(last)


def build():
    docs=load_chapters();doc=Document(TEMPLATE);src=deepcopy(doc.sections[5]._sectPr)
    for e in list(doc.element.body):doc.element.body.remove(e)
    for e in src.xpath('./w:headerReference | ./w:footerReference | ./w:pgNumType | ./w:titlePg'):e.getparent().remove(e)
    doc.element.body.append(src)
    for rid,rel in list(doc.part.rels.items()):
        if rel.reltype.rsplit('/',1)[-1] in {'image','header','footer','hyperlink','comments','footnotes','endnotes'}:doc.part.drop_rel(rid)
    for e in doc.settings.element.xpath('./w:attachedTemplate | ./w:documentProtection | ./w:trackRevisions | ./w:updateFields'):e.getparent().remove(e)
    doc.settings.element.append(element('updateFields',val='true'));doc.settings.odd_and_even_pages_header_footer=True
    front(doc);comp=Composer(doc)
    for i,c in enumerate(docs,1):
        title=c.paragraphs[0].text.strip()
        section(doc,title,'decimal',1 if i==1 else None,odd=(i==1));
        if i in numeric:convert(c,i)
        normalize(c,i)
        # 第2/6章英文图题已在源稿补齐（图表英文题注_源稿_20261218.py），不再硬编码插入
        # 第2/6章英文图题已在源稿补齐（图表英文题注_源稿_20261218.py），不再硬编码插入
        comp.append(c)
    section(doc,'参考文献','decimal',odd=True);p=doc.add_heading('参考文献',1);p.alignment=A.CENTER
    for key,text in sorted(entries.items(),key=lambda kv:bibliography_sort_key(kv[1])):
        label=aliases[key].rsplit(', ',1)[-1]
        m=publication_year(text)
        if m and re.fullmatch(r'\d{4}[a-z]?',label):
            text=text[:m.start()]+label+text[m.end():]
        p=doc.add_paragraph();f=p.paragraph_format;f.left_indent=Pt(24);f.first_line_indent=Pt(-24);f.line_spacing=1.25;f.space_before=Pt(0);f.space_after=Pt(0);typography(p.add_run(text),'宋体',12,False)
        f.alignment=A.JUSTIFY;f.keep_together=True
        p._p.get_or_add_pPr().find(qn('w:ind')).set(qn('w:hangingChars'),'200')
    packs=[(3,ROOT/'chapter3/手稿/第三章_补充材料.docx'),(4,next((ROOT/'chapter4/手稿').glob('补充材料*.docx'))),(6,ROOT/'chapter6/report/Chapter6_Appendix_CN.docx')]
    for j,(i,path) in enumerate(packs,1):
        label=f'附录{("一","二","三")[j-1]}　第{i}章补充材料';section(doc,label,'decimal',odd=True);p=doc.add_heading(label,1);p.alignment=A.CENTER
        pack=Document(path)
        if i in numeric:convert(pack,i)
        for x in pack.element.body.xpath('.//w:pPr/w:sectPr'):x.getparent().remove(x)
        normalize(pack,appendix=True);comp.append(pack)
    for label,txt in [('致　谢','〔由作者据实撰写。〕'),('作者简历及攻读学位期间发表的学术论文与其他相关学术成果','〔由作者据实填写；正式提交前核对。〕')]:
        section(doc,label,'decimal',odd=True);p=doc.add_heading(label,1);p.alignment=A.CENTER;doc.add_paragraph(txt)
    doc.core_properties.title=TITLE;doc.core_properties.author='';doc.core_properties.subject='博士学位论文整合审阅稿'
    populate_toc(doc)
    comp.save(OUT)
    log=ROOT/'chapter7/工具/合稿核对记录.md'
    log.write_text('# 合稿核对与待办\n\n- 主目录仅存全卷 Word；各章源稿、数据及脚本保留在对应目录。\n- 第5章英文期刊补充材料留在第5章作来源档案，不以原双算例版本纳入学位论文正文附录。\n- 封面元数据、正式声明签署、致谢与成果清单待作者补足；第2章已接入新版上传手稿，版面与文献元数据仍待终验。\n- 数字引用按本章书目自动转为著者—出版年，文献按 DOI、规范化题名和作者或全文初步去重；中文按第一著者拼音排序；不同版本、同作者同年及其他章节的原引文对应仍须逐项人工核验。\n- 目录已预置可跳转条目；未排版的页码为“—”，不是实际页码。在桌面 Word 中打开后，分别右键总目录、图目录、表目录，选择“更新域 → 更新整个目录”；待分页稳定后再更新页码并保存。Windows 桌面 Word 也可用同目录的 `更新论文页码.ps1` 另存排版副本（提供 `-InputDocx` 和 `-OutputDocx`）。须目检封面、奇偶页、图表跨页及字体替换。\n\n## 引文转换待核\n\n'+('\n'.join(f'- {x}' for x in dict.fromkeys(refnotes)) or '无扫描项。')+'\n',encoding='utf-8')
    print(OUT,len(entries),'reference entries')

if __name__=='__main__':build()
