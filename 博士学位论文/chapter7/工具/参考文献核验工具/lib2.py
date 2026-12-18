# -*- coding: utf-8 -*-
import re, unicodedata

def norm(s):
    s = unicodedata.normalize("NFKC", s)
    return s.replace("U.S.", "US").replace("U.K.", "UK").replace("U. S.", "US")

INIT = re.compile(r"^[A-Z]\.?$|^[A-Z](\.[A-Z])+\.?$")

ORG = [  # (匹配正则, 规范键)
    (r"energy information administration|\bEIA\b|EIA-930|RECS", "eia"),
    (r"census bureau|\bACS\b|American Community Survey", "census"),
    (r"bureau of labor statistics|\bBLS\b|ATUS|American Time Use", "bls"),
    (r"oak ridge|ORNL|EAGLE-I", "ornl"),
    (r"national weather service|NWS|Iowa Environmental Mesonet|VTEC", "nws"),
    (r"memphis light|MLGW", "mlgw"),
    (r"federal energy regulatory|FERC|NERC", "ferc"),
    (r"international society of automation|\bISA\b", "isa"),
    (r"national centers for environmental information|NCEI", "ncei"),
    (r"nuclear regulatory|\bNRC\b", "nrc"),
    (r"national grid electricity system", "neso"),
    (r"\bEPRI\b|Electric Power Research Institute", "epri"),
    (r"\bIEEE\b", "ieee"),
    (r"\bKSB\b", "ksb"),
    (r"\bEmerson\b", "emerson"),
    (r"GE Energy|General Electric", "ge"),
    (r"PRISMA", "prisma"),
]

def org_of(s):
    s2 = norm(s)
    for pat, key in ORG:
        if re.search(pat, s2, re.I):
            return key
    return None

def author_key(a):
    a = norm(a).strip(" 　，,;；:：.[]")
    a = re.sub(r"^(?:以及|和|与|国内|国外|此外|另见)+", "", a)
    a = re.sub(r"\s*et\s*al\.?\s*$", "", a, flags=re.I)
    a = re.sub(r"等$", "", a)
    a = re.split(r"\s*(?:和|与|&|and)\s*", a)[0]
    a = a.strip(" 　，,;；:：.[]")
    if not a:
        return ""
    o = org_of(a)
    if o:
        return o
    if re.match(r"^[\u4e00-\u9fff]", a):
        return re.sub(r"等$", "", a)
    toks = [t for t in re.split(r"\s+", a) if t]
    toks = [t for t in toks if not INIT.match(t)]
    return (toks[0] if toks else a).lower().strip(".,")

def entry_author(e):
    e2 = norm(e)
    e2 = re.sub(r"^\[?\d+\]?\s*", "", e2)
    head = re.split(r"\.\s", e2, maxsplit=1)[0]
    o = org_of(head)
    if o:
        return o
    seg = re.split(r"[，,]", head)[0]
    return author_key(seg)

YEAR = re.compile(r"(?<![\d\-—/〔(（\[])((?:19|20)\d{2})(?![-\d])")

def entry_year(e):
    e2 = norm(e)
    cut = re.split(r"https?://|doi\.org|DOI:", e2)[0]
    cands = [(m.start(), m.group(1)) for m in YEAR.finditer(cut)]
    if not cands:
        m = re.search(r"((?:19|20)\d{2})", cut)
        return (m.group(1) if m else None)
    best, best_score = None, -1
    for pos, y in cands:
        after = cut[pos + 4:]
        score = 0
        if re.match(r"\s*[,;]\s*\d{1,4}\s*[:(（]", after): score += 4
        elif re.match(r"\s*[,;]\s*\d{1,4}", after): score += 2
        if re.match(r"\s*\.", after): score += 2
        if re.match(r"\s*[）)\]]", after): score += 1
        if re.match(r"\s*年", after): score += 1
        if score >= best_score:
            best_score, best = score, (y, pos)
    return best[0] if best else None
