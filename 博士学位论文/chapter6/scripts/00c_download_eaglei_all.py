"""00c_download_eaglei_all.py —— M7 历史停电：EAGLE-I 2014–2025 全部年份，流式过滤只保留 Shelby（FIPS 47157）。

全国文件每年 0.08–1.4 GB，不落地；各年并行下载（约 5–15 分钟）。已存在的年份跳过。
列名不统一：2014–2022、2024、2025 为 customers_out（2024 另有 total_customers），2023 为 sum；后续统一处理。
同时保存 coverage_history.csv、DQI.csv（州 / FEMA 区覆盖率与数据质量指数）。
"""
import csv
import subprocess
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
from common import RAW

UA = 'shelby-timeuse-research/1.0 (academic project)'
FILES = {2014: 42547717, 2015: 42547822, 2016: 42547825, 2017: 42547828, 2018: 42547879, 2019: 42547885,
         2020: 42547894, 2021: 42547891, 2022: 42547897, 2023: 44574907, 2024: 53581661, 2025: 62164877}
AUX = {'coverage_history.csv': 42547714, 'DQI.csv': 42547705}
ED = RAW / 'eaglei'


def get(year):
    f = ED / f'eaglei_shelby_{year}.csv'
    if f.exists() and f.stat().st_size > 100:
        return year, 'exists', f
    url = f'https://ndownloader.figshare.com/files/{FILES[year]}'
    cmd = f"curl -sSL --retry 5 -A '{UA}' '{url}' | grep -E '^(fips_code|47157,)'"
    out = subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout
    f.write_text(out, encoding='utf-8')
    return year, 'downloaded', f


def main():
    ED.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
    rows = []
    for name, fid in AUX.items():
        f = ED / name
        if not f.exists():
            subprocess.run(f"curl -sSL -A '{UA}' -o '{f}' https://ndownloader.figshare.com/files/{fid}", shell=True)
        rows.append([str(f.relative_to(RAW.parent.parent)), f'https://ndownloader.figshare.com/files/{fid}', f'EAGLE-I {name}', f.stat().st_size, now])
    with ThreadPoolExecutor(max_workers=6) as ex:
        for year, st, f in ex.map(get, sorted(FILES)):
            n = sum(1 for _ in open(f, encoding='utf-8')) - 1
            print(f'{year}: {st}, Shelby {n} 行', flush=True)
            if st == 'downloaded':
                rows.append([str(f.relative_to(RAW.parent.parent)), f'https://ndownloader.figshare.com/files/{FILES[year]}',
                             f'EAGLE-I {year} 全国 15 分钟停电用户数（UTC），流式过滤仅保留 Shelby FIPS 47157；只记录非零值', f.stat().st_size, now])
    with open(RAW / 'SOURCES.csv', 'a', encoding='utf-8', newline='') as fh:
        csv.writer(fh).writerows(rows)


if __name__ == '__main__':
    main()
