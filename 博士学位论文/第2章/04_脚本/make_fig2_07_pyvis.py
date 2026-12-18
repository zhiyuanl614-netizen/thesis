#!/usr/bin/env python3
"""Generate interactive PyVis network topology + high-res static PNG for CHAIN-1
cyber-physical coupling network (referencing kg_ch5_info.png).

Revisions applied:
  - NCS removed (verified n=0 in both GAP-4 and L2_clean)
  - EMS monitoring feedback closed-looped (Scheme A: grid->EMS & turb->EMS prior edges)
  - RP removed per user instruction
  - Unified 2-category palette & minimal legend: 物理节点 / 信息节点 only
  - 9 nodes (7 physical + 2 information) / 17 directed edges (7 physical + 10 info/control)

Outputs:
  1. /home/user/第2章/03_图件/fig2_07_chain1_pyvis.html   (100% offline self-contained PyVis HTML)
  2. /home/user/第2章/03_图件/fig2_07_chain1_pyvis.png    (high-res Chromium screenshot, 3x DPR)
"""
from __future__ import annotations

import csv
import json
import os
import re
from pathlib import Path

from pyvis.network import Network

# ---------------------------------------------------------------------------
# 1. Grounded workspace data verification (strictly read from 01_数据表/)
# ---------------------------------------------------------------------------
DATA_DIR = Path("/home/user/第2章/01_数据表")
OUT_DIR = Path("/home/user/第2章/03_图件")
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_HTML = OUT_DIR / "fig2_07_chain1_pyvis.html"
OUT_PNG = OUT_DIR / "fig2_07_chain1_pyvis.png"

