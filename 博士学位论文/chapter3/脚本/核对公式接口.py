"""Read-only checks on dimensions and archived interfaces; no simulation solver."""
import json
import math
import re

from 核对基准工况 import R, read


def main():
    case = (R/'data/IEEE30/case30.m').read_text()

    def matrix(key):
        body = re.search(rf'mpc\.{key}\s*=\s*\[(.*?)\];',case,re.S)[1]
        return [list(map(float,line.split())) for line in body.split(';') if line.strip()]

    bus, gen, branch = map(matrix, ('bus','gen','branch'))
    assert (len(bus),len(gen),len(branch))==(30,6,41)
    assert math.isclose(math.fsum(b[2] for b in bus),189.2)
    assert all(b[4]==0 for b in bus) and all(l[5]>0 for l in branch)
    affected=next(g for g in gen if g[0]==2)
    assert affected[1]==60.97 and affected[8]==80
    p0 = [q[1]-.001 if q[1]>.001 else q[1] for q in gen]
    slack=next(i for i,q in enumerate(gen) if q[0]==1)
    p0[slack]-=math.fsum(p0)-189.2
    p=read(R/'结果/IEEE30_DCOPF/ieee30_selected_run.json.xz'); g=p['passive_dc']['trajectory']
    assert math.isclose(g['p_mw'][0],affected[1]-.001,abs_tol=1e-12)
    assert all(math.isclose(a,b,abs_tol=1e-12) for a,b in zip(p0,g["p_all_mw"][0]))
    area=1600*affected[8]/500
    assert math.isclose(g['water_m3'][0],area*3.5)
    geom=max(abs(v-area*h) for v,h in zip(g['water_m3'],g['water_level_m']))
    pb=max(abs(v-.6108*math.exp(17.27*t/(t+237.3))) for v,t in zip(g['pb_kpa'],g['tsat_c']))
    assert geom<1e-9 and pb<1e-9
    c=json.loads((R/'结果/冷端闭合核验.json').read_text()); x=c['reference']; z=c['zero_flow_test']
    w=997*4180*(15.77*80/500)/1e6
    conductance=w*(-math.expm1(-x['UA_design_MW_per_K']/w)); capacity=90*conductance
    assert math.isclose(w,x['W_design_MW_per_K']) and math.isclose(capacity,x['Cc_MJ_per_K'])
    assert z['W']==z['G']==z['removed_MW']==0
    assert math.isclose(z['Tsat_new_C'],z['Tsat_old_C']+z['heat_input_MW']/capacity)
    start=int(g['trip_s']); end=p['T_s']; step=p['LP_step_s']
    knots=[*range(start,end,step),end]; y=g['load_shed_mw']
    weighted=math.fsum(((b-a+1)*y[a]+(b-a-1)*y[b])/2 for a,b in zip(knots,knots[1:]))/3600
    assert math.isclose(weighted,math.fsum(y[start:end])/3600,abs_tol=1e-10)
    print(f'Geometry max error {geom:g} m³; pressure max error {pb:g} kPa; Cc={capacity:.9f} MJ/K')
    print(f'{len(knots)} DC-OPF knots, last interval {knots[-1]-knots[-2]} s, weighted ENS {weighted:.12f} MWh')

if __name__=='__main__':
    main()
