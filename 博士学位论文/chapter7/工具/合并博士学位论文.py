"""Assemble the seven source chapters using the UCAS resource/environment template.
Requires python-docx and docxcompose. Does not run or edit research data.
"""
from pathlib import Path
from copy import deepcopy
from io import BytesIO
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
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
TITLE='城市水-电信息物理系统机理模型构建与韧性优化研究'
EN='Mechanism Model Construction and Resilience Optimization of Urban Water-Electricity Cyber-Physical Systems'
OUT=ROOT/'博士学位论文完整手稿.docx'
W=qn('w:p')

def mainfile(i):
    base=ROOT/f'chapter{i}'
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

def author_year(s):
    lhs=re.split(r'(?<!U\.S)\. ',s,maxsplit=1)[0]; chunks=[a.strip() for a in lhs.split(',')]; chinese=bool(re.match(r'[\u3400-\u9fff]',lhs));
    def surname(a):
        if chinese:return a
        tokens=a.split(); keep=[p for p in tokens if not re.fullmatch(r'[A-Z](?:[.-]?[A-Z]){0,3}\.?',p)]
        text=' '.join(keep) or tokens[0];return text.title() if text.isupper() else text
    who=chunks[0] if chunks[0].startswith('U.S.') else surname(chunks[0]);many=len(chunks)>=3 or bool(re.search(r'\bet al\b|\b等\b',lhs))
    if many:who+= ' 等' if chinese else ' et al.'
    elif len(chunks)==2:who+= ('和' if chinese else ' & ')+surname(chunks[1])
    # Exclude access/link years when possible; preserve original metadata in the bibliography.
    cleaned=re.split(r'https?://|\bDOI\b',s,1,flags=re.I)[0]
    cleaned=re.sub(r'\[\d{4}(?:-\d{2}){0,2}\]','',cleaned)
    years=re.findall(r'(?<!\d)(?:19|20)\d{2}(?!\d)',cleaned)
    return who,years[-1] if years else '年份待核'

def load_chapters():
    docs=[]
    for i in range(1,8):
        doc=Document(mainfile(i)); ps=doc.paragraphs; marker=next((k for k,p in enumerate(ps) if re.fullmatch(r'(?:本章)?参考文献(?:（本章暂列）)?',p.text.strip())),None)
        if marker is not None:
            loc={}
            for p in ps[marker+1:]:
                s=p.text.strip()
                if not s or s.startswith('注：'):continue
                m=re.match(r'^\[(\d+)\]\s*(.*)',s)
                if m:s=m[2]
                key=refid(s)
                parts=re.split(r'(?<!U\.S)\. ',s,maxsplit=2)
                if len(parts)>1:
                    title=re.split(r'\[[A-Z]+(?:/[A-Z]+)?\]',parts[1],maxsplit=1)[0]
                    title_key=re.sub(r'[^\w]','',unicodedata.normalize('NFKC',title).casefold())
                    if len(title_key)>23:
                        # Match exact normalized titles, including entries without DOIs.
                        signature=(title_key,author_year(s)[0].casefold())
                        key=indexed_titles.setdefault(signature,key)
                entries.setdefault(key,s)
                if m:loc[int(m[1])]=key
            numeric[i]=loc
            anchor=ps[marker]._p
            for e in list(doc.element.body)[list(doc.element.body).index(anchor):]:
                if e.tag!=qn('w:sectPr'):e.getparent().remove(e)
        for x in doc.element.body.xpath('.//w:pPr/w:sectPr'):x.getparent().remove(x)
        docs.append(doc)
    # Detect collisions in the mechanically derived author-year map for human verification.
    labels={}
    for key,s in entries.items():labels.setdefault(author_year(s),[]).append(key)
    for (author,year),keys in labels.items():
        for j,k in enumerate(keys):
            aliases[k]=f'{author}, {year}'+(chr(97+j) if len(keys)>1 else '')
        if len(keys)>1:refnotes.append(f'{author}，{year}：{len(keys)} 条同标注文献，需与原作者—年份引文核对后统一后缀。')
    return docs