gap4_counts: dict[str, int] = {}
with open(DATA_DIR / "03_缺口与级联判定/gap4_pooled_node_matches.csv", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        if row["chain"] == "CHAIN-1":
            gap4_counts[row["node"]] = int(row["n_inst"])

with open(DATA_DIR / "05_清洗归一图_L2_clean/nodes_l2_clean.csv", encoding="utf-8-sig") as f:
    l2_nodes = list(csv.DictReader(f))

ncs_l2_hits = [
    r for r in l2_nodes
    if re.search(r"\bncs\b|network(?:ed)? control system", r["canon_name"].lower())
]
assert gap4_counts.get("ncs", 0) == 0 and len(ncs_l2_hits) == 0, "NCS must be 0 to remove!"
print(f"Verified NCS hits: GAP-4={gap4_counts.get('ncs')}, L2_clean={len(ncs_l2_hits)} -> REMOVED")
print("GAP-4 CHAIN-1 counts:", gap4_counts)

# ---------------------------------------------------------------------------
# 2. Clean 2-category palette aligned strictly with legend (物理节点 / 信息节点)
# ---------------------------------------------------------------------------
PHY_BORDER = "#174994"
PHY_BG = "#EDF3FB"
PHY_HOVER_BG = "#DCE8F7"
PHY_EDGE = "#174994"
PHY_FONT = "#0F2A56"

INFO_BORDER = "#9A5B0A"
INFO_BG = "#FFF4D6"
INFO_HOVER_BG = "#FDE8B1"
INFO_EDGE = "#A46214"
INFO_FONT = "#5C3404"

FONT_FAMILY = "Noto Sans CJK SC, WenQuanYi Zen Hei, PingFang SC, Microsoft YaHei, sans-serif"

# ---------------------------------------------------------------------------
# 3. Node definitions (9 nodes: 7 physical + 2 information; NCS & RP removed)
#    EMS, 汽轮机发电机组, and 凝汽器 aligned horizontally at y=275 for visual balance.
# ---------------------------------------------------------------------------
NODES = [
    dict(
        id="makeup",
        label="补水节点\nn = %d" % gap4_counts["makeup"],
        x=185, y=-300, size=48,
        bg=PHY_BG, border=PHY_BORDER, hover_bg=PHY_HOVER_BG, bw=2.8,
        font_color=PHY_FONT,
        title="补水节点（物理节点）\nGAP-4 实例数：n = %d\n示例：FAC::makeup water micro-filtration system\n说明：向冷却水系统集水池补充蒸发与排污损失水量。" % gap4_counts["makeup"],
    ),
    dict(
        id="tower",
        label="冷却塔\nn = %d" % gap4_counts["tower"],
        x=-175, y=-140, size=50,
        bg=PHY_BG, border=PHY_BORDER, hover_bg=PHY_HOVER_BG, bw=2.8,
        font_color=PHY_FONT,
        title="冷却塔（物理节点）\nGAP-4 实例数：n = %d\n示例：cooling tower, wet/dry cooling towers\n说明：接受凝汽器排热并将冷却后循环水送回集水池。" % gap4_counts["tower"],
    ),
    dict(
        id="basin",
        label="集水池\nn = %d" % gap4_counts["basin"],
        x=325, y=-140, size=48,
        bg=PHY_BG, border=PHY_BORDER, hover_bg=PHY_HOVER_BG, bw=2.8,
        font_color=PHY_FONT,
        title="集水池（物理节点）\nGAP-4 实例数：n = %d\n示例：cooling pond, cooling water basins\n说明：汇集补水与冷却塔回水，向循环水泵供水。" % gap4_counts["basin"],
    ),
    dict(
        id="dcs",
        label="DCS\nn = %d*" % gap4_counts["dcs"],
        x=130, y=15, size=49,
        bg=INFO_BG, border=INFO_BORDER, hover_bg=INFO_HOVER_BG, bw=2.8,
        font_color=INFO_FONT,
        title="DCS 集散控制系统（信息节点）\nGAP-4 实例数：n = %d*（FAC::集散控制系统 (dcs)）\n注：L2_clean 中另见 3 条英文缩略词 dcs 均指数据中心，已剔除。\n说明：监测补水/集水池/水泵/凝汽器/冷却塔，并控制水泵与冷却塔。" % gap4_counts["dcs"],
    ),
    dict(
        id="cwp",
        label="循环水泵\nn = %d" % gap4_counts["cwp"],
        x=360, y=135, size=49,
        bg=PHY_BG, border=PHY_BORDER, hover_bg=PHY_HOVER_BG, bw=2.8,
        font_color=PHY_FONT,
        title="循环水泵（物理节点）\nGAP-4 实例数：n = %d\n示例：FAC::circulation pump with a frequency inverter\n说明：从集水池取水并驱动冷却水进入凝汽器。" % gap4_counts["cwp"],
    ),
    dict(
        id="cond",
        label="凝汽器\nn = %d" % gap4_counts["cond"],
        x=140, y=275, size=49,
        bg=PHY_BG, border=PHY_BORDER, hover_bg=PHY_HOVER_BG, bw=2.8,
        font_color=PHY_FONT,
        title="凝汽器（物理节点）\nGAP-4 实例数：n = %d\n示例：steam condenser, air-cooled condensers\n说明：通过背压影响汽轮机发电机组出力，并将废热排至冷却塔。" % gap4_counts["cond"],
    ),
    dict(
        id="turb",
        label="汽轮机\n发电机组\nn = %d" % gap4_counts["turb"],
        x=-175, y=275, size=56,
        bg=PHY_BG, border=PHY_BORDER, hover_bg=PHY_HOVER_BG, bw=2.8,
        font_color=PHY_FONT,
        title="汽轮机发电机组（物理节点）\nGAP-4 实例数：n = %d\n说明：通过“出力”边与电网建立全语料唯一严格直接支撑边（GAP-4 #5）；原经 NCS 汇聚的监测链路已等效折叠为“汽轮机发电机组→EMS”。" % gap4_counts["turb"],
    ),
    dict(
        id="grid",
        label="电网\nn = %d" % gap4_counts["grid"],
        x=-395, y=65, size=52,
        bg=PHY_BG, border=PHY_BORDER, hover_bg=PHY_HOVER_BG, bw=2.8,
        font_color=PHY_FONT,
        title="电网（物理节点）\nGAP-4 实例数：n = %d\n说明：接收汽轮机发电机组“出力”的严格直接支撑节点（GAP-4 #5）；因全语料 NCS=0 已移除，原经 NCS 汇聚的监测链路已等效折叠为“电网→EMS”。" % gap4_counts["grid"],
    ),
    dict(
        id="ems",
        label="EMS\nn = %d" % gap4_counts["ems"],
        x=-455, y=275, size=49,
        bg=INFO_BG, border=INFO_BORDER, hover_bg=INFO_HOVER_BG, bw=2.8,
        font_color=INFO_FONT,
        title="EMS 能量管理系统（信息节点）\nGAP-4 实例数：n = %d\n说明：原经 NCS 汇聚的“电网→NCS→EMS”与“汽轮机发电机组→NCS→EMS”监测链路已等效折叠为直接虚线先验边（闭环表达）；L2_clean 中 EMS 多连向微网/储能/建筑，未直接连向火电机组。" % gap4_counts["ems"],
    ),
]

# ---------------------------------------------------------------------------
# 4. Edge definitions (17 directed edges: 7 physical + 10 info/control)
# ---------------------------------------------------------------------------
EDGES = [
    # --- Physical layer (7 solid blue) ---
    dict(
        src="makeup", dst="basin", label="补水", kind="phy",
        smooth=dict(enabled=True, type="curvedCCW", roundness=0.08),
        font=dict(size=15, color=PHY_EDGE, vadjust=-12, strokeWidth=5, strokeColor="#FFFFFF"),
        title="补水（物理层 · 机理先验）\n补水节点 → 集水池\n对应 GAP-4 #1：严格口径无直接命中。",
    ),
    dict(
        src="basin", dst="cwp", label="取水", kind="phy",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.10),
        font=dict(size=15, color=PHY_EDGE, vadjust=-14, strokeWidth=5, strokeColor="#FFFFFF"),
        title="取水（物理层 · 机理先验）\n集水池 → 循环水泵\n对应 GAP-4 #2：严格口径无直接命中。",
    ),
    dict(
        src="cwp", dst="cond", label="冷却", kind="phy",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.10),
        font=dict(size=15, color=PHY_EDGE, vadjust=16, strokeWidth=5, strokeColor="#FFFFFF"),
        title="冷却（物理层 · 机理先验）\n循环水泵 → 凝汽器\n对应 GAP-4 #3：严格口径无直接命中。",
    ),
    dict(
        src="cond", dst="tower", label="排热", kind="phy",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.18),
        font=dict(size=15, color=PHY_EDGE, vadjust=-14, strokeWidth=5, strokeColor="#FFFFFF"),
        title="排热（物理层 · 机理先验）\n凝汽器 → 冷却塔\n注：遵循热力学与参考架构（凝汽器→冷却塔）；旧 GAP-4 表 #6 记为汽轮发电机→冷却塔，严格口径均无直接命中。",
    ),
    dict(
        src="tower", dst="basin", label="回水", kind="phy",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.04),
        font=dict(size=15, color=PHY_EDGE, vadjust=-16, strokeWidth=5, strokeColor="#FFFFFF"),
        title="回水（物理层 · 机理先验）\n冷却塔 → 集水池\n对应 GAP-4 #7：严格口径无直接命中（L2_clean 仅见冷却塔→水库宽口径边 1 条）。",
    ),
    dict(
        src="cond", dst="turb", label="背压", kind="phy",
        smooth=False,
        font=dict(size=15, color=PHY_EDGE, vadjust=18, strokeWidth=5, strokeColor="#FFFFFF"),
        title="背压（物理层 · 机理先验）\n凝汽器 → 汽轮机发电机组\n对应 GAP-4 #4：严格口径无直接命中。",
    ),
    dict(
        src="turb", dst="grid", label="出力", kind="phy_emp",
        smooth=False,
        font=dict(size=16, color=PHY_EDGE, vadjust=-18, strokeWidth=6, strokeColor="#FFFFFF"),
        title="出力（物理层 · 严格直接支撑）\n汽轮机发电机组 → 电网\n对应 GAP-4 #5：唯一严格直接支撑边。\n实证：FAC::thermoelectric generating unit --[SUPPLIES_OR_AFFECTS]--> SYS::laotian thai power grid（journal，doc = 1）。",
    ),

    # --- Information / Control layer (10 dashed amber-brown) ---
    dict(
        src="makeup", dst="dcs", label="监测", kind="info",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.05),
        font=dict(size=14, color=INFO_EDGE, vadjust=46, strokeWidth=5, strokeColor="#FFFFFF"),
        title="监测（信息控制层 · 控制先验）\n补水节点 → DCS\n22 类受控谓词不含监测/控制语义；DCS 未连向冷却水回路。",
    ),
    dict(
        src="basin", dst="dcs", label="监测", kind="info",
        smooth=False,
        font=dict(size=14, color=INFO_EDGE, vadjust=14, strokeWidth=4, strokeColor="#FFFFFF"),
        title="监测（信息控制层 · 控制先验）\n集水池 → DCS\n对应 GAP-4 #12：22 类受控谓词不含监测/控制语义。",
    ),
    dict(
        src="cwp", dst="dcs", label="监测", kind="info",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.22),
        font=dict(size=14, color=INFO_EDGE, vadjust=13, strokeWidth=4, strokeColor="#FFFFFF"),
        title="监测（信息控制层 · 控制先验）\n循环水泵 → DCS\n对应 GAP-4 #10：22 类受控谓词不含监测/控制语义。",
    ),
    dict(
        src="dcs", dst="cwp", label="控制", kind="info",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.22),
        font=dict(size=14, color=INFO_EDGE, vadjust=-13, strokeWidth=4, strokeColor="#FFFFFF"),
        title="控制（信息控制层 · 控制先验）\nDCS → 循环水泵\n扩展控制边：22 类受控谓词不含监测/控制语义。",
    ),
    dict(
        src="cond", dst="dcs", label="监测", kind="info",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.10),
        font=dict(size=14, color=INFO_EDGE, vadjust=14, strokeWidth=4, strokeColor="#FFFFFF"),
        title="监测（信息控制层 · 控制先验）\n凝汽器 → DCS\n对应 GAP-4 #11：22 类受控谓词不含监测/控制语义。",
    ),
    dict(
        src="tower", dst="dcs", label="监测", kind="info",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.22),
        font=dict(size=14, color=INFO_EDGE, vadjust=-13, strokeWidth=4, strokeColor="#FFFFFF"),
        title="监测（信息控制层 · 控制先验）\n冷却塔 → DCS\n对应 GAP-4 #13：22 类受控谓词不含监测/控制语义。",
    ),
    dict(
        src="dcs", dst="tower", label="控制", kind="info",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.22),
        font=dict(size=14, color=INFO_EDGE, vadjust=14, strokeWidth=4, strokeColor="#FFFFFF"),
        title="控制（信息控制层 · 控制先验）\nDCS → 冷却塔\n扩展控制边：22 类受控谓词不含监测/控制语义。",
    ),
    dict(
        src="grid", dst="ems", label="监测", kind="info",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.10),
        font=dict(size=14, color=INFO_EDGE, vadjust=0, strokeWidth=5, strokeColor="#FFFFFF"),
        title="监测（信息控制层 · 等效折叠先验）\n电网 → EMS\n说明：因全语料 NCS=0 已移除，原“电网→NCS→EMS”量测链路等效折叠为直接监测先验边（方案 A 简化闭环）；22 类受控谓词不含监测/控制语义。",
    ),
    dict(
        src="turb", dst="ems", label="监测", kind="info",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.22),
        font=dict(size=14, color=INFO_EDGE, vadjust=14, strokeWidth=5, strokeColor="#FFFFFF"),
        title="监测（信息控制层 · 等效折叠先验）\n汽轮机发电机组 → EMS\n说明：因全语料 NCS=0 已移除，原“汽轮机发电机组→NCS→EMS”量测链路等效折叠为直接监测先验边（方案 A 简化闭环）；22 类受控谓词不含监测/控制语义。",
    ),
    dict(
        src="ems", dst="turb", label="控制", kind="info",
        smooth=dict(enabled=True, type="curvedCW", roundness=0.22),
        font=dict(size=14, color=INFO_EDGE, vadjust=-14, strokeWidth=5, strokeColor="#FFFFFF"),
        title="控制（信息控制层 · 控制先验）\nEMS → 汽轮机发电机组\n对应 GAP-4 #17：22 类受控谓词不含控制语义；L2_clean 中 EMS 仅连向微网/储能/建筑等。",
    ),
]

