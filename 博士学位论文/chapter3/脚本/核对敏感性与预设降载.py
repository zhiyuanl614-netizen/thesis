"""Read-only audit of archived Chapter 3 OAT and prescribed trajectories."""
import json
import math
from 核对基准工况 import R, read, cross


def main():
    folder = R/'结果/冷端参数敏感性'
    cases = json.loads((folder/'汇总.json').read_text(encoding='utf-8'))['cases']['IEEE30']
    assert len(cases)==14
    solved = {}
    for row in cases:
        d=read(folder/(row['id']+'.json.xz')); p=d['passive_physical']; s=row['physical']
        t=p['t_s']; assert t==list(range(len(t)))
        boundary=cross(t,p['volume_m3'],row['vmin_m3'],False) if min(p['volume_m3'])<=row['vmin_m3'] else None
        trip=next((i for i,pb in zip(t,p['pb_kpa']) if pb>=15),None)
        assert trip==s['trip_s']
        expected=s['boundary_s_interpolated']
        assert (boundary is None and expected is None) or math.isclose(boundary,expected,abs_tol=1e-7)
        if trip is None:
            assert t[-1]==18000 and 'passive_network_trajectory' not in d
            print(row['id'], 'no event within 18000 s; no post-trip series');continue
        assert math.isclose(trip-boundary,s['boundary_to_trip_s'],abs_tol=1e-7)
        g=d['passive_network_trajectory']; y=g['load_shed_mw']; assert g['shed_time_s']==list(range(18001)); assert trip==g['trip_s']
        ens=math.fsum(y[:-1])/3600; assert math.isclose(ens,row['passive']['ens_mwh'],abs_tol=1e-9)
        active=[i for i,v in enumerate(y) if v>1e-6]; clear=None if active[-1]==18000 else active[-1]+1
        solved[row["id"]]=(int(trip),y)
        print(f'{row["id"]}: boundary={boundary:.3f}, trip={trip}, gap={trip-boundary:.3f}, ENS={ens:.6f}, end={y[-1]:.6f}, clear={clear}')
    common=min(18000-trip for trip,_ in solved.values())
    assert common==932
    for key in ('IEEE30_00_baseline_1','IEEE30_01_area_0.5','IEEE30_06_CoC_6'):
        trip,y=solved[key]; print(f'{key}: first {common} s after trip ENS={math.fsum(y[trip:trip+common])/3600:.6f} (saved schedules; not reoptimized)')
    x=read(R/'结果/水量缓冲_降载机制对照.json.xz')['cases']['IEEE30']
    for key, v in x['series'].items():
        t=v['time_s']; i=t.index(3600); s=x['trajectories'][key]; water=v['water_m3']; assert math.isclose(min(water),s['minimum_water_before_event_m3'],abs_tol=1e-6)
        assert v['power_MW'][i]>32 and (s['actual_stop_s'] is None or s['actual_stop_s']>3600)
        print(f'{key}: at 3600 s loss={water[0]-water[i]:.6f} m³ p={v["power_MW"][i]:.6f} MW; min water={min(water):.6f} m³; stop={s["actual_stop_s"]} ({s["stop_reason"]})')

if __name__=='__main__':
    main()
