#!/usr/bin/env python3
"""图3-6：真实线性标尺下的全程阶段与局部事件；只读结果，不重跑仿真。"""
from pathlib import Path
from PIL import Image, ImageDraw
import json, lzma, os, math
import numpy as np
from 学术图文字 import AcademicText

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(os.environ.get('CHAPTER3_FIGURE_OUTPUT_DIR', ROOT/'图片/vivid_图件'))/'图3-6_级联事件时序_300dpi.png'
W, H = 3600, 2890
BLUE = '#174994'; GREEN = '#006C3B'; RED = '#C00000'
GRAY = '#697785'; GRID = '#E5E9ED'; RULE = '#D7DEE5'
im = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(im)
# Word width 5,278,120 EMU = 415.6 pt (14.6614 cm); effective text size is exactly 10.5 pt.
typography = AcademicText(d, ROOT, W, H, 5278120)
L, R, VALUE_RIGHT = 1050, 2830, 3470
BAR_HEIGHT = 140

main = json.load(lzma.open(ROOT/'结果/IEEE30_DCOPF/ieee30_selected_run.json.xz', 'rt'))
run = main['passive_dc']; a = run['trajectory']
t = np.asarray(a['time_s'], float)
h = np.asarray(a['water_level_m'], float)
pb = np.asarray(a['pb_kpa'], float)
pt = np.asarray(a['power_time_s'], float)
shed = np.asarray(a['load_shed_mw'], float)
trip = float(run['trip_s'])

def cross(values, threshold, down=False):
    g = threshold-values if down else values-threshold
    i = np.flatnonzero((g[:-1] < 0) & (g[1:] >= 0))[0]
    return float(t[i]-g[i]*(t[i+1]-t[i])/(g[i+1]-g[i]))

bound = cross(h, 1, True)
a3 = cross(pb, 13); a4 = cross(pb, 15)
clear = float(pt[np.flatnonzero((pt > trip) & (shed <= 0))[0]])
assert 0 < bound < a3 < a4 < trip < clear <= float(main['T_s'])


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
        length = math.hypot(dx, dy)
        for z in range(0, int(length), 38):
            lo, hi = z/length, min(z+20, length)/length
            d.line([(p[0]+lo*dx, p[1]+lo*dy), (p[0]+hi*dx, p[1]+hi*dy)], fill=color, width=width)

def xcoord(value, maximum):
    return L+value/maximum*(R-L)

def headers(y, left, middle, right):
    text(100, y, left, maxw=840)
    text((L+R)/2, y, middle, anchor='mm', maxw=R-L)
    text(VALUE_RIGHT, y, right, anchor='rm', maxw=520)
    line([(100, y+80), (3500, y+80)], RULE, 3)

def grid(ticks, maximum, top, bottom):
    for v in ticks:
        xx = xcoord(v, maximum)
        line([(xx, top), (xx, bottom)], GRID, 3)

def axis(y, maximum, ticks, label=None):
    line([(L, y), (R, y)], GRAY, 4)
    for v in ticks:
        xx = xcoord(v, maximum)
        line([(xx, y), (xx, y+18)], GRAY, 4)
        text(xx, y+95, str(v), anchor='mm')
    if label:
        text((L+R)/2, y+240, label, anchor='mm', maxw=R-L+150)

# The three stages retain their actual durations and positions on 0–300 min.
text(100, 120, '全程阶段时长', maxw=3400)
headers(300, '阶段', '时间区间', '时长 / min')
grid([0, 60, 120, 180, 240, 300], 300, 430, 1230)
phases = [
    (550, '水量缓冲', 0, bound/60, BLUE),
    (830, '边界后热响应', bound/60, trip/60, RED),
    (1110, '电网缺供消减', trip/60, clear/60, GREEN),
]
for cy, name, begin, end, color in phases:
    left, right = xcoord(begin, 300), xcoord(end, 300)
    # No minimum display width is imposed on the short thermal-response interval.
    d.rectangle((left, cy-BAR_HEIGHT//2, right, cy+BAR_HEIGHT//2), fill=tint(color, .85))
    text(100, cy, name, maxw=840)
    text(VALUE_RIGHT, cy, f'{end-begin:.2f}', anchor='rm', maxw=520)
axis(1310, 300, [0, 60, 120, 180, 240, 300], '补水中断后时间 / min')
text(100, 1685, f'水量缓冲时长约为边界后热响应的{bound/(trip-bound):.0f}倍', maxw=3400)
line([(100, 1810), (3500, 1810)], tint(BLUE, .18), 4)

# Compact secondary event locator: no repeated column headers or axis title.
# The title defines its independent linear scale; row values include the unit.
text(100, 1940, '事件定位：相对低水位边界时间 / s', maxw=3400)
grid([0, 30, 60, 90, 120, 150], 150, 2030, 2610)
line([(xcoord(trip-bound, 150), 2030), (xcoord(trip-bound, 150), 2610)], tint(RED, .48), 4, True)
events = [
    (2100, '低水位边界', bound, BLUE, .85, False),
    (2250, '背压达到13 kPa(a)', a3, RED, .48, False),
    (2400, '背压达到15 kPa(a)', a4, RED, .78, False),
    (2550, '保护跳机', trip, RED, 1, True),
]
for cy, name, when, color, alpha, discrete in events:
    z = when-bound
    xx = xcoord(z, 150)
    line([(L, cy), (xx, cy)], tint(color, alpha), 6)
    if discrete:
        radius = 20
        d.polygon([(xx, cy-radius), (xx+radius, cy), (xx, cy+radius), (xx-radius, cy)], fill=color)
    else:
        radius = 16
        d.ellipse((xx-radius, cy-radius, xx+radius, cy+radius), fill=tint(color, alpha), outline='white', width=3)
    text(100, cy, name, maxw=840)
    text(VALUE_RIGHT, cy, f'{z:.1f} s', anchor='rm', maxw=520)
axis(2670, 150, [0, 30, 60, 90, 120, 150])

OUT.parent.mkdir(parents=True, exist_ok=True)
typography.check('图3-6')
im.save(OUT, dpi=(300, 300))
print('Saved', OUT, im.size, '10.5 pt black SimSun / Times New Roman')
print('boundary_s=', bound, 'trip_s=', trip, 'clear_s=', clear,
      'A3_relative_s=', a3-bound, 'A4_relative_s=', a4-bound,
      'trip_relative_s=', trip-bound, 'A4_to_trip_s=', trip-a4)

# Optional containers preserve this raster; not editable vector graphics.
if globals().get('OUTPUT_VECTORS', False):
    import base64
    vec = ROOT/'图片/3.6_结果图矢量版'
    vec.mkdir(parents=True, exist_ok=True)
    stem = '图3-6_级联事件时序'
    im.save(vec/(stem+'.pdf'), resolution=300)
    data = base64.b64encode(OUT.read_bytes()).decode('ascii')
    (vec/(stem+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><image width="{W}" height="{H}" href="data:image/png;base64,{data}"/></svg>')
    print('Figure 3-6 PDF/SVG contain the raster chart, not editable vector objects.')
