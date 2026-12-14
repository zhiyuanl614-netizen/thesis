"""10b_uncertainty_people.py —— 受影响人数 H_int、每人中断时长 D、人群强度比与钟点倍数的自助法区间（论文 3.5 / 4.3–4.5 节、第 5 节，表 4–6、附表 A2）。

思路
  T_loss 与 H_int 对日记权重是线性的：
    T(c) = N/60 · Σ_p ŵ_p Σ_t a(t)·1[p 在钟点 c+t 进行 1–6 类居家用电活动]
    H(c) = N   · Σ_p ŵ_p g(F_pc)，F_pc = max_t { a(t) : p 在 c+t 进行 1–6 类活动 }，
           g(x) = 嵌套切负荷优先级网格上 q < x 的测度（与 06 的 400 点网格完全一致）
  因此每个日记者的贡献只需算一次，自助法只改权重 → 500 次重抽样几乎无额外计算。
  重抽样方案与 04 相同：工作日/周末分层有放回重抽，层内权重总和保持不变。
  预警钟点：每 5 分钟一个（288 个），锚点 = 预警时刻（与 07 的 C2 相同），全周平均（all_days）。

输出（outputs/uncertainty/）
  U1_people_metrics_ci.csv   各策略 T、H、D、A 的期望值及 90% 区间；H 与 T 相对 PR 的降幅区间
  U2_group_ci.csv            各人群每受影响小时被中断分钟数（PR）与相对 15–64 岁的比值及区间
  U3_clock_ci.csv            PR 钟点倍数：最差/最好、P90/P10 及区间；最差/最好钟点
  U4_group_contrasts.csv     年龄、性别组内对比（女/男；45–64、65+ 相对 15–44）及 90% 区间
"""
import importlib.util
from pathlib import Path
import numpy as np
import pandas as pd
from common import ROOT, PROC, CATEGORIES, ACTIVE_CATS

HERE = Path(__file__).resolve().parent
OUT = ROOT / 'outputs' / 'uncertainty'
M = 1440
STRATS = ['PR', 'SPD', 'DPD']
WARN_S = 11261
Q_GRID = 400
CAT_IDS = [c for c, _ in CATEGORIES]
B = 500
SEED = 20261201


def _load(name, fn):
    spec = importlib.util.spec_from_file_location(name, HERE / fn)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def any_core(resp, ep):
    """[P, 1440] 布尔：该分钟是否在进行 1–6 类居家用电活动。"""
    pos = {cid: i for i, cid in enumerate(resp.TUCASEID.values)}
    A = np.zeros((len(resp), M), bool)
    e = ep[ep.category.isin(ACTIVE_CATS)]
    for cid, s, d in zip(e.TUCASEID.values, e.start_clock.values, e.dur.values):
        A[pos[cid], (s + np.arange(d)) % M] = True
    return A


def smooth_rows(A, win=15):
    """与 03 相同的居中循环滑动平均（T 使用平滑后的参与率曲线，H 使用逐人原始日志）。"""
    h = win // 2
    X = A.astype(np.float32)
    ext = np.concatenate([X[:, -h:], X, X[:, :h]], axis=1)
    cs = np.cumsum(np.pad(ext, ((0, 0), (1, 0))), axis=1, dtype=np.float64)
    return ((cs[:, win:] - cs[:, :-win]) / win).astype(np.float32)


def contributions(A, fm, clocks=range(0, M, 5)):
    """返回 {s: (Tc[P, C], Gc[P, C])}：每个日记者在各预警钟点的 T 贡献（人·小时/人）与 H 贡献（停电概率测度）。"""
    As = smooth_rows(A)
    anchor = WARN_S / 60
    clocks = list(clocks)
    t0 = np.array([int(round(c - anchor)) % M for c in clocks])
    out = {}
    for s in STRATS:
        f = fm[f'f_{s}'].values
        win = np.where(f > 0)[0]
        fw = f[win]
        fmax = f.max()
        qs = (np.arange(Q_GRID) + 0.5) / Q_GRID * fmax
        dq = fmax / Q_GRID
        idx = (t0[:, None] + win[None, :]) % M                      # [C, n_w]
        Tc = np.zeros((A.shape[0], len(clocks)), np.float32)
        Fm = np.zeros((A.shape[0], len(clocks)), np.float32)
        for j in range(len(clocks)):
            E = A[:, idx[j]]                                          # [P, n_w]
            Tc[:, j] = (As[:, idx[j]] * fw[None, :]).sum(1) / 60.0
            Fm[:, j] = (E * fw[None, :]).max(1)
        Gc = np.searchsorted(qs, Fm, side='left') * dq                # q < F 的网格测度
        out[s] = (Tc, Gc.astype(np.float32), f.sum() / 60.0)          # 第三项：Σ a(t)·Δt（小时）
    return out


