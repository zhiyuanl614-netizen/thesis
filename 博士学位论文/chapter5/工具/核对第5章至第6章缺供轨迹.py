"""Read-only comparison of the archived scenario, workbook and minute-level handoff."""
from pathlib import Path
import csv,hashlib,json,lzma
from openpyxl import load_workbook

root=Path(__file__).resolve().parents[2]
a=root/'chapter5/结果/Shelby_County_逐秒时序数据.xlsx'
b=root/'chapter6/data/raw/simulation/Shelby_County.xlsx'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(a)==sha(b)
with lzma.open(root/'chapter5/结果/Shelby_County_DCOPF/shelby_county_selected_run.json.xz','rt') as f:
    active=json.load(f)['active']
w=load_workbook(b,read_only=True,data_only=True)
itr=w['逐秒时序'].values; head=next(itr); data=list(itr)
assert [r[0] for r in data]==list(range(18001))
info={k.split()[1]:v.split('|') for k,v,*_ in w['说明与校验'].values if isinstance(k,str) and k in {'Shelby PR','Shelby SPD','Shelby DPD'}}
w.close()
with (root/'chapter6/data/processed/simulation_f_minute.csv').open() as f:minutes=list(csv.DictReader(f))
assert len(minutes)==300 and [int(r['time_min']) for r in minutes]==list(range(300))
# Keep the same small-value filter as chapter 6's actual reader.
script=(root/'chapter6/scripts/06_simulation_coupling.py').read_text();import re
threshold=float(re.search(r'^TINY_MW\s*=\s*([\d.eE+-]+)',script,re.M)[1]); print('sha256:',sha(a))
for label,key in [('PR','passive'),('SPD','static'),('DPD','dynamic')]:
    u,g,h=[head.index(f'Shelby_{label}_{x}_MW') for x in ('未供电功率','受影响机组','其余机组合计')]
    rows=data[:-1]; vals=[r[u] for r in rows]; archived=active[key]['trajectory']['load_shed_mw'][:18000]
    assert len(archived)==len(vals) and max(abs(x-y) for x,y in zip(vals,archived))<1e-8
    ens=sum(vals)/3600; assert abs(ens-float(info[label][3]))<1e-6
    assert int(info[label][0])==active['alarm'] and int(info[label][1])==active[key]['trip'] and info[label][2].strip()==active[key]['reason']
    ratios=[0 if r[u]<threshold else r[u]/(r[u]+r[g]+r[h]) for r in rows]
    err=max(abs(sum(ratios[i*60:(i+1)*60])/60-float(r[f'f_{label}'])) for i,r in enumerate(minutes)); assert err<1e-8
    filtered=sum(x for x in vals if x>=threshold)/3600
    print(f'{label}: raw ENS={ens:.9f}; filtered ENS={filtered:.9f}; minute max error={err:.3g}; action={int(info[label][1])} s')