assert len(NODES) == 9
assert len(EDGES) == 17

# ---------------------------------------------------------------------------
# 5. Build PyVis Network (offline in_line Vis.js bundle)
# ---------------------------------------------------------------------------
net = Network(
    height="660px",
    width="100%",
    directed=True,
    bgcolor="#FFFFFF",
    font_color="#0F172A",
    cdn_resources="in_line",
)

for n in NODES:
    net.add_node(
        n["id"],
        label=n["label"],
        x=n["x"],
        y=n["y"],
        shape="circle",
        size=n["size"],
        widthConstraint=dict(minimum=n["size"] * 2, maximum=n["size"] * 2),
        color=dict(
            background=n["bg"],
            border=n["border"],
            highlight=dict(background=n["hover_bg"], border=n["border"]),
            hover=dict(background=n["hover_bg"], border=n["border"]),
        ),
        borderWidth=n["bw"],
        borderWidthSelected=n["bw"] + 1.4,
        font=dict(
            face=FONT_FAMILY,
            size=16 if n["id"] != "turb" else 15,
            color=n["font_color"],
            multi=False,
        ),
        title=n["title"],
        physics=False,
    )

EDGE_STYLE = {
    "phy":     dict(color=PHY_EDGE,  width=2.1, dashes=False,  arrow_scale=0.92),
    "phy_emp": dict(color=PHY_EDGE,  width=3.2, dashes=False,  arrow_scale=1.06),
    "info":    dict(color=INFO_EDGE, width=1.9, dashes=[7, 5], arrow_scale=0.88),
}

