# 论文 Word 与图片对照台

本地只读浏览工具：在同一页面查看 DOCX 正文顺序、表格和文档内嵌图片，并与第2章仓库 PNG 原图并排对照。无需额外安装 Python 包。

## 启动

在仓库根目录运行：

```bash
python "论文对照工具/server.py"
```

浏览器打开 `http://localhost:8000`。Arena 工作区中也可使用当前会话提供的 **论文 Word 与图片对照台** 实时预览。

## 功能

- 选择第2章当前独立稿、全卷终稿（自动定位第2章）或历史第2章稿。
- 展示文档段落、表格、题注顺序及 DOCX 内嵌图片。
- 右栏查看 `博士学位论文/chapter2/03_图件/` 下的独立 PNG 与 SVG；点击图片可放大。
- 图2-2 纵向 PRISMA 图由 `draw_prisma_figure.py` 使用 Python 标准库生成 SVG，可用 `python "论文对照工具/draw_prisma_figure.py"` 重绘；`embed_svg_into_manuscript.py` 将 SVG 写入两份正文 DOCX（Word SVG 扩展格式，并保留旧版 PNG 回退图）。
- 搜索正文、图题和表格文字。
- 每 1.8 秒检查所选 DOCX 的修改时间，文件保存后自动刷新；也可点“立即刷新”。

## 显示说明

这是便于内容与图件核对的浏览视图，不是 Word/LibreOffice 排版引擎：它不复刻分页、页眉页脚、域更新、字体替换和浮动对象的精确布局。DOCX 内嵌图按文档顺序呈现，侧栏的 PNG 是仓库中单独保存的图件版本。工具仅读取文件，不写回或修改论文。
