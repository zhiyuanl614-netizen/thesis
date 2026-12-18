#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clean_l2_graph_v92.py — Deterministic, auditable L2 -> L2_clean entity normalization
& noise-filtering pipeline (read-only on 01_全语料汇总图/).

Outputs under /home/user/第2章/01_数据表/05_清洗归一图_L2_clean/:
  - nodes_l2_clean.csv            (full cleaned & normalized graph; exact sums for raw_mentions;
                                   conservative lower/upper bounds for unique_doc_count since
                                   chunk-level p1_entities.jsonl is not archived here)
  - edges_l2_clean.csv            (re-indexed & re-aggregated edges; self-loops dropped only if
                                   same node collapsed; manual_dir_verified kept False)
  - nodes_l2_clean_doc2.csv       (cross-doc consensus core subgraph: doc_count_lb >= 2)
  - edges_l2_clean_doc2.csv       (induced edges among doc_count_lb >= 2 nodes)
  - nodes_l2_clean_raw2.csv       (repeated-mention subgraph: raw_mentions >= 2)
  - edges_l2_clean_raw2.csv       (induced edges among raw_mentions >= 2 nodes)
  - merge_mapping_log.csv         (1-to-1 audit log for ALL 22,629 original L2 nodes)
  - synonym_dict_used.json        (transparent synonym/alias dictionary applied)
  - clean_summary.json            (exact before/after counts & funnel metrics)
