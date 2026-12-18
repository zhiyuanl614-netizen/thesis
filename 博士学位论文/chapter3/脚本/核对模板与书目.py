"""Check chapter bibliography against native citations and template layout metadata."""
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH as A
from docx.oxml.ns import qn
from docx.shared import Pt

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R.parent/'chapter7/工具'))
from 合并博士学位论文 import author_year, bibliography_sort_key


def split(doc):
    pp=doc.paragraphs
    i=next(i for i,p in enumerate(pp) if p.text=='参考文献' and p.style.name=='Heading 1')
    j=next((j for j in range(i+1,len(pp)) if pp[j].style.name=='Heading 1'),len(pp))
    return pp[i], [p for p in pp[i+1:j] if p.text.strip()]


def label(text):
    who,year=author_year(text)
    for prefix,alias in {'Wang C,':'Wang C et al.', 'Zhang C,':'Zhang C et al.', 'Li Y, Zhang M.':'Li Y & Zhang'}.items():
        if text.startswith(prefix):who=alias
    return who,year


def main():
    path=next((R/'手稿').glob('第3章*.docx')); full=R.parent/'博士学位论文完整手稿.docx'
    docs=[Document(p) for p in (path,full)]
    for p in (path,full):
        with ZipFile(p) as z:assert z.testzip() is None
    for d in docs:
        _, refs=split(d)
        texts=[p.text for p in refs]
        assert texts==sorted(texts,key=bibliography_sort_key)
        assert all(not re.match(r'^\[\d+\]',t) for t in texts)
        for p in refs:
            f=p.paragraph_format
            assert f.alignment==A.JUSTIFY and f.line_spacing==1.25
            assert f.left_indent==Pt(24) and f.first_line_indent==Pt(-24)
            assert f.space_before==f.space_after==Pt(0)
            assert p._p.get_or_add_pPr().find(qn('w:ind')).get(qn('w:hangingChars'))=='200'
            assert all(r.font.name=='Times New Roman' and r.font.size==Pt(12) for r in p.runs)
    marker, refs=split(docs[0]); supplementary=Document(R/'手稿/第三章_补充材料.docx')
    body=[]
    for d in (docs[0],supplementary):
        for e in d.element.body:
            if e==marker._p:break
            body.append(''.join(e.xpath('.//w:t/text()')))
    s='\n'.join(body)
    expected={label(p.text) for p in refs}; assert len(expected)==len(refs)==35
    full_keys={label(p.text) for p in split(docs[1])[1]}
    assert expected <= full_keys, f'Chapter 3 keys missing in full bibliography: {expected-full_keys}'
    found=set()
    for event in re.findall(r'[（(]([^（）()\n]{1,250})[）)]',s):
        for item in event.split('; '):
            m=re.fullmatch(r'(.+?),\s*((?:19|20)\d{2}[a-z]?|n\.d\.)',item)
            if m:found.add(m.groups())
    for who, yr in expected:
        if re.search(re.escape(who)+r'[（(]'+re.escape(yr)+r'[）)]',s):found.add((who,yr))
    assert expected==found, f'missing or unused: {expected^found}'
    assert len(docs[0].inline_shapes)==9 and len(docs[0].tables)==7
    assert len(docs[0].element.xpath('.//m:oMath'))==19
    print(f'{len(refs)} Chapter 3 references matched; {len(split(docs[1])[1])} formatted full-volume references.')


if __name__=='__main__':main()
