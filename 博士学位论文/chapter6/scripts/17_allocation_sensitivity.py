"""Compare fixed nested allocation and independent minute reassignment at fixed a(t).
Reuses Chapter 6's diary, clock, grid and participation-curve conventions.
Run: python scripts/17_allocation_sensitivity.py (numpy, pandas).
"""
import importlib
import numpy as np
import pandas as pd
from common import ROOT, PROC

U = importlib.import_module('10b_uncertainty_people')


def main():
    resp = pd.read_csv(PROC / 'atus_respondents_weighted.csv')
    ep = pd.read_csv(PROC / 'atus_episodes.csv')
    fm = pd.read_csv(PROC / 'simulation_f_minute.csv')
    w = resp.w_shelby.to_numpy(float)
    A = U.any_core(resp, ep)
    smooth = U.smooth_rows(A)
    clocks = range(0, U.M, 5)
    c2 = pd.read_csv(ROOT / 'outputs/clock_scenarios/C2_curve_5min.csv')
    rows = []
    for s in U.STRATS:
        f = fm[f'f_{s}'].to_numpy(float)
        win = np.flatnonzero(f > 0)
        a = f[win]
        assert np.all((f >= 0) & (f < 1))
        grid = (np.arange(U.Q_GRID) + .5) * a.max() / U.Q_GRID
        fixed, reassigned, activity = [], [], []
        for c in clocks:
            idx = (int(round(c - U.WARN_S / 60)) + win) % U.M
            active = A[:, idx]
            fixed.append(w @ (np.searchsorted(grid, (active * a).max(axis=1), side='left') * a.max() / U.Q_GRID))
            p = -np.expm1(active @ np.log1p(-a))
            assert np.all(p + 1e-12 >= (active * a).max(axis=1))
            reassigned.append(w @ p)
            activity.append(w @ (smooth[:, idx] @ a) / 60)
        expected = c2[c2.strategy == s]
        assert abs(np.mean(fixed) - expected.H_int_any.mean()) < 0.1
        assert abs(np.mean(activity) - expected.T_loss_ph.mean()) < 0.1
        for method, counts in [('fixed_nested', fixed), ('independent_minute', reassigned)]:
            h, t = np.mean(counts), np.mean(activity)
            rows.append(dict(allocation=method, strategy=s, H_int_people=h, T_loss_person_h=t,
                             A_ph_person_h=w.sum()*f.sum()/60, D_min=60*t/h,
                             ENS_filtered_MWh=f.sum()*1434/60))
    out = pd.DataFrame(rows)
    base = out[out.strategy == 'PR'].set_index('allocation').H_int_people
    out['H_reduction_pct'] = 100*(1-out.H_int_people/out.allocation.map(base))
    base = out[out.strategy == 'PR'].set_index('allocation').ENS_filtered_MWh
    out['ENS_reduction_pct'] = 100*(1-out.ENS_filtered_MWh/out.allocation.map(base))
    out.to_csv(ROOT / 'outputs/uncertainty/U5_allocation_sensitivity.csv', index=False, float_format='%.8f')
    print(out.round(3).to_string(index=False))


if __name__ == '__main__':
    main()
