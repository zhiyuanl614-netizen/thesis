# -*- coding: utf-8 -*-
"""把合稿上的第2章口径同步补丁，同步到各章源稿（源稿才是合稿脚本的输入）。"""
import re, os, shutil, zipfile

ROOT = "博士学位论文"
BK = f"{ROOT}/chapter7/工具/同步前备份_20261218"
os.makedirs(BK, exist_ok=True)

T_RE = re.compile(r"(<w:t(?: [^>]*)?>)(.*?)(</w:t>)", re.S)
PARA_RE = re.compile(r"<w:p[ >].*?</w:p>", re.S)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def patch_docx(path, edits):
    """edits: list of dict(find=..., run=None, mode='full'|'sub', old=..., new=..., newpara=...)"""
    zin = zipfile.ZipFile(path)
    xml = zin.read("word/document.xml").decode("utf-8")
    paras = [(m.start(), m.end(), m.group(0)) for m in PARA_RE.finditer(xml)]
    out_edits = []
    for ed in edits:
        idx = None
        for i, (s, e, blk) in enumerate(paras):
            if ed["find"] in "".join(t[2] for t in T_RE.finditer(blk)):
                idx = i
                break
        assert idx is not None, f"未找到段落: {ed['find'][:30]}"
        s, e, blk = paras[idx]
        runs = [(t.start(2), t.end(2), t.group(2)) for t in T_RE.finditer(blk)]
        r = ed.get("run", 0)
        rs, re_, inner = runs[r]
        if ed["mode"] == "full":
            new_inner = esc(ed["new"])
        else:
            assert ed["old"] in inner, f"run{r} 未命中: {ed['old'][:30]}"
            new_inner = inner.replace(ed["old"], esc(ed["new"]), 1)
        out_edits.append((s + rs, s + re_, new_inner))
    for st, en, new in sorted(out_edits, key=lambda t: -t[0]):
        xml = xml[:st] + new + xml[en:]
    # 写出
    tmp = path + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if info.filename == "word/document.xml":
                data = xml.encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            zo.writestr(zi, data)
    zin.close()
    os.replace(tmp, path)
    print("patched:", path)


def patch_text(path, pairs):
    s = open(path, encoding="utf-8").read()
    for old, new in pairs:
        assert old in s, f"{path} 未命中: {old[:30]}"
        s = s.replace(old, new, 1)
    open(path, "w", encoding="utf-8").write(s)
    print("patched:", path)


# ── 文本常量（与合稿补丁完全一致） ─────────────────────────────────────
CN_OLD_HEAD = "本文的贡献在于显式连接冷端状态、机组保护和网侧缺供，明确预警到调度启动的时间边界，并把系统侧供电结果与居民侧活动指标置于同一情景中比较。"
CN_NEW_HEAD = ("作为后续建模的支撑，本文以 248 份核心材料构建水—电领域知识库，组织为五类主题视图，"
               "并以冻结评测集报告实体与关系的抽取质量，为对象、策略与案例选择提供可追溯索引。") + CN_OLD_HEAD
EN_OLD_HEAD = "The dissertation connects cooling-system states and unit protection to network shortfalls,"
EN_NEW_HEAD = ("As supporting work, a domain knowledge base built from 248 core documents is organized into "
               "five thematic views, and entity- and relation-level extraction quality is reported on a frozen "
               "test set, providing a traceable index for the object, strategy, and case choices in later chapters. ") + EN_OLD_HEAD

NEW_122 = ("本文第2章在同一知识库上组织五类主题视图，其中三支直接支撑后续章节：级联故障视图回答"
           "“涉及哪些场站、设备和节点，如何连接，有哪些故障情景”，面向第3章的对象与关系说明；"
           "韧性优化策略视图回答“有哪些策略、如何触发及更新、本文选取哪些策略作对照”，面向第4章的策略选择；"
           "研究案例视图回答“哪些算例用于建模、对照和区域应用”，面向第5、6章的案例配置；另设理论与方法、"
           "灾害情景两类视图，用于说明知识谱系与影响分布。知识库对后续章节的支撑以对象、关系、策略和案例的"
           "可追溯组织为主，不以图谱推算物理参数或自动生成调度方案。抽取质量、图谱结构与冷却水回路链路支撑的"
           "实测结果见第2章2.3.1—2.3.7节；涉及关系方向的强推断仍以人工核验为前提。")

NEW_132 = (" 围绕冷却用水、机组设备及保护、电网响应、韧性策略和研究案例，构建面向本文的领域知识库："
           "以场站／设备节点—关系—故障情景为主线组织级联故障视图，以策略—触发—动作—更新为主线组织"
           "韧性策略视图，以案例—场景—用途为主线组织研究案例视图，并另设理论与方法、灾害情景两类视图。"
           "已对 248 份核心材料完成抽取、清洗归一与图谱构建，并按冻结评测集报告抽取质量。"
           "其作用是提供概念与来源索引，后续模型仍须独立说明物理关系和参数依据。")

OLD_133 = "第2章的三个专题视图分别面向第3、4、5章，支撑对象与关系说明、策略选择和案例说明。"
NEW_133 = ("第2章的五类主题视图分别面向第3—6章，其中级联故障、韧性优化策略与研究案例三支支撑对象与"
           "关系说明、策略选择和案例说明。")

NEW_15 = ("第2章围绕水—电信息物理系统构建知识库，并组织为级联故障、韧性优化策略、研究案例、理论与方法、"
          "灾害情景五类主题视图，说明领域知识如何为第3—6章提供对象、策略与案例支撑，同时报告抽取质量、"
          "图谱结构与链路支撑的评估结果。")

