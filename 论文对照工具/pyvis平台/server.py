#!/usr/bin/env python3
"""Interactive PyVis/vis-network workbench for Chapter 2 graph figures."""
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
import csv, json, os, sys
from pyvis.network import Network

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / '博士学位论文/chapter2/01_数据表/05_清洗归一图_L2_clean'
NODES_FILE = DATA / 'nodes_l2_clean.csv'
EDGES_FILE = DATA / 'edges_l2_clean.csv'

def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

NODES = {r['l2_clean_id']: r for r in read_csv(NODES_FILE)}
EDGES = read_csv(EDGES_FILE)
GRAPH_CATALOG = [
 {'id':'all','title':'全量拓扑总览','description':'L2_clean 全量清洗图；节点/关系阈值可自行调整。'},
 {'id':'fig23','title':'图2-3｜全局高频节点与拓扑聚类','description':'全图高频节点子图，初始阈值 raw_mentions ≥ 15；可在左侧调整。'},
 {'id':'fig24','title':'图2-4｜理论与方法知识谱系','description':'THY + MTH，doc_count_lb ≥ 2。'},
 {'id':'fig25','title':'图2-5｜水—电系统跨域骨干','description':'SYS + FAC 及跨域连接，doc_count_lb ≥ 2。'},
 {'id':'fig26','title':'图2-6｜灾害—影响关联子图','description':'DIS + IMP，doc_count_lb ≥ 2。'},
 {'id':'fig27','title':'图2-7｜冷却水回路关联拓扑','description':'以水冷、冷却回路相关节点词项生成的可交互子图，支持手动再筛选。'},
 {'id':'fig28','title':'图2-8｜研究案例邻接关系','description':'CAS 节点及其一阶邻居，doc_count_lb ≥ 2。'},
 {'id':'fig29','title':'图2-9｜韧性策略与优化方法','description':'STR + IND + MTH，doc_count_lb ≥ 2。'},
]

