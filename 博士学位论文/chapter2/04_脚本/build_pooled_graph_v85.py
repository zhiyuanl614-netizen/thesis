# -*- coding: utf-8 -*-
"""
build_pooled_graph_v85.py —— 全语料汇总图（期刊全文 L2 ∪ 灰色语料 L2，一张图）
- 复用 05_fuse_and_export_kg.py 的 normalize_surface（同一 alias/protected 规则）
- 节点：P1 全语料（public_journal + public_grey）实体实例 → type::canon，dominant_subsystem=众数
- 边  ：P2（primary model）全语料关系 → (source_l2, relation, target_l2, direction) 去重聚合
- 校验：仅 journal 子集应与 nodes_l2.csv / edges_l2.csv 完全一致（21,228 / 23,239）；
        仅 grey 子集应与 nodes_l2_grey.csv / edges_l2_grey.csv 一致（1,583 / 965）
输出：
  outputs/nodes_l2_all.csv
  outputs/edges_l2_all.csv
  outputs/pooled_graph_summary.json   （节点类型、子系统、类型×子系统矩阵、关系分布、跨域、结构指标、页岩对照）
  outputs/v85_gap_aggregates.json     （GAP-1/2/3 全语料聚合）
"""
import csv
import io
import json
import re
import sys
import os
import importlib.util
from collections import Counter, defaultdict
from pathlib import Path

import yaml

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

KIT = Path(r"C:\Users\995599\Desktop\Chapter2\wpn_ch2_starter_kit")
OUT = KIT / "outputs"
os.chdir(KIT)

spec = importlib.util.spec_from_file_location("m05", KIT / "scripts" / "05_fuse_and_export_kg.py")
m05 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m05)
normalize_surface = m05.normalize_surface

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
vocab = yaml.safe_load(open("ontology/controlled_vocab.yaml", encoding="utf-8"))
aliases = vocab.get("aliases", {})
protected = [re.compile(p, re.IGNORECASE) for p in vocab.get("protected_modifier_patterns", [])]
primary_model = cfg["cstcloud"]["models"]["extract_primary"]
print("primary model:", primary_model)

# ---------------- P1: L1 实体 + L2 节点（全语料） ----------------
l1_by_chunk_name = {}
# per-layer L2 node dict for validation
layer_nodes = {"journal": defaultdict(list), "grey": defaultdict(list)}
sub_sys = {}      # nid -> Counter subsystem
doc_sets = {}     # nid -> set doc
raw_cnt = {}      # nid -> int
type_of = {}
canon_of = {}

layer_map = {"public_journal": "journal", "public_grey": "grey"}

for line in open(OUT / "p1_entities.jsonl", encoding="utf-8"):
    if not line.strip():
        continue
    rec = json.loads(line)
    layer = layer_map.get(rec["corpus_layer"])
    if layer is None:
        continue
    cid, doc_id = rec["chunk_id"], rec["doc_id"]
    for e in rec["data"].get("entities", []):
        l1_by_chunk_name[(cid, e["name"])] = e["type"]
        canon = normalize_surface(e["name"], aliases, protected)
        nid = f"{e['type']}::{canon}"
        layer_nodes[layer][nid].append((doc_id, e.get("subsystem", "UNKNOWN")))
        type_of[nid] = e["type"]; canon_of[nid] = canon
        sub_sys.setdefault(nid, Counter())[e.get("subsystem", "UNKNOWN")] += 1
        doc_sets.setdefault(nid, set()).add(doc_id)
        raw_cnt[nid] = raw_cnt.get(nid, 0) + 1

print("L2 nodes journal/grey/pooled:", len(layer_nodes["journal"]), len(layer_nodes["grey"]), len(type_of))
print("L1 entities journal/grey/pooled:", sum(len(v) for v in layer_nodes["journal"].values()),
      sum(len(v) for v in layer_nodes["grey"].values()),
      sum(len(v) for v in layer_nodes["journal"].values()) + sum(len(v) for v in layer_nodes["grey"].values()))