def summarize(w, C, N, groups=None, A=None):
    """w: 权重（任意尺度）；返回指标字典。"""
    wn = w / w.sum()
    r = {}
    for s in STRATS:
        Tc, Gc, ah = C[s]
        T = N * (wn @ Tc)                                             # [C]
        H = N * (wn @ Gc)
        r[f'T_{s}'] = T.mean(); r[f'H_{s}'] = H.mean(); r[f'A_{s}'] = N * ah
        r[f'D_{s}'] = 60 * T.mean() / H.mean()
        r[f'Tclock_{s}'] = T; r[f'Hclock_{s}'] = H
    for s in ['SPD', 'DPD']:
        for k in ['T', 'H']:
            r[f'R{k}_{s}'] = 100 * (1 - r[f'{k}_{s}'] / r[f'{k}_PR'])
    for k in ['T', 'H']:
        r[f'R{k}_DPDvsSPD'] = 100 * (1 - r[f'{k}_DPD'] / r[f'{k}_SPD'])
    T = r['Tclock_PR']
    r['PR_worst_best'] = T.max() / max(T.min(), 1e-9)
    r['PR_p90_p10'] = np.quantile(T, 0.9) / np.quantile(T, 0.1)
    r['PR_worst_clock'] = int(T.argmax()) * 5; r['PR_best_clock'] = int(T.argmin()) * 5
    if groups is not None:
        share = A.astype(np.float32)
        for gid, mask in groups.items():
            wg = w * mask
            # 每受影响小时被中断分钟数（全天钟点期望）= 60 × 日均 1–6 类参与率
            r[f'grp_{gid}'] = 60 * float((wg @ share).mean() / wg.sum())
        base = r['grp_age2_15-64|15–64岁']
        for gid in groups:
            r[f'ratio_{gid}'] = r[f'grp_{gid}'] / base
    return r


def boot_weights(resp, w, rng):
    is_wd = (resp.day_type == 'weekday').values
    wv = np.zeros(len(w))
    for m in [is_wd, ~is_wd]:
        ix = np.where(m)[0]
        cnt = np.bincount(rng.integers(0, len(ix), len(ix)), minlength=len(ix))
        wv[ix] = w[ix] * cnt
        wv[ix] *= w[ix].sum() / wv[ix].sum()
    return wv


