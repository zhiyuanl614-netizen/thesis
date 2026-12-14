#!/usr/bin/env python3
"""图3-7：增发构成、缺供消减及累计ENS；只读逐秒结果，不重跑仿真。"""
from pathlib import Path
from PIL import Image, ImageDraw
import json, lzma, os, re, math
import numpy as np
from 学术图文字 import AcademicText

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(os.environ.get('CHAPTER3_FIGURE_OUTPUT_DIR', ROOT/'图片/vivid_图件'))/'图3-7_电网侧级联影响_300dpi.png'
W, H = 4156, 3510
BLUE = '#174994'; GREEN = '#006C3B'; RED = '#C00000'
GRAY = '#697785'; GRID = '#E5E9ED'
im = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(im)
# Word embeds this at 5,278,120 EMU = 415.6 pt: 105 px = 10.5 pt.
typography = AcademicText(d, ROOT, W, H, 5278120)
L, R = 440, 3980

main = json.load(lzma.open(ROOT/'结果/IEEE30_DCOPF/ieee30_selected_run.json.xz', 'rt'))
run = main['passive_dc']; a = run['trajectory']
pt = np.asarray(a['power_time_s'], float)
pg = np.asarray(a['p_all_mw'], float)
shed = np.asarray(a['load_shed_mw'], float)
trip = float(run['trip_s']); T = float(main['T_s'])
F = int(a['affected_index']); P0 = pg[0]
healthy = np.flatnonzero(np.arange(pg.shape[1]) != F)
start = int(np.flatnonzero(pt == trip)[0])
times = pt[start:]
assert np.allclose(np.diff(times), 1) and times[-1] == T
minutes = (times-trip)/60
sh = shed[start:]
inc = pg[start:, healthy]-P0[healthy]
lost = float(P0[F]); total = inc.sum(axis=1)
cum = np.r_[0, np.cumsum(sh[:-1]/3600)]
clear = float(pt[np.flatnonzero((pt > trip) & (shed <= 0))[0]])
clear_min = (clear-trip)/60
XMAX = (T-trip)/60
balance_error = float(np.max(np.abs(total+sh-lost)))
assert inc.min() >= -1e-9 and balance_error < 1e-8
assert abs(cum[-1]-float(run['ens_mwh'])) < 1e-10
assert abs(sh.max()-float(run['peak_unserved_mw'])) < 1e-10
assert np.allclose(sh[times >= clear], 0)
assert np.allclose(cum[times >= clear], cum[-1])
assert np.allclose(total[times >= clear], lost)

gen_block = re.search(r'mpc.gen\s*=\s*\[(.*?)\];', (ROOT/'data/IEEE30/case30.m').read_text(), re.S).group(1)
buses = np.array([int(row.split()[0]) for row in gen_block.splitlines() if row.strip() and not row.strip().startswith('%')])
labels = [f'节点 {int(v)}' for v in buses[healthy]]
assert list(buses[healthy]) == [1, 22, 27, 23, 13]


def tint(c, alpha):
    rgb = [int(c[i:i+2], 16) for i in (1, 3, 5)]
    return tuple(round(255*(1-alpha)+v*alpha) for v in rgb)

def text(x, y, s, anchor='lm', maxw=None):
    return typography.text(x, y, s, anchor=anchor, maxw=maxw)

def line(points, color=GRAY, width=4, dash=False):
    if not dash:
        d.line(points, fill=color, width=width)
        return
    for p, q in zip(points, points[1:]):
        dx, dy = q[0]-p[0], q[1]-p[1]
        le = math.hypot(dx, dy)
        for z in range(0, int(le), 42):
            low, high = z/le, min(z+23, le)/le
            d.line([(p[0]+low*dx, p[1]+low*dy), (p[0]+high*dx, p[1]+high*dy)], fill=color, width=width)

def xcoord(v):
    return L+np.asarray(v)/XMAX*(R-L)

def ycoord(values, top, bottom, maximum):
    return bottom-np.asarray(values)/maximum*(bottom-top)

def points(values, top, bottom, maximum):
    return list(zip(xcoord(minutes).tolist(), ycoord(values, top, bottom, maximum).tolist()))

def axes(top, bottom, maximum, yticks, xticklabels=False):
    for v in [0, 10, 20, 30, 40]:
        xx = float(xcoord(v))
        line([(xx, top), (xx, bottom)], GRID, 3)
    for v in yticks:
        yy = float(ycoord(v, top, bottom, maximum))
        line([(L, yy), (R, yy)], GRID, 3)
        text(L-65, yy, str(v), anchor='rm', maxw=250)
        line([(L-18, yy), (L, yy)], GRAY, 4)
    line([(L, top), (L, bottom), (R, bottom)], GRAY, 4)
    for v in [0, 10, 20, 30, 40]:
        xx = float(xcoord(v))
        line([(xx, bottom), (xx, bottom+18)], GRAY, 4)
        if xticklabels:
            text(xx, bottom+100, str(v), anchor='mm')

