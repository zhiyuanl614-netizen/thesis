"""Audit all nine embedded images; optionally extract exact PNGs without redrawing."""
import argparse
import hashlib
import json
import math
import re
import struct
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn

R = Path(__file__).resolve().parents[1]
NAMES = (
    'IEEE30拓扑单线图', '冷端系统运行机理链', '电网侧级联运行机理链', '信息层闭环结构',
    '被动冷端热水力演化', '级联事件时序', '电网侧级联影响', '物理信息双时间线', '敏感性概览',
)


def audit(path, export=None):
    doc = Document(path)
    width = min(s.page_width - s.left_margin - s.right_margin for s in doc.sections)
    height = min(s.page_height - s.top_margin - s.bottom_margin for s in doc.sections)
    records = []
    for i, p in enumerate(doc.paragraphs[:-3]):
        caption = doc.paragraphs[i+1]
        match = re.match(r'^图\s*3-(\d+)\s', caption.text)
        if not match:
            continue
        blips = p._p.xpath('.//a:blip')
        if not blips:
            continue
        n = int(match[1]); assert n == len(records)+1
        english, note = doc.paragraphs[i+2:i+4]
        assert re.match(rf'^Figure\s+3-{n}\s', english.text) and note.text.startswith('注：')
        assert len(blips) == 1 and len(p._p.xpath('.//wp:inline')) == 1
        blob = doc.part.related_parts[blips[0].get(qn('r:embed'))].blob
        assert blob.startswith(b'\x89PNG\r\n\x1a\n')
        px, py = struct.unpack_from('>II', blob, 16)
        ext, = p._p.xpath('.//wp:extent')
        cx, cy = (int(ext.get(k)) for k in ('cx','cy'))
        assert math.isclose(cx/cy, px/py, rel_tol=2e-6)
        assert cx <= width and cy < height
        assert p.paragraph_format.keep_with_next and caption.paragraph_format.keep_with_next
        assert english.paragraph_format.keep_with_next and not note.paragraph_format.keep_with_next
        # Provenance is preserved in the audit file; Word pagination is not inferred.
        records.append(dict(figure=n, px=[px,py], extent_emu=[cx,cy], sha256=hashlib.sha256(blob).hexdigest()))
        if export is not None:
            dest = export/f'图3-{n}_{NAMES[n-1]}_300dpi.png'
            if dest.exists() and dest.read_bytes() != blob:
                raise FileExistsError(f'Refusing to overwrite a different image: {dest}')
            dest.write_bytes(blob)
    assert len(records)==len(NAMES), (path, len(records))
    return records


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--export-dir', type=Path, help='optional folder for exact PNG copies')
    args=ap.parse_args()
    if args.export_dir is not None:
        args.export_dir.mkdir(parents=True, exist_ok=True)
    single=audit(next((R/'手稿').glob('第3章*.docx')), args.export_dir)
    full=audit(R.parent/'博士学位论文完整手稿.docx')
    assert single==full, 'Embedded image hashes or sizes differ between the manuscripts'
    print(json.dumps(single, ensure_ascii=False, indent=2))


if __name__=='__main__':
    main()
