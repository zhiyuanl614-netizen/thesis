"""00b_download_m5_data.py —— M5 辅助数据下载（只需运行一次，约 2–3 分钟）。

1) EAGLE-I（ORNL）县级 15 分钟停电用户数：流式下载 2022、2023 年全国文件，只保留 Shelby（FIPS 47157），不落地全国文件
   → data/raw/eaglei/eaglei_shelby_YYYY.csv；MCC.csv（各县用户总数）只保留 Shelby 行 → data/raw/eaglei/mcc_shelby.csv
2) EIA-930 小时级平衡数据：TVA 平衡区需求（MW）。当缺少仿真系统负荷 L(t) 时，作为负荷“形状”代理；2022 下半年用于 Elliott 寒潮事件
   → data/raw/eia930/eia930_tva_demand_YYYY_H.csv
所有来源追加记录到 data/raw/SOURCES.csv。
"""
import csv
import io
import subprocess
import datetime as dt
import pandas as pd
from common import RAW

UA = 'shelby-timeuse-research/1.0 (academic project)'
EAGLEI = {2022: 'https://ndownloader.figshare.com/files/42547897', 2023: 'https://ndownloader.figshare.com/files/44574907'}
MCC = 'https://ndownloader.figshare.com/files/42547708'
EIA930 = {f'{y}_{h}': f'https://www.eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_BALANCE_{y}_{h}.csv'
          for y, h in [(2022, 'Jul_Dec'), (2024, 'Jan_Jun'), (2024, 'Jul_Dec'), (2025, 'Jan_Jun'), (2025, 'Jul_Dec')]}
FIPS = '47157'


def log(rows):
    with open(RAW / 'SOURCES.csv', 'a', encoding='utf-8', newline='') as f:
        csv.writer(f).writerows(rows)


def stream_filter(url, prefix):
    """curl 流式下载并用 grep 过滤行首，返回 (header, lines)。"""
    cmd = f"curl -sSL --retry 3 -A '{UA}' '{url}' | grep -E '^(fips_code|{prefix},)'"
    out = subprocess.run(cmd, shell=True, capture_output=True, text=True, check=False).stdout
    return out


def main():
    now = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M')
    ed = RAW / 'eaglei'; ed.mkdir(parents=True, exist_ok=True)
    rows = []
    for y, url in EAGLEI.items():
        f = ed / f'eaglei_shelby_{y}.csv'
        if not f.exists():
            txt = stream_filter(url, FIPS)
            f.write_text(txt, encoding='utf-8')
        n = sum(1 for _ in open(f, encoding='utf-8')) - 1
        print(f'EAGLE-I {y}: Shelby {n} 行')
        rows.append([str(f.relative_to(RAW.parent.parent)), url, f'EAGLE-I {y} 全国 15 分钟停电用户数（UTC），流式过滤仅保留 Shelby FIPS 47157；只记录非零值',
                     f.stat().st_size, now])
    f = ed / 'mcc_shelby.csv'
    if not f.exists():
        txt = subprocess.run(f"curl -sSL -A '{UA}' '{MCC}'", shell=True, capture_output=True, text=True).stdout.replace('\r', '')
        lines = [l for l in txt.splitlines() if l.startswith('County_FIPS') or l.lstrip('\ufeff').startswith('County_FIPS') or l.startswith(FIPS + ',')]
        f.write_text('\n'.join(l.lstrip('\ufeff') for l in lines) + '\n', encoding='utf-8')
    rows.append([str(f.relative_to(RAW.parent.parent)), MCC, 'EAGLE-I MCC：各县电力用户总数（模型估计，2022 口径），仅 Shelby', f.stat().st_size, now])

    xd = RAW / 'eia930'; xd.mkdir(parents=True, exist_ok=True)
    for key, url in EIA930.items():
        f = xd / f'eia930_tva_demand_{key}.csv'
        if not f.exists():
            raw = subprocess.run(f"curl -sSL --retry 3 -A 'Mozilla/5.0' '{url}'", shell=True, capture_output=True).stdout
            df = pd.read_csv(io.BytesIO(raw), low_memory=False, thousands=',')
            df = df[df['Balancing Authority'] == 'TVA']
            keep = [c for c in df.columns if c in ('Balancing Authority', 'Data Date', 'Hour Number', 'Local Time at End of Hour',
                                                   'UTC Time at End of Hour', 'Demand Forecast (MW)', 'Demand (MW)',
                                                   'Demand (MW) (Adjusted)', 'Net Generation (MW)', 'Total Interchange (MW)')]
            df[keep].to_csv(f, index=False)
        print(f'EIA-930 {key}: {sum(1 for _ in open(f)) - 1} 行')
        rows.append([str(f.relative_to(RAW.parent.parent)), url, 'EIA-930 小时平衡数据，仅 TVA 平衡区（需求 MW，当地时间 = 小时末）', f.stat().st_size, now])
    log(rows)


if __name__ == '__main__':
    main()
