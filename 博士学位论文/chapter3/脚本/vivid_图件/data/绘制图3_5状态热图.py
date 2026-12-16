#!/usr/bin/env python3
"""图3-5：三列对齐的状态热图；宋体/Times New Roman，正文尺寸10.5 pt黑字。"""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
import json, lzma, math, os
from 学术图文字 import AcademicText

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(os.environ.get('CHAPTER3_FIGURE_OUTPUT_DIR', ROOT/'图片/vivid_图件'))/'图3-5_被动冷端热水力演化_300dpi.png'
W, H = 4156, 4360
BLUE = '#174994'; GREEN = '#006C3B'; RED = '#C00000'
GRAY = '#667585'; RULE = '#DDE3E8'
im = Image.new('RGB', (W, H), 'white')
d = ImageDraw.Draw(im)
# The manuscript embeds this image at 415.6 pt: 105 source pixels = 10.5 pt.
typography = AcademicText(d, ROOT, W, H, 5278120)
L, R = 1360, 3170
SL, SR = 3370, 4030
BAND_HEIGHT, SCALE_HEIGHT = 220, 100

def rgb(c):
    return tuple(int(c[i:i+2], 16) for i in (1, 3, 5))

def tint(c, a):
    return tuple(round(255*(1-a)+x*a) for x in rgb(c))

def text(x, y, s, anchor='lm', maxw=None):
    return typography.text(x, y, s, anchor=anchor, maxw=maxw)

def line(points, c=GRAY, w=4, dash=False):
    if not dash:
        d.line(points, fill=c, width=w)
        return
    for a, b in zip(points, points[1:]):
        dx, dy = b[0]-a[0], b[1]-a[1]
        le = math.hypot(dx, dy)
        for z in range(0, int(le), 40):
            q, r = z/le, min(z+22, le)/le
            d.line([(a[0]+q*dx, a[1]+q*dy), (a[0]+r*dx, a[1]+r*dy)], fill=c, width=w)

def diamond(x, y, c=RED, r=20):
    d.polygon([(x, y-r), (x+r, y), (x, y+r), (x-r, y)], fill=c)

run = json.load(lzma.open(ROOT/'结果/IEEE30_DCOPF/ieee30_selected_run.json.xz', 'rt'))['passive_dc']
a = run['trajectory']
t = np.asarray(a['time_s'], float); trip = float(run['trip_s'])
h = np.asarray(a['water_level_m']); x = np.asarray(a['qcw_frac'])
tin = np.asarray(a['tin_c']); ts = np.asarray(a['tsat_c'])
pb = np.asarray(a['pb_kpa']); p = np.asarray(a['p_mw']); cap = np.asarray(a['p_cap_mw'])
g = 1-h
idx = np.flatnonzero((g[:-1] < 0) & (g[1:] >= 0))[0]
bound = float(t[idx]-g[idx]/(g[idx+1]-g[idx])*(t[idx+1]-t[idx]))
lag = trip-bound
assert np.allclose(p[:-1], p[0]) and np.allclose(cap, p[0]) and p[-1] == 0

def strip(cy, values, time, lo, hi, color):
    """Original one-second samples; only display interpolation, no smoothing or refit."""
    vmin, vmax = float(np.min(values)), float(np.max(values))
    z = lo+(np.arange(R-L)+.5)*(hi-lo)/(R-L)
    valid = (z >= time[0]) & (z <= time[-1])
    v = np.interp(z, time, values)
    norm = np.clip((v-vmin)/(vmax-vmin), 0, 1)
    light, dark = np.array(tint(color, .07)), np.array(rgb(color))
    ar = (light[None, :]*(1-norm[:, None])+dark[None, :]*norm[:, None]).astype('uint8')
    # Draw only supported samples: neither grey placeholders nor extrapolated tails.
    supported = np.flatnonzero(valid)
    assert supported.size
    first, last = int(supported[0]), int(supported[-1])+1
    y = cy-BAND_HEIGHT//2
    im.paste(Image.fromarray(np.repeat(ar[None, first:last, :], BAND_HEIGHT, axis=0)), (L+first, y))
    d.rectangle((L+first, y, L+last, y+BAND_HEIGHT), outline=tint(color, .30), width=3)
    return vmin, vmax

def check_scale(bounds, low, high):
    """Fail rather than silently reusing stale printed endpoints after a data change."""
    for value, label in zip(bounds, (low, high)):
        assert (abs(value) < 5e-4 if label == '≈ 0' else
                f'{value:.{len(label.partition(".")[2])}f}' == label), (value, label)


def scale(cy, color, low, high):
    # A 100-pixel-high swatch stays comparable to the 105-pixel text, rather than
    # a hairline. Endpoint labels have their own baseline below the swatch.
    q = np.linspace(0, 1, SR-SL)
    a, b = np.array(tint(color, .07)), np.array(rgb(color))
    ar = (a[None, :]*(1-q[:, None])+b[None, :]*q[:, None]).astype('uint8')
    y = cy-90
    im.paste(Image.fromarray(np.repeat(ar[None, :, :], SCALE_HEIGHT, axis=0)), (SL, y))
    d.rectangle((SL, y, SR, y+SCALE_HEIGHT), outline=tint(color, .30), width=3)
    left = text(SL, cy+110, low, maxw=300)
    right = text(SR, cy+110, high, anchor='rm', maxw=300)
    assert left[2]+65 <= right[0], ('scale endpoint spacing', low, high)

