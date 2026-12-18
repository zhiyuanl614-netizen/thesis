# -*- coding: utf-8 -*-
"""
第2章口径同步补丁（只读原稿，写成新文件）
- 逐段、逐 run 精确替换正文文本，保留原有样式与字体
- 修 3.5 节首段误用二级标题样式（style "2" → 正文）
"""
import re, shutil, zipfile, sys

SRC = "博士学位论文/博士学位论文完整手稿.docx"
DST = "博士学位论文/博士学位论文完整手稿_第2章口径同步_20261218.docx"

PARA_RE = re.compile(r"<w:p[ >].*?</w:p>", re.S)
T_RE = re.compile(r"(<w:t(?: [^>]*)?>)(.*?)(</w:t>)", re.S)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def parse(xml):
    out = []
    for m in PARA_RE.finditer(xml):
        blk = m.group(0)
        st = re.search(r'<w:pStyle w:val="([^"]+)"', blk)
        runs = [(tm.start(2), tm.end(2), tm.group(2)) for tm in T_RE.finditer(blk)]
        text = "".join(r[2] for r in runs)
        out.append(dict(span=(m.start(), m.end()), style=(st.group(1) if st else None),
                        runs=runs, text=text, xml=blk))
    return out


def check(paras, idx, must_start, must_style=None):
    p = paras[idx]
    assert p["text"].startswith(must_start), f"[{idx}] 文本前缀不符: {p['text'][:40]}"
    if must_style is not None:
        assert p["style"] == must_style, f"[{idx}] 样式不符: {p['style']}"
    return p


