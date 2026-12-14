"""00_download_data.py —— 下载并整理 v2 所需的全部外部原始数据（可重复运行）。

输出：
  data/raw/acs/        ACS 2020–2024 5 年数据（Shelby County / Memphis MSA / Tennessee），原始 JSON + 整理后的长表 CSV
  data/raw/recs/       RECS 2024 v1 与 RECS 2020 v7 微观数据的 East South Central 分区摘录 + 码本
  data/raw/mlgw/       MLGW 2026 Utility Bill Comparisons（含 2025 年用户数与售电量）及历年 Facts & Figures
  data/raw/SOURCES.csv 数据来源清单（URL、版本、下载时间、文件大小）
完整的 RECS 全国微观数据缓存在 .cache/（不进入工作区快照，需要时由本脚本重新下载）。
"""
from pathlib import Path
from datetime import datetime, timezone
import json
import time
import urllib.request
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'data' / 'raw'
CACHE = ROOT / '.cache'
for d in (RAW / 'acs', RAW / 'recs', RAW / 'mlgw', CACHE):
    d.mkdir(parents=True, exist_ok=True)

UA_BROWSER = 'Mozilla/5.0 (X11; Linux x86_64)'
UA_PROJECT = 'shelby-timeuse-research/1.0 (academic project)'
SOURCES = []


def fetch(url, dest, ua=UA_BROWSER, note='', force=False):
    dest = Path(dest)
    if force or not dest.exists() or dest.stat().st_size == 0:
        req = urllib.request.Request(url, headers={'User-Agent': ua})
        with urllib.request.urlopen(req, timeout=300) as r:
            data = r.read()
        dest.write_bytes(data)
        time.sleep(0.5)
    SOURCES.append({
        'file': str(dest.relative_to(ROOT)) if dest.is_relative_to(ROOT) else str(dest),
        'url': url, 'note': note,
        'size_bytes': dest.stat().st_size,
        'retrieved_utc': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M'),
    })
    return dest


# ---------------------------------------------------------------- ACS 5-year 2020–2024
ACS_RELEASE = 'acs2024_5yr'
ACS_GEOS = {'05000US47157': 'Shelby County, TN', '31000US32820': 'Memphis, TN-MS-AR MSA', '04000US47': 'Tennessee'}
ACS_TABLES = {
    'B01001': '性别×年龄（权重校准主边际；15+ 放大人口）',
    'B09021': '18 岁以上成人居住安排（独居比例，可选校准边际）',
    'B11016': '户类型×户规模',
    'B25010': '平均户规模',
    'B18101': '性别×年龄×残障（脆弱人群核对）',
    'B25040': '住房采暖燃料（燃气化程度）',
    'B25117': '产权×采暖燃料',
}


def tidy_acs(js, table):
    t = js['tables'][table]
    cols = t['columns']
    # 用缩进还原层级标签，如 "Male: | 15 to 17 years"
    stack, labels = [], {}
    for cid, c in cols.items():
        ind = int(c.get('indent') or 0)
        stack = stack[:ind] + [c['name'].strip()]
        labels[cid] = ' | '.join(stack)
    rows = []
    for geo, v in js['data'].items():
        est, moe = v[table]['estimate'], v[table]['error']
        for cid in cols:
            rows.append({'release': js['release']['id'], 'table_id': table, 'table_title': t['title'],
                         'column_id': cid, 'label': labels[cid], 'geo_id': geo,
                         'geo_name': js['geography'][geo]['name'],
                         'estimate': est.get(cid), 'moe': moe.get(cid)})
    return pd.DataFrame(rows)