for e in EDGES:
    st = EDGE_STYLE[e["kind"]]
    fdict = dict(face=FONT_FAMILY, align="horizontal", **e["font"])
    net.add_edge(
        e["src"],
        e["dst"],
        label=e["label"],
        color=dict(color=st["color"], highlight=st["color"], hover=st["color"], opacity=0.96),
        width=st["width"],
        dashes=st["dashes"],
        arrows=dict(to=dict(enabled=True, scaleFactor=st["arrow_scale"], type="arrow")),
        smooth=e["smooth"],
        font=fdict,
        title=e["title"],
        hoverWidth=1.0,
        selectionWidth=1.5,
    )

options = {
    "physics": {
        "enabled": False,
        "stabilization": {"enabled": False},
        "barnesHut": {
            "gravitationalConstant": -8000,
            "centralGravity": 0.25,
            "springLength": 200,
            "springConstant": 0.03,
            "damping": 0.2,
            "avoidOverlap": 0.8,
        },
    },
    "interaction": {
        "hover": True,
        "tooltipDelay": 120,
        "dragNodes": True,
        "dragView": True,
        "zoomView": True,
        "navigationButtons": False,
        "keyboard": False,
    },
    "layout": {
        "improvedLayout": False,
    },
}
net.set_options(json.dumps(options, ensure_ascii=False))