CITE=re.compile(r'\[\s*\d+(?:\s*[,，;；–—-]\s*\d+)*\s*\]')
def convert(doc,idx):
    for p in doc.element.body.iter(W):
        ts=list(p.iter(qn('w:t')));s=''.join(n.text or '' for n in ts)
        for c in reversed(list(CITE.finditer(s))):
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

def normalize(doc,idx=None):
    for p in doc.paragraphs:
        s=visible(p).strip();f=p.paragraph_format
        if p._p.xpath('.//w:drawing | .//w:pict'):
            p.alignment=A.CENTER; f.first_line_indent=Pt(0);f.keep_with_next=True;continue
        if not s or p._p.xpath('.//m:oMath'):continue
        h=re.match(r'^([1-7](?:\.\d+){1,2})[\s　]+',s)
        if re.match(r'^第\s*[一二三四五六七1-7]\s*章\b|^第[1-7]章[\s　]',s):level=1
        elif h:level=h[1].count('.')+1
        elif idx is None and p.style.name.startswith('Heading') and re.match(r'^[SA](?:\.\d|\d)',s):level=2 if s.count('.')<=1 else 3
        else:level=0
        caption=bool(re.match(r'^(?:图|表|Figure\s+|Table\s+|附表|附图)\s*[1-7AS][-－.]?\d+\s',s,re.I))
        if idx==3 and re.match(r'^(图|表)\s*3-',s) and p.style.name!='Caption':caption=False
        if level:
            p.style=f'Heading {level}';pr=p._p.get_or_add_pPr();n=pr.find(qn('w:numPr'))
            if n is not None:pr.remove(n)
            n=element('numPr');n.append(element('numId',val=0));pr.append(n)
            f.alignment=A.CENTER if level==1 else A.LEFT;f.first_line_indent=Pt(0);f.line_spacing=1;f.space_before=Pt(24 if level<3 else 12);f.space_after=Pt(18 if level==1 else 6);f.keep_with_next=True;f.page_break_before=False
            for run in p.runs:typography(run,'黑体',14 if level==1 else 12,level==1)
        elif caption:
            p.style='Caption'; f.alignment=A.CENTER;f.first_line_indent=Pt(0);f.line_spacing=1.25;f.space_before=Pt(6 if re.match('[图表附]',s) else 0);f.space_after=Pt(0 if re.match('[图表附]',s) else 12);f.keep_with_next=bool(re.match(r'^(图|表|附|Table)',s));f.keep_together=True
            for run in p.runs:typography(run,'宋体',10.5,True)
            m=re.match(r'^(图|表)\s*([1-7])[-－]\d+',s)
            if idx and m:
                field(p,f'TC "{s.split("。")[0].replace(chr(34),chr(39))}" \\f {"F" if m[1]=="图" else "T"}')
        elif s.startswith('注：'):
            p.alignment=A.LEFT;f.line_spacing=1.25
            for run in p.runs:typography(run,'宋体',10.5)
        elif not re.match(r'^\s*[（(][1-7]-\d+[）)]\s*$',s):
            p.style='Normal';f.alignment=A.JUSTIFY;f.line_spacing=1.25;f.first_line_indent=Pt(24);f.space_before=Pt(0);f.space_after=Pt(0);f.widow_control=True
            for run in p.runs:typography(run,'宋体',12)
    for shape in doc.inline_shapes:
        if shape.width>Cm(14.5):shape.height=round(shape.height*Cm(14.5)/shape.width);shape.width=Cm(14.5)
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
    return s

