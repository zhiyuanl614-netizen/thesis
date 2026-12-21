#!/usr/bin/env python3
"""Local, read-only DOCX and figure review server for this repository."""
from __future__ import annotations
import json, mimetypes, re, urllib.parse, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
THESIS = ROOT / "博士学位论文"
DOCS = {
    "full": THESIS / "博士学位论文完整手稿.docx",
    "chapter2": THESIS / "chapter2" / "02_关键文档" / "第2章_基于大语言模型的水-电级联数据库与知识图谱构建.docx",
    "chapter2-old": THESIS / "chapter2" / "手稿" / "第2章_知识提取与图谱构建.docx",
}
FIG_DIR = THESIS / "chapter2" / "03_图件"
NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "asvg": "http://schemas.microsoft.com/office/drawing/2016/SVG/main",
}

def text_of(el):
    return "".join((t.text or "") for t in el.findall(".//w:t", NS))

def chapter_bounds(body, only_ch2):
    children = list(body)
    if not only_ch2:
        return children
    starts = [i for i, x in enumerate(children) if x.tag.endswith("}p") and text_of(x).strip().startswith("第2章") and "知识图谱构建" in text_of(x)]
    # Prefer the actual chapter heading (the TOC copy ends with an em dash).
    start = next((i for i in starts if not text_of(children[i]).rstrip().endswith("—")), starts[-1] if starts else 0)
    ends = [i for i in range(start + 1, len(children)) if children[i].tag.endswith("}p") and text_of(children[i]).strip().startswith("第3章") and "级联模型构建" in text_of(children[i])]
    end = ends[0] if ends else len(children)
    return children[start:end]

def read_doc(doc_id):
    path = DOCS[doc_id]
    if not path.exists():
        raise FileNotFoundError(f"找不到文档：{path}")
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
        body = root.find("w:body", NS)
        relroot = ET.fromstring(z.read("word/_rels/document.xml.rels"))
        rels = {r.attrib["Id"]: r.attrib["Target"] for r in relroot if "Id" in r.attrib}
        selected = chapter_bounds(body, doc_id != "full")
        blocks, embedded = [], {}
        for child in selected:
            if child.tag.endswith("}p"):
                ptext = text_of(child).strip()
                style = child.find("w:pPr/w:pStyle", NS)
                style_name = style.attrib.get(f"{{{NS['w']}}}val", "") if style is not None else ""
                img_ids = []
                for blip in child.findall(".//a:blip", NS):
                    # Prefer the modern Office SVG extension; retain the PNG fallback for older Word clients.
                    svg = blip.find("a:extLst/a:ext/asvg:svgBlip", NS)
                    rid = (svg.attrib.get(f"{{{NS['r']}}}embed") if svg is not None else None) or blip.attrib.get(f"{{{NS['r']}}}embed")
                    target = rels.get(rid, "")
                    media = str(Path("word") / target).replace("\\", "/")
                    key = f"{doc_id}:{rid}"
                    if rid and media in z.namelist():
                        embedded[key] = {"member": media, "mime": mimetypes.guess_type(media)[0] or "image/png"}
                        img_ids.append(key)
                if ptext or img_ids:
                    blocks.append({"type": "p", "text": ptext, "style": style_name, "images": img_ids})
            elif child.tag.endswith("}tbl"):
                rows = []
                for row in child.findall("w:tr", NS):
                    rows.append([text_of(cell).strip() for cell in row.findall("w:tc", NS)])
                blocks.append({"type": "table", "rows": rows})
        return {"id": doc_id, "name": path.name, "mtime": path.stat().st_mtime_ns,
                "blocks": blocks, "embedded": embedded}

class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("[viewer] " + fmt % args)
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/":
            return self.file(ROOT / "论文对照工具" / "index.html", "text/html; charset=utf-8")
        if parsed.path == "/app.js":
            return self.file(ROOT / "论文对照工具" / "app.js", "text/javascript; charset=utf-8")
        if parsed.path == "/style.css":
            return self.file(ROOT / "论文对照工具" / "style.css", "text/css; charset=utf-8")
        if parsed.path == "/api/docs":
            return self.json({k: {"name": v.name, "exists": v.exists(), "mtime": v.stat().st_mtime_ns if v.exists() else None} for k,v in DOCS.items()})
        if parsed.path == "/api/figure-candidates":
            # Newly rendered candidates are discovered automatically from the shared figure folder.
            candidates=[]
            for path in sorted(FIG_DIR.iterdir(), key=lambda p:p.stat().st_mtime_ns, reverse=True):
                if not path.is_file() or path.suffix.lower() not in {".svg", ".png", ".jpg", ".jpeg", ".webp"}: continue
                if "候选" not in path.stem: continue
                if path.name.startswith(("已替换_", "已取消_", "已弃用_")): continue
                candidates.append({"name": path.name, "mtime": path.stat().st_mtime_ns})
            return self.json(candidates)
        if parsed.path == "/api/document":
            doc_id = urllib.parse.parse_qs(parsed.query).get("id", ["chapter2"])[0]
            if doc_id not in DOCS: return self.send_error(404)
            try: return self.json(read_doc(doc_id))
            except Exception as e: return self.json({"error": str(e)}, 500)
        if parsed.path.startswith("/api/image/"):
            parts = parsed.path.split("/", 4)
            if len(parts) == 5:
                _,_,_,doc_id,key = parts
                key = urllib.parse.unquote(key)
                try:
                    data = read_doc(doc_id)
                    meta = data["embedded"].get(f"{doc_id}:{key}")
                    if meta:
                        with zipfile.ZipFile(DOCS[doc_id]) as z:
                            return self.bytes(z.read(meta["member"]), meta["mime"])
                except Exception: pass
            return self.send_error(404)
        if parsed.path.startswith("/figures/"):
            name = urllib.parse.unquote(parsed.path[len("/figures/"):])
            target = (FIG_DIR / name).resolve()
            if target.parent != FIG_DIR.resolve() or not target.is_file(): return self.send_error(404)
            return self.file(target, mimetypes.guess_type(target)[0] or "application/octet-stream")
        return self.send_error(404)
    def json(self, obj, status=200):
        payload = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(payload))); self.end_headers(); self.wfile.write(payload)
    def bytes(self, data, content_type):
        self.send_response(200); self.send_header("Content-Type", content_type); self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def file(self, path, content_type):
        if not path.is_file(): return self.send_error(404)
        self.bytes(path.read_bytes(), content_type)

if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 8000), Handler)
    print("论文对照工具运行中：http://0.0.0.0:8000")
    server.serve_forever()