raw_html = net.generate_html()
raw_html = re.sub(r'<link[^>]*cdn\.jsdelivr\.net[^>]*>', '', raw_html)
raw_html = re.sub(r'<script[^>]*cdn\.jsdelivr\.net[^>]*>\s*</script>', '', raw_html)

init_positions = {n["id"]: {"x": n["x"], "y": n["y"]} for n in NODES}

custom_css = f"""
<style>
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0;
    padding: 0;
    background: #FFFFFF;
    font-family: {FONT_FAMILY};
    color: #0F172A;
    overflow: hidden;
  }}
  .card {{
    width: 100vw;
    height: 100vh;
    margin: 0;
    padding: 12px 14px;
    border: none;
    background: #FFFFFF;
    display: flex;
    flex-direction: column;
  }}
  #frame-box {{
    position: relative;
    flex: 1;
    display: flex;
    flex-direction: column;
    border: 1.5px solid #CBD5E1;
    border-radius: 14px;
    background: #FFFFFF;
    overflow: hidden;
  }}
  #mynetwork {{
    flex: 1 1 0;
    min-height: 0;
    width: 100% !important;
    height: auto !important;
    border: none !important;
    background: #FFFFFF;
  }}
  #controls {{
    position: absolute;
    top: 12px;
    right: 14px;
    z-index: 20;
    display: flex;
    gap: 8px;
  }}
  #controls button {{
    font-family: {FONT_FAMILY};
    font-size: 12px;
    color: #1E293B;
    background: rgba(248, 250, 252, 0.94);
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 5px 10px;
    cursor: pointer;
    transition: all 0.15s ease;
  }}
  #controls button:hover {{
    background: #E2E8F0;
    border-color: #94A3B8;
  }}
  #controls button.active {{
    background: #174994;
    border-color: #174994;
    color: #FFFFFF;
  }}
  #legend-bar {{
    flex: 0 0 auto;
    display: flex;
    justify-content: center;
    padding: 4px 14px 16px 14px;
    background: #FFFFFF;
    z-index: 10;
  }}
  .legend-box {{
    display: inline-flex;
    align-items: center;
    gap: 36px;
    background: #F8FAFC;
    border: 1.1px solid #CBD5E1;
    border-radius: 9px;
    padding: 9px 28px;
    font-size: 14.5px;
    color: #1E293B;
  }}
  .leg-item {{
    display: inline-flex;
    align-items: center;
    gap: 9px;
    white-space: nowrap;
  }}
  .leg-node {{
    width: 19px;
    height: 19px;
    border-radius: 50%;
    display: inline-block;
    flex-shrink: 0;
  }}
  .vis-tooltip {{
    font-family: {FONT_FAMILY} !important;
    font-size: 12.5px !important;
    line-height: 1.55 !important;
    color: #0F172A !important;
    background: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    border-radius: 8px !important;
    padding: 9px 12px !important;
    box-shadow: 0 6px 18px rgba(15, 23, 42, 0.12) !important;
    max-width: 340px !important;
    white-space: pre-wrap !important;
  }}
  body.print-mode #controls {{
    display: none !important;
  }}
  body.print-mode .card {{
    padding: 10px;
  }}
  body.print-mode .legend-box {{
    font-size: 15.5px;
    padding: 10px 32px;
    gap: 44px;
  }}
</style>
"""

