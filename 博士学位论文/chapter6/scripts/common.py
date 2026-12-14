"""common.py —— v2 各脚本共用的路径、活动分类与工具函数。"""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'data' / 'raw'
PROC = ROOT / 'data' / 'processed'
CONFIG = ROOT / 'config'
OUT_T = ROOT / 'outputs' / 'tables'
OUT_F = ROOT / 'outputs' / 'figures'
for _d in (PROC, CONFIG, OUT_T, OUT_F):
    _d.mkdir(parents=True, exist_ok=True)

SHELBY_GEO = '05000US47157'
DIARY_START_MIN = 240          # ATUS 日记从 04:00 开始

# ------------------------------------------------------------------ 8 大类（沿用 v1 已验证的分类）
CATEGORIES = [
    ('personal_care_home', '1. 居家个人洗漱护理'),
    ('cooking_home', '2. 居家烹饪与备餐'),
    ('housework_appliances_home', '3. 居家洗烘与清洁家务'),
    ('leisure_elec_home', '4. 居家视听与电脑娱乐'),
    ('work_study_home', '5. 居家办公与学习'),
    ('other_light_elec_home', '6. 其他居家轻度照明活动'),
    ('sleep_non_elec_home', '7. 居家睡眠与无主动电器'),
    ('out_of_home', '8. 非居家外出活动'),
]
CAT_LABEL = dict(CATEGORIES)
ACTIVE_CATS = [c for c, _ in CATEGORIES[:6]]      # 核心层：1–6 类


def is_home(trcode: int, tewhere: int) -> bool:
    """居家判定：TEWHERE==1；或 01xxxx 个人起居（ATUS 不问地点，TEWHERE==-1）。"""
    s = str(int(trcode)).zfill(6)
    return tewhere == 1 or (s.startswith('01') and tewhere == -1)


def map_category(trcode: int, home: bool) -> str:
    if not home:
        return 'out_of_home'
    s = str(int(trcode)).zfill(6)
    if s.startswith('0101') or s == '010499' or s == '020501' or s.startswith('13') or s.startswith('18'):
        return 'sleep_non_elec_home'
    if s.startswith('01'):
        return 'personal_care_home'
    if s in ('020201', '020202'):
        return 'cooking_home'
    if s.startswith('02'):
        return 'housework_appliances_home'
    if s in ('120303', '120304', '120305', '120306', '120307', '120308'):
        return 'leisure_elec_home'
    if s.startswith('05') or s.startswith('06') or s == '160103':
        return 'work_study_home'
    return 'other_light_elec_home'


def map_enduse_group(trcode: int, home: bool) -> str:
    """细分到"用电终端组"，用于参数标定（每组对应一个有效功率）。"""
    if not home:
        return 'none'
    s = str(int(trcode)).zfill(6)
    cat = map_category(trcode, home)
    if cat in ('sleep_non_elec_home', 'out_of_home'):
        return 'none'
    if s.startswith('0102'):
        return 'grooming'                 # 洗漱沐浴 → 热水
    if s in ('020201', '020202'):
        return 'cooking'                  # 灶具/微波炉 + 厨房热水
    if s == '020203':
        return 'kitchen_cleanup'          # 洗碗机 + 厨房热水
    if s == '020102':
        return 'laundry'                  # 洗衣机/干衣机 + 洗衣热水
    if s == '020101':
        return 'interior_cleaning'        # 主结果仅照明；吸尘器进入敏感性
    if s in ('120303', '120304'):
        return 'tv'
    if s in ('120307', '120308'):
        return 'computer_leisure'
    if s in ('120305', '120306'):
        return 'audio'
    if cat == 'work_study_home':
        return 'computer_work'
    if s.startswith('07'):
        return 'computer_shopping'        # 居家网购/购物相关（v1 口径：电脑）
    return 'light_only'


# ------------------------------------------------------------------ 加权工具
def n_eff(w):
    w = np.asarray(w, float)
    return w.sum() ** 2 / (w ** 2).sum()