def clear_reference(top, bottom):
    xx = float(xcoord(clear_min))
    line([(xx, top), (xx, bottom)], tint(GREEN, .7), 4, True)

# Main layer 1: five observed increment components, no duplicate deficit fill.
text(L, 110, '健康机组增发量 / MW', maxw=R-L)
colors = [tint(BLUE, .95), tint(BLUE, .68), tint(BLUE, .40), tint(GREEN, .90), tint(GREEN, .55)]
for i, (label, color) in enumerate(zip(labels, colors)):
    left = L+i*700
    d.rectangle((left, 252, left+145, 348), fill=color)
    text(left+190, 300, label, maxw=450)
line([(L, 440), (L+200, 440)], GRAY, 4, True)
text(L+270, 440, f'退出注入量 {lost:.3f} MW', maxw=R-L-270)
top1, bottom1 = 560, 1210
axes(top1, bottom1, 70, [0, 20, 40, 60])
base = np.zeros(len(minutes))
for j, color in enumerate(colors):
    upper = base+inc[:, j]
    poly = points(upper, top1, bottom1, 70)+points(base, top1, bottom1, 70)[::-1]
    d.polygon(poly, fill=color)
    line(points(upper, top1, bottom1, 70), 'white', 3)
    base = upper
line(points(total, top1, bottom1, 70), BLUE, 5)
refy = float(ycoord(lost, top1, bottom1, 70))
line([(L, refy), (R, refy)], GRAY, 4, True)
clear_reference(top1, bottom1)
# Re-establish the common baseline over the fills.
line([(L, top1), (L, bottom1), (R, bottom1)], GRAY, 4)

# Main layer 2: only the instantaneous deficit, with one peak and one time label.
text(L, 1480, '未供电功率 / MW', maxw=R-L)
text(L, 1640, f'峰值 {sh.max():.3f} MW', maxw=1500)
text(R, 1640, f'切负荷清零 {clear_min:.2f} min', anchor='rm', maxw=1700)
top2, bottom2 = 1750, 2320
axes(top2, bottom2, 70, [0, 20, 40, 60])
curve = points(sh, top2, bottom2, 70)
d.polygon([(L, bottom2)]+curve+[(R, bottom2)], fill=tint(RED, .10))
line(curve, RED, 8)
peakx, peaky = curve[0]
d.ellipse((peakx-13, peaky-13, peakx+13, peaky+13), fill=RED)
clear_reference(top2, bottom2)
line([(L, top2), (L, bottom2), (R, bottom2)], GRAY, 4)

# Secondary layer: left-endpoint one-second cumulative sum, full valid plateau.
text(L, 2550, '累计 ENS / MWh', maxw=1400)
text(R, 2550, f'终值 {cum[-1]:.3f} MWh', anchor='rm', maxw=1700)
top3, bottom3 = 2720, 3130
axes(top3, bottom3, 20, [0, 10, 20], xticklabels=True)
curve = points(cum, top3, bottom3, 20)
d.polygon([(L, bottom3)]+curve+[(R, bottom3)], fill=tint(BLUE, .07))
line(curve, BLUE, 8)
clear_reference(top3, bottom3)
line([(L, top3), (L, bottom3), (R, bottom3)], GRAY, 4)
text((L+R)/2, 3370, '跳机后时间 / min', anchor='mm', maxw=R-L)

OUT.parent.mkdir(parents=True, exist_ok=True)
typography.check('图3-7')
im.save(OUT, dpi=(300, 300))
print('Saved', OUT, im.size, '10.5 pt black SimSun / Times New Roman')
print('window_min=', XMAX, 'clear_min=', clear_min, 'peak_mw=', sh.max(),
      'ENS_mwh=', cum[-1], 'balance_error_mw=', balance_error,
      'healthy_nodes=', buses[healthy].tolist(), 'final_increments_mw=', inc[-1].tolist())

# Optional containers embed the raster, not editable vector objects.
if globals().get('OUTPUT_VECTORS', False):
    import base64
    vec = ROOT/'图片/3.6_结果图矢量版'
    vec.mkdir(parents=True, exist_ok=True)
    stem = '图3-7_电网侧级联影响'
    im.save(vec/(stem+'.pdf'), resolution=300)
    data = base64.b64encode(OUT.read_bytes()).decode('ascii')
    (vec/(stem+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><image width="{W}" height="{H}" href="data:image/png;base64,{data}"/></svg>')
    print('Figure 3-7 PDF/SVG contain the raster chart, not editable vector objects.')