legend_and_controls_html = """
<div id="controls">
  <button id="btn-physics" type="button">开启力导向</button>
  <button id="btn-reset" type="button">重置布局</button>
</div>
<div id="legend-bar">
  <div class="legend-box">
    <div class="leg-item"><span class="leg-node" style="background:#EDF3FB;border:2.6px solid #174994;"></span>物理节点</div>
    <div class="leg-item"><span class="leg-node" style="background:#FFF4D6;border:2.6px solid #9A5B0A;"></span>信息节点</div>
  </div>
</div>
"""

custom_js = f"""
<script>
(function() {{
  const isPrint = window.location.search.includes("print=1");
  if (isPrint) document.body.classList.add("print-mode");

  const netDiv = document.getElementById("mynetwork");
  const parentEl = document.querySelector(".card") || document.body;
  if (!parentEl.classList.contains("card")) parentEl.classList.add("card");
  const frameBox = document.createElement("div");
  frameBox.id = "frame-box";
  parentEl.insertBefore(frameBox, netDiv);
  frameBox.appendChild(netDiv);
  frameBox.insertAdjacentHTML("beforeend", {json.dumps(legend_and_controls_html, ensure_ascii=False)});

  const INIT_POS = {json.dumps(init_positions)};
  let physicsOn = false;
  const btnPhysics = document.getElementById("btn-physics");
  const btnReset = document.getElementById("btn-reset");

  function fitNice() {{
    if (typeof network === "undefined") return;
    const h = netDiv.getBoundingClientRect().height;
    const w = netDiv.getBoundingClientRect().width;
    network.setSize(w + "px", h + "px");
    network.redraw();
    network.fit({{ animation: false }});
    const scale = network.getScale() * 0.93;
    const pos = network.getViewPosition();
    network.moveTo({{ position: pos, scale: scale, animation: false }});
    window.__PYVIS_READY__ = true;
  }}

  if (btnPhysics) {{
    btnPhysics.addEventListener("click", function() {{
      physicsOn = !physicsOn;
      btnPhysics.classList.toggle("active", physicsOn);
      btnPhysics.textContent = physicsOn ? "固定布局" : "开启力导向";
      const updates = Object.keys(INIT_POS).map(id => ({{ id: id, physics: physicsOn }}));
      nodes.update(updates);
      network.setOptions({{ physics: {{ enabled: physicsOn }} }});
    }});
  }}

  if (btnReset) {{
    btnReset.addEventListener("click", function() {{
      physicsOn = false;
      btnPhysics.classList.remove("active");
      btnPhysics.textContent = "开启力导向";
      network.setOptions({{ physics: {{ enabled: false }} }});
      const updates = Object.keys(INIT_POS).map(id => ({{
        id: id, x: INIT_POS[id].x, y: INIT_POS[id].y, physics: false
      }}));
      nodes.update(updates);
      fitNice();
    }});
  }}

  if (typeof network !== "undefined") {{
    network.on("click", function(params) {{
      if (params.nodes.length === 0) {{
        edges.update(edges.get().map(e => ({{ id: e.id, color: {{ ...e.color, opacity: 0.96 }} }})));
        return;
      }}
      const sel = params.nodes[0];
      const conn = new Set(network.getConnectedEdges(sel));
      edges.update(edges.get().map(e => ({{
        id: e.id,
        color: {{ ...e.color, opacity: conn.has(e.id) ? 1.0 : 0.16 }}
      }})));
    }});
  }}

  window.addEventListener("load", function() {{
    setTimeout(fitNice, 200);
    setTimeout(fitNice, 600);
  }});
  window.addEventListener("resize", fitNice);
}})();
</script>
"""