# ---------------- P2: L2 边（全语料，primary model） ----------------
layer_edges = {"journal": {}, "grey": {}}
pool_edges = {}
missing_ep = Counter()
for line in open(OUT / "p2_relations.jsonl", encoding="utf-8"):
    if not line.strip():
        continue
    rec = json.loads(line)
    layer = layer_map.get(rec["corpus_layer"])
    if layer is None or rec.get("model") != primary_model:
        continue
    cid, doc_id = rec["chunk_id"], rec["doc_id"]
    for r in rec["data"].get("relations", []):
        st = l1_by_chunk_name.get((cid, r["source_name"]))
        tt = l1_by_chunk_name.get((cid, r["target_name"]))
        if not st or not tt:
            missing_ep[layer] += 1
            continue
        sc = f"{st}::{normalize_surface(r['source_name'], aliases, protected)}"
        tc = f"{tt}::{normalize_surface(r['target_name'], aliases, protected)}"
        key = (sc, r["relation"], tc, r["direction"])
        for container, k in ((layer_edges[layer], key), (pool_edges, key)):
            if k not in container:
                container[k] = {
                    "source_l2": sc, "relation": r["relation"], "target_l2": tc,
                    "direction": r["direction"], "cross_domain": bool(r["cross_domain"]),
                    "support_docs": set(), "support_rows": 0, "manual_dir_verified": False,
                    "layers": set(),
                }
            container[k]["support_docs"].add(doc_id)
            container[k]["support_rows"] += 1
            container[k]["layers"].add(layer)

print("L2 edges journal/grey/union:", len(layer_edges["journal"]), len(layer_edges["grey"]), len(pool_edges))
print("missing endpoint rows journal/grey:", missing_ep["journal"], missing_ep["grey"])
inter = set(layer_edges["journal"]) & set(layer_edges["grey"])
print("edges present in both layers (same key):", len(inter))

# ---------------- 校验：与现有分表一致 ----------------
old_nj = {r["l2_node_id"] for r in csv.DictReader(open(OUT / "nodes_l2.csv", encoding="utf-8-sig"))}
old_ng = {r["l2_node_id"] for r in csv.DictReader(open(OUT / "nodes_l2_grey.csv", encoding="utf-8-sig"))}
print("== validate nodes: journal match", len(set(layer_nodes["journal"]) & old_nj), "/", len(old_nj),
      "| grey match", len(set(layer_nodes["grey"]) & old_ng), "/", len(old_ng))
old_ej = {(r["source_l2"], r["relation"], r["target_l2"], r["direction"]) for r in csv.DictReader(open(OUT / "edges_l2.csv", encoding="utf-8-sig"))}
old_eg = {(r["source_l2"], r["relation"], r["target_l2"], r["direction"]) for r in csv.DictReader(open(OUT / "edges_l2_grey.csv", encoding="utf-8-sig"))}
print("== validate edges: journal match", len(set(layer_edges["journal"]) & old_ej), "/", len(old_ej),
      "| grey match", len(set(layer_edges["grey"]) & old_eg), "/", len(old_eg))

# ---------------- 写 nodes_l2_all.csv / edges_l2_all.csv ----------------
node_rows = []
for nid in sorted(type_of):
    subs = sub_sys[nid].most_common()
    dom = subs[0][0]
    # 出现层：journal / grey / both
    lj = nid in layer_nodes["journal"]; lg = nid in layer_nodes["grey"]
    node_rows.append({
        "l2_node_id": nid, "type": type_of[nid], "canon_name": canon_of[nid],
        "dominant_subsystem": dom, "unique_doc_count": len(doc_sets[nid]), "raw_mentions": raw_cnt[nid],
        "corpus": "both" if (lj and lg) else ("journal" if lj else "grey"),
    })
