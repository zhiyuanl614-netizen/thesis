"""11_paper_figures_en.py -- English-language figures for the journal manuscript.

Focus: cooling-water-shortage-induced generator failure -> household activity disruption,
PR impacts on household activities (main); SPD/DPD early-warning re-evaluation; historical benchmark.

Inputs (already produced by earlier scripts):
  data/raw/simulation/Shelby_County.xlsx                                   (co-simulation, 1-s)
  outputs/shelby_activity_energy_profile.csv                                (03)
  outputs/clock_scenarios/C2_curve_5min.csv, C4_clock_groups.csv, C6_case_timeseries.csv (07)
  outputs/historical_events/H2_events.csv, H5_simulation_bridge.csv         (09)
  data/raw/geo/*.geojson (Census cartographic boundaries), data/raw/eia930/*.csv, outputs/historical_events/H2_events.csv
Output: outputs/paper_figures_en/Fig1..Fig8 (*.png, 300 dpi) when run standalone; the English set was removed
in M11y and the functions are used by 15_paper_figures_cn.py for the Chinese set.
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.lines import Line2D
from common import ROOT

OUT = ROOT / 'outputs' / 'paper_figures_en'
H = ROOT / 'outputs' / 'historical_events'
C = ROOT / 'outputs' / 'clock_scenarios'
XLSX = ROOT / 'data' / 'raw' / 'simulation' / 'Shelby_County.xlsx'
WARN_S = 11261

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.spines.top': False,
                     'axes.spines.right': False, 'savefig.dpi': 300, 'savefig.bbox': 'tight'})

STRAT = ['PR', 'SPD', 'DPD']
SIMC = {'PR': '#7A0010', 'SPD': '#D17A00', 'DPD': '#0B4F9C'}
SLAB = {'PR': 'PR (passive response)', 'SPD': 'SPD (early warning: static proactive dispatch)', 'DPD': 'DPD (early warning: dynamic proactive dispatch)'}
ACT = ['personal_care_home', 'cooking_home', 'housework_appliances_home', 'leisure_elec_home',
       'work_study_home', 'other_light_elec_home']
ACT_EN = {'personal_care_home': 'Personal care', 'cooking_home': 'Cooking',
          'housework_appliances_home': 'Laundry & housework', 'leisure_elec_home': 'Screen-based leisure',
          'work_study_home': 'Work/study at home', 'other_light_elec_home': 'Other lit activities'}
ACT_COL = ['#4C72B0', '#DD8452', '#55A868', '#C44E52', '#8172B3', '#937860']
GRP = ['overall', 'age2_15-64', 'age3_65+', 'sex_Male', 'sex_Female',
       'vuln_single_hh', 'vuln_high_alone', 'vuln_disabled']
GRP_EN = {'overall': 'Overall', 'age2_15-64': 'Age 15–64', 'age3_65+': 'Age 65+',
          'sex_Male': 'Men', 'sex_Female': 'Women',
          'vuln_high_alone': 'High solitude (alone ≥8 h)', 'vuln_single_hh': 'Living alone',
          'vuln_disabled': 'Disability*'}
GRP_SEP = [0.5, 2.5, 4.5]          # Fig 6 分隔线：总体 | 年龄 | 性别 | 居住与独处
# 年龄按劳动年龄/老年两组（15–64、65+）报告；三档年龄只用于权重校准（附表 A.8 列出）
DEMO = [(lambda d: d.age < 65, 'Age 15–64'), (lambda d: d.age >= 65, 'Age 65+'),
        (lambda d: d.sex == 'Male', 'Men'), (lambda d: d.sex == 'Female', 'Women')]
DEMO_COL = ['#C9A27E', '#6B3A1E', '#3B6E8F', '#B0436E']
PERIODS = [(0, 5, 'Night'), (5, 9, 'Morning'), (9, 17, 'Day'), (17, 22, 'Evening')]


def box(ax, x, y, w, h, title, body, fc, ec, fs=8.2, tag=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.012,rounding_size=0.015', fc=fc, ec=ec, lw=1.3))
    ax.text(x + w / 2, y + h - 0.025, title, ha='center', va='top', fontsize=10, weight='bold')
    if tag:
        ax.text(x + w / 2, y + h - 0.068, tag, ha='center', va='top', fontsize=8, style='italic', color='#555555')
    ax.text(x + w / 2, y + h - (0.11 if tag else 0.09), body, ha='center', va='top', fontsize=fs, linespacing=1.5)


def arrow(ax, x0, y0, x1, y1, col='#555555'):
    ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', lw=1.5, color=col))


def shade_periods(ax):
    for a, b, lab in PERIODS:
        if lab in ('Morning', 'Evening'):
            ax.axvspan(a, b, color='#f2f2f2', zorder=0, lw=0)


# ---------------------------------------------------------------------------------------- Fig 2 framework
# Layout follows common Applied Energy framework figures: dashed module panels with rotated side labels
# (module name), colour-coded node types (input data / model or process / output), orthogonal
# connectors inside modules, grey block arrows between modules, mini-plots in output boxes and a key.
MM = 1 / 25.4
C_IN = ('#E4F1DF', '#4F8A46')     # input data
C_MO = ('#FBE3CD', '#C0662B')     # model / process
C_OUT = ('#DDEAF6', '#3A6EA5')    # output


def _node(ax, x, y, w, h, kind, title, body=None, tag=None, icon=None, tfs=6.9, bfs=6.3, bold=True, icon_bottom=None):
    from matplotlib.patches import FancyBboxPatch
    fc, ec = kind
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.0', fc=fc, ec=ec, lw=0.8, zorder=3))
    tx, yc = x + w / 2, y + h / 2
    if icon is not None:
        icon(ax, x + 1.6, y + h / 2 - 3.2, 8.5, 6.4)
        tx = x + 10.6 + (w - 10.6) / 2
    if icon_bottom is not None:
        icon_bottom(ax, x + 2.0, y + 1.8, 9.5, 5.6)
        yc = y + 7.0 + (h - 7.0) / 2 - 0.6
    if body:
        ax.text(tx, yc + 0.2, title, ha='center', va='bottom', fontsize=tfs, weight='bold', zorder=4, linespacing=1.15)
        ax.text(tx, yc - 0.6, body, ha='center', va='top', fontsize=bfs, zorder=4, linespacing=1.25)
    else:
        ax.text(tx, yc, title, ha='center', va='center', fontsize=tfs if bold else bfs + 0.3,
                weight='bold' if bold else 'normal', zorder=4, linespacing=1.15)


def _module(ax, x, y, w, h, label):
    from matplotlib.patches import FancyBboxPatch
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=1.5', fc='#FCFCFC', ec='#3C3C3C',
                                lw=0.9, ls=(0, (4, 2.5)), zorder=1))
    ax.text(x + 4.0, y + h / 2, label, rotation=90, ha='center', va='center', fontsize=7.2, weight='bold',
            color='#2B2B2B', linespacing=1.2, zorder=2)


def _con(ax, pts, col='#2F4F6F'):
    xs, ys = zip(*pts)
    ax.plot(xs[:-1] + (xs[-1],), ys[:-1] + (ys[-1],), color=col, lw=0.8, zorder=2.5, solid_capstyle='butt')
    ax.annotate('', xy=pts[-1], xytext=pts[-2], zorder=2.6,
                arrowprops=dict(arrowstyle='-|>', lw=0.8, color=col, mutation_scale=6.5, shrinkA=0, shrinkB=0))


def _block(ax, x, y0, y1, w=9.0):
    from matplotlib.patches import FancyArrow
    ax.add_patch(FancyArrow(x, y0, 0, y1 - y0, width=w * 0.55, head_width=w, head_length=2.6,
                            length_includes_head=True, fc='#A6A6A6', ec='none', zorder=2))


def _ic_frame(ax, x, y, w, h):
    ax.plot([x, x, x + w], [y + h, y, y], color='#333333', lw=0.6, zorder=5)


def _ic_shortfall(ax, x, y, w, h):
    _ic_frame(ax, x, y, w, h)
    t = np.array([0, .25, .30, .62, .72, 1.0]); v = np.array([0, 0, .85, .85, 0, 0])
    ax.plot(x + 0.5 + t * (w - 1), y + 0.5 + v * (h - 1), color='#7A0010', lw=0.9, zorder=5)


def _ic_profile(ax, x, y, w, h):
    _ic_frame(ax, x, y, w, h)
    m = np.linspace(0, 1, 80)
    v = 0.15 + 0.35 * np.exp(-((m - 0.30) / 0.06) ** 2) + 0.75 * np.exp(-((m - 0.80) / 0.08) ** 2)
    ax.fill_between(x + 0.5 + m * (w - 1), y + 0.4, y + 0.4 + v * (h - 1.2) * 0.62, color='#4C72B0', alpha=0.45, lw=0, zorder=5)
    ax.plot(x + 0.5 + m * (w - 1), y + 0.4 + v * (h - 1.2), color='#C44E52', lw=0.8, zorder=5)


def _ic_bars(ax, x, y, w, h):
    _ic_frame(ax, x, y, w, h)
    for i, hh in enumerate([.45, .85, .30]):
        ax.add_patch(plt.Rectangle((x + 1.0 + i * 2.5, y), 1.7, hh * (h - 0.6), fc='#3A6EA5', ec='none', zorder=5))


def _ic_clock(ax, x, y, w, h):
    _ic_frame(ax, x, y, w, h)
    m = np.linspace(0, 1, 80)
    v = 0.12 + 0.3 * np.exp(-((m - 0.32) / 0.07) ** 2) + 0.8 * np.exp(-((m - 0.82) / 0.06) ** 2)
    ax.plot(x + 0.5 + m * (w - 1), y + 0.4 + v * (h - 1.2), color='#7A0010', lw=0.9, zorder=5)


def fig1():
    W, Hh = 190, 152
    fig = plt.figure(figsize=(W * MM, Hh * MM))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, Hh); ax.axis('off')
    # ---------------- (i) supply failure
    _module(ax, 0, 97, 93.5, 54, 'Supply failure')
    _node(ax, 9, 125, 24, 22, C_IN, 'Cooling-water\nshortage', 'loss of\nmakeup water')
    _node(ax, 9, 100, 24, 22, C_IN, 'Plant and grid\ndata', 'Shelby County\nnetwork')
    _node(ax, 38.5, 100, 24, 47, C_MO, 'Water–power\nco-simulation', 'basin level\n↓\ncondenser\nbackpressure\n↓\nunit trip under\npassive response', '3.1.1–3.1.2')
    _node(ax, 67.5, 125, 24, 22, C_OUT, 'Supply\nshortfall', '$U(t)$, $f(t)$, 1 s', '3.1.3', icon_bottom=_ic_shortfall)
    _node(ax, 67.5, 100, 24, 22, C_OUT, 'Warning and\ntrip times', 'available\nadjustment time', '3.1.2')
    for yc in (136, 111):
        _con(ax, [(33, yc), (38.5, yc)]); _con(ax, [(62.5, yc), (67.5, yc)])
    # ---------------- (ii) behaviour-driven electricity model
    _module(ax, 96.5, 97, 93.5, 54, 'Behaviour model')
    _node(ax, 105.5, 132.5, 24, 14.5, C_IN, 'ATUS diaries', '176, Memphis MSA')
    _node(ax, 105.5, 116.5, 24, 14.5, C_IN, 'ACS margins', 'county population')
    _node(ax, 105.5, 100, 24, 14.5, C_IN, 'RECS', 'end-use energy')
    _node(ax, 135, 123, 24, 24, C_MO, 'Diary\ncalibration', 'weights raked to\ncounty population', '3.2.1')
    _node(ax, 135, 100, 24, 19, C_MO, 'Energy\nallocation', 'daily energy\nfitted to RECS', '3.2.2')
    _node(ax, 164.5, 100, 24, 47, C_OUT, 'Activity\nprofiles', 'participation $s_k(m)$\nand power $P_k(m)$;\n6 classes ×\n1,440 min;\nclosed to RECS,\nchecked against\nMLGW', '3.2.2–3.2.3', icon_bottom=_ic_profile)
    _con(ax, [(129.5, 139.75), (135, 139.75)]); _con(ax, [(129.5, 123.75), (135, 123.75)])
    _con(ax, [(129.5, 107.25), (135, 107.25)]); _con(ax, [(147, 123), (147, 119)])
    _con(ax, [(159, 109.5), (164.5, 109.5)])
    # ---------------- block arrows into (iii)
    _block(ax, 46.75, 96.6, 89.6); _block(ax, 143.25, 96.6, 89.6)
    # ---------------- (iii) coupling and impact metrics
    _module(ax, 0, 52, 190, 37, 'Coupling and metrics')
    _node(ax, 8, 76.5, 31, 9, C_IN, 'Supply shortfall $f(t)$')
    _node(ax, 8, 65, 31, 9, C_IN, 'Activity profiles $s_k(m)$, $P_k(m)$')
    _node(ax, 8, 54.5, 31, 9, C_IN, 'Shortfall clock time (24 h)')
    _node(ax, 44, 74.5, 38, 13, C_MO, 'Transfer to residents',
          'share $\\alpha$ not covered by reserves or imports\nshed at feeders by UFLS or rotating outages', '3.1.3', bfs=6.0)
    _node(ax, 87, 54.5, 36, 33, C_MO, 'Activity disruption', 'share without power\n$a(t) = \\alpha\\,f(t)$, applied to\n$s_k(m)$ and $P_k(m)$ at the\nclock time of the shortfall', '3.3.1–3.3.2')
    _node(ax, 128, 71, 60, 15, C_OUT, 'Energy-based metrics', 'ENS, peak shortfall,\nforgone household energy $E_{\\mathrm{loss}}$', '3.3.1', icon=_ic_bars)
    _node(ax, 128, 54.5, 60, 15, C_OUT, 'Activity-based metrics', '$T_{\\mathrm{loss}}$, $H_{\\mathrm{int}}$, $D$ by activity, clock time and group', '3.3.1', icon=_ic_clock)
    _con(ax, [(39, 81), (44, 81)]); _con(ax, [(82, 81), (87, 81)])
    _con(ax, [(39, 69.5), (87, 69.5)]); _con(ax, [(39, 59), (87, 59)])
    _con(ax, [(123, 78.5), (128, 78.5)]); _con(ax, [(123, 62), (128, 62)])
    # ---------------- block arrow into (iv)
    _block(ax, 95, 51.6, 44.6)
    # ---------------- (iv) evaluation
    _module(ax, 0, 7, 190, 37, 'Evaluation')
    cols = [('EAGLE-I outages', '431 events, 2014–2025', 'Historical benchmark', '3.4', 'Rank by customer-hours\nand by activity'),
            ('Resampling and alternatives', 'diaries, RECS weights, α, weighting', 'Uncertainty and robustness', '3.5', '90% intervals and\nsensitivity ranges'),
            ('Early-warning dispatch', 'SPD, DPD (companion study)', 'Early-warning comparison', '3.6', 'Reductions $R_X$ and\ndisruption index $I$')]
    cw, x0 = 54, 11
    for i, (gt, gb, mt, tag, ob) in enumerate(cols):
        x = x0 + i * (cw + 4.5)
        _node(ax, x, 31.5, cw, 10.5, C_IN, gt, gb)
        _node(ax, x, 20.5, cw, 8.5, C_MO, mt, None, tag)
        _node(ax, x, 9.5, cw, 8.5, C_OUT, ob.replace('\n', ' '), None, bold=False)
        _con(ax, [(x + cw / 2, 31.5), (x + cw / 2, 29)]); _con(ax, [(x + cw / 2, 20.5), (x + cw / 2, 18)])
    # ---------------- key
    from matplotlib.patches import FancyBboxPatch
    kx = 32
    for lab, (fc, ec) in [('Input data', C_IN), ('Model or process', C_MO), ('Output', C_OUT)]:
        ax.add_patch(FancyBboxPatch((kx, 1.2), 7, 3.6, boxstyle='round,pad=0,rounding_size=0.6', fc=fc, ec=ec, lw=0.8))
        ax.text(kx + 8.5, 3.0, lab, fontsize=6.6, va='center'); kx += 36
    ax.add_patch(FancyBboxPatch((kx, 1.2), 7, 3.6, boxstyle='round,pad=0,rounding_size=0.6', fc='#FCFCFC', ec='#3C3C3C', lw=0.9, ls=(0, (3, 2))))
    ax.text(kx + 8.5, 3.0, 'Module', fontsize=6.6, va='center')
    ax.text(2, 3.0, 'Key:', fontsize=6.8, weight='bold', va='center')
    fig.savefig(OUT / 'Fig2_framework.png', dpi=600, bbox_inches=None); plt.close(fig)


# ---------------------------------------------------------------------------------------- Fig 2 study area
SOUTH = {'DE', 'MD', 'DC', 'VA', 'WV', 'NC', 'SC', 'GA', 'FL', 'KY', 'TN', 'MS', 'AL', 'AR', 'LA', 'OK', 'TX'}
ESC = {'KY', 'TN', 'MS', 'AL'}
MSA = {'47157', '47047', '47167', '05035', '28009', '28033', '28093', '28137', '28143'}
CAUSE_EN = {'无预警': ('No weather warning', '#8C8C8C'), '雷暴/龙卷': ('Thunderstorm / tornado', '#D1495B'),
            '暴雨洪水': ('Heavy rain / flood', '#2E86AB'), '大风': ('High wind', '#EDAE49'),
            '高温': ('Heat', '#F18F01'), '冬季冰雪/寒潮': ('Winter storm / cold', '#5E60CE'),
            '发电不足轮停': ('Generation shortfall (rotating outages)', '#111111')}


def _albers(lon, lat, lon0=-96.0, lat0=37.5, p1=29.5, p2=45.5):
    lon, lat = np.radians(np.asarray(lon)), np.radians(np.asarray(lat))
    lon0, lat0, p1, p2 = map(np.radians, (lon0, lat0, p1, p2))
    n = (np.sin(p1) + np.sin(p2)) / 2
    C_ = np.cos(p1) ** 2 + 2 * n * np.sin(p1)
    rho = np.sqrt(C_ - 2 * n * np.sin(lat)) / n
    rho0 = np.sqrt(C_ - 2 * n * np.sin(lat0)) / n
    th = n * (lon - lon0)
    return rho * np.sin(th), rho0 - rho * np.cos(th)


def _rings(geom):
    polys = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']
    for poly in polys:
        yield np.asarray(poly[0])


def _draw(ax, feats, color_fn, lw=0.4, ec='white', proj=None):
    from matplotlib.patches import Polygon as MPoly
    for f in feats:
        fc = color_fn(f['properties'])
        for r in _rings(f['geometry']):
            xy = np.column_stack(proj(r[:, 0], r[:, 1])) if proj else r
            ax.add_patch(MPoly(xy, closed=True, fc=fc, ec=ec, lw=lw))


def _outage_timeline(c, title):
    E = pd.read_csv(H / 'H2_events.csv', encoding='utf-8-sig', parse_dates=['start_local'])
    for k, (lab, cc) in CAUSE_EN.items():
        m = E.cause == k
        c.scatter(E.start_local[m], 100 * E.peak_f[m], s=8 + 6 * np.sqrt(E.duration_h[m]), color=cc, alpha=0.8,
                  edgecolor='white', lw=0.4, label=f'{lab} (n = {int(m.sum())})', zorder=3)
    c.axhline(22.2, color='#7A0010', ls='--', lw=1.2, zorder=2)
    c.text(pd.Timestamp('2014-12-01'), 24.3, 'Simulated passive-response failure: 22.2% of load for 26 min', color='#7A0010', fontsize=8.5)
    ann = {'E083': ('May 2017 storms', (-60, 4)), 'E242': ('Feb 2022 ice storm', (-95, 6)),
           'E292': ('Winter Storm Elliott, Dec 2022\n(TVA-ordered rotating outages)', (-175, -34)),
           'E400': ('Feb 2025, 30-min outage\nwithout weather warning', (-150, -34))}
    for eid, (t, off) in ann.items():
        rr = E[E.event_id == eid].iloc[0]
        c.annotate(t, (rr.start_local, 100 * rr.peak_f), xytext=off, textcoords='offset points', fontsize=7.8,
                   arrowprops=dict(arrowstyle='-', color='#444444', lw=0.6))
    c.set_yscale('log'); c.set_ylim(0.8, 60); c.set_yticks([1, 2, 5, 10, 20, 50]); c.set_yticklabels(['1', '2', '5', '10', '20', '50'])
    c.set_ylabel('Peak share of customers out (%)'); c.grid(alpha=0.3, which='major', lw=0.5)
    c.set_xlim(pd.Timestamp('2014-10-01'), pd.Timestamp('2026-02-01'))
    c.legend(frameon=False, fontsize=7.6, ncol=4, loc='upper left', bbox_to_anchor=(0, -0.09), markerscale=1.0)
    c.set_title(title, loc='left', fontsize=10)


def _label_point(xy, n=160):
    """多边形视觉中心（最大内切圆圆心，网格搜索），用于把标签放在县域中央。"""
    from matplotlib.path import Path as MPath
    (x0, y0), (x1, y1) = xy.min(0), xy.max(0)
    gx, gy = np.meshgrid(np.linspace(x0, x1, n), np.linspace(y0, y1, n))
    pts = np.column_stack([gx.ravel(), gy.ravel()])
    pts = pts[MPath(xy).contains_points(pts)]
    a, b_ = xy[:-1], xy[1:]
    ab = b_ - a; L2 = (ab ** 2).sum(1); L2[L2 == 0] = 1e-12
    tt = np.clip(((pts[:, None, :] - a[None]) * ab[None]).sum(2) / L2[None], 0, 1)
    dist = np.sqrt(((pts[:, None, :] - (a[None] + tt[..., None] * ab[None])) ** 2).sum(2)).min(1)
    return tuple(pts[dist.argmax()])


def fig2_study_area():
    import json
    from matplotlib.patches import Polygon as MPoly
    MM_ = 1 / 25.4
    G = ROOT / 'data' / 'raw' / 'geo'
    st = json.load(open(G / 'states_conus_20m.geojson'))['features']
    co = json.load(open(G / 'counties_TN_MS_AR_20m.geojson'))['features']
    fig = plt.figure(figsize=(190 * MM_, 92 * MM_))
    a = fig.add_axes([0.0, 0.22, 0.56, 0.70])
    b = fig.add_axes([0.60, 0.22, 0.39, 0.70])
    # (a) contiguous US: diary sampling regions
    col = lambda p: '#C9D9EE' if p['STUSPS'] in ESC else ('#E8EEF6' if p['STUSPS'] in SOUTH else '#F7F7F7')
    _draw(a, st, col, lw=0.35, ec='#9A9A9A', proj=_albers)
    sh = [f for f in co if f['properties']['GEOID'] == '47157'][0]
    r = next(_rings(sh['geometry'])); x, y = _albers(r[:, 0].mean(), r[:, 1].mean())
    a.plot(x, y, marker='s', ms=5, mfc='#B2182B', mec='k', mew=0.5, zorder=5)
    import matplotlib.patheffects as pe
    a.annotate('Shelby County, TN', (x, y), xytext=(x + 0.035, y + 0.07), fontsize=6.8, weight='bold', color='#B2182B',
               ha='left', arrowprops=dict(arrowstyle='-', color='#B2182B', lw=0.6),
               path_effects=[pe.withStroke(linewidth=2.2, foreground='white')])
    a.set_aspect('equal'); a.autoscale_view(); a.axis('off')
    a.set_title('(a) Study area and regional diary samples', loc='left', fontsize=8)
    fig.legend(handles=[Line2D([], [], marker='s', ls='', mfc='#B2182B', mec='k', ms=5),
                        plt.Rectangle((0, 0), 1, 1, fc='#C9D9EE', ec='#9A9A9A', lw=0.5),
                        plt.Rectangle((0, 0), 1, 1, fc='#E8EEF6', ec='#9A9A9A', lw=0.5)],
               labels=['Study area (Shelby County)', 'East South Central division (2,739 diaries)',
                       'Other Census South states (South total: 14,854 diaries)'],
               loc='upper left', bbox_to_anchor=(0.03, 0.20), frameon=False, fontsize=6.5, handlelength=1.4)
    # (b) Shelby County and the Memphis MSA
    lat0 = np.radians(35.1)
    pj = lambda lo, la: (np.asarray(lo) * np.cos(lat0), np.asarray(la))
    colc = lambda p: '#B2182B' if p['GEOID'] == '47157' else ('#F4C7C3' if p['GEOID'] in MSA else '#F3F3F3')
    _draw(b, co, colc, lw=0.3, ec='#BBBBBB', proj=pj)
    for f in [f for f in st if f['properties']['STUSPS'] in ('TN', 'MS', 'AR')]:
        for rr in _rings(f['geometry']):
            b.add_patch(MPoly(np.column_stack(pj(rr[:, 0], rr[:, 1])), closed=True, fc='none', ec='#555555', lw=0.8))
    for rr in _rings(sh['geometry']):
        b.add_patch(MPoly(np.column_stack(pj(rr[:, 0], rr[:, 1])), closed=True, fc='none', ec='#5A0010', lw=0.9, zorder=4))
    b.set_xlim(*(np.array([-91.15, -88.75]) * np.cos(lat0))); b.set_ylim(34.25, 35.95); b.set_aspect('equal')
    b.set_xticks([]); b.set_yticks([])
    for sp in b.spines.values():
        sp.set_visible(True); sp.set_color('#999999'); sp.set_linewidth(0.6)
    for lab, lo, la in [('TENNESSEE', -89.25, 35.85), ('MISSISSIPPI', -89.05, 34.36), ('ARKANSAS', -90.80, 35.60)]:
        b.text(*pj(lo, la), lab, fontsize=6, color='#555555', ha='center', style='italic')
    sx, sy = _label_point(np.column_stack(pj(r[:, 0], r[:, 1])))
    b.text(sx, sy, 'Shelby\nCounty', fontsize=7, weight='bold', color='white', ha='center', va='center', zorder=6)
    # scale bar (50 km) and north arrow
    km = 1 / 111.32
    x0, y0 = b.get_xlim()[0] + 0.08, 34.36
    b.plot([x0, x0 + 50 * km], [y0, y0], color='k', lw=1.4, solid_capstyle='butt', zorder=6)
    for xx in (x0, x0 + 25 * km, x0 + 50 * km):
        b.plot([xx, xx], [y0, y0 + 0.03], color='k', lw=0.7, zorder=6)
    for xx, t in ((x0, '0'), (x0 + 25 * km, '25'), (x0 + 50 * km, '50')):
        b.text(xx, y0 + 0.045, t, fontsize=5.6, ha='center', va='bottom', zorder=6)
    b.text(x0 + 50 * km + 0.035, y0 + 0.045, 'km', fontsize=5.6, ha='left', va='bottom', zorder=6)
    nx, ny = b.get_xlim()[1] - 0.10, 35.70
    b.annotate('', xy=(nx, ny + 0.15), xytext=(nx, ny), arrowprops=dict(arrowstyle='-|>', lw=0.9, color='k', mutation_scale=8))
    b.text(nx, ny + 0.17, 'N', fontsize=7, ha='center', va='bottom', weight='bold')
    b.set_title('(b) Shelby County within the Memphis MSA', loc='left', fontsize=8)
    fig.legend(handles=[plt.Rectangle((0, 0), 1, 1, fc='#B2182B', ec='#5A0010', lw=0.5),
                        plt.Rectangle((0, 0), 1, 1, fc='#F4C7C3', ec='#BBBBBB', lw=0.5)],
               labels=['Shelby County (study area; 919,173 residents)', 'Other Memphis MSA counties (local diaries: 176)'],
               loc='upper left', bbox_to_anchor=(0.60, 0.20), frameon=False, fontsize=6.5, handlelength=1.4)
    fig.savefig(OUT / 'Fig1_study_area.png', dpi=600, bbox_inches='tight', pad_inches=0.02); plt.close(fig)

# ---------------------------------------------------------------------------------------- Fig 3 (PR only)
STATE = ACT + ['sleep_non_elec_home', 'out_of_home']
STATE_EN = dict(ACT_EN, sleep_non_elec_home='Asleep / no active appliance', out_of_home='Away from home')
STATE_COL = ACT_COL + ['#CFCFCF', '#E8E8E8']


def fig2():
    d = pd.read_excel(XLSX, sheet_name='逐秒时序')
    tm = (d['时间_s'] - WARN_S) / 60.0
    win = (tm >= -20) & (tm <= 60)
    cs = pd.read_csv(C / 'C6_case_timeseries.csv')
    s, col = 'PR', SIMC['PR']
    trip = (12900 - WARN_S) / 60
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.2), sharex=True)
    (a, b), (c, e) = axes
    a.plot(tm[win], d[f'Shelby_{s}_水位_m'][win], color=col, lw=1.9)
    b.plot(tm[win], d[f'Shelby_{s}_受影响机组_MW'][win], color=col, lw=1.9, label='affected unit (319 MW)')
    b.plot(tm[win], d[f'Shelby_{s}_其余机组合计_MW'][win] - 1115, color='#444444', lw=1.4, ls='--', label='other units above 1,115 MW')
    c.fill_between(tm[win], 0, d[f'Shelby_{s}_未供电功率_MW'][win], color=col, alpha=0.25, lw=0)
    c.plot(tm[win], d[f'Shelby_{s}_未供电功率_MW'][win], color=col, lw=1.9)
    g = cs[cs.strategy == s].copy()
    g['t'] = g.time_min - WARN_S / 60.0
    g = g[(g.t >= -20) & (g.t <= 60)]
    e.stackplot(g.t, np.vstack([g[f'people_{k}'].values / 1e3 for k in STATE]), colors=STATE_COL,
                labels=[STATE_EN[k] for k in STATE], lw=0, step='post')
    for ax in axes.flat:
        ax.axvline(0, color='k', lw=0.9, ls=':')
        ax.axvline(trip, color=col, lw=0.8, ls='-.', alpha=0.7)
        ax.grid(alpha=0.3, lw=0.5)
    a.axhline(1.3, color='#666', lw=0.7, ls='--'); a.text(-19.5, 1.315, 'warning level 1.30 m', fontsize=7.5, color='#444')
    a.axhline(1.0, color='#999', lw=0.7, ls=':'); a.text(-19.5, 0.965, 'low-water boundary 1.0 m', fontsize=8, color='#666')
    a.text(0.7, 1.56, 'warning ($t$ = 0)', fontsize=8)
    lv = d.loc[12900, f'Shelby_{s}_水位_m']
    a.annotate(f'protection trip\n{trip:.1f} min, {lv:.2f} m', (trip, lv), xytext=(36, 1.25), textcoords='data', fontsize=8,
               color=col, arrowprops=dict(arrowstyle='->', color=col, lw=0.8))
    a.set_ylabel('Cooling-water basin level (m)'); a.set_ylim(0.9, 1.65)
    a.set_title('(a) Cooling-water basin level', loc='left', fontsize=10)
    b.set_ylabel('MW'); b.set_title('(b) Output of the affected unit and ramp-up of the other units', loc='left', fontsize=10)
    b.legend(frameon=False, fontsize=8, loc='center right')
    c.set_ylabel('Unserved power U(t) (MW)'); c.set_ylim(0, 360)
    c.set_title('(c) Unserved power (ENS 62.3 MWh)', loc='left', fontsize=10)
    c.text(trip + 1.0, 330, 'peak 319 MW (22.2% of load); 26 min', color=col, fontsize=8.5)
    e.set_ylabel('Residents aged 15+ without power (10³)')
    e.set_title('(d) Residents without power by activity (warning at 19:00)', loc='left', fontsize=10)
    e.legend(frameon=False, fontsize=7.3, loc='upper left', ncol=1)
    for ax in (c, e):
        ax.set_xlabel('Minutes after the cooling-water warning')
    e.set_xlim(-20, 60)
    fig.tight_layout(); fig.savefig(OUT / 'Fig3_failure_mechanism.png'); plt.close(fig)


# ---------------------------------------------------------------------------------------- Fig 3
def _household_check():
    """Per-household daily electricity: model layers vs RECS (calibration target) and MLGW metered sales (independent)."""
    import re
    par = pd.read_csv(ROOT / 'config' / 'parameters.csv', encoding='utf-8-sig').set_index('param_id').value
    par = pd.to_numeric(par, errors='coerce')
    hh = par['adults_per_household']
    cl = pd.read_csv(ROOT / 'outputs' / 'tables' / 'M2_energy_closure.csv', encoding='utf-8-sig')
    daily = pd.read_csv(ROOT / 'outputs' / 'tables' / 'M3_daily_by_category.csv', encoding='utf-8-sig')
    d = daily[(daily.group_id == 'overall') & (daily.day_type == 'all_days')].set_index('activity')
    core = [d.loc[a, 'kwh_per_person_day'] * hh for a in ACT]
    bg = cl[cl.layer.str.startswith('背景层') | cl.layer.str.startswith('调整项')]
    hvac = bg[bg.item.str.startswith('空调与采暖')].Wh_per_person15_day.sum() / 1000 * hh
    frig = bg[bg.item.str.startswith('冰箱')].Wh_per_person15_day.sum() / 1000 * hh
    other = bg.Wh_per_person15_day.sum() / 1000 * hh - hvac - frig
    rec = pd.read_csv(ROOT / 'outputs' / 'tables' / 'M4_reconciliation_summary.csv', encoding='utf-8-sig')
    rrow = rec[rec.item.str.startswith('RECS')].iloc[0]
    lo, hi = [float(v) for v in re.search(r'CI (\d+)–(\d+)', rrow.note).groups()]
    recs = (rrow.Wh_per_person15_day / 1000 * hh, lo / 1000 * hh, hi / 1000 * hh)
    mlgw = par['mlgw_kwh_per_res_customer'] / 365
    return core, (hvac, frig, other), recs, mlgw, hh


def fig3():
    P = pd.read_csv(ROOT / 'outputs' / 'shelby_activity_energy_profile.csv')
    P = P[P.group_id == 'overall']
    core, bgl, recs, mlgw, hh = _household_check()
    fig = plt.figure(figsize=(13.2, 6.8))
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 0.62], height_ratios=[1.6, 1], wspace=0.22, hspace=0.18)
    axes = np.empty((2, 2), dtype=object)
    for i in range(2):
        for j in range(2):
            axes[i, j] = fig.add_subplot(gs[i, j], sharex=axes[0, 0] if (i or j) else None)
    x = np.arange(1440) / 60
    for j, dt in enumerate(['weekday', 'weekend']):
        d = P[P.day_type == dt]
        Y = np.vstack([d[d.activity == a].sort_values('minute_of_day').w_per_person.values for a in ACT])
        S = np.vstack([d[d.activity == a].sort_values('minute_of_day').share_engaged.values for a in ACT])
        axes[0, j].stackplot(x, Y, colors=ACT_COL, labels=[ACT_EN[a] for a in ACT], lw=0)
        axes[1, j].stackplot(x, S * 100, colors=ACT_COL, lw=0)
        axes[0, j].set_title(f"({'ab'[j]}) {dt.capitalize()} — behaviour-driven demand", loc='left', fontsize=10)
        axes[1, j].set_title(f"({'cd'[j]}) {dt.capitalize()} — share of residents in core activities", loc='left', fontsize=10)
        e = Y.sum() / 60 / 1000
        axes[0, j].text(0.98, 0.95, f'Core layer: {e:.2f} kWh per resident aged 15+ per day\n({e * hh:.1f} kWh per household)',
                        transform=axes[0, j].transAxes, ha='right', va='top', fontsize=8.5)
        axes[1, j].set_xlabel('Clock time (h)')
        axes[1, j].set_xticks(range(0, 25, 3)); axes[1, j].set_xlim(0, 24)
        plt.setp(axes[0, j].get_xticklabels(), visible=False)
        for a in axes[:, j]:
            a.grid(alpha=0.3, lw=0.5)
    axes[0, 0].set_ylabel('W per resident aged 15+'); axes[1, 0].set_ylabel('% of residents aged 15+')
    ymax = max(axes[0, 0].get_ylim()[1], axes[0, 1].get_ylim()[1]) * 1.18; [a.set_ylim(0, ymax) for a in axes[0]]
    ymax = max(axes[1, 0].get_ylim()[1], axes[1, 1].get_ylim()[1]); [a.set_ylim(0, ymax) for a in axes[1]]

    # (e) model vs RECS vs MLGW, kWh per household per day
    ax = fig.add_subplot(gs[:, 2])
    BGC = ['#8C8C8C', '#B5B5B5', '#DADADA']
    BGL = ['Space conditioning', 'Refrigeration', 'Other background loads']
    b = 0.0
    for v, c in zip(core, ACT_COL):
        ax.bar(0, v, 0.62, bottom=b, color=c, lw=0); b += v
    core_tot = b
    for v, c, l in zip(bgl, BGC, BGL):
        ax.bar(0, v, 0.62, bottom=b, color=c, lw=0, label=l); b += v
    model = b
    ax.bar(1, recs[0], 0.62, color='white', ec='#555555', hatch='///', lw=0.8, label='RECS 2020 (calibration target)')
    ax.errorbar(1, recs[0], yerr=[[recs[0] - recs[1]], [recs[2] - recs[0]]], color='k', capsize=4, lw=1)
    ax.bar(2, mlgw, 0.62, color='#2F4F6F', lw=0, label='MLGW 2025 residential sales')
    for xi, v, t in [(0, model, f'{model:.1f}'), (1, recs[2], f'{recs[0]:.1f}'), (2, mlgw, f'{mlgw:.1f}\n(+{100 * (mlgw / model - 1):.1f}%)')]:
        ax.text(xi, v + 0.6, t, ha='center', va='bottom', fontsize=8.5)
    ax.annotate('', xy=(-0.40, 0), xytext=(-0.40, core_tot), arrowprops=dict(arrowstyle='<->', lw=0.8, color='k'))
    ax.text(-0.44, core_tot / 2, f'Core layer\n(all days)\n{core_tot:.1f} kWh\n({100 * core_tot / model:.1f}%)', ha='right', va='center', fontsize=8)
    # day-type core values (same calibration as panels a, b): short ticks on the core layer
    for k, (dt, ls) in enumerate([('weekday', '--'), ('weekend', ':')]):
        dd = P[P.day_type == dt]
        ek = dd.w_per_person.sum() / 60 / 1000 * hh
        ax.plot([-0.31, 0.31], [ek, ek], color='k', lw=1.0, ls=ls, label=f'Core layer, {dt}s ({ek:.1f} kWh)')
    ax.set_xticks([0, 1, 2]); ax.set_xticklabels(['Model', 'RECS', 'MLGW'])
    ax.set_xlim(-1.25, 2.5); ax.set_ylim(0, max(model, mlgw) * 1.17)
    ax.set_ylabel('kWh per household per day')
    ax.set_title('(e) Electricity per household', loc='left', fontsize=10)
    ax.grid(axis='y', alpha=0.3, lw=0.5)
    hh_, ll_ = ax.get_legend_handles_labels()
    order = list(range(2, len(hh_))) + [0, 1] if ll_[0].startswith('Core layer') else list(range(len(hh_)))
    ax.legend([hh_[i] for i in order], [ll_[i] for i in order], frameon=False, fontsize=7.8, loc='upper center', bbox_to_anchor=(0.5, -0.07), ncol=1)

    h_, l_ = axes[0, 0].get_legend_handles_labels()
    fig.legend(h_, l_, frameon=False, fontsize=8.5, loc='lower center', ncol=6, bbox_to_anchor=(0.36, -0.01))
    fig.subplots_adjust(left=0.05, right=0.99, top=0.95, bottom=0.12)
    fig.savefig(OUT / 'Fig4_behaviour_profile.png'); plt.close(fig)


# ---------------------------------------------------------------------------------------- Fig 4
def fig4():
    cv = pd.read_csv(C / 'C2_curve_5min.csv')
    g = cv[cv.strategy == 'PR'].sort_values('start_hour')
    fig = plt.figure(figsize=(14, 7.4))
    gs = fig.add_gridspec(3, 2, width_ratios=[1, 1], hspace=0.42, wspace=0.26)
    at = fig.add_subplot(gs[0, 0]); ah = fig.add_subplot(gs[1, 0], sharex=at); ae = fig.add_subplot(gs[2, 0], sharex=at)
    ac = fig.add_subplot(gs[:, 1])
    at.fill_between(g.start_hour, g.T_loss_p05 / 1e3, g.T_loss_p95 / 1e3, color=SIMC['PR'], alpha=0.2, lw=0, label='90% interval')
    at.plot(g.start_hour, g.T_loss_ph / 1e3, color=SIMC['PR'], lw=2, label='expected value')
    at.set_ylabel('$T_{\\mathrm{loss}}$\n(10³ person-h)')
    at.set_title('(a) Interrupted activity time', loc='left', fontsize=10)
    at.legend(frameon=False, fontsize=7.8, loc='upper left')
    ah.plot(g.start_hour, g.H_int_any / 1e3, color='#333333', lw=1.8)
    ah.set_ylabel('$H_{\\mathrm{int}}$\n(10³ persons)')
    ah.set_title('(b) People interrupted', loc='left', fontsize=10)
    ae.fill_between(g.start_hour, g.E_loss_p05, g.E_loss_p95, color='#2CA58D', alpha=0.2, lw=0)
    ae.plot(g.start_hour, g.E_loss_MWh, color='#2CA58D', lw=1.8)
    ae.set_ylabel('$E_{\\mathrm{loss}}$\n(MWh)')
    ae.set_title('(c) Forgone activity energy', loc='left', fontsize=10)
    for ax in (at, ah, ae):
        shade_periods(ax); ax.grid(alpha=0.3, lw=0.5); ax.set_ylim(0, None)
        ax.set_xlim(0, 24); ax.set_xticks(range(0, 25, 3))
    for ax in (at, ah):
        plt.setp(ax.get_xticklabels(), visible=False)
    ae.set_xlabel('Clock time of warning (h)')
    Tm = np.vstack([g[f'T_{k}'].values for k in ACT])
    share = Tm / Tm.sum(axis=0, keepdims=True) * 100
    ac.stackplot(g.start_hour, share, colors=ACT_COL, labels=[ACT_EN[k] for k in ACT], lw=0)
    ac.set_xlim(0, 24); ac.set_ylim(0, 100); ac.set_xticks(range(0, 25, 3))
    ac.set_xlabel('Clock time of warning (h)'); ac.set_ylabel('% of $T_{\\mathrm{loss}}$')
    ac.set_title('(d) Composition of interrupted activity time', loc='left', fontsize=10)
    ac.legend(frameon=False, fontsize=7.8, loc='upper center', bbox_to_anchor=(0.5, -0.09), ncol=3)
    fig.savefig(OUT / 'Fig5_PR_impact.png'); plt.close(fig)


# ---------------------------------------------------------------------------------------- Fig 8 (extension)
def fig5():
    d = pd.read_excel(XLSX, sheet_name='逐秒时序')
    tm = (d['时间_s'] - WARN_S) / 60.0
    win = (tm >= -5) & (tm <= 60)
    cs = pd.read_csv(C / 'C6_case_timeseries.csv')
    cv = pd.read_csv(C / 'C2_curve_5min.csv')
    fig, axes = plt.subplots(2, 3, figsize=(16.5, 9.0), gridspec_kw={'hspace': 0.42, 'wspace': 0.4})
    (a, b, c), (e, f, h) = axes
    off = {'PR': 12900, 'SPD': 12796, 'DPD': 14363}
    for s in STRAT:
        a.plot(tm[win], d[f'Shelby_{s}_受影响机组_MW'][win], color=SIMC[s], lw=1.8, label=SLAB[s])
        u = d[f'Shelby_{s}_未供电功率_MW'].where(d[f'Shelby_{s}_未供电功率_MW'] > 0.01)
        b.plot(tm[win], u[win], color=SIMC[s], lw=1.8)
        g = cs[cs.strategy == s].copy()
        g['t'] = g.time_min - WARN_S / 60.0
        g['core'] = g[[f'people_{k}' for k in ACT]].sum(axis=1)
        g = g[(g.t >= -5) & (g.t <= 60)]
        c.plot(g.t, g.core.where(g.core > 0.5), color=SIMC[s], lw=1.8, drawstyle='steps-post')
        for ax in (a, b, c):
            ax.axvline((off[s] - WARN_S) / 60, color=SIMC[s], lw=0.7, ls='-.', alpha=0.6)
    for ax in (a, b, c):
        ax.axvline(0, color='k', lw=0.9, ls=':'); ax.grid(alpha=0.3, lw=0.5); ax.set_xlim(-5, 60)
        ax.set_xlabel('Minutes after the cooling-water warning')
    a.set_ylabel('Output of the affected unit (MW)'); a.set_title('(a) Affected unit: trip vs planned shutdown', loc='left', fontsize=10)
    a.legend([Line2D([], [], color=SIMC[k], lw=1.8) for k in STRAT], ['PR (passive response)', 'SPD (static, early warning)', 'DPD (dynamic, early warning)'], frameon=False, fontsize=7.5, loc='center right', bbox_to_anchor=(1.0, 0.62))
    b.set_yscale('log'); b.set_ylim(0.5, 600); b.set_ylabel('Unserved power U(t) (MW, log)')
    b.set_title('(b) Unserved power', loc='left', fontsize=10)
    for s, (pk, t) in {'PR': (319, 'PR: 319 MW, 26 min'), 'SPD': (25.8, 'SPD: 25.8 MW, 6 min'), 'DPD': (4.1, 'DPD: 4.1 MW, 3 min')}.items():
        b.text({'PR': 29, 'SPD': 4, 'DPD': 28}[s], {'PR': 420, 'SPD': 30, 'DPD': 1.6}[s], t, color=SIMC[s], fontsize=8)
    c.set_yscale('log'); c.set_ylim(50, 3e5)
    c.set_ylabel('Residents in an electricity-using\nactivity without power (log)')
    c.set_title('(c) Residents interrupted (warning at 19:00)', loc='left', fontsize=10)
    for s in STRAT:
        g = cv[cv.strategy == s].sort_values('start_hour')
        e.plot(g.start_hour, g.H_int_any, color=SIMC[s], lw=1.8, label=s)
    shade_periods(e)
    e.set_yscale('log'); e.set_xlim(0, 24); e.set_xticks(range(0, 25, 3)); e.grid(alpha=0.3, which='both', lw=0.4)
    e.set_xlabel('Clock time of warning (h)'); e.set_ylabel('$H_{\\mathrm{int}}$ (persons, log)')
    e.set_title('(d) People interrupted by warning clock time', loc='left', fontsize=10)
    e.legend(frameon=False, fontsize=8, loc='lower right', ncol=3)
    p = cv.pivot(index='start_hour', columns='strategy', values=['ENS_MWh', 'T_loss_ph', 'H_int_any'])
    for s in ['SPD', 'DPD']:
        for k, sty, lab in [('T_loss_ph', '-', '$T_{\\mathrm{loss}}$'), ('H_int_any', '--', '$H_{\\mathrm{int}}$')]:
            f.plot(p.index, 100 * p[k][s] / p[k]['PR'], color=SIMC[s], lw=1.6, ls=sty, label=f'{s}: {lab}')
        f.axhline(100 * p['ENS_MWh'][s].iloc[0] / p['ENS_MWh']['PR'].iloc[0], color=SIMC[s], lw=0.9, ls=':')
    f.text(9.3, 1.85, 'dotted: ENS ratio SPD = 1.30%', fontsize=7.5, color=SIMC['SPD'])
    f.text(9.3, 0.115, 'dotted: ENS ratio DPD = 0.17%', fontsize=7.5, color=SIMC['DPD'])
    f.set_yscale('log'); f.set_ylim(0.05, 60); f.set_xlim(0, 24); f.set_xticks(range(0, 25, 3)); f.grid(alpha=0.3, which='both', lw=0.4)
    f.set_xlabel('Clock time of warning (h)'); f.set_ylabel('Residual impact, % of PR (log)')
    f.set_title('(e) Residual impact after early warning', loc='left', fontsize=10)
    f.legend(frameon=False, fontsize=7.3, ncol=2, loc='upper center')
    m = cv.groupby('strategy').mean(numeric_only=True)
    m['D'] = m.T_loss_ph / m.H_int_any * 60
    v1 = pd.read_csv(ROOT / 'outputs' / 'weighting' / 'V1_duration_weighting.csv', encoding='utf-8-sig').set_index('strategy')
    m['V'] = v1['idx_loglog_v2.2 (central)']
    mets = [('ENS_MWh', 'ENS'), ('T_loss_ph', '$T_{\\mathrm{loss}}$*'), ('H_int_any', '$H_{\\mathrm{int}}$'), ('V', '$I$'), ('D', '$D$')]
    x = np.arange(len(mets)); w = 0.36
    for i, s in enumerate(['SPD', 'DPD']):
        vals = [100 * m.loc[s, k] / m.loc['PR', k] for k, _ in mets]
        h.bar(x + (i - 0.5) * w, vals, w, color=SIMC[s], label=s)
        for xb, v in zip(x + (i - 0.5) * w, vals):
            h.text(xb, v * 1.15, f'{v:.2f}' if v < 10 else f'{v:.0f}', ha='center', fontsize=7, rotation=90)
    h.axhline(100, color=SIMC['PR'], lw=1, ls='--'); h.text(4.45, 115, 'PR = 100%', color=SIMC['PR'], fontsize=7.5, ha='right')
    h.set_yscale('log'); h.set_ylim(0.05, 400); h.set_xticks(x); h.set_xticklabels([l for _, l in mets], fontsize=8.5)
    h.set_ylabel('Expected value, % of PR (log)'); h.grid(axis='y', alpha=0.3, which='both', lw=0.4)
    h.legend(frameon=False, fontsize=8, ncol=2, loc='upper left')
    h.set_title('(f) Expected metrics relative to PR', loc='left', fontsize=10)
    fig.savefig(OUT / 'Fig8_early_warning_comparison.png'); plt.close(fig)


# ---------------------------------------------------------------------------------------- Fig 6
def _wq(x, w, qs):
    o = np.argsort(x); x, w = x[o], w[o]
    c = (np.cumsum(w) - 0.5 * w) / w.sum()
    return np.interp(qs, c, x)


def fig6():
    G = pd.read_csv(C / 'C4_clock_groups.csv')
    s = G.groupby(['group_id', 'strategy']).agg(T=('T_loss_ph', 'mean'), A=('A_ph', 'mean')).reset_index()
    s['I'] = s['T'] / s['A'] * 60
    fig = plt.figure(figsize=(14, 9.6))
    gs = fig.add_gridspec(2, 2, width_ratios=[1, 1.15], height_ratios=[1.1, 1], wspace=0.45, hspace=0.32)
    ax, bx = fig.add_subplot(gs[0, 0]), fig.add_subplot(gs[0, 1])
    y = np.arange(len(GRP))
    v = s[s.strategy == 'PR'].set_index('group_id').loc[GRP, 'I'].values
    U = pd.read_csv(ROOT / 'outputs' / 'uncertainty' / 'U2_group_ci.csv', encoding='utf-8-sig')
    U.index = U.group_id.str.split('|').str[0]; U = U.loc[GRP]
    lo, hi = U.p05.values, U.p95.values
    ax.barh(y, v, 0.6, color=SIMC['PR'], alpha=0.85,
            xerr=[np.clip(v - lo, 0, None), np.clip(hi - v, 0, None)], error_kw=dict(ecolor='#222222', capsize=3, lw=1))
    for yy, vv, gid in zip(y, v, GRP):
        r = U.loc[gid]
        rt = 'reference' if gid == 'age2_15-64' else f'×{r.ratio_to_15_64:.2f} ({r.ratio_p05:.2f}–{r.ratio_p95:.2f})'
        ax.text(r.p95 + 0.8, yy, f'{vv:.1f}', va='center', fontsize=8)
        ax.text(51, yy, rt, va='center', fontsize=8, color='#333333')
    ax.text(51, -0.75, 'Ratio to age 15–64 (90% interval)', va='center', fontsize=7.8, color='#333333', style='italic')
    for sp in GRP_SEP:
        ax.axhline(sp, color='#999999', lw=0.6, ls='-')
    ax.set_yticks(y); ax.set_yticklabels([GRP_EN[g] for g in GRP], fontsize=8.5); ax.set_ylim(len(GRP) - 0.5, -1.1)
    ov = s[(s.strategy == 'PR') & (s.group_id == 'overall')].I.iloc[0]
    ax.axvline(ov, color='k', lw=0.8, ls=':')
    ax.set_xlabel('Interrupted activity (min per affected person-hour)'); ax.grid(axis='x', alpha=0.3)
    ax.set_xlim(0, 68)
    ax.set_title('(a) PR failure: intensity by group, expected over clock times', loc='left', fontsize=10)
    g = G[(G.strategy == 'PR') & G.group_id.isin(GRP)]
    M = g.pivot(index='group_id', columns='start_clock', values='disrupted_min_per_affected_hour').loc[GRP]
    im = bx.imshow(M.values, aspect='auto', cmap='YlOrRd')
    for sp in GRP_SEP:
        bx.axhline(sp, color='white', lw=1.6)
    bx.set_yticks(range(len(GRP))); bx.set_yticklabels([GRP_EN[k] for k in GRP], fontsize=8.5)
    bx.set_xticks(range(0, 24, 3)); bx.set_xticklabels([M.columns[i] for i in range(0, 24, 3)], fontsize=8)
    bx.set_xlabel('Clock time of warning')
    cb = fig.colorbar(im, ax=bx, fraction=0.04, pad=0.02); cb.set_label('min per affected person-hour')
    bx.set_title('(b) PR failure by warning clock time', loc='left', fontsize=10)

    # (c)(d) 年龄、性别的个体日分布（加权分位数；全周）
    I = pd.read_csv(ROOT / 'outputs' / 'tables' / 'M3_individual_daily.csv')
    cx, dx = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])
    for axx, col, xl, ttl in [(cx, 'home_awake_min', 'Core activity time (min per resident per day)',
                               '(c) Daily core activity time by age and sex'),
                              (dx, 'kwh_core_total', 'Activity-triggered electricity (kWh per resident per day)',
                               '(d) Daily activity-triggered electricity by age and sex')]:
        for k, (sel, lab) in enumerate(DEMO):
            d = I[sel(I)]
            x, w = d[col].values.astype(float), d.w_shelby.values.astype(float)
            p10, p25, p50, p75, p90 = _wq(x, w, [0.10, 0.25, 0.50, 0.75, 0.90])
            mu = np.average(x, weights=w)
            yk = k + (0.5 if k >= 2 else 0)
            axx.add_patch(plt.Rectangle((p25, yk - 0.3), p75 - p25, 0.6, fc=DEMO_COL[k], ec='#222222', lw=0.8, alpha=0.85))
            axx.plot([p50, p50], [yk - 0.3, yk + 0.3], color='white', lw=2)
            axx.plot([p10, p25], [yk, yk], color='#222222', lw=0.9); axx.plot([p75, p90], [yk, yk], color='#222222', lw=0.9)
            for e in (p10, p90):
                axx.plot([e, e], [yk - 0.13, yk + 0.13], color='#222222', lw=0.9)
            axx.plot(mu, yk, marker='D', ms=5, mfc='white', mec='#222222', mew=0.9, zorder=5)
            axx.text(p90, yk, f'  {mu:.0f}' if col == 'home_awake_min' else f'  {mu:.2f}', va='center', fontsize=8)
        ov = np.average(I[col], weights=I.w_shelby)
        axx.axvline(ov, color='k', lw=0.8, ls=':')
        axx.axhline(1.75, color='#999999', lw=0.6)
        axx.set_yticks([0, 1, 2.5, 3.5]); axx.set_yticklabels([lab for _, lab in DEMO], fontsize=8.5)
        axx.set_ylim(4.0, -0.6); axx.set_xlabel(xl); axx.grid(axis='x', alpha=0.3)
        axx.set_xlim(0, axx.get_xlim()[1] * 1.08)
        axx.set_title(ttl, loc='left', fontsize=10)
    hs = [plt.Rectangle((0, 0), 1, 1, fc='#BBBBBB', ec='#222222', lw=0.8),
          Line2D([], [], color='#222222', lw=0.9, marker='|', ms=8),
          Line2D([], [], ls='', marker='D', ms=5, mfc='white', mec='#222222'),
          Line2D([], [], color='k', lw=0.8, ls=':')]
    fig.legend(hs, ['(c, d) 25th–75th percentile (white line: median)', '10th–90th percentile', 'Weighted mean (value at right)',
                    'Overall mean'], frameon=False, fontsize=8, loc='lower center', ncol=4, bbox_to_anchor=(0.5, 0.035))
    fig.text(0.5, 0.012, '*Disability that prevents work; very small diary sample; indicative only.', ha='center', fontsize=7.5, color='#555555')
    fig.savefig(OUT / 'Fig6_population_groups.png'); plt.close(fig)


# ---------------------------------------------------------------------------------------- Fig 7
def fig7():
    E = pd.read_csv(H / 'H2_events.csv')
    S = pd.read_csv(H / 'H5_simulation_bridge.csv')
    cls = [('< 3 h', E.duration_h < 3, '#9DB4D8'), ('3–24 h', (E.duration_h >= 3) & (E.duration_h < 24), '#5A86C5'),
           ('≥ 24 h', E.duration_h >= 24, '#1F3F75')]
    fig = plt.figure(figsize=(13.5, 11.2))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.9, 1], hspace=0.42, wspace=0.25)
    _outage_timeline(fig.add_subplot(gs[0, :]),
                     '(a) Outage events in Shelby County, Nov 2014–Dec 2025 (EAGLE-I; marker area ∝ √duration)')
    axes = [fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1])]
    for ax, k, sk, lab in [(axes[0], 'T_loss_24', 'T', 'Interrupted activity, $T_{\\mathrm{loss}}$ (person-hours)'),
                           (axes[1], 'H_int_24', 'H', 'People interrupted, $H_{\\mathrm{int}}$')]:
        for name, msk, col in cls:
            ax.scatter(E.CH_24[msk], E[k][msk], s=20, color=col, alpha=0.75, edgecolor='white', lw=0.3,
                       label=f'Historical, {name} (n={int(msk.sum())})')
        for _, r in S[S.strategy == 'PR'].iterrows():
            m, lo, hi = r[f'{sk}_mean'], r[f'{sk}_min'], r[f'{sk}_max']
            ax.errorbar(r.CH, m, yerr=[[m - lo], [hi - m]], fmt='*', ms=15, color=SIMC[r.strategy], capsize=4, lw=1.4, zorder=5)
            ax.annotate(r.strategy, (r.CH, m), fontsize=9, xytext=(8, -4), textcoords='offset points', color=SIMC[r.strategy], weight='bold')
        ax.set_xscale('log'); ax.set_yscale('log'); ax.grid(alpha=0.3, which='both', lw=0.4)
        ax.set_xlabel('Customer-hours (first 24 h)'); ax.set_ylabel(lab)
    axes[0].legend(frameon=False, fontsize=8, loc='upper left')
    pr = S.set_index('strategy').loc['PR']
    axes[1].annotate(f"PR: rank {int(pr.CH_rank_among_hist)} of 431 by customer-hours,\nrank {int(pr.H_rank_among_hist_mean)} by people interrupted",
                     (pr.CH, pr.H_mean), xytext=(0.03, 0.96), textcoords='axes fraction', va='top', fontsize=8.5,
                     arrowprops=dict(arrowstyle='->', color=SIMC['PR']), color=SIMC['PR'])
    axes[0].set_title('(b) Interrupted activity vs customer-hours', loc='left', fontsize=10)
    axes[1].set_title('(c) People interrupted vs customer-hours', loc='left', fontsize=10)
    fig.savefig(OUT / 'Fig7_historical_benchmark.png'); plt.close(fig)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob('*.png'):
        f.unlink()
    for f in [fig1, fig2_study_area, fig2, fig3, fig4, fig5, fig6, fig7]:
        f()
    print('saved to', OUT, sorted(p.name for p in OUT.glob('*.png')))


if __name__ == '__main__':
    main()
