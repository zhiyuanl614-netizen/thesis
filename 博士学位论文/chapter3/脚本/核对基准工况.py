"""Read-only recomputation of the archived IEEE30 passive comparator (stdlib only)."""
import json
import lzma
import math
from pathlib import Path

R = Path(__file__).resolve().parents[1]

def read(path):
    with lzma.open(path, 'rt', encoding='utf-8') as f:
        return json.load(f)

def cross(t, y, v, rising):
    for i in range(1, len(y)):
        if (y[i-1] < v <= y[i]) if rising else (y[i-1] > v >= y[i]):
            return t[i-1] + (v-y[i-1])/(y[i]-y[i-1])*(t[i]-t[i-1])
    raise AssertionError(f'No crossing: {v}')

def main():
    src = R/'结果/IEEE30_DCOPF/ieee30_selected_run.json.xz'
    p = read(src); b = p['passive_dc']; tr = b['trajectory']; t = tr['time_s']; n = p['T_s']
    shed = tr['load_shed_mw']; times = tr['shed_time_s']
    assert t == list(range(len(t))) and times == list(range(n+1))
    a1 = cross(t,tr['water_level_m'],1.5,False)
    boundary = cross(t,tr['water_level_m'],1.0,False)
    a3 = cross(t,tr['pb_kpa'],13,True); a4 = cross(t,tr['pb_kpa'],15,True)
    trip = next(s for s,y in zip(t,tr['pb_kpa']) if y >= 15)
    assert trip == tr['trip_s'] == b['trip_s']
    nz = [s for s,y in zip(times,shed) if y>1e-6]; assert nz[0] == trip
    clear = nz[-1]+1; assert max(shed[int(clear):]) <= 1e-6
    ens = math.fsum(shed[:-1])/3600; peak = max(shed)
    assert math.isclose(ens,b['ens_mwh'],abs_tol=1e-10) and math.isclose(peak,b['peak_unserved_mw'],abs_tol=1e-10)
    assert all(math.isclose(y,peak,abs_tol=1e-8) for y in tr['p_mw'][:-1])
    ch4 = read(R.parent/'chapter4/结果/IEEE30_DCOPF/ieee30_selected_run.json.xz')
    assert ch4['T_s'] == n and ch4['LP_step_s'] == p['LP_step_s'] and ch4['network'] == p['network']
    assert all(b[k]==v for k,v in ch4['passive_dc'].items())
    info = json.loads(next((R/'结果/信息侧级联').glob('*.json')).read_text(encoding='utf-8'))['physical_events']
    for k,v in dict(t_A1_cross_s=a1,t_boundary_s=boundary,t_A3_cross_s=a3,t_A4_cross_s=a4,t_trip_s=trip,t_shed_clear_s=clear).items():
        assert math.isclose(info[k],v,rel_tol=0,abs_tol=.011),(k,info[k],v)
    print(f'A1={a1:.6f}, boundary={boundary:.6f}, A3={a3:.6f}, A4={a4:.6f}, trip={trip:.0f}, clear={clear:.0f} s')
    print(f'boundary-to-trip={trip-boundary:.6f} s, A1-to-boundary={boundary-a1:.6f} s, A3-to-trip={trip-a3:.6f} s')
    print(f'peak={peak:.9f} MW, ENS={ens:.12f} MWh, fraction={ens/(tr["demand_mw"]*n/3600):.9%}')
    print('Chapter 4 passive summary and archived information-event times agree.')

if __name__ == '__main__':
    main()