def weighted_quantile(x, q, w):
    x, w = np.asarray(x, float), np.asarray(w, float)
    o = np.argsort(x)
    x, w = x[o], w[o]
    cw = (np.cumsum(w) - 0.5 * w) / w.sum()
    return np.interp(q, cw, x)


# ------------------------------------------------------------------ Memphis 日照（照明昼夜权重）
MEMPHIS_LAT, MEMPHIS_LON = 35.1495, -90.0490


def _is_dst(year, doy):
    import datetime as dt
    d = dt.date(year, 1, 1) + dt.timedelta(days=doy - 1)
    mar = dt.date(year, 3, 8); mar += dt.timedelta(days=(6 - mar.weekday()) % 7)     # 3 月第 2 个周日
    nov = dt.date(year, 11, 1); nov += dt.timedelta(days=(6 - nov.weekday()) % 7)    # 11 月第 1 个周日
    return mar <= d < nov


def darkness_profile(year=2023, sun_alt_deg=-0.833):
    """返回长度 1440 的数组：一年中该本地钟表分钟处于日落后/日出前的天数比例（NOAA 简化太阳位置算法，含夏令时）。"""
    dark = np.zeros(1440)
    days = 365
    for doy in range(1, days + 1):
        g = 2 * np.pi / 365 * (doy - 1)
        eqt = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g)
                        - 0.014615 * np.cos(2 * g) - 0.040849 * np.sin(2 * g))
        decl = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g)
                + 0.000907 * np.sin(2 * g) - 0.002697 * np.cos(3 * g) + 0.00148 * np.sin(3 * g))
        lat = np.radians(MEMPHIS_LAT)
        cos_ha = (np.sin(np.radians(sun_alt_deg)) - np.sin(lat) * np.sin(decl)) / (np.cos(lat) * np.cos(decl))
        ha = np.degrees(np.arccos(np.clip(cos_ha, -1, 1)))
        tz = -5 if _is_dst(year, doy) else -6
        noon = 720 - 4 * MEMPHIS_LON - eqt + 60 * tz
        rise, sett = noon - 4 * ha, noon + 4 * ha
        m = np.arange(1440)
        dark += ((m < rise) | (m >= sett)).astype(float)
    return dark / days


def read_acs():
    return pd.read_csv(RAW / 'acs' / 'acs2024_5yr_tables_long.csv')


# ------------------------------------------------------------------ 中文字体（绘图）
def cjk_font_path():
    """从 Noto Sans CJK 字体集合中提取简体中文 SC 字型，供 matplotlib 使用（结果缓存在 .cache/）。"""
    import os
    custom = os.getenv('ATUS_CJK_FONT')
    if custom:
        return Path(custom)
    dest = ROOT / '.cache' / 'NotoSansCJK-SC-Regular.otf'
    if dest.exists():
        return dest
    from fontTools.ttLib import TTCollection
    src = Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
    if not src.exists():
        raise RuntimeError('缺少中文字体，请设置环境变量 ATUS_CJK_FONT 指向一个中文 TTF/OTF 文件')
    col = TTCollection(src)
    for f in col.fonts:
        names = [n.toUnicode() for n in f['name'].names if n.nameID in (1, 16)]
        if 'Noto Sans CJK SC' in names:
            dest.parent.mkdir(parents=True, exist_ok=True)
            f.save(dest)
            return dest
    raise RuntimeError('未找到 Noto Sans CJK SC 字型')


def setup_matplotlib():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    # 中文图统一用宋体风格：优先思源宋体（Noto Serif CJK SC，含常规与粗体），缺失时回退到 cjk_font_path()
    if 'Noto Serif CJK SC' in {f.name for f in font_manager.fontManager.ttflist}:
        name = 'Noto Serif CJK SC'
    else:
        fp = cjk_font_path()
        font_manager.fontManager.addfont(str(fp))
        name = font_manager.FontProperties(fname=str(fp)).get_name()
    plt.rcParams.update({'font.family': name, 'mathtext.fontset': 'stix', 'axes.unicode_minus': False, 'figure.dpi': 110,
                         'savefig.dpi': 300, 'savefig.bbox': 'tight', 'axes.spines.top': False, 'axes.spines.right': False})
    return plt
