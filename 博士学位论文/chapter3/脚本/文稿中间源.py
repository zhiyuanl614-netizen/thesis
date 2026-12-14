#!/usr/bin/env python3
"""仅在临时目录生成内容中间稿，加载为内存Document后自动清除，不保留第二份完整稿。"""
from pathlib import Path
import os,sys,tempfile,subprocess
from docx import Document

def load_content_document():
    root=Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix='chapter3_content_') as tmp:
        output=Path(tmp)/'内容中间稿.docx'
        env=dict(os.environ,CHAPTER3_CONTENT_OUTPUT=str(output),PYTHONDONTWRITEBYTECODE='1')
        result=subprocess.run([sys.executable,'-B',str(root/'脚本/生成第三章手稿.py')],env=env,capture_output=True,text=True,check=True)
        if not output.is_file():
            raise RuntimeError('临时内容稿未生成：'+result.stdout+result.stderr)
        return Document(output)