def build_graph(gid, min_mentions=1, min_docs=1, edge_floor=1):
    min_mentions=max(1,int(min_mentions)); min_docs=max(1,int(min_docs)); edge_floor=max(1,int(edge_floor))
    eligible={k:r for k,r in NODES.items() if int(r.get('raw_mentions') or 0)>=min_mentions and int(r.get('doc_count_lb') or 0)>=min_docs}
    if gid=='fig24': allowed={'THY','MTH'}; eligible={k:r for k,r in eligible.items() if r['type'] in allowed}
    elif gid=='fig25': eligible={k:r for k,r in eligible.items() if r['type'] in {'SYS','FAC'}}
    elif gid=='fig26': eligible={k:r for k,r in eligible.items() if r['type'] in {'DIS','IMP'}}
    elif gid=='fig29': eligible={k:r for k,r in eligible.items() if r['type'] in {'STR','IND','MTH'}}
    elif gid=='fig28':
        eligible={k:r for k,r in eligible.items() if r['type']=='CAS'}
        case_ids=set(eligible)
        for e in EDGES:
            if e['source_clean'] in case_ids and e['target_clean'] in NODES: eligible.setdefault(e['target_clean'],NODES[e['target_clean']])
            if e['target_clean'] in case_ids and e['source_clean'] in NODES: eligible.setdefault(e['source_clean'],NODES[e['source_clean']])
    elif gid=='fig27':
        terms=('cooling','coolant','water loop','cooling water','condenser','冷却','冷却水','水冷')
        eligible={k:r for k,r in eligible.items() if any(t in r['canon_name'].lower() for t in terms)}
        # augment with endpoints adjacent to keyword-matched core nodes
        seed=set(eligible)
        for e in EDGES:
            if e['source_clean'] in seed and e['target_clean'] in NODES: eligible.setdefault(e['target_clean'],NODES[e['target_clean']])
            if e['target_clean'] in seed and e['source_clean'] in NODES: eligible.setdefault(e['source_clean'],NODES[e['source_clean']])
    elif gid=='fig23': eligible={k:r for k,r in eligible.items() if int(r.get('raw_mentions') or 0)>=max(15,min_mentions)}
    # Keep selected subgraphs connected by the source edge list; a repeated relation pair is combined.
    pairs={}
    for e in EDGES:
        a,b=e['source_clean'],e['target_clean']
        if a not in eligible or b not in eligible: continue
        if e.get('cross_domain') not in ('True','true','1') and gid=='fig25': continue
        key=tuple(sorted((a,b)))
        pair=pairs.setdefault(key,{'source':a,'target':b,'count':0,'labels':set(),'weight':0})
        pair['count']+=1; pair['labels'].add(e.get('relation','')); pair['weight']+=int(e.get('support_rows') or 1)
    pairs={k:v for k,v in pairs.items() if v['count']>=edge_floor}
    used=set()
    for a,b in pairs: used.update((a,b))
    # For broad graph, avoid rendering millions of objects; threshold and degree-ranked cap are exposed.
    if gid=='all' and len(used)>2000:
        degree={u:0 for u in used}
        for a,b in pairs: degree[a]+=1;degree[b]+=1
        keep=set(sorted(used,key=lambda u:(-degree[u],-int(eligible[u].get('raw_mentions') or 0)))[:2000])
        pairs={k:v for k,v in pairs.items() if k[0] in keep and k[1] in keep}; used={u for k in pairs for u in k}
    # Use PyVis data model so the generated graph follows PyVis defaults and serialization conventions.
    net=Network(height='100%',width='100%',directed=False,cdn_resources='in_line',notebook=False)
    type_colors={'FAC':'#f97316','SYS':'#0ea5e9','DIS':'#ef4444','IMP':'#a855f7','MTH':'#14b8a6','IND':'#eab308','THY':'#6366f1','STR':'#ec4899','CAS':'#64748b'}
    for node_id in sorted(used):
        r=eligible[node_id]; label=r['canon_name']
        net.add_node(node_id,label=label,title=f"{label} | {r['type']} | raw mentions {r.get('raw_mentions','?')} | doc lower bound {r.get('doc_count_lb','?')}",color=type_colors.get(r['type'],'#94a3b8'),size=min(36,10+int(r.get('raw_mentions') or 0)**0.5*2),group=r['type'])
    for p in pairs.values():
        net.add_edge(p['source'],p['target'],value=max(1,p['count']),title=f"{p['count']} relation records · {', '.join(sorted(x for x in p['labels'] if x))}",label=(str(p['count']) if p['count']>1 else ''))
    nodes=net.nodes; edges=net.edges
    return {'nodes':nodes,'edges':edges,'nodeCount':len(nodes),'edgeCount':len(edges),'catalog':GRAPH_CATALOG,'pyvis':'PyVis network model'}

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs): super().__init__(*args,directory=str(HERE),**kwargs)
    def do_GET(self):
        parsed=urlparse(self.path)
        if parsed.path=='/api/catalog': return self.send_json(GRAPH_CATALOG)
        if parsed.path=='/api/graph':
            from urllib.parse import parse_qs
            q=parse_qs(parsed.query)
            try: data=build_graph(q.get('id',['all'])[0],q.get('mentions',[1])[0],q.get('docs',[1])[0],q.get('edges',[1])[0])
            except Exception as ex: return self.send_json({'error':str(ex)},500)
            return self.send_json(data)
        if parsed.path=='/': self.path='/index.html'
        return super().do_GET()
    def send_json(self,obj,status=200):
        body=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(body))); self.send_header('Access-Control-Allow-Origin','*'); self.end_headers(); self.wfile.write(body)

if __name__=='__main__':
    port=int(os.environ.get('PORT','8000')); print(f'PyVis topology workbench: http://0.0.0.0:{port}')
    ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