with open(OUT / "nodes_l2_all.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(node_rows[0].keys())); w.writeheader(); w.writerows(node_rows)

edge_rows = []
for k, v in pool_edges.items():
    edge_rows.append({
        "source_l2": v["source_l2"], "relation": v["relation"], "target_l2": v["target_l2"],
        "direction": v["direction"], "cross_domain": v["cross_domain"],
        "unique_doc_count": len(v["support_docs"]), "support_rows": v["support_rows"],
        "manual_dir_verified": False,
        "corpus": "both" if len(v["layers"]) == 2 else ("journal" if "journal" in v["layers"] else "grey"),
    })
with open(OUT / "edges_l2_all.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(edge_rows[0].keys())); w.writeheader(); w.writerows(edge_rows)

# ---------------- 汇总统计 ----------------
N = len(node_rows); E = len(edge_rows)
ntype = Counter(r["type"] for r in node_rows)
nsub = Counter(r["dominant_subsystem"] for r in node_rows)
rel_c = Counter(r["relation"] for r in edge_rows)
mat = defaultdict(Counter)
for r in node_rows:
    mat[r["type"]][r["dominant_subsystem"]] += 1

node_type_of = {r["l2_node_id"]: r["type"] for r in node_rows}
cross_all = sum(1 for r in edge_rows if r["cross_domain"])
fac_edges = [r for r in edge_rows if node_type_of.get(r["source_l2"]) in ("FAC", "SYS") and node_type_of.get(r["target_l2"]) in ("FAC", "SYS")]
fac_cross = sum(1 for r in fac_edges if r["cross_domain"])

# 结构指标（networkx）
import networkx as nx
G = nx.MultiDiGraph()
for r in node_rows:
    G.add_node(r["l2_node_id"])
for r in edge_rows:
    G.add_edge(r["source_l2"], r["target_l2"])
iso = sum(1 for n, d in G.degree() if d == 0)
wcc = max((len(c) for c in nx.weakly_connected_components(G)), default=0)
struct = {
    "nodes": N, "edges": E,
    "avg_degree": round(2 * E / N, 3),
    "isolated_nodes": iso, "isolated_pct": round(iso / N * 100, 2),
    "largest_wcc_nodes": wcc, "largest_wcc_pct": round(wcc / N * 100, 2),
}

# 与期刊子图结构指标对照校验（同一算法）
Gj = nx.MultiDiGraph()
for n in old_nj:
    Gj.add_node(n)
for k in old_ej:
    Gj.add_edge(k[0], k[2])
iso_j = sum(1 for n, d in Gj.degree() if d == 0)
wcc_j = max((len(c) for c in nx.weakly_connected_components(Gj)), default=0)
print("validate journal structure: avg_deg", round(2 * len(old_ej) / len(old_nj), 3), "iso", iso_j, "wcc", wcc_j)

summary = {
    "name": "第2章 全语料汇总图（v8.5）",
    "scale": {"nodes": N, "edges": E},
    "node_types": {k: [v, round(v / N * 100, 1)] for k, v in ntype.most_common()},
    "subsystems": {k: [v, round(v / N * 100, 1)] for k, v in nsub.most_common()},
    "type_x_subsystem": {k: dict(v) for k, v in mat.items()},
    "relations": {k: [v, round(v / E * 100, 1)] for k, v in rel_c.most_common()},
    "cross_domain_all": {"cross": cross_all, "total": E, "pct": round(cross_all / E * 100, 1)},
    "facility_level": {"fac_sys_edges": len(fac_edges), "cross": fac_cross, "pct": round(fac_cross / len(fac_edges) * 100, 1)},
    "structure": struct,
    "manual_dir_verified_false": sum(1 for r in edge_rows if not r["manual_dir_verified"]),
    "l1_counts": {"journal_entities": 40298, "grey_entities": 2174, "pooled_entities": 40298 + 2174,
                  "journal_edges": 23898, "grey_edges": 967, "pooled_edges": 23898 + 967},
    "layer_overlap": {"nodes_both": sum(1 for r in node_rows if r["corpus"] == "both"),
                      "nodes_journal_only": sum(1 for r in node_rows if r["corpus"] == "journal"),
                      "nodes_grey_only": sum(1 for r in node_rows if r["corpus"] == "grey"),
                      "edges_both": sum(1 for r in edge_rows if r["corpus"] == "both"),
                      "edges_journal_only": sum(1 for r in edge_rows if r["corpus"] == "journal"),
                      "edges_grey_only": sum(1 for r in edge_rows if r["corpus"] == "grey")},
    "layers": {
        "journal": {"nodes": len(old_nj), "edges": len(old_ej)},
        "grey": {"nodes": len(old_ng), "edges": len(old_eg)},
    },
    "validate": {"nodes_journal_match": len(set(layer_nodes["journal"]) & old_nj) == len(old_nj),
                 "nodes_grey_match": len(set(layer_nodes["grey"]) & old_ng) == len(old_ng),
                 "edges_journal_match": len(set(layer_edges["journal"]) & old_ej) == len(old_ej),
                 "edges_grey_match": set(layer_edges["grey"]) == old_eg},
}
json.dump(summary, open(OUT / "pooled_graph_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------------- GAP-1/2/3 全语料聚合 ----------------
p0 = {}
for l in open(OUT / "p0_metadata.jsonl", encoding="utf-8"):
    r = json.loads(l); p0[r["doc_id"]] = r.get("data", {})

docs_by_layer = {"journal": set(), "grey": set()}
ents = []
for line in open(OUT / "p1_entities.jsonl", encoding="utf-8"):
    if not line.strip():
        continue
    r = json.loads(line)
    layer = layer_map.get(r.get("corpus_layer"))
    if layer is None:
        continue
    docs_by_layer[layer].add(r["doc_id"])
    for e in r.get("data", {}).get("entities", []):
        e = dict(e); e["_doc"] = r["doc_id"]; e["_layer"] = layer; ents.append(e)
print("docs journal/grey/pooled:", len(docs_by_layer["journal"]), len(docs_by_layer["grey"]),
      len(docs_by_layer["journal"] | docs_by_layer["grey"]))
all_docs = docs_by_layer["journal"] | docs_by_layer["grey"]
print("p0 domain coverage:", sum(1 for d in all_docs if p0.get(d, {}).get("domain")), "/", len(all_docs))
dom = Counter(p0.get(d, {}).get("domain", "unknown") for d in all_docs)
lens = Counter(p0.get(d, {}).get("lens", "unknown") for d in all_docs)
dom_j = Counter(p0.get(d, {}).get("domain", "unknown") for d in docs_by_layer["journal"])
dom_g = Counter(p0.get(d, {}).get("domain", "unknown") for d in docs_by_layer["grey"])
lens_j = Counter(p0.get(d, {}).get("lens", "unknown") for d in docs_by_layer["journal"])
lens_g = Counter(p0.get(d, {}).get("lens", "unknown") for d in docs_by_layer["grey"])
realcase = sum(1 for d in all_docs if p0.get(d, {}).get("is_real_case"))


def norm(s):
    return re.sub(r"\s+", " ", (s or "").strip().lower())


g1 = defaultdict(Counter)
for e in ents:
    if e.get("type") == "STR":
        g1[norm(e.get("category", "unknown"))][p0.get(e["_doc"], {}).get("domain", "unknown")] += 1

imp_lens = Counter(); imp_docs = set(); imp_by_layer = Counter()
for e in ents:
    if e.get("type") == "IMP":
        imp_lens[p0.get(e["_doc"], {}).get("lens", "unknown")] += 1; imp_docs.add(e["_doc"])
        imp_by_layer[e["_layer"]] += 1
imp_doc_lens = Counter(p0.get(d, {}).get("lens", "unknown") for d in imp_docs)

cas = defaultdict(set)
for e in ents:
    if e.get("type") == "CAS":
        cas[norm(e.get("name", ""))].add(e["_doc"])
cas_top = sorted(cas.items(), key=lambda x: -len(x[1]))[:12]

str_cats = len(g1)
str_unknown = sum(sum(v.values()) for k, v in g1.items() if k == "unknown")

gap_res = {
    "docs_total": len(all_docs), "docs_journal": len(docs_by_layer["journal"]), "docs_grey": len(docs_by_layer["grey"]),
    "p1_entities_total": len(ents),
    "domain_all": dict(dom), "domain_journal": dict(dom_j), "domain_grey": dict(dom_g),
    "lens_all": dict(lens), "lens_journal": dict(lens_j), "lens_grey": dict(lens_g),
    "real_case_docs": realcase,
    "gap1": {k: dict(v) for k, v in sorted(g1.items(), key=lambda x: -sum(x[1].values()))},
    "gap1_str_categories": str_cats, "gap1_unknown_count": str_unknown,
    "gap2_imp_node_lens": dict(imp_lens), "gap2_imp_node_total": sum(imp_lens.values()),
    "gap2_imp_doc_lens": dict(imp_doc_lens), "gap2_imp_docs": len(imp_docs), "gap2_imp_nodes_by_layer": dict(imp_by_layer),
    "gap3_cas_top": [[k, len(v)] for k, v in cas_top],
    "gap3_cas_categories": len(cas),
}
json.dump(gap_res, open(OUT / "v85_gap_aggregates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("\n=== pooled graph summary ===")
print(json.dumps({k: summary[k] for k in ("scale", "node_types", "subsystems", "cross_domain_all", "facility_level", "structure", "layer_overlap")}, ensure_ascii=False, indent=1))
print("type_x_subsystem FAC/POWER/WATER/COUPLED:",
      {t: {k: summary["type_x_subsystem"][t].get(k, 0) for k in ("POWER", "WATER", "COUPLED", "CYBER", "UNKNOWN")} for t in ("FAC", "MTH", "SYS")})
print("\n=== GAP aggregates (pooled) ===")
print("docs", gap_res["docs_total"], "journal", gap_res["docs_journal"], "grey", gap_res["docs_grey"], "| domain:", dict(dom), "| lens:", dict(lens))
print("GAP-1 STR categories:", str_cats, "unknown_total:", str_unknown)
print("GAP-1 top10:", [(k, sum(v.values())) for k, v in sorted(g1.items(), key=lambda x: -sum(x[1].values()))[:10]])
print("GAP-2 IMP nodes:", sum(imp_lens.values()), dict(imp_lens), "| docs:", len(imp_docs), dict(imp_doc_lens), "| by layer", dict(imp_by_layer))
print("GAP-3 top12:", [(k, len(v)) for k, v in cas_top])
print("real case docs:", realcase)