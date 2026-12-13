#!/usr/bin/env python3
"""图3-8：连续水位与A1提示等待、同一事件的同步呈现；只读回放结果。"""
from pathlib import Path
from PIL import Image, ImageDraw
import json, lzma, os, math
import numpy as np
from 学术图文字 import AcademicText

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(os.environ.get('CHAPTER3_FIGURE_OUTPUT_DIR', ROOT/'图片/vivid_图件'))/'图3-8_物理信息双时间线_300dpi.png'
W, H = 4156, 4000
BLUE = '#174994'; GREEN = '#006C3B'; RED = '#C00000'
GRAY = '#697785'; GRID = '#E5E9ED'
im = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(im)
typography = AcademicText(d, ROOT, W, H, 5278120)

main = json.load(lzma.open(ROOT/'结果/IEEE30_DCOPF/ieee30_selected_run.json.xz', 'rt'))
run = main['passive_dc']; a = run['trajectory']
info = json.loads((ROOT/'结果/信息侧级联/信息侧仿真结果.json').read_text())
t = np.asarray(a['time_s'], float)
h = np.asarray(a['water_level_m'], float)
shown_h = np.asarray(info['series']['level_true_m'], float)
assert info['config']['presentation'] == 'synchronous'
assert np.array_equal(np.asarray(info['series']['phys_time_s'], float), t)
assert np.array_equal(shown_h, h)
assert np.array_equal(np.asarray(info['series']['shed_true_mw'], float), np.asarray(a['load_shed_mw'], float))
# The replay supplies true samples plus the identity presentation rule. A separate
# independent measurement series is NOT inferred from the zero-error definition.
trip = float(run['trip_s'])
assert t[0] == 0 and t[-1] == trip
rules = {v['id']: v for v in info['config']['alarm_rules']}
assert rules['A1']['threshold'] == 1.5
alarms = {v['id']: v for v in info['alarms']}
g = 1.5-h
i = np.flatnonzero((g[:-1] < 0) & (g[1:] >= 0))[0]
a1 = float(t[i]-g[i]*(t[i+1]-t[i])/(g[i+1]-g[i]))
assert abs(a1-float(alarms['A1']['physical_crossing_s'])) < .05
# Use the unrounded physical crossing for the upper curve. Recorded physical
# crossing/alarm pairs below use the SAME precision stored by the replay.
events = []
for key, label in [('A1', 'A1 水位预告警'), ('A2', 'A2 低水位越限'),
                   ('A3', 'A3 背压预告警'), ('A4', 'A4 背压定值越限')]:
    record = alarms[key]
    events.append((label, float(record['physical_crossing_s']), float(record['alarm_time_s'])))
for physical_key, event_name, label in [
    ('t_trip_s', '保护跳机（15 kPa）', '保护跳机 SOE'),
    ('t_shed_clear_s', '切负荷清零呈现', '切负荷清零'),
]:
    record = next(v for v in info['events_info_vs_physical'] if v['event'] == event_name)
    physical = float(info['physical_events'][physical_key])
    assert physical == float(record['physical_s'])
    events.append((label, physical, float(record['info_s'])))
assert all(physical == presented for _, physical, presented in events)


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
        for z in range(0, int(length), 46):
            lo, hi = z/length, min(z+26, length)/length
            d.line([(p[0]+lo*dx, p[1]+lo*dy), (p[0]+hi*dx, p[1]+hi*dy)], fill=color, width=width)

def dashed_curve(points, color, width=5):
    # Dash pattern follows path length continuously across all one-second samples.
    period, on, distance = 65, 38, 0.
    for p, q in zip(points, points[1:]):
        dx, dy = q[0]-p[0], q[1]-p[1]
        length = math.hypot(dx, dy)
        if length == 0:
            continue
        position = 0.
        while position < length-1e-9:
            phase = distance % period
            step = min(length-position, (on if phase < on else period)-phase)
            if step < 1e-8:
                distance += 1e-7
                continue
            if phase < on:
                lo, hi = position/length, (position+step)/length
                d.line([(p[0]+lo*dx, p[1]+lo*dy), (p[0]+hi*dx, p[1]+hi*dy)], fill=color, width=width)
            position += step
            distance += step

def circle(x, y, color, radius=16):
    d.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)

def diamond(x, y, color, radius=19):
    d.polygon([(x, y-radius), (x+radius, y), (x, y+radius), (x-radius, y)], fill=color)

# Upper block: continuous telemetry is visible before A1, without a blind-zone fill.
L, R = 440, 3980
TOP, BOTTOM = 600, 1300
XMAX = trip/60

def xupper(value):
    return L+np.asarray(value)/XMAX*(R-L)

def yupper(value):
    return BOTTOM-(np.asarray(value)-.8)/(3.7-.8)*(BOTTOM-TOP)

