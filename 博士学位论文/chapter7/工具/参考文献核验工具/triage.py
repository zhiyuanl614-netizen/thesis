# -*- coding: utf-8 -*-
import zipfile, re, json, collections, sys, os, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib2 import entry_author, entry_year, author_key, norm

DOCX = sys.argv[1] if len(sys.argv)>1 else "博士学位论文/博士学位论文完整手稿_第2章口径同步_20261218.docx"
z = zipfile.ZipFile(DOCX); x = z.read("word/document.xml").decode("utf-8")
import html
ts = [html.unescape("".join(re.findall(r"<w:t(?: [^>]*)?>(.*?)</w:t>", q, re.S)))
      for q in re.findall(r"<w:p[ >].*?</w:p>", x, re.S)]
END = len(ts)
REF = next(i for i, t in enumerate(ts) if t.strip() == '参考文献' and i > 200)
APP = next(i for i, t in enumerate(ts) if re.match(r'^附录[一二三]', t.strip()) and i > REF)

heads = [(i, t.strip()) for i, t in enumerate(ts)
         if re.match(r"^第[1-7]章", t.strip()) and len(t.strip()) < 60]
apps = [(i, t.strip()) for i, t in enumerate(ts)
        if re.match(r"^附录[一二三]", t.strip())]
def ch_of(i):
    cur = "前置"
    for j, s in heads:
        if j <= i: cur = s[:6]
    for j, s in apps:
        if j <= i: cur = s[:8]
    return cur

entries = []
for i in range(REF + 1, APP):
    t = ts[i].strip()
    if t:
        entries.append(dict(idx=i, raw=t, author=entry_author(t), year=entry_year(t)))

NARR = re.compile(r"((?:[a-z]{2,4}\s+)?[A-Z][A-Za-zÀ-ÿ'\-]+(?:\s+[A-Z]\.?)*\s*等?"
                  r"(?:\s+(?:et\s+al\.?|(?:and|&|和|与)\s+[A-Z][A-Za-zÀ-ÿ'\-]+(?:\s+[A-Z]\.?)*\s*(?:et\s+al\.?)?))?"
                  r"|[\u4e00-\u9fff]{2,10}等?)\s*$")
SCAN = list(range(20, 47)) + list(range(335, REF)) + list(range(APP, END))
cites = []
for i in SCAN:
    t = ts[i]
    if not t.strip(): continue
    for m in re.finditer(r"[（(【]([^（）()【】]{1,220}?)[）)】]", t):
        inner = m.group(1)
        if not re.search(r"(?:19|20)\d{2}", inner): continue
        pre = t[max(0, m.start() - 60):m.start()]
        post = t[m.end():m.end() + 30]
        for chunk in re.split(r"[;；]", inner):
            ym = re.search(r"((?:19|20)\d{2})([a-z]?)", chunk)
            if not ym: continue
            head = chunk[:ym.start()].strip(" 　，,、")
            if head:
                a = author_key(head)
            else:
                nm = NARR.search(pre)
                a = author_key(nm.group(1)) if nm else ""
            cites.append(dict(para=i, ch=ch_of(i), author=a, year=ym.group(1), suf=ym.group(2),
                              raw=chunk.strip()[:70], ctx=(pre[-45:] + "【" + chunk.strip()[:40] + "】" + post[:12])))

by = collections.defaultdict(list)
for e in entries: by[(e["author"], e["year"])].append(e)
hit = [c for c in cites if (c["author"], c["year"]) in by]
miss = [c for c in cites if (c["author"], c["year"]) not in by]
print("引文 %d（命中 %d，未命中 %d）；条目 %d" % (len(cites), len(hit), len(miss), len(entries)))
print("\n" + "=" * 90 + "\nA. 未命中引文 + 候选条目\n" + "=" * 90)
seen = set()
for c in miss:
    k = (c["author"], c["year"])
    if k in seen: continue
    seen.add(k)
    tok = c["author"]
    cands = [e for e in entries if tok and tok in norm(e["raw"]).lower()]
    print("\n· 引文 %-16s %s%s  [%s]  %s" % (tok or "(空)", c["year"], c["suf"], c["ch"], c["ctx"][:95]))
    if cands:
        for e in cands[:3]:
            print("    候选: %-6s %-5s %s" % (e["author"], e["year"], e["raw"][:85]))
    else:
        print("    候选: （书目中未见该姓氏）")

print("\n" + "=" * 90 + "\nB. 未被引用条目 + 正文中是否出现其姓氏\n" + "=" * 90)
cited = collections.Counter((c["author"], c["year"]) for c in cites)
body_all = "\n".join(ts)
for e in entries:
    if cited[(e["author"], e["year"])]:
        continue
    tok = e["author"]
    hits = [m.start() for m in re.finditer(re.escape(tok), body_all.lower())] if len(tok) > 3 else []
    sample = ""
    if hits:
        st = max(0, hits[0] - 30)
        sample = body_all[st:hits[0] + 40].replace("\n", " ")
    print("\n· %-16s %-5s %s" % (tok, e["year"], e["raw"][:80]))
    print("    正文出现 %d 次 %s" % (len(hits), ("| " + sample) if sample else ""))

print("\n" + "=" * 90 + "\nC. 同作者同年多条目 与 后缀使用\n" + "=" * 90)
for k, v in sorted(by.items()):
    if len(v) > 1:
        sufs = sorted({c["suf"] for c in cites if (c["author"], c["year"]) == k})
        print("\n· %s %s → %d 条；正文使用后缀: %s" % (k[0], k[1], len(v), sufs))
        for e in v: print("    ·", e["raw"][:100])
print("\n· 正文有后缀但该(作者,年)仅 1 条：")
for c in cites:
    k = (c["author"], c["year"])
    if c["suf"] and k in by and len(by[k]) == 1:
        print("    %s %s%s | 条目: %s" % (c["author"], c["year"], c["suf"], by[k][0]["raw"][:70]))