def hm(m):
    return f'{m // 60:02d}:{m % 60:02d}'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    AE = _load('ae', '03_activity_energy.py')
    resp = pd.read_csv(PROC / 'atus_respondents_weighted.csv')
    ep = pd.read_csv(PROC / 'atus_episodes.csv')
    fm = pd.read_csv(PROC / 'simulation_f_minute.csv')
    w = resp.w_shelby.values.astype(float)
    N = w.sum()
    A = any_core(resp, ep)
    C = contributions(A, fm)
    groups = AE.group_defs(resp)
    point = summarize(w, C, N, groups, A)

    # 与 07 的 C2 核对
    c2 = pd.read_csv(ROOT / 'outputs' / 'clock_scenarios' / 'C2_curve_5min.csv')
    for s in STRATS:
        g = c2[c2.strategy == s]
        print(f'{s}: T {point[f"T_{s}"]:.2f} vs C2 {g.T_loss_ph.mean():.2f} | H {point[f"H_{s}"]:.2f} vs C2 {g.H_int_any.mean():.2f}')

    rng = np.random.default_rng(SEED)
    boots = [summarize(boot_weights(resp, w, rng), C, N, groups, A) for _ in range(B)]

    def ci(key):
        v = np.array([b[key] for b in boots], float)
        return point[key], np.quantile(v, 0.05), np.quantile(v, 0.95)

    rows = []
    for s in STRATS:
        for k, lab in [('T', 'T_loss_ph'), ('H', 'H_int'), ('D', 'D_min_per_person'), ('A', 'A_ph')]:
            p, lo, hi = ci(f'{k}_{s}')
            rows.append({'strategy': s, 'metric': lab, 'point': p, 'p05': lo, 'p95': hi})
    for s in ['SPD', 'DPD', 'DPDvsSPD']:
        for k in ['T', 'H']:
            p, lo, hi = ci(f'R{k}_{s}')
            rows.append({'strategy': s, 'metric': f'reduction_{k}_pct' + ('' if s != 'DPDvsSPD' else '_DPD_vs_SPD'),
                         'point': p, 'p05': lo, 'p95': hi})
    # 期望 Eloss = N·(ENS/L)·E_core/24（均匀时刻权重下按构造成立），其重复样本区间即日核心能耗的自助法区间（含 RECS 重复权重误差）
    bs = pd.read_csv(ROOT / 'outputs' / 'tables' / 'M4_bootstrap_summary.csv')
    ek = bs[(bs.day_type == 'all_days') & (bs.metric == 'daily_kwh')].iloc[0]
    for s in STRATS:
        e_pt = point[f'A_{s}'] * ek.point / 24 / 1000
        rows.append({'strategy': s, 'metric': 'E_loss_MWh', 'point': e_pt,
                     'p05': e_pt * ek.boot_p05 / ek.point, 'p95': e_pt * ek.boot_p95 / ek.point})
    u1 = pd.DataFrame(rows)
    u1.round(4).to_csv(OUT / 'U1_people_metrics_ci.csv', index=False, encoding='utf-8-sig')

    rows = []
    for gid, mask in groups.items():
        p, lo, hi = ci(f'grp_{gid}')
        rp, rlo, rhi = ci(f'ratio_{gid}')
        rows.append({'group_id': gid, 'n_diaries': int(mask.sum()), 'pop_group': float(w[mask].sum()),
                     'min_per_affected_hour': p, 'p05': lo, 'p95': hi,
                     'ratio_to_15_64': rp, 'ratio_p05': rlo, 'ratio_p95': rhi,
                     'ratio_ci_excludes_1': bool(rlo > 1 or rhi < 1)})
    u2 = pd.DataFrame(rows)
    u2.round(4).to_csv(OUT / 'U2_group_ci.csv', index=False, encoding='utf-8-sig')

    rows = []
    for k in ['PR_worst_best', 'PR_p90_p10']:
        p, lo, hi = ci(k)
        rows.append({'metric': k, 'point': p, 'p05': lo, 'p95': hi})
    wc = pd.Series([b['PR_worst_clock'] for b in boots]); bc = pd.Series([b['PR_best_clock'] for b in boots])
    rows.append({'metric': 'PR_worst_clock', 'point': hm(point['PR_worst_clock']),
                 'p05': hm(int(wc.quantile(0.05))), 'p95': hm(int(wc.quantile(0.95)))})
    rows.append({'metric': 'PR_best_clock', 'point': hm(point['PR_best_clock']),
                 'p05': hm(int(bc.quantile(0.05))), 'p95': hm(int(bc.quantile(0.95)))})
    rows.append({'metric': 'share_boot_worst_clock_17_22h', 'point': float(((wc >= 1020) & (wc < 1320)).mean()), 'p05': None, 'p95': None})
    u3 = pd.DataFrame(rows)
    u3.to_csv(OUT / 'U3_clock_ci.csv', index=False, encoding='utf-8-sig')

    # 年龄、性别组内对比（女/男；45–64 与 65+ 相对 15–44），比值区间取自同一批自助法重抽样
    rows = []
    for num, den in [('sex_Female|女性', 'sex_Male|男性'), ('age3_45-64|45-64岁', 'age3_15-44|15-44岁'),
                     ('age3_65+|65+岁', 'age3_15-44|15-44岁'), ('age3_65+|65+岁', 'age3_45-64|45-64岁')]:
        v = np.array([b[f'grp_{num}'] / b[f'grp_{den}'] for b in boots])
        rows.append({'contrast': f'{num.split("|")[0]} / {den.split("|")[0]}',
                     'point': point[f'grp_{num}'] / point[f'grp_{den}'],
                     'p05': np.quantile(v, 0.05), 'p95': np.quantile(v, 0.95)})
    u4 = pd.DataFrame(rows)
    u4.round(4).to_csv(OUT / 'U4_group_contrasts.csv', index=False, encoding='utf-8-sig')
    pd.set_option('display.width', 200)
    print(u1.round(3).to_string(index=False)); print(u2.round(3).to_string(index=False)); print(u3.to_string(index=False))


if __name__ == '__main__':
    main()