OLD_71 = ("现阶段，第2章明确了级联故障、韧性优化策略与研究案例三个专题图谱的支撑范围，"
          "尚未形成经过实证评估的知识库，因此不把图谱性能或图谱对建模的实际增益列为已取得的研究结论。")
NEW_71 = ("第2章已完成 248 份核心材料的抽取、清洗归一与图谱构建，并以冻结评测集报告实体与关系的抽取质量、"
          "图谱结构特征与冷却水回路的链路支撑程度；图谱对建模的实际增益尚未作独立检验，"
          "因此不把图谱性能列为已取得的研究结论。")

NEW_72 = (" 已明确五类主题视图分别面向场站及故障路径、策略分类及选择、研究案例及用途、理论与方法谱系、"
          "灾害情景分布，并报告了抽取质量与图谱结构评估。但评测集规模有限、由单名标注者构建，缺少双盲"
          "一致性检验；10 229 篇摘要语料尚未同口径抽取；清洗后关系边的方向均未经人工核验。因此，第3章的"
          "对象与物理关系主要依据文献、守恒约束和算例假设，不能声称由已验证的图谱自动生成；"
          "图谱对建模的实际增益仍需在独立任务上检验。")

OLD_73 = "使三个专题图谱能够随新增场站"
NEW_73 = "使五类主题视图能够随新增场站"

main = lambda *a, **k: None

def run():
    # 备份
    for rel in ["chapter1/手稿/第1章_绪论.docx", "chapter1/手稿/第1章_绪论.md",
                "chapter7/手稿/第7章_结论与展望.docx", "chapter7/手稿/第7章_结论与展望.md",
                "chapter7/工具/中英文摘要.md", "chapter7/工具/合并博士学位论文.py"]:
        dst = os.path.join(BK, rel.replace("/", "__"))
        shutil.copy2(os.path.join(ROOT, rel), dst)

    # 第1章 docx
    patch_docx(f"{ROOT}/chapter1/手稿/第1章_绪论.docx", [
        dict(find="本文第2章拟从同一知识库组织三个专题视图", run=0, mode="full", new=NEW_122),
        dict(find="（1）用大语言模型辅助组织领域知识", run=2, mode="full", new=NEW_132),
        dict(find="研究以“知识组织支撑建模与案例配置", run=0, mode="sub", old=OLD_133, new=NEW_133),
        dict(find="第2章围绕水—电信息物理系统构建知识库及级联故障", run=0, mode="full", new=NEW_15),
    ])
    # 第7章 docx
    patch_docx(f"{ROOT}/chapter7/手稿/第7章_结论与展望.docx", [
        dict(find="本文以湿式循环冷却机组外部补水中断为起点", run=0, mode="sub", old=OLD_71, new=NEW_71),
        dict(find="（1）知识库的实证支撑尚待完善", run=1, mode="full", new="知识库的实证支撑仍有缺口。"),
        dict(find="（1）知识库的实证支撑尚待完善", run=2, mode="full", new=NEW_72),
        dict(find="（1）形成可持续更新、可追溯的领域知识库", run=2, mode="sub", old=OLD_73, new=NEW_73),
    ])
    # Markdown 镜像
    patch_text(f"{ROOT}/chapter1/手稿/第1章_绪论.md", [
        ("本文第2章拟从同一知识库组织三个专题视图。级联故障图谱回答“涉及哪些场站、设备和节点，如何连接，有哪些故障情景”；韧性优化策略图谱回答“有哪些策略、如何触发及更新、本文选取哪些策略作对照”；研究案例图谱回答“哪些算例用于建模、对照和区域应用”。知识库对第3—5章的支撑以对象、关系、策略和案例的可追溯组织为主，不以图谱推算物理参数或自动生成调度方案。图谱实证和质量结果以第2章实际构建、复核结果为准。", NEW_122),
        ("计划以场站／设备节点—关系—故障情景为级联图谱主线，以策略—触发—动作—更新为策略图谱主线，以案例—场景—用途为案例图谱主线。", "以场站／设备节点—关系—故障情景为主线组织级联故障视图，以策略—触发—动作—更新为主线组织韧性策略视图，以案例—场景—用途为主线组织研究案例视图，并另设理论与方法、灾害情景两类视图。"),
        ("其作用是提供概念与来源索引，后续模型仍须独立说明物理关系和参数依据。", "已对 248 份核心材料完成抽取、清洗归一与图谱构建，并按冻结评测集报告抽取质量。其作用是提供概念与来源索引，后续模型仍须独立说明物理关系和参数依据。"),
        (OLD_133, NEW_133),
        ("第2章围绕水—电信息物理系统构建知识库及级联故障、韧性优化策略和研究案例三个专题图谱，说明领域知识如何为第3—5章提供对象、策略与案例支撑。第2章的具体构建成果以实际整理与人工复核结果为准。", NEW_15),
    ])
    patch_text(f"{ROOT}/chapter7/手稿/第7章_结论与展望.md", [
        (OLD_71, NEW_71),
        ("（1）**知识库的实证支撑尚待完善。** 已明确三个专题图谱分别面向场站及故障路径、策略分类及选择、研究案例及用途，但尚未完成经人工核验的图谱与留出样本评估。因此，第3章的对象与物理关系主要依据文献、守恒约束和算例假设，不能声称由已验证的图谱自动生成。在现阶段，知识组织的覆盖率、关系方向及适用条件的准确性均不能作定量判断。",
         "（1）**知识库的实证支撑仍有缺口。**" + NEW_72),
        (OLD_73, NEW_73),
    ])
    # 摘要
    patch_text(f"{ROOT}/chapter7/工具/中英文摘要.md", [
        (CN_OLD_HEAD, CN_NEW_HEAD),
        (EN_OLD_HEAD, EN_NEW_HEAD),
    ])


if __name__ == "__main__":
    run()