def centered(doc,text,size=14):
    p=doc.add_paragraph();p.alignment=A.CENTER;p.paragraph_format.first_line_indent=Pt(0);typography(p.add_run(text),'黑体',size,True);return p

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
    line(TITLE,20,after=54,bold=True)
    for text in ('作者姓名：〔待填写〕','指导教师：〔姓名、职称及单位待填写〕','学位类别：〔待确认〕','学科专业：〔待填写〕','培养单位：〔待填写〕'):
        line(text,14,after=12)
    line('提交年月：〔待填写〕',14,before=45)
    line(EN,18,before=54,after=36,new=True,bold=True)
    for text in ('A dissertation submitted to','University of Chinese Academy of Sciences','in partial fulfillment of the requirements','for the degree of Doctor of [Degree category]','in [Discipline]'):
        line(text,14,after=5)
    for text in ('By [Author]','Supervisor: [Name and title]','[Institute]','[Month and year]'):
        line(text,14,before=20)
    line('中国科学院大学',14,new=True,bold=True)
    texts=[p.text for p in Document(TEMPLATE).paragraphs]
    found=[next(x for x in texts if x.startswith(label)) for label in ('本人郑重声明','本人完全了解','涉密及延迟公开')]
    centered(doc,'研究生学位论文原创性声明');doc.add_paragraph(found[0]);doc.add_paragraph('作者签名：　　　　　　　　日期：')
    centered(doc,'学位论文使用授权声明');doc.add_paragraph(found[1]);doc.add_paragraph(found[2]);doc.add_paragraph('作者签名：　　　　　　　　导师签名：');doc.add_paragraph('日　　期：　　　　　　　　日　　期：')
    section(doc,'摘要','upperRoman',1,True);centered(doc,'摘　要');doc.add_paragraph('〔中英文摘要均待作者定稿；第2章图谱实证与质量评估未完成，不在摘要预写结果。〕')
    doc.add_paragraph('本文以湿冷机组外部补水中断为切入点，构建从冷端状态、机组保护退出到网侧缺供的级联模型，比较预警驱动的主动调度策略，并在 Shelby County 区域算例中将缺供轨迹与居民活动用电相耦合。算例结果表明，主动调度可减少供电损失，但未供电量的降幅不能直接替代受影响人数的降幅。上述发现是给定模型、参数及缺供分配条件下的仿真与情景估计。')
    doc.add_paragraph('关键词：水—电耦合，级联建模，早期预警，主动韧性，居民活动')
    section(doc,'Abstract','upperRoman',odd=True);centered(doc,'Abstract');doc.add_paragraph('[Draft abstract; final text subject to author review.]')
    doc.add_paragraph('This thesis models how a makeup-water interruption at a wet-cooled unit propagates through cooling-system states and generator protection to unserved power. It evaluates warning-driven dispatch in benchmark and regional test cases and couples the Shelby County deficit trajectories with residential activity data. The scenarios show that reductions in energy not served do not necessarily translate into proportional reductions in the number of residents whose activities are interrupted.')
    doc.add_paragraph('Key Words: Water–electricity coupling, Cascade modeling, Early warning, Proactive resilience, Residential activities')
    section(doc,'目录','upperRoman',odd=True);centered(doc,'目　录');field(doc.add_paragraph(),r'TOC \o "1-3" \h \z','〔待排版〕')
    section(doc,'图表目录','upperRoman',odd=True);centered(doc,'图目录');field(doc.add_paragraph(),r'TOC \f F \h','〔待排版〕');centered(doc,'表目录');field(doc.add_paragraph(),r'TOC \f T \h','〔待排版〕')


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
        if i==6:
            translations=['Study area','Framework for estimating impacts on residential activities','From cooling-water shortage to activity interruption under passive response','Activity-driven residential electricity use and participation','Activity interruptions by warning clock time','Activity interruption intensity by population group','Simulated passive response compared with historical outages','Electricity supply and residential activity outcomes of warning-driven dispatch']
            for cp in list(c.paragraphs):
                m=re.match(r'^图6-([1-8])\s',cp.text)
                if not m or cp.style.name!='Caption':continue
                k=int(m[1]); en=c.add_paragraph(style='Caption');en.alignment=A.CENTER;fmt=en.paragraph_format;fmt.first_line_indent=Pt(0);fmt.line_spacing=1.25;fmt.space_before=Pt(0);fmt.space_after=Pt(12);typography(en.add_run(f'Figure 6-{k}  {translations[k-1]}'),'宋体',10.5,True);cp._p.addnext(en._p)
        comp.append(c)
    section(doc,'参考文献','decimal',odd=True);p=doc.add_heading('参考文献',1);p.alignment=A.CENTER
    for key,text in sorted(entries.items(),key=lambda kv:(not bool(re.match(r'[\u3400-\u9fff]',kv[1])),unicodedata.normalize('NFKC',kv[1]).casefold())):
        label=aliases[key].rsplit(', ',1)[-1]
        if re.fullmatch(r'\d{4}[a-z]',label):
            m=list(re.finditer(r'(?<!\d)'+label[:4]+r'(?!\d)',text));
            if m:text=text[:m[-1].start()]+label+text[m[-1].end():]
        p=doc.add_paragraph();f=p.paragraph_format;f.left_indent=Pt(24);f.first_line_indent=Pt(-24);f.line_spacing=1.25;f.space_before=Pt(0);f.space_after=Pt(0);typography(p.add_run(text),'宋体',12)
    packs=[(3,ROOT/'chapter3/手稿/第三章_补充材料.docx'),(4,next((ROOT/'chapter4/手稿').glob('补充材料*.docx'))),(6,ROOT/'chapter6/report/Chapter6_Appendix_CN.docx')]
    for j,(i,path) in enumerate(packs,1):
        label=f'附录{("一","二","三")[j-1]}　第{i}章补充材料';section(doc,label,'decimal',odd=True);p=doc.add_heading(label,1);p.alignment=A.CENTER
        pack=Document(path)
        if i in numeric:convert(pack,i)
        for x in pack.element.body.xpath('.//w:pPr/w:sectPr'):x.getparent().remove(x)
        normalize(pack);comp.append(pack)
    for label,txt in [('致谢','〔由作者据实撰写。〕'),('作者简历及攻读学位期间发表的学术论文与其他相关学术成果','〔由作者据实填写；正式提交前核对。〕')]:
        section(doc,label,'decimal',odd=True);p=doc.add_heading(label,1);p.alignment=A.CENTER;doc.add_paragraph(txt)
    doc.core_properties.title=TITLE;doc.core_properties.author='';doc.core_properties.subject='博士学位论文整合审阅稿'
    populate_toc(doc)
    comp.save(OUT)
    log=ROOT/'chapter7/工具/合稿核对记录.md'
    log.write_text('# 合稿核对与待办\n\n- 主目录仅存全卷 Word；各章源稿、数据及脚本保留在对应目录。\n- 第5章英文期刊补充材料留在第5章作来源档案，不以原双算例版本纳入学位论文正文附录。\n- 封面元数据、正式声明签署、完整摘要、致谢与成果清单待作者补足；第2章图谱实证尚待完成。\n- 数字引用按本章书目自动转为著者—出版年，文献按 DOI、规范化题名和作者或全文初步去重；同作者同年、中文姓氏排序、不同版本及原引文对应须逐项人工核验。\n- 目录已预置可跳转条目；未排版的页码为“—”，不是实际页码。在桌面 Word 中打开后，分别右键总目录、图目录、表目录，选择“更新域 → 更新整个目录”；待分页稳定后再更新页码并保存。Windows 桌面 Word 也可用同目录的 `更新论文页码.ps1` 另存排版副本（提供 `-InputDocx` 和 `-OutputDocx`）。须目检封面、奇偶页、图表跨页及字体替换。\n\n## 引文转换待核\n\n'+('\n'.join(f'- {x}' for x in dict.fromkeys(refnotes)) or '无扫描项。')+'\n',encoding='utf-8')
    print(OUT,len(entries),'reference entries')

if __name__=='__main__':build()