def main():
    zin = zipfile.ZipFile(SRC)
    xml = zin.read("word/document.xml").decode("utf-8")
    paras = parse(xml)

    edits = []   # (abs_start, abs_end, new_inner)

    def set_run(idx, run_no, new_text, must_start):
        p = check(paras, idx, must_start)
        s, e, _ = p["runs"][run_no]
        base = p["span"][0]
        edits.append((base + s, base + e, esc(new_text)))

    def sub_run(idx, run_no, old, new, must_start):
        p = check(paras, idx, must_start)
        s, e, old_inner = p["runs"][run_no]
        assert old in old_inner, f"[{idx}] run{run_no} 未找到待替换片段: {old[:30]}"
        base = p["span"][0]
        edits.append((base + s, base + e, old_inner.replace(old, esc(new), 1)))

    # ── E1 中文摘要：补第2章支撑性工作（贡献段前） ───────────────────────
    old_cn = ("本文的贡献在于显式连接冷端状态、机组保护和网侧缺供，明确预警到调度启动的时间边界，"
              "并把系统侧供电结果与居民侧活动指标置于同一情景中比较。")
    new_cn = ("作为后续建模的支撑，本文以 248 份核心材料构建水—电领域知识库，组织为五类主题视图，"
              "并以冻结评测集报告实体与关系的抽取质量，为对象、策略与案例选择提供可追溯索引。") + old_cn
    p = check(paras, 35, old_cn[:18])
    s, e, inner = p["runs"][0]
    assert inner.startswith(old_cn)
    edits.append((p["span"][0] + s, p["span"][0] + e, esc(new_cn + inner[len(old_cn):])))

    # ── E2 英文摘要：平行补一句 ─────────────────────────────────────────
    old_en = ("The dissertation connects cooling-system states and unit protection to network shortfalls,")
    new_en = ("As supporting work, a domain knowledge base built from 248 core documents is organized into "
              "five thematic views, and entity- and relation-level extraction quality is reported on a frozen "
              "test set, providing a traceable index for the object, strategy, and case choices in later chapters. ") + old_en
    p = check(paras, 44, old_en)
    s, e, inner = p["runs"][0]
    edits.append((p["span"][0] + s, p["span"][0] + e, esc(new_en + inner[len(old_en):])))

    # ── E3 1.2.2 末段：三个专题视图 → 五类视图 + 实测质量 ──────────────
    set_run(361, 0,
            "本文第2章在同一知识库上组织五类主题视图，其中三支直接支撑后续章节：级联故障视图回答"
            "“涉及哪些场站、设备和节点，如何连接，有哪些故障情景”，面向第3章的对象与关系说明；"
            "韧性优化策略视图回答“有哪些策略、如何触发及更新、本文选取哪些策略作对照”，面向第4章的策略选择；"
            "研究案例视图回答“哪些算例用于建模、对照和区域应用”，面向第5、6章的案例配置；另设理论与方法、"
            "灾害情景两类视图，用于说明知识谱系与影响分布。知识库对后续章节的支撑以对象、关系、策略和案例的"
            "可追溯组织为主，不以图谱推算物理参数或自动生成调度方案。抽取质量、图谱结构与冷却水回路链路支撑的"
            "实测结果见第2章2.3.1—2.3.7节；涉及关系方向的强推断仍以人工核验为前提。",
            "本文第2章拟从同一知识库组织三个专题视图")

    # ── E4 1.3.2(1)：计划以 → 已完成构建 ───────────────────────────────
    set_run(414, 2,
            " 围绕冷却用水、机组设备及保护、电网响应、韧性策略和研究案例，构建面向本文的领域知识库："
            "以场站／设备节点—关系—故障情景为主线组织级联故障视图，以策略—触发—动作—更新为主线组织"
            "韧性策略视图，以案例—场景—用途为主线组织研究案例视图，并另设理论与方法、灾害情景两类视图。"
            "已对 248 份核心材料完成抽取、清洗归一与图谱构建，并按冻结评测集报告抽取质量。"
            "其作用是提供概念与来源索引，后续模型仍须独立说明物理关系和参数依据。",
            "（1）")
    assert paras[414]["runs"][1][2] == "用大语言模型辅助组织领域知识。"

    # ── E5 1.3.3：三视图面向3、4、5章 → 五视图面向3—6章 ────────────────
    sub_run(420, 0,
            "第2章的三个专题视图分别面向第3、4、5章，支撑对象与关系说明、策略选择和案例说明。",
            "第2章的五类主题视图分别面向第3—6章，其中级联故障、韧性优化策略与研究案例三支支撑对象与"
            "关系说明、策略选择和案例说明。",
            "研究以“知识组织支撑建模与案例配置")

    # ── E6 1.5 章节安排 ───────────────────────────────────────────────
    set_run(432, 0,
            "第2章围绕水—电信息物理系统构建知识库，并组织为级联故障、韧性优化策略、研究案例、理论与方法、"
            "灾害情景五类主题视图，说明领域知识如何为第3—6章提供对象、策略与案例支撑，同时报告抽取质量、"
            "图谱结构与链路支撑的评估结果。",
            "第2章围绕水—电信息物理系统构建知识库")

    # ── E7 7.1 首段：删除“尚未形成经过实证评估的知识库” ────────────────
    sub_run(2617, 0,
            "现阶段，第2章明确了级联故障、韧性优化策略与研究案例三个专题图谱的支撑范围，"
            "尚未形成经过实证评估的知识库，因此不把图谱性能或图谱对建模的实际增益列为已取得的研究结论。",
            "第2章已完成 248 份核心材料的抽取、清洗归一与图谱构建，并以冻结评测集报告实体与关系的抽取质量、"
            "图谱结构特征与冷却水回路的链路支撑程度；图谱对建模的实际增益尚未作独立检验，"
            "因此不把图谱性能列为已取得的研究结论。",
            "本文以湿式循环冷却机组外部补水中断为起点")

    # ── E8 7.2(1) 研究不足：从“不能定量判断”改为列明具体缺口 ──────────
    set_run(2624, 1, "知识库的实证支撑仍有缺口。", "（1）")
    set_run(2624, 2,
            " 已明确五类主题视图分别面向场站及故障路径、策略分类及选择、研究案例及用途、理论与方法谱系、"
            "灾害情景分布，并报告了抽取质量与图谱结构评估。但评测集规模有限、由单名标注者构建，缺少双盲"
            "一致性检验；10 229 篇摘要语料尚未同口径抽取；清洗后关系边的方向均未经人工核验。因此，第3章的"
            "对象与物理关系主要依据文献、守恒约束和算例假设，不能声称由已验证的图谱自动生成；"
            "图谱对建模的实际增益仍需在独立任务上检验。",
            "（1）")

    # ── E9 7.3(1)：三个专题图谱 → 五类主题视图 ────────────────────────
    sub_run(2629, 2, "使三个专题图谱能够随新增场站", "使五类主题视图能够随新增场站", "（1）")

    # ── E10 修 3.5 节首段误用二级标题样式 ─────────────────────────────
    p = check(paras, 1351, "3.3 与 3.4 节分别给出冷端状态演化", must_style="2")
    blk = p["xml"]
    new_blk, n = re.subn(r'<w:pStyle w:val="2"/>', "", blk, count=1)
    assert n == 1
    edits.append((p["span"][0], p["span"][1], None, new_blk))

    # ── 应用补丁（统一按起点倒序，避免偏移互相干扰） ─────────────────
    out = xml
    all_edits = []
    for e in edits:
        if len(e) == 3:
            all_edits.append((e[0], e[1], e[2]))
        else:
            all_edits.append((e[0], e[1], e[3]))
    # 同一段落内多个 run 编辑时，起点互不相同，倒序即可
    for s, e, new in sorted(all_edits, key=lambda t: -t[0]):
        out = out[:s] + new + out[e:]

    # ── 写出新 DOCX（其余部件逐字节保留） ─────────────────────────────
    with zipfile.ZipFile(DST, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "word/document.xml":
                data = out.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zout.writestr(zi, data)
    print("written:", DST)
    print("total edits:", len(all_edits))


if __name__ == "__main__":
    main()