final_html = raw_html.replace("</head>", custom_css + "\n</head>", 1)
final_html = final_html.replace("</body>", custom_js + "\n</body>", 1)
final_html = re.sub(r'<center>\s*<h1>\s*</h1>\s*</center>', '', final_html)
OUT_HTML.write_text(final_html, encoding="utf-8")
print(f"Saved {OUT_HTML} ({OUT_HTML.stat().st_size:,} B)")

ext_tags = re.findall(r'<(?:script|link)[^>]+(?:src|href)=["\'](https?://[^"\']+)["\']', final_html)
print(f"External script/link tags remaining: {len(ext_tags)}")

# ---------------------------------------------------------------------------
# 6. Capture crisp high-res PNG directly from the PyVis HTML via Playwright
# ---------------------------------------------------------------------------
os.environ["PLAYWRIGHT_BROWSERS_PATH"] = "/opt/playwright/browsers"
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={"width": 1160, "height": 740}, device_scale_factor=3)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda err: errs.append(str(err)))
    page.goto(f"file://{OUT_HTML}?print=1", wait_until="load")
    page.wait_for_function("() => window.__PYVIS_READY__ === true", timeout=10000)
    page.wait_for_timeout(450)
    print("Page errors:", len(errs), errs)
    page.screenshot(path=str(OUT_PNG), full_page=False)
    browser.close()

from PIL import Image
im = Image.open(OUT_PNG)
print(f"Saved {OUT_PNG} ({OUT_PNG.stat().st_size:,} B) | size={im.size} px")