def download_acs():
    frames = []
    for tb, note in ACS_TABLES.items():
        url = (f'https://api.censusreporter.org/1.0/data/show/{ACS_RELEASE}'
               f'?table_ids={tb}&geo_ids={",".join(ACS_GEOS)}')
        p = fetch(url, RAW / 'acs' / f'{ACS_RELEASE}_{tb}.json', ua=UA_PROJECT,
                  note=f'ACS 2020–2024 5-year via Census Reporter API；{note}')
        js = json.loads(p.read_text())
        assert js['release']['id'] == ACS_RELEASE, js['release']
        frames.append(tidy_acs(js, tb))
    out = pd.concat(frames, ignore_index=True)
    out.to_csv(RAW / 'acs' / f'{ACS_RELEASE}_tables_long.csv', index=False, encoding='utf-8-sig')
    return out


# ---------------------------------------------------------------- RECS
RECS = {
    '2024': {
        'base': 'https://www.eia.gov/consumption/residential/data/2024',
        'csv': 'csv/recs2024_public_v1.csv',
        'extra': {},   # 码本/说明文档不参与计算，已不再下载
        'note': 'RECS 2024 初步住房特征微观数据 v1（无热水/采暖变量；分用途能耗表 2027 春发布）',
    },
    '2020': {
        'base': 'https://www.eia.gov/consumption/residential/data/2020',
        'csv': 'csv/recs2020_public_v7.csv',
        'extra': {},
        'note': 'RECS 2020 微观数据 v7（含 FUELH2O 热水燃料、UGASHERE 燃气可得性、分用途 kWh）',
    },
}
ESC_STATES = ['TN', 'MS', 'AL', 'KY']   # East South Central 分区


def download_recs():
    summary = {}
    for yr, cfg in RECS.items():
        full = fetch(f"{cfg['base']}/{cfg['csv']}", CACHE / Path(cfg['csv']).name, note=cfg['note'] + '（全国完整文件，仅缓存）')
        df = pd.read_csv(full, low_memory=False)
        sub = df[df['state_postal'].isin(ESC_STATES)].copy()
        sub.to_csv(RAW / 'recs' / f'recs{yr}_eastsouthcentral_extract.csv', index=False)
        SOURCES.append({'file': f'data/raw/recs/recs{yr}_eastsouthcentral_extract.csv', 'url': f"{cfg['base']}/{cfg['csv']}",
                        'note': f'由全国文件筛选 state_postal ∈ {ESC_STATES}，保留全部列', 'size_bytes': (RAW / 'recs' / f'recs{yr}_eastsouthcentral_extract.csv').stat().st_size,
                        'retrieved_utc': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')})
        for rel, name in cfg['extra'].items():
            fetch(f"{cfg['base']}/{rel}", RAW / 'recs' / name, note=f'RECS {yr} 文档')
        ua_col = 'UATYP20' if 'UATYP20' in df.columns else 'UATYP10'
        tn = df[df['state_postal'] == 'TN']
        summary[yr] = {'national_n': len(df), 'ESC_n': len(sub), 'TN_n': len(tn),
                       'TN_by_urban_type': tn[ua_col].value_counts().to_dict(), 'MS_n': int((df['state_postal'] == 'MS').sum())}
    return summary


# ---------------------------------------------------------------- MLGW
MLGW = {
    'https://www.mlgw.com/images/content/files/pdf_rates/RateSurvey/26ratesurveywebsite.pdf':
        ('mlgw_2026_utility_bill_comparisons.pdf', 'MLGW 2026 Utility Bill Comparisons；p.15 为 2025 年用户数与售电量，p.17 为户均年用电 13,699 kWh'),
}


def download_mlgw():
    for url, (name, note) in MLGW.items():
        fetch(url, RAW / 'mlgw' / name, note=note)


if __name__ == '__main__':
    acs = download_acs()
    recs_summary = download_recs()
    download_mlgw()
    pd.DataFrame(SOURCES).to_csv(RAW / 'SOURCES.csv', index=False, encoding='utf-8-sig')
    print('ACS rows:', len(acs))
    print('RECS summary:', json.dumps(recs_summary, ensure_ascii=False, indent=1))
    print('Sources logged:', len(SOURCES))
