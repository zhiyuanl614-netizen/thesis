# -*- coding: utf-8 -*-
"""全稿表格三线表化（合稿后，2026-12-18）

模板要求（资环分委员会《研究生学位论文撰写具体要求》二·（六）6（2））：
「表格尽量用『三线表』，避免出现竖线」。
本稿 69 个表格均由各章源稿携带完整网格边框（左右边线与竖线），
合稿后统一改为：顶线 1.5 pt、底线 1.5 pt、内部横线 0.5 pt，取消左右边线与全部竖线。

用法：python 三线表化_合稿_20261218.py <docx> [--out 输出.docx]
幂等：重复运行不改变已有三线表。
"""
import sys, pathlib, re
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement


def border(tag, sz, val='single'):
    el = OxmlElement('w:' + tag)
    el.set(qn('w:val'), val)
    el.set(qn('w:sz'), str(sz))
    el.set(qn('w:space'), '0')
    el.set(qn('w:color'), '000000')
    return el


def three_line(tbl):
    tblPr = tbl._tbl.tblPr
    # 去掉已有的 tblBorders 与样式自带的边框
    for old in tblPr.findall(qn('w:tblBorders')):
        tblPr.remove(old)
    borders = OxmlElement('w:tblBorders')
    borders.append(border('top', 12))
    borders.append(border('left', 0, 'nil'))
    borders.append(border('bottom', 12))
    borders.append(border('right', 0, 'nil'))
    borders.append(border('insideH', 4))
    borders.append(border('insideV', 0, 'nil'))
    # tblBorders 须位于 tblW/jc 之后、tblLayout/tblCellMar 之前
    anchor = None
    for tag in ('w:shd', 'w:tblLayout', 'w:tblCellMar', 'w:tblLook', 'w:tblCaption', 'w:tblDescription'):
        node = tblPr.find(qn(tag))
        if node is not None:
            anchor = node
            break
    if anchor is not None:
        anchor.addprevious(borders)
    else:
        tblPr.append(borders)
    # 逐单元格清除覆盖用的竖线
    for tc in tbl._tbl.iter(qn('w:tc')):
        tcPr = tc.find(qn('w:tcPr'))
        if tcPr is None:
            continue
        for tag in ('w:tcBorders',):
            for old in tcPr.findall(qn(tag)):
                tcPr.remove(old)
    return 1


def main():
    src = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[sys.argv.index('--out') + 1]) if '--out' in sys.argv else src
    doc = Document(str(src))
    n = sum(three_line(t) for t in doc.tables)
    doc.save(str(out))
    print(f'{out.name}：三线表 {n} 个（原网格边框已取消）')


main()
