#!/usr/bin/env python3
"""图3-9：14组单因素事件时间对照；不排序，不将未发生事件替代为窗口终点。"""
from pathlib import Path
from PIL import Image, ImageDraw
import json, os, math
import numpy as np
from 学术图文字 import AcademicText

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(os.environ.get('CHAPTER3_FIGURE_OUTPUT_DIR', ROOT/'图片/vivid_图件'))/'图3-9_敏感性概览_300dpi.png'
W, H = 4156, 3660
BLUE = '#174994'; GREEN = '#006C3B'; RED = '#C00000'
GRAY = '#697785'; GRID = '#E5E9ED'
im = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(im)
typography = AcademicText(d, ROOT, W, H, 5278120)
rows = json.loads((ROOT/'结果/冷端参数敏感性/汇总.json').read_text())['cases']['IEEE30']
assert len(rows) == 14 and rows[0]['factor'] == 'baseline'
assert all(v['status'] == 'completed' for v in rows)
baseline = float(rows[0]['physical']['boundary_to_trip_s'])
PARAMETER = {'baseline': '基线', 'area': '集水池面积', 'CoC': '浓缩倍数 CoC',
             'tau_p': '泵时间常数', 'tau_c': '凝汽器时间常数',
             'tau_T': '冷却塔时间常数', 'cleanliness': '凝汽器清洁度'}
TL, TR = 1430, 2680
DL, DR = 2960, 3660
VALUE_RIGHT = 4056


def tint(c, alpha):
    return tuple(round(255*(1-alpha)+int(c[i:i+2], 16)*alpha) for i in (1, 3, 5))

def text(x, y, s, anchor='lm', maxw=None):
    return typography.text(x, y, s, anchor=anchor, maxw=maxw)

def line(points, color=GRAY, width=4, dash=False):
    if not dash:
        d.line(points, fill=color, width=width)
        return
    for p, q in zip(points, points[1:]):
        dx, dy = q[0]-p[0], q[1]-p[1]
        length = math.hypot(dx, dy)
        for z in range(0, int(length), 42):
            low, high = z/length, min(z+22, length)/length
            d.line([(p[0]+low*dx, p[1]+low*dy), (p[0]+high*dx, p[1]+high*dy)], fill=color, width=width)

def circle(x, y, color, radius=17):
    d.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)

def diamond(x, y, color, radius=20):
    d.polygon([(x, y-radius), (x+radius, y), (x, y+radius), (x-radius, y)], fill=color)

def open_arrow(x, y, radius=21):
    # A right-censoring symbol AT the observation boundary, not an event value.
    d.polygon([(x-radius, y-radius), (x+radius, y), (x-radius, y+radius)], fill='white', outline=RED, width=5)

def xtime(seconds):
    return TL+seconds/60/300*(TR-TL)

def xduration(seconds):
    return DL+seconds/250*(DR-DL)

# Preserve the original scientific grouping/order, not a sensitivity ranking.
ys = []
y = 650
for i, record in enumerate(rows):
    if i and record['factor'] != rows[i-1]['factor']:
        y += 40
    ys.append(y)
    y += 180
assert ys[-1] == 3230
assert all((record['physical']['trip_s'] is None) == (record['physical']['boundary_to_trip_s'] is None) for record in rows)

# One keyed legend, no large title or explanatory paragraph inside the figure.
circle(130, 150, BLUE, 18)
text(200, 150, '低水位边界', maxw=750)
diamond(1030, 150, RED, 21)
text(1100, 150, '保护跳机', maxw=650)
open_arrow(1900, 150)
text(1970, 150, '窗口内未发生', maxw=850)
line([(2850, 150), (3020, 150)], tint(GREEN, .75), 4, True)
text(3080, 150, f'基线{baseline:.1f} s', maxw=970)
text(100, 380, '参数', maxw=750)
text(1100, 380, '设定', anchor='mm', maxw=320)
text((TL+TR)/2, 380, '事件时刻 / min', anchor='mm', maxw=TR-TL)
text((DL+VALUE_RIGHT)/2, 380, '边界后时长 / s', anchor='mm', maxw=VALUE_RIGHT-DL)
line([(100, 470), (4056, 470)], '#D7DEE5', 3)