text(100, 120, '水位遥测与A1提示', maxw=3900)
line([(L, 300), (L+230, 300)], BLUE, 9)
text(L+295, 300, '物理水位', maxw=1100)
line([(2130, 300), (2360, 300)], GREEN, 6, True)
text(2425, 300, '呈现水位（同步设定）', maxw=1550)
text(L, 450, '集水池水位 / m', maxw=1500)
text(R, 450, 'A1阈值 1.5 m', anchor='rm', maxw=1500)
for v in [0, 60, 120, 180, 240]:
    xx = float(xupper(v))
    line([(xx, TOP), (xx, BOTTOM)], GRID, 3)
for v in [1, 2, 3]:
    yy = float(yupper(v))
    line([(L, yy), (R, yy)], GRID, 3)
    text(L-65, yy, str(v), anchor='rm', maxw=250)
    line([(L-18, yy), (L, yy)], GRAY, 4)
threshold_y = float(yupper(1.5))
line([(L, threshold_y), (R, threshold_y)], tint(RED, .68), 4, True)
curve = list(zip(xupper(t/60).tolist(), yupper(h).tolist()))
line(curve, BLUE, 9)
presented_curve = list(zip(xupper(t/60).tolist(), yupper(shown_h).tolist()))
dashed_curve(presented_curve, GREEN, 5)
circle(float(xupper(a1/60)), threshold_y, RED, 18)
line([(L, TOP), (L, BOTTOM), (R, BOTTOM)], GRAY, 4)
for v in [0, 60, 120, 180, 240]:
    xx = float(xupper(v))
    line([(xx, BOTTOM), (xx, BOTTOM+18)], GRAY, 4)
    text(xx, BOTTOM+95, str(v), anchor='mm')
text((L+R)/2, 1660, '补水中断后时间 / min', anchor='mm', maxw=R-L)
# A separate interval, not a physical-event-to-presentation lag comparison.
end_a1 = float(xupper(a1/60))
text((L+end_a1)/2, 1840, f'补水中断至A1提示：{a1/60:.2f} min', anchor='mm', maxw=R-L)
line([(L, 1925), (end_a1, 1925)], tint(RED, .75), 5)
line([(L, 1898), (L, 1952)], tint(RED, .75), 5)
line([(end_a1, 1898), (end_a1, 1952)], tint(RED, .75), 5)
line([(100, 2070), (4056, 2070)], tint(BLUE, .18), 4)

# Lower block: every row compares the SAME event, never onset vs the A1 crossing.
text(100, 2210, '事件同步呈现（设定）', maxw=3900)
circle(460, 2400, BLUE, 18)
text(535, 2400, '物理参照时刻', maxw=1450)
diamond(2200, 2400, GREEN, 21)
text(2275, 2400, '信息呈现时刻', maxw=1550)
EL, ER = 1320, 3980

def xevent(seconds):
    return EL+seconds/60/300*(ER-EL)

for v in [0, 60, 120, 180, 240, 300]:
    xx = xevent(v*60)
    line([(xx, 2540), (xx, 3530)], GRID, 3)
for row, (label, physical, presented) in enumerate(events):
    cy = 2630+160*row
    text(100, cy, label, maxw=1040)
    # The vertical offset is solely to reveal both symbols; their x coordinates
    # are identical. No temporal jitter, amplified gap, or artificial delay.
    circle(xevent(physical), cy-26, BLUE, 16)
    diamond(xevent(presented), cy+26, GREEN, 19)
line([(EL, 3600), (ER, 3600)], GRAY, 4)
for v in [0, 60, 120, 180, 240, 300]:
    xx = xevent(v*60)
    line([(xx, 3600), (xx, 3618)], GRAY, 4)
    text(xx, 3700, str(v), anchor='mm')
text((EL+ER)/2, 3860, '补水中断后时间 / min', anchor='mm', maxw=ER-EL)

OUT.parent.mkdir(parents=True, exist_ok=True)
typography.check('图3-8')
im.save(OUT, dpi=(300, 300))
print('Saved', OUT, im.size, '10.5 pt black SimSun / Times New Roman')
print('A1 raw crossing_s=', a1, 'A1 recorded_s=', alarms['A1']['physical_crossing_s'],
      'synchronous event pairs=', events, 'same-event lags_s=', [v-u for _, u, v in events])

# Optional containers embed this raster, not editable vector graphics.
if globals().get('OUTPUT_VECTORS', False):
    import base64
    vec = ROOT/'图片/3.6_结果图矢量版'
    vec.mkdir(parents=True, exist_ok=True)
    stem = '图3-8_物理信息双时间线'
    im.save(vec/(stem+'.pdf'), resolution=300)
    data = base64.b64encode(OUT.read_bytes()).decode('ascii')
    (vec/(stem+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><image width="{W}" height="{H}" href="data:image/png;base64,{data}"/></svg>')
    print('Figure 3-8 PDF/SVG contain the raster chart, not editable vector objects.')