def variable(cy, name, unit):
    suffix = {'h / m': ' h / m', 'x / 无量纲': ' x / 1',
              '温度 / °C': ' / °C', '绝对压力 / kPa': ' / kPa(a)',
              'P / MW': ' P / MW'}[unit]
    text(100, cy, name+suffix, maxw=1130)

def column_headers(y):
    text(100, y, '状态量与单位', maxw=870)
    text((L+R)/2, y, '时间演化', anchor='mm', maxw=R-L)
    text((SL+SR)/2, y, '色标 / 状态', anchor='mm', maxw=SR-SL)
    line([(100, y+85), (4030, y+85)], RULE, 3)

def row_rule(y):
    line([(100, y), (4030, y)], '#EDF0F3', 2)

def axis(y, lo, hi, ticks, label):
    line([(L, y), (R, y)], GRAY, 4)
    for v in ticks:
        xx = L+(v-lo)/(hi-lo)*(R-L)
        line([(xx, y), (xx, y+20)], GRAY, 4)
        text(xx, y+95, str(v) if float(v).is_integer() else f'{v:.1f}', anchor='mm')
    text((L+R)/2, y+255, label, anchor='mm', maxw=R-L+100)

# Upper block: two evenly spaced rows and a separate axis-label zone.
text(100, 130, '全时段：水量缓冲', maxw=3900)
column_headers(310)
for cy, name, unit, values, times, color, low, high in [
    (560, '集水池水位', 'h / m', h, t/60, BLUE, '0.998', '3.500'),
    (940, '循环流量分数', 'x / 无量纲', x[:-1], t[:-1]/60, BLUE, '≈ 0', '1.000'),
]:
    variable(cy, name, unit)
    check_scale(strip(cy, values, times, 0, trip/60, color), low, high)
    scale(cy, color, low, high)
row_rule(750)
for val, color in [(bound/60, GRAY), (trip/60, RED)]:
    xx = L+val/(trip/60)*(R-L)
    line([(xx, 420), (xx, 1090)], color, 5, True)
axis(1140, 0, trip/60, [0, 60, 120, 180, 240], '补水中断后时间 / min')
line([(100, 1510), (4030, 1510)], tint(BLUE, .18), 4)

# Lower block: fixed row pitch, centred bands and distinct label/scale columns.
text(100, 1650, '边界邻域：流量与热状态', maxw=3900)
column_headers(1820)
rel = t-bound
for cy, name, unit, values, times, color, low, high in [
    (2060, '循环流量分数', 'x / 无量纲', x[:-1], rel[:-1], BLUE, '≈ 0', '0.931'),
    (2440, '凝汽器入口水温', '温度 / °C', tin, rel, GREEN, '22.83', '24.40'),
    (2820, '凝汽器饱和温度', '温度 / °C', ts, rel, GREEN, '36.81', '54.08'),
    (3200, '凝汽器背压', '绝对压力 / kPa', pb, rel, RED, '6.21', '15.07'),
]:
    mask = times >= -30
    variable(cy, name, unit)
    check_scale(strip(cy, values[mask], times[mask], -30, lag, color), low, high)
    scale(cy, color, low, high)
    row_rule(cy+190)

# Actual power is a discrete state band, not another normalised heat map.
cy = 3580
y = cy-BAND_HEIGHT//2
xx = R
d.rectangle((L, y, R, y+BAND_HEIGHT), fill=tint(GREEN, .10), outline=tint(GREEN, .30), width=3)
d.rectangle((L+2, y+2, xx, y+BAND_HEIGHT-2), fill=tint(GREEN, .10))
variable(cy, '机组实际出力', 'P / MW')
text((L+xx)/2, cy, '60.969 MW', anchor='mm', maxw=1800)
text((SL+SR)/2, cy, 'P = 0', anchor='mm', maxw=SR-SL)
diamond(xx, y+BAND_HEIGHT)
bx = L+30/(lag+30)*(R-L)
line([(bx, 1920), (bx, 3720)], GRAY, 4, True)
line([(xx, 1920), (xx, 3720)], RED, 5, True)
axis(3770, -30, lag, [-30, 0, 30, 60, 90, 120, lag], '相对低水位边界时间 / s')

# Event legend only; no missing-data swatch or post-trip placeholder.
line([(100, 4140), (4030, 4140)], tint(BLUE, .18), 4)
line([(730, 4250), (1030, 4250)], GRAY, 5, True)
text(1100, 4250, '低水位边界', maxw=700)
line([(2440, 4250), (2740, 4250)], RED, 5, True)
text(2810, 4250, '保护跳机', maxw=650)

OUT.parent.mkdir(parents=True, exist_ok=True)
typography.check('图3-5')
im.save(OUT, dpi=(300, 300))
print('Saved', OUT, im.size, 'SimSun + Times New Roman; 10.5 pt black text; 220 px bands / 100 px scales')

# Optional containers embed this raster; they are not editable vector graphics.
if globals().get('OUTPUT_VECTORS', False):
    import base64
    vec = ROOT/'图片/3.6_结果图矢量版'
    vec.mkdir(parents=True, exist_ok=True)
    stem = '图3-5_被动冷端热水力演化'
    im.save(vec/(stem+'.pdf'), resolution=300)
    data = base64.b64encode(OUT.read_bytes()).decode('ascii')
    (vec/(stem+'.svg')).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><image width="{W}" height="{H}" href="data:image/png;base64,{data}"/></svg>')
    print('Figure 3-5 PDF/SVG contain the raster heatmap, not editable vector objects.')