# Baseline is a reference row only, not a ranking highlight.
d.rectangle((80, ys[0]-80, 4076, ys[0]+80), fill=tint(BLUE, .045))
for v in [0, 100, 200, 300]:
    xx = xtime(v*60)
    line([(xx, 540), (xx, 3350)], GRID, 3)
for v in [0, 100, 200]:
    xx = xduration(v)
    line([(xx, 540), (xx, 3350)], GRID, 3)
line([(xduration(baseline), 540), (xduration(baseline), 3350)], tint(GREEN, .75), 4, True)

# Group labels occupy their own column and are written only once per parameter.
start = 0
while start < len(rows):
    factor = rows[start]['factor']
    end = start+1
    while end < len(rows) and rows[end]['factor'] == factor:
        end += 1
    text(100, (ys[start]+ys[end-1])/2, PARAMETER[factor], maxw=810)
    if end < len(rows):
        yy = (ys[end-1]+ys[end])/2
        line([(100, yy), (4056, yy)], '#DDE3E8', 3)
    start = end

censored = 0
for record, cy in zip(rows, ys):
    factor, setting = record['factor'], record['setting']
    if factor == 'baseline':
        label = '参考'
    elif record['setting_type'] == 'multiplier':
        label = f'{setting:g}×'
    else:
        label = f'{setting:g}'
    # CoC and cleanliness are absolute settings; never label them as multipliers.
    if factor in ('CoC', 'cleanliness'):
        assert record['setting_type'] != 'multiplier'
    text(1100, cy, label, anchor='mm', maxw=320)
    p = record['physical']
    tb, tt, lag = p['boundary_s_interpolated'], p['trip_s'], p['boundary_to_trip_s']
    if tt is None:
        assert tb is None and lag is None
        censored += 1
        text((TL+TR)/2-30, cy, '窗口内未发生', anchor='mm', maxw=TR-TL-130)
        open_arrow(TR, cy)
        text(VALUE_RIGHT, cy, '—', anchor='rm', maxw=300)
        continue
    assert 0 <= tb <= tt <= 18000
    assert abs((tt-tb)-lag) < 1e-9
    # Two symbols are separated only vertically so close event times stay legible.
    bx, tx = xtime(float(tb)), xtime(float(tt))
    line([(bx, cy-22), (tx, cy+22)], tint(GRAY, .70), 4)
    circle(bx, cy-22, BLUE)
    diamond(tx, cy+22, RED)
    circle(xduration(float(lag)), cy, GREEN, 17)
    text(VALUE_RIGHT, cy, f'{lag:.1f}', anchor='rm', maxw=300)
assert censored == 2

# Column headers carry the units; no repeated or wrapped horizontal axis titles.
AXIS_Y = 3410
for left, right, ticks, convert in [
    (TL, TR, [0, 100, 200, 300], lambda v: xtime(v*60)),
    (DL, DR, [0, 100, 200], xduration),
]:
    line([(left, AXIS_Y), (right, AXIS_Y)], GRAY, 4)
    for value in ticks:
        xx = convert(value)
        line([(xx, AXIS_Y), (xx, AXIS_Y+18)], GRAY, 4)
        text(xx, AXIS_Y+105, str(value), anchor='mm')

OUT.parent.mkdir(parents=True, exist_ok=True)
typography.check('图3-9')
im.save(OUT, dpi=(300, 300))
print('Saved', OUT, im.size, '10.5 pt black SimSun / Times New Roman')
print('Cases=', len(rows), 'censored=', censored, 'baseline_lag_s=', baseline,
      'labels in source order=', [(v['factor'], v['setting']) for v in rows])

# Optional containers embed this raster, not editable vector objects.
if globals().get('OUTPUT_VECTORS', False):
    import base64
    vec = ROOT/'图片/3.6_结果图矢量版'
    vec.mkdir(parents=True, exist_ok=True)
    stem = '图3-9_敏感性概览'
    im.save(vec/(stem+'.pdf'), resolution=300)
    data = base64.b64encode(OUT.read_bytes()).decode('ascii')
    (vec/(stem+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><image width="{W}" height="{H}" href="data:image/png;base64,{data}"/></svg>')
    print('Figure 3-9 PDF/SVG contain the raster chart, not editable vector objects.')