"""
import csv, json, os, re, unicodedata
from collections import Counter, defaultdict

SRC_DIR = "/home/user/第2章/01_数据表/01_全语料汇总图"
OUT_DIR = "/home/user/第2章/01_数据表/05_清洗归一图_L2_clean"
os.makedirs(OUT_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Protected modifier patterns (from controlled_vocab.yaml) — NEVER collapse
#    two strings carrying DIFFERENT matches of these patterns!
# ---------------------------------------------------------------------------
PROTECTED_PATTERNS = [
    re.compile(r"\bieee\s*\d+[\-\s]?bus\b", re.IGNORECASE),
    re.compile(r"\b\d+\s*kv\b", re.IGNORECASE),
    re.compile(r"\b\d+\s*mw\b", re.IGNORECASE),
    re.compile(r"\bc[- ]?town\b", re.IGNORECASE),
    re.compile(r"\bnet\s*[123]\b", re.IGNORECASE),
    re.compile(r"\bshelby\s+county\b", re.IGNORECASE),
    re.compile(r"\b\d{4}\b", re.IGNORECASE),
]

def modifier_signature(s):
    hits = []
    for p in PROTECTED_PATTERNS:
        found = sorted(set(re.sub(r"[\s\-]+", "", m.lower()) for m in p.findall(s)))
        hits.append(tuple(found))
    return tuple(hits)

# ---------------------------------------------------------------------------
# 2. Noise & cross-document unanchored placeholder detectors
# ---------------------------------------------------------------------------
RE_COORD = re.compile(r"^\s*\(\s*\d+[\d\s,.\-]*\)\s*$")
RE_PURE_NUM = re.compile(r"^[\s\d.,+\-*/=<>%$€£¥°◦·~^(){}\[\]:;_]+$")
RE_MONEY = re.compile(r"^\s*[\$€£¥]\s*[\d,.]+")
RE_SIGNED_VAL = re.compile(r"^\s*[\+\-]\s*\d+(\.\d+)?\s*(mw|kw|gw|m|km|psi|hz|%)\b", re.IGNORECASE)
RE_BARE_VAL_UNIT = re.compile(
    r"^\s*\d[\d,.]*\s*(mw|kw|gw|kv|m3/s|m3|m²|m|km|cm|mm|psi|hz|s|min|h|hr|hrs|"
    r"days?|years?|yrs?|cny|usd|million|billion|residents|nodes?|buses?|pipes?|"
    r"pumps?|lines?|units?|%)\s*$", re.IGNORECASE
)
RE_PCT_ONLY = re.compile(r"^\s*[\+\-]?\d+(\.\d+)?\s*%\s*$")
RE_PLACEHOLDER = re.compile(
    r"^(case|scenario|strategy|node|bus|line|pipe|pump|tank|substation|generator|"
    r"valve|section|zone|area|cluster|group|phase|stage|step|type|tier|level|"
    r"layer|model|method|algorithm|eq\.?|equation|fig\.?|figure|table|ref\.?|ex\.?|"
    r"s|c|p|n|v|t|x|y|z|str)\s*[-_#]?\s*(\d+|[ivx]+|[a-z])?\s*$",
    re.IGNORECASE
)
# Whitelist legitimate short domain terms that might collide with RE_PLACEHOLDER
PLACEHOLDER_WHITELIST = {
    "pga", "pgv", "wds", "wdn", "pdn", "pds", "dr", "dg", "dgs", "ev", "evs",
    "pv", "scada", "epanet", "swmm", "milp", "minlp", "lp", "qp", "ga", "pso",
    "rl", "drl", "abm", "bn", "dbn", "ann", "cnn", "rnn", "lstm", "svm", "diim",
    "opf", "acopf", "dcopf", "chp", "pat", "bess", "ems", "dms", "gis", "wtp",
    "wwtp", "swtp", "ies", "eps", "wss", "4r", "ccgt", "misocp", "socp", "sdo",
    "ens", "lole", "lolp", "saidi", "saifi", "caidi", "eens", "var", "cvar",
    "dso", "tso", "iso", "rto", "ncs", "plc", "dcs", "mtu", "rtu", "iot",
    "rcp", "ssp", "bau", "hazus", "gams", "cplex", "gurobi", "matlab", "python",
}
RE_SINGLE_CHAR = re.compile(r"^.{1}$")

def classify_drop(ntype, raw_name):
    s = raw_name.strip()
    sl = s.lower()
    if sl in PLACEHOLDER_WHITELIST:
        return None
    # Bare type label noise (e.g., STR::str, CAS::case)
    if sl in {"str", "fac", "sys", "dis", "imp", "mth", "ind", "thy", "cas", "src", "unknown", "none", "null", "n/a"}:
        return "DROPPED_PLACEHOLDER"
    if RE_SINGLE_CHAR.match(s):
        return "DROPPED_NOISE"
    if RE_COORD.match(s) or RE_PURE_NUM.match(s) or RE_MONEY.match(s) or RE_PCT_ONLY.match(s):
        return "DROPPED_NOISE"
    if RE_SIGNED_VAL.match(s) or RE_BARE_VAL_UNIT.match(s):
        return "DROPPED_NOISE"
    if ntype in ("CAS", "STR", "MTH", "IND", "FAC") and RE_PLACEHOLDER.match(s):
        # Guard against real named short words (e.g. "pump", "tank", "node", "bus" WITHOUT trailing number)
        if re.search(r"\d|\b(i|ii|iii|iv|v|vi|vii|viii|ix|x)\b|\s[a-z]$", sl) or re.match(r"^(case|scenario|strategy|algorithm|eq\.?|equation|fig\.?|figure|table|ref\.?|s|c|p|n|v|t|x|y|z)\b", sl):
            if sl not in {"case", "strategy", "algorithm", "scenario", "model", "method", "pump", "tank", "pipe", "line", "bus", "node", "valve", "substation", "generator"}:
                return "DROPPED_PLACEHOLDER"
            # Also drop bare "case", "scenario", "strategy", "s1", "s2" etc.
            if sl in {"case", "scenario", "strategy", "algorithm"}:
                return "DROPPED_PLACEHOLDER"
    if RE_PLACEHOLDER.match(s) and re.match(r"^[scpvntxyz]\d+$", sl):
        return "DROPPED_PLACEHOLDER"
    return None

# ---------------------------------------------------------------------------
# 3. Conservative English surface normalization & singularization
# ---------------------------------------------------------------------------
# Words ending in 's' that must NEVER be stripped
NO_SINGULAR = {
    "wds", "pds", "ies", "gis", "bus", "gas", "loss", "stress", "mass", "process",
    "analysis", "series", "hazus", "status", "bias", "focus", "basis", "nexus",
    "radius", "access", "progress", "class", "glass", "pass", "cross", "axis",
    "diagnosis", "hypothesis", "crisis", "thesis", "synthesis", "emphasis",
    "debris", "chassis", "dgs", "ers", "ems", "dms", "wss", "eps", "ecs", "ess",
    "res", "les", "des", "mes", "ves", "ces", "ops", "dps", "nps", "ips", "ups",
    "bps", "cps", "fps", "hps", "sps", "tps", "vps", "aws", "gis", "bis", "lis",
    "cis", "dis", "mis", "pis", "ris", "sis", "tis", "vis", "bess", "pmus", "rtus",
    "plcs", "dcs", "ncs", "texas", "kansas", "arkansas", "illinois", "paris",
    "athens", "memphis", "dallas", "los angeles", "las vegas", "st. louis",
    "new orleans", "united states", "states", "islands", "headwaters", "plains", "falls", "hills", "springs", "rapids", "cpws", "eps", "wds", "series", "species", "means", "us", "netherlands", "philippines", "honduras",
    "bahamas", "maldives", "as", "is", "vs", "plus", "minus", "less", "gross",
    "continuous", "previous", "various", "serious", "autonomous", "heterogeneous",
    "homogeneous", "simultaneous", "instantaneous", "hazardous", "anonymous",
    "consensus", "census", "campus", "apparatus", "stimulus", "modulus", "calculus",
}

def singularize_word(w):
    if len(w) <= 3 or w in NO_SINGULAR or re.search(r"\d", w):
        return w
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if w.endswith(("ches", "shes", "sses", "xes", "zes")) and len(w) > 5:
        return w[:-2]
    if w.endswith("ses") and w[:-1] in {"phase", "case", "base", "response", "release", "increase", "decrease", "course", "pulse", "license", "purpose", "expense", "sense", "clause", "pause", "house", "abuse", "cause", "disease", "collapse", "eclipse", "impulse"}:
        return w[:-1]
    if w.endswith("s") and not w.endswith(("ss", "us", "is", "as", "os")):
        return w[:-1]
    return w

LIGATURES = {
    "\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl",
    "–": "-", "—": "-", "−": "-", "’": "'", "‘": "'", "“": '"', "”": '"',
    "\u00a0": " ", "\u00ad": "", "\u200b": "",
    "¯o": "o", "ō": "o", "ū": "u", "ē": "e", "ā": "a", "ī": "i",
    "t¯ohoku": "tohoku", "tōhoku": "tohoku",
}

RE_TRAILING_ABBR = re.compile(r"\s*\(\s*[a-z0-9\-/]{2,8}\s*\)\s*$", re.IGNORECASE)

def normalize_surface_v92(raw_name):
    s = raw_name.strip()
    s = unicodedata.normalize("NFKC", s)
    for k, v in LIGATURES.items():
        s = s.replace(k, v)
    # Strip combining macrons/accents left by PDF extraction (e.g. tōhoku)
    s = "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch))
    s = s.lower().strip()
    # Strip leading English articles
    s = re.sub(r"^(the|a|an)\s+", "", s)
    # Strip trailing parenthetical short acronym if main phrase has >= 2 words (preserve place/unit/qualifier words)
    KEEP_PAREN = {"wuhan","london","beijing","shanghai","texas","california","florida","chicago","boston","houston","seattle","new york","months","years","hours","days","minutes","seconds","overall","total","annual","daily","hourly","monthly","seasonal","summer","winter","rainfall","ponds","buses","tower"}
    if len(s.split()) >= 3:
        m = RE_TRAILING_ABBR.search(s)
        if m:
            ins = m.group(0).strip().strip("()").strip().lower()
            if ins not in KEEP_PAREN:
                s2 = s[:m.start()].strip()
                if s2 and len(s2) >= 4:
                    s = s2
    # Normalize punctuation spacing: underscores, hyphens, repeated spaces
    s = s.replace("_", " ")
    s = re.sub(r"\s*-\s*", "-", s)
    # Normalize apostrophe-s only at display edge? Keep inside words for laws, standardize hyphens to spaces for token norm except protected patterns
    if not re.search(r"\b(ieee|c-town|net\s*[123])\b", s):
        s_tok = re.sub(r"-", " ", s)
    else:
        # Still normalize "ieee-14 bus" -> "ieee 14-bus", "ieee 14 bus" -> "ieee 14-bus"
        s_tok = re.sub(r"\bieee[\-\s]+(\d+)[\-\s]+bus\b", r"ieee \1-bus", s)
        s_tok = re.sub(r"\bc\s+town\b", "c-town", s_tok)
    s_tok = re.sub(r"\s+", " ", s_tok).strip()
    # Clean trailing/leading stray punctuation
    s_tok = s_tok.strip(".,;:!?'\"")
    # Conservative plural singularization on LAST word only (if English alphabetic)
    toks = s_tok.split()
    if toks and re.match(r"^[a-z]+$", toks[-1]):
        toks[-1] = singularize_word(toks[-1])
    # Also handle common plural adjectives like "lines hardening" -> "line hardening", "plants" inside clean compound?
    if len(toks) == 2 and toks[0] in {"lines", "pipes", "pumps", "tanks", "nodes", "valves", "grids", "plants", "substations", "generators"}:
        toks[0] = singularize_word(toks[0])
    return " ".join(toks)

# ---------------------------------------------------------------------------
# 4. Transparent, auditable per-type synonym & abbreviation dictionary
#    Every entry maps normalized_surface -> canonical_concept
# ---------------------------------------------------------------------------
ALIAS_BY_TYPE = {
    "FAC": {
        "wtp": "water treatment plant",
        "净水厂": "water treatment plant",
        "自来水厂": "water treatment plant",
        "water treatment facility": "water treatment plant",
        "wwtp": "wastewater treatment plant",
        "swtp": "wastewater treatment plant",
        "污水处理厂": "wastewater treatment plant",
        "waste water treatment plant": "wastewater treatment plant",
        "sewage treatment plant": "wastewater treatment plant",
        "substation": "power substation",
        "electrical substation": "power substation",
        "electric substation": "power substation",
        "变电站": "power substation",
        "pump station": "pumping station",
        "water pump station": "pumping station",
        "water pumping station": "pumping station",
        "泵站": "pumping station",
        "加压泵站": "booster pumping station",
        "booster pump station": "booster pumping station",
        "water tank": "water storage tank",
        "storage tank": "water storage tank",
        "elevated tank": "elevated water tank",
        "elevated storage tank": "elevated water tank",
        "dg": "distributed generator",
        "dgs": "distributed generator",
        "distributed generation": "distributed generator",
        "distributed generation unit": "distributed generator",
        "pv": "photovoltaic",
        "pv system": "photovoltaic",
        "pv panel": "photovoltaic",
        "solar pv": "photovoltaic",
        "solar photovoltaic": "photovoltaic",
        "bess": "battery energy storage system",
        "chp": "combined heat and power",
        "chp plant": "combined heat and power",
        "chp unit": "combined heat and power",
        "ccgt": "combined cycle gas turbine",
        "ccgt plant": "combined cycle gas turbine",
        "thermal plant": "thermal power plant",
        "thermoelectric plant": "thermal power plant",
        "thermoelectric power plant": "thermal power plant",
        "coal fired power plant": "coal power plant",
        "gas fired power plant": "gas power plant",
        "power generating station": "power plant",
        "generating station": "power plant",
        "power generation plant": "power plant",
        "electricity transmission line": "transmission line",
        "power transmission line": "transmission line",
        "electric transmission line": "transmission line",
        "electric distribution line": "distribution line",
        "power distribution line": "distribution line",
        "water pipe": "water pipeline",
    },
    "SYS": {
        "wds": "water distribution system",
        "water distribution network": "water distribution network",
        "wdn": "water distribution network",
        "water network": "water distribution network",
        "water system": "water supply system",
        "wss": "water supply system",
        "water supply network": "water supply system",
        "water infrastructure": "water system",
        "pdn": "power distribution network",
        "electric power distribution network": "power distribution network",
        "pds": "power distribution system",
        "electric power distribution system": "power distribution system",
        "eps": "power system",
        "electric power system": "power system",
        "electrical power system": "power system",
        "electricity system": "power system",
        "electric power grid": "power grid",
        "electrical power grid": "power grid",
        "electrical grid": "power grid",
        "electric grid": "power grid",
        "electricity grid": "power grid",
        "electric power network": "power network",
        "electrical power network": "power network",
        "electricity network": "power network",
        "power grid network": "power network",
        "scada system": "scada",
        "ies": "integrated energy system",
        "ems": "energy management system",
        "dms": "distribution management system",
        "gis": "geographic information system",
        "der": "distributed energy resource",
        "ders": "distributed energy resource",
        "ev": "electric vehicle",
        "evs": "electric vehicle",
        "natural gas network": "gas network",
        "natural gas system": "gas network",
        "transport network": "transportation network",
        "road network": "transportation network",
        "comms network": "communication network",
        "ict network": "communication network",
        "telecommunication network": "communication network",
        "microgrid system": "microgrid",
    },
    "DIS": {
        "flooding": "flood",
        "flood event": "flood",
        "flood hazard": "flood",
        "seismic event": "earthquake",
        "seismic shaking": "earthquake",
        "earthquake event": "earthquake",
        "earthquake hazard": "earthquake",
        "cascade failure": "cascading failure",
        "power blackout": "blackout",
        "electrical outage": "power outage",
        "electricity outage": "power outage",
        "electric power outage": "power outage",
        "drought condition": "drought",
        "drought event": "drought",
        "extreme weather": "extreme weather event",
        "2011 japan earthquake": "2011 tohoku earthquake",
        "2011 mw 9.0 japan earthquake": "2011 tohoku earthquake",
        "2011 tohoku earthquake": "2011 tohoku earthquake",
        "2011 great east japan earthquake": "2011 tohoku earthquake",
        "heatwave": "heat wave",
        "wild fire": "wildfire",
        "cyberattack": "cyber attack",
        "pipe break": "pipe failure",
        "pipeline break": "pipe failure",
        "pipe burst": "pipe failure",
        "water main break": "pipe failure",
    },
    "MTH": {
        "epanet 2.2": "epanet",
        "epanet 2": "epanet",
        "epanet model": "epanet",
        "milp model": "milp",
        "mixed integer linear programming": "milp",
        "mixed integer linear program": "milp",
        "minlp model": "minlp",
        "mixed integer nonlinear programming": "minlp",
        "mixed integer nonlinear program": "minlp",
        "misocp": "mixed integer second order cone program",
        "mc simulation": "monte carlo simulation",
        "mcs": "monte carlo simulation",
        "monte carlo sampling": "monte carlo simulation",
        "monte carlo": "monte carlo simulation",
        "monte carlo method": "monte carlo simulation",
        "ga": "genetic algorithm",
        "abm": "agent based model",
        "agent based modeling": "agent based model",
        "agent based simulation": "agent based model",
        "bn": "bayesian network",
        "dbn": "dynamic bayesian network",
        "ann": "artificial neural network",
        "pso": "particle swarm optimization",
        "svm": "support vector machine",
        "rl": "reinforcement learning",
        "drl": "deep reinforcement learning",
        "opf": "optimal power flow",
        "acopf": "ac optimal power flow",
        "dcopf": "dc optimal power flow",
        "ac opf": "ac optimal power flow",
        "dc opf": "dc optimal power flow",
        "diim": "dynamic inoperability input output model",
        "gurobi solver": "gurobi",
        "cplex solver": "cplex",
        "swmm model": "swmm",
        "storm water management model": "swmm",
        "matlab software": "matlab",
        "fragility curve": "fragility curve",
        "fragility function": "fragility curve",
        "graph theory method": "graph theory",
    },
    "THY": {
        "4r": "4r resilience framework",
        "4r 框": "4r resilience framework",
        "4r framework": "4r resilience framework",
        "4 r's of resilience": "4r resilience framework",
        "percolate theory": "percolation theory",
        "kirchhoff's law": "kirchhoff law",
        "kirchhoff's current law": "kirchhoff law",
        "kirchhoff's voltage law": "kirchhoff law",
        "bernoulli's equation": "bernoulli equation",
        "water energy nexus": "water-energy nexus",
        "system resilience": "resilience",
        "infrastructure resilience": "resilience",
    },
    "IND": {
        "peak ground acceleration": "pga",
        "peak ground velocity": "pgv",
        "resilience metric": "resilience index",
        "system resilience": "resilience",
        "resilience score": "resilience index",
        "unserved demand": "unmet demand",
        "loss of load": "load loss",
        "ens": "energy not supplied",
        "energy not served": "energy not supplied",
        "lole": "loss of load expectation",
        "water demand": "water demand",
        "electricity demand": "electric load",
        "power demand": "electric load",
        "electrical load": "electric load",
        "co2 emission": "co2 emission",
        "carbon emission": "co2 emission",
    },
    "STR": {
        "dr": "demand response",
        "dr program": "demand response",
        "demand response program": "demand response",
        "需求响应": "demand response",
        "dsm": "demand side management",
        "hardening transmission line": "line hardening",
        "transmission line hardening": "line hardening",
        "power line hardening": "line hardening",
        "infrastructure reinforcement": "infrastructure hardening",
        "防灾加固": "infrastructure hardening",
        "基础设施加固": "infrastructure hardening",
        "physical hardening": "infrastructure hardening",
        "hardening action": "hardening",
        "hardening measure": "hardening",
        "hardening strategy": "hardening",
        "recovery strategy": "restoration strategy",
        "service restoration strategy": "restoration strategy",
        "service restoration": "restoration strategy",
        "resilience enhancement strategy": "resilience enhancement",
        "resilience improvement": "resilience enhancement",
        "resilience improvement strategy": "resilience enhancement",
        "韧性优化/提升策略": "resilience enhancement",
        "韧性提升策略": "resilience enhancement",
        "topology reconfiguration": "network reconfiguration",
        "reconfiguration strategy": "network reconfiguration",
        "reconfiguration": "network reconfiguration",
        "emergency response strategy": "emergency response",
        "应急响应策略": "emergency response",
        "load curtailment": "load shedding",
        "load curtailment strategy": "load shedding",
        "load shedding strategy": "load shedding",
        "负荷削减": "load shedding",
        "operation strategy": "operational strategy",
        "运行策略": "operational strategy",
        "distributed generation placement": "dg placement",
        "islanding operation strategy": "islanding strategy",
        "island operation strategy": "islanding strategy",
    },
    "CAS": {
        "shelby county": "shelby county, tn",
        "memphis shelby county": "shelby county, tn",
        "15 node wds": "15-node water distribution system",
        "15 node water network": "15-node water distribution system",
        "15 node water distribution network": "15-node water distribution system",
        "15 node water distribution system": "15-node water distribution system",
        "ieee 33-bus pdn": "ieee 33-bus system",
        "ieee 33-bus distribution network": "ieee 33-bus system",
        "ieee 33-bus power distribution network": "ieee 33-bus system",
        "ieee 33-bus test system": "ieee 33-bus system",
        "ieee 118-bus power system": "ieee 118-bus system",
        "ieee 118-bus test system": "ieee 118-bus system",
        "ieee 14-bus power system": "ieee 14-bus system",
        "ieee 14-bus test system": "ieee 14-bus system",
        "ieee 57-bus test system": "ieee 57-bus system",
        "us": "united states",
        "u.s.": "united states",
        "usa": "united states",
        "u.s": "united states",
        "cascade failure": "cascading failure",
    },
    "IMP": {
        "power outage": "power outage",
        "electricity outage": "power outage",
        "electrical outage": "power outage",
        "water scarcity": "water shortage",
        "water supply shortage": "water shortage",
        "carbon emission": "co2 emission",
    },
}

# ---------------------------------------------------------------------------
# 5. Execute cleaning & build 1-to-1 audit log
# ---------------------------------------------------------------------------
nodes_orig = list(csv.DictReader(open(f"{SRC_DIR}/nodes_l2_all.csv", encoding="utf-8-sig")))
edges_orig = list(csv.DictReader(open(f"{SRC_DIR}/edges_l2_all.csv", encoding="utf-8-sig")))

mapping = {}          # old_l2_node_id -> new_l2_clean_id or None (dropped)
audit_rows = []
groups = defaultdict(list)

for r in nodes_orig:
    oid = r["l2_node_id"]
    ntype = r["type"]
    raw_c = r["canon_name"]
    drop_reason = classify_drop(ntype, raw_c)
    if drop_reason:
        mapping[oid] = None
        audit_rows.append({
            "old_l2_node_id": oid, "type": ntype, "old_canon_name": raw_c,
            "new_l2_clean_id": "", "new_canon_name": "", "action": drop_reason,
            "old_doc_count": r["unique_doc_count"], "old_raw_mentions": r["raw_mentions"],
        })
        continue

    norm_c = normalize_surface_v92(raw_c)
    alias_map = ALIAS_BY_TYPE.get(ntype, {})
    final_c = alias_map.get(norm_c, norm_c)
    action = "KEEP"
    if final_c != norm_c:
        # Safety check: never allow alias to violate protected modifier signature!
        sig_old = modifier_signature(norm_c)
        sig_new = modifier_signature(final_c)
        # Allow adding state/canonical name only when old has empty signature or same signature
        if any(sig_old) and sig_old != sig_new:
            final_c = norm_c
            action = "MERGED_NORM" if norm_c != raw_c else "KEEP"
        else:
            action = "MERGED_ALIAS"
    elif norm_c != raw_c:
        action = "MERGED_NORM"

    # Guard empty after cleaning
    if not final_c or len(final_c.strip()) == 0:
        mapping[oid] = None
        audit_rows.append({
            "old_l2_node_id": oid, "type": ntype, "old_canon_name": raw_c,
            "new_l2_clean_id": "", "new_canon_name": "", "action": "DROPPED_NOISE",
            "old_doc_count": r["unique_doc_count"], "old_raw_mentions": r["raw_mentions"],
        })
        continue

    nid = f"{ntype}::{final_c}"
    mapping[oid] = nid
    groups[nid].append(r)
    audit_rows.append({
        "old_l2_node_id": oid, "type": ntype, "old_canon_name": raw_c,
        "new_l2_clean_id": nid, "new_canon_name": final_c, "action": action,
        "old_doc_count": r["unique_doc_count"], "old_raw_mentions": r["raw_mentions"],
    })

# Aggregate cleaned nodes
nodes_clean = []
for nid, rows in sorted(groups.items()):
    ntype, final_c = nid.split("::", 1)
    sub_w = Counter()
    corpora = set()
    doc_lb, doc_ub, rm_sum = 0, 0, 0
    for r in rows:
        rm = int(r["raw_mentions"])
        dc = int(r["unique_doc_count"])
        sub_w[r["dominant_subsystem"]] += rm
        doc_lb = max(doc_lb, dc)
        doc_ub += dc
        rm_sum += rm
        cval = r["corpus"]
        if cval == "both":
            corpora.update(["journal", "grey"])
        else:
            corpora.add(cval)
    dom_sub = sub_w.most_common(1)[0][0]
    corpus_tag = "both" if len(corpora) > 1 else next(iter(corpora))
    nodes_clean.append({
        "l2_clean_id": nid,
        "type": ntype,
        "canon_name": final_c,
        "dominant_subsystem": dom_sub,
        "doc_count_lb": doc_lb,
        "doc_count_ub": min(248, doc_ub),
        "raw_mentions": rm_sum,
        "merged_from_n": len(rows),
        "corpus": corpus_tag,
    })

# Aggregate cleaned edges
edge_agg = {}
dropped_edges_noise = 0
dropped_edges_self = 0
for e in edges_orig:
    ns = mapping.get(e["source_l2"])
    nt_ = mapping.get(e["target_l2"])
    if not ns or not nt_:
        dropped_edges_noise += 1
        continue
    if ns == nt_:
        dropped_edges_self += 1
        continue
    key = (ns, e["relation"], nt_, e["direction"])
    dc = int(e["unique_doc_count"])
    sr = int(e["support_rows"])
    cd = str(e["cross_domain"]).lower() == "true"
    cval = e["corpus"]
    if key not in edge_agg:
        edge_agg[key] = {
            "source_clean": ns, "relation": e["relation"], "target_clean": nt_,
            "direction": e["direction"], "cross_domain": cd,
            "doc_count_lb": dc, "doc_count_ub": dc,
            "support_rows": sr, "manual_dir_verified": False,
            "corpora": set(["journal", "grey"] if cval == "both" else [cval]),
        }
    else:
        rec = edge_agg[key]
        rec["cross_domain"] = rec["cross_domain"] or cd
        rec["doc_count_lb"] = max(rec["doc_count_lb"], dc)
        rec["doc_count_ub"] = min(248, rec["doc_count_ub"] + dc)
        rec["support_rows"] += sr
        if cval == "both":
            rec["corpora"].update(["journal", "grey"])
        else:
            rec["corpora"].add(cval)

edges_clean = []
for rec in edge_agg.values():
    c = "both" if len(rec["corpora"]) > 1 else next(iter(rec["corpora"]))
    edges_clean.append({
        "source_clean": rec["source_clean"], "relation": rec["relation"],
        "target_clean": rec["target_clean"], "direction": rec["direction"],
        "cross_domain": rec["cross_domain"],
        "doc_count_lb": rec["doc_count_lb"], "doc_count_ub": rec["doc_count_ub"],
        "support_rows": rec["support_rows"], "manual_dir_verified": False,
        "corpus": c,
    })

# Post-pass: distinguish formatting-only singleton changes from actual multi-node merges
for a in audit_rows:
    if a["new_l2_clean_id"] and a["action"] == "MERGED_NORM":
        if len(groups[a["new_l2_clean_id"]]) == 1:
            a["action"] = "NORMALIZED_SINGLETON"
    elif a["new_l2_clean_id"] and a["action"] == "MERGED_ALIAS":
        if len(groups[a["new_l2_clean_id"]]) == 1:
            a["action"] = "RENAMED_ALIAS_SINGLETON"

def write_csv(path, rows):
    if not rows: return
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

def filter_induced(ns, es, pred_fn):
    keep_ids = {r["l2_clean_id"] for r in ns if pred_fn(r)}
    sub_n = [r for r in ns if r["l2_clean_id"] in keep_ids]
    sub_e = [e for e in es if e["source_clean"] in keep_ids and e["target_clean"] in keep_ids]
    return sub_n, sub_e

n_doc2, e_doc2 = filter_induced(nodes_clean, edges_clean, lambda r: r["doc_count_lb"] >= 2)
n_raw2, e_raw2 = filter_induced(nodes_clean, edges_clean, lambda r: r["raw_mentions"] >= 2)
n_doc3, e_doc3 = filter_induced(nodes_clean, edges_clean, lambda r: r["doc_count_lb"] >= 3)

write_csv(f"{OUT_DIR}/nodes_l2_clean.csv", nodes_clean)
write_csv(f"{OUT_DIR}/edges_l2_clean.csv", edges_clean)
write_csv(f"{OUT_DIR}/nodes_l2_clean_doc2.csv", n_doc2)
write_csv(f"{OUT_DIR}/edges_l2_clean_doc2.csv", e_doc2)
write_csv(f"{OUT_DIR}/nodes_l2_clean_raw2.csv", n_raw2)
write_csv(f"{OUT_DIR}/edges_l2_clean_raw2.csv", e_raw2)
write_csv(f"{OUT_DIR}/merge_mapping_log.csv", audit_rows)
json.dump(ALIAS_BY_TYPE, open(f"{OUT_DIR}/synonym_dict_used.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

# Stats summary
def type_counts(ns):
    return dict(Counter(r["type"] for r in ns).most_common())

act_cnt = Counter(r["action"] for r in audit_rows)
merged_groups = sum(1 for r in nodes_clean if r["merged_from_n"] > 1)
summary = {
    "orig_l2": {"nodes": len(nodes_orig), "edges": len(edges_orig), "by_type": type_counts(nodes_orig)},
    "audit_actions": dict(act_cnt),
    "merged_groups_count": merged_groups,
    "dropped_edges_noise_endpoint": dropped_edges_noise,
    "dropped_edges_self_loop": dropped_edges_self,
    "l2_clean": {"nodes": len(nodes_clean), "edges": len(edges_clean), "by_type": type_counts(nodes_clean),
                 "sum_raw_mentions": sum(r["raw_mentions"] for r in nodes_clean)},
    "l2_clean_raw2": {"nodes": len(n_raw2), "edges": len(e_raw2), "by_type": type_counts(n_raw2)},
    "l2_clean_doc2_lb": {"nodes": len(n_doc2), "edges": len(e_doc2), "by_type": type_counts(n_doc2)},
    "l2_clean_doc3_lb": {"nodes": len(n_doc3), "edges": len(e_doc3), "by_type": type_counts(n_doc3)},
    "note": "doc_count_lb = conservative exact max() lower bound across merged rows because chunk-level p1_entities.jsonl is not in this workspace archive; doc_count_ub = min(248, sum())."
}
json.dump(summary, open(f"{OUT_DIR}/clean_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

print(json.dumps(summary, ensure_ascii=False, indent=2))
print("\n=== TOP 12 MERGED GROUPS (by merged_from_n) ===")
top_m = sorted(nodes_clean, key=lambda r: (-r["merged_from_n"], -r["raw_mentions"]))[:12]
for r in top_m:
    members = [a["old_canon_name"] for a in audit_rows if a["new_l2_clean_id"] == r["l2_clean_id"]]
    print(f"  {r['l2_clean_id']} (from {r['merged_from_n']}, rm={r['raw_mentions']}, d_lb={r['doc_count_lb']}): {members[:8]}")
print("\n=== SAMPLE DROPPED NOISE / PLACEHOLDER ===")
d_noise = [a["old_l2_node_id"] for a in audit_rows if a["action"] == "DROPPED_NOISE"]
d_ph = [a["old_l2_node_id"] for a in audit_rows if a["action"] == "DROPPED_PLACEHOLDER"]
print(f"  DROPPED_NOISE ({len(d_noise)}):", d_noise[:25])
print(f"  DROPPED_PLACEHOLDER ({len(d_ph)}):", d_ph[:25])