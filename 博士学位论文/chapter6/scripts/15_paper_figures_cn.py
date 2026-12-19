"""15_paper_figures_cn.py -- 论文图 Fig1–Fig8 的中文版（宋体风格：思源宋体 Noto Serif CJK SC）。

做法：直接复用 11_paper_figures_en.py 的全部绘图函数（数据、布局与英文版完全一致），
在文字对象创建时（matplotlib Text.set_text）按下方对照表译成中文，因此布局按中文字宽计算。
数学符号（$T_{loss}$ 等）用 STIX 字体，与宋体搭配。

输出：outputs/paper_figures_cn/Fig1..Fig8（*.png，与英文版同名同编号）
report/Chapter6_CN.docx（原 Manuscript_EN.docx，M11z 改写为第6章）中的 8 幅图自 M11p 起为本脚本输出的中文版（按 rId10–rId17 对应 Fig1–Fig8 替换）；
英文版图目录已于 M11y 移除，如需英文图可单独运行 11_paper_figures_en.py 重新生成。
"""
import importlib.util
import re
import pathlib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.text import Text
from common import ROOT

# ---- 全卷绘图规范（chapter7/工具/绘图规范.py）----
import sys
_SPEC_DIR = pathlib.Path(__file__).resolve().parents[2] / 'chapter7' / '工具'
sys.path.insert(0, str(_SPEC_DIR))
import 绘图规范 as plot_spec  # noqa: E402

HERE = ROOT / 'scripts'
OUT = ROOT / 'outputs' / 'paper_figures_cn'

ACT = {'Personal care': '个人护理', 'Cooking': '做饭', 'Laundry & housework': '洗衣与家务',
       'Screen-based leisure': '屏幕娱乐', 'Work/study at home': '居家工作学习',
       'Other lit activities': '其他用电照明活动'}

EXACT = {
    **ACT,
    # ---- Fig2 研究框架
    '$T_{\\mathrm{loss}}$, $H_{\\mathrm{int}}$, $D$ by activity, clock time and group':
        '按活动、钟点与人群统计 $T_{\\mathrm{loss}}$、$H_{\\mathrm{int}}$、$D$',
    '$U(t)$, $f(t)$, 1 s': '$U(t)$、$f(t)$，1 s',
    '176, Memphis MSA': '176 份，孟菲斯都市区',
    '431 events, 2014–2025': '431 次事件，2014–2025',
    '90% intervals and sensitivity ranges': '90% 区间与敏感性范围',
    'ACS margins': 'ACS 边际',
    'ATUS diaries': 'ATUS 时间日志',
    'Activity\nprofiles': '活动曲线',
    'Activity disruption': '活动中断',
    'Activity profiles $s_k(m)$, $P_k(m)$': '活动曲线 $s_k(m)$、$P_k(m)$',
    'Activity-based metrics': '活动类指标',
    'Behaviour model': '行为模型',
    'Cooling-water\nshortage': '冷却水短缺',
    'Coupling and metrics': '耦合与指标',
    'Diary\ncalibration': '日志校准',
    'EAGLE-I outages': 'EAGLE-I 停电记录',
    'ENS, peak shortfall,\nforgone household energy $E_{\\mathrm{loss}}$':
        'ENS、峰值缺电、\n未发生的居民用电 $E_{\\mathrm{loss}}$',
    'Transfer to residents': '向居民传导',
    'share $\\alpha$ not covered by reserves or imports\nshed at feeders by UFLS or rotating outages':
        '未被备用与外部输入吸收的比例 $\\alpha$\n经低频减载或轮停按馈线切除',
    'Early-warning comparison': '早期预警对比',
    'Early-warning dispatch': '早期预警调度',
    'Energy\nallocation': '电量分配',
    'Energy-based metrics': '电量类指标',
    'Evaluation': '评估',
    'Historical benchmark': '历史对标',
    'Input data': '输入数据',
    'Key:': '图例：',
    'Model or process': '模型或过程',
    'Module': '模块',
    'Output': '输出',
    'Plant and grid\ndata': '电厂与电网数据',
    'Rank by customer-hours and by activity': '按用户小时与活动指标排序',
    'Reductions $R_X$ and disruption index $I$': '降幅 $R_X$ 与中断指数 $I$',
    'Resampling and alternatives': '重抽样与替代方案',
    'SPD, DPD (companion study)': 'SPD、DPD（第5章）',
    'Shelby County\nnetwork': 'Shelby County\n电网',
    'Shortfall clock time (24 h)': '缺电钟点（24 h）',
    'Supply\nshortfall': '供电缺口',
    'Supply failure': '供电故障',
    'Supply shortfall $f(t)$': '供电缺口 $f(t)$',
    'Uncertainty and robustness': '不确定性与稳健性',
    'Warning and\ntrip times': '预警与跳闸时刻',
    'Water–power\nco-simulation': '水–电联合仿真',
    'available\nadjustment time': '可调整时间',
    'basin level\n↓\ncondenser\nbackpressure\n↓\nunit trip under\npassive response':
        '水池水位\n↓\n凝汽器\n背压升高\n↓\n被动响应下\n机组跳闸',
    'county population': '全县人口',
    'daily energy\nfitted to RECS': '日用电量\n拟合 RECS',
    'diaries, RECS weights, α, weighting': '日志、RECS 权重、α、加权方式',
    'end-use energy': '终端用电',
    'loss of\nmakeup water': '补水不足',
    'participation $s_k(m)$\nand power $P_k(m)$;\n6 classes ×\n1,440 min;\nclosed to RECS,\nchecked against\nMLGW':
        '参与率 $s_k(m)$\n与功率 $P_k(m)$；\n6 类 ×\n1,440 min；\n与 RECS 闭合，\n经 MLGW\n校验',
    'share without power\n$a(t) = \\alpha\\,f(t)$, applied to\n$s_k(m)$ and $P_k(m)$ at the\nclock time of the shortfall':
        '停电居民比例\n$a(t) = \\alpha\\,f(t)$，\n在缺电钟点作用于\n$s_k(m)$ 与 $P_k(m)$',
    'weights raked to\ncounty population': '权重按全县\n人口迭代校准',
    # ---- Fig1 研究区
    '(a) Study area and regional diary samples': '(a) 研究区与区域日志样本',
    '(b) Shelby County within the Memphis MSA': '(b) Shelby County 在孟菲斯都市区中的位置',
    'ARKANSAS': '阿肯色州', 'MISSISSIPPI': '密西西比州', 'TENNESSEE': '田纳西州',
    'East South Central division (2,739 diaries)': '东南中部分区（2,739 份日志）',
    'Other Census South states (South total: 14,854 diaries)': '南部大区其他州（南部合计 14,854 份日志）',
    'Other Memphis MSA counties (local diaries: 176)': '孟菲斯都市区其他县（本地日志 176 份）',
    'Shelby County (study area; 919,173 residents)': 'Shelby County（研究区；919,173 人）',
    'Shelby County, TN': 'Shelby County（田纳西州）',
    'Study area (Shelby County)': '研究区（Shelby County）',
    'km': 'km',
    # ---- Fig3 故障机理
    '(a) Cooling-water basin level': '(a) 冷却水池水位',
    '(b) Output of the affected unit and ramp-up of the other units': '(b) 故障机组出力与其余机组爬坡',
    '(c) Unserved power (ENS 62.3 MWh)': '(c) 缺供功率（ENS 62.3 MWh）',
    '(d) Residents without power by activity (warning at 19:00)': '(d) 停电居民按活动构成（19:00 预警）',
    'Asleep / no active appliance': '睡眠/未用电器',
    'Away from home': '外出',
    'Cooling-water basin level (m)': '冷却水池水位（m）',
    'Minutes after the cooling-water warning': '冷却水预警后时间（min）',
    'Residents aged 15+ without power (10³)': '停电的 15+ 居民（10³ 人）',
    'Unserved power U(t) (MW)': '缺供功率 U(t)（MW）',
    'affected unit (319 MW)': '故障机组（319 MW）',
    'low-water boundary 1.0 m': '低水位边界 1.0 m',
    'other units above 1,115 MW': '其余机组超出 1,115 MW 的出力',
    'peak 319 MW (22.2% of load); 26 min': '峰值 319 MW（占负荷 22.2%），持续 26 min',
    'protection trip\n27.3 min, 1.00 m': '保护跳闸\n27.3 min，1.00 m',
    'warning ($t$ = 0)': '预警（$t$ = 0）',
    'warning level 1.30 m': '预警水位 1.30 m',
    # ---- Fig4 行为曲线
    '% of residents aged 15+': '占 15+ 居民比例（%）',
    '(a) Weekday — behaviour-driven demand': '(a) 工作日：行为驱动用电',
    '(b) Weekend — behaviour-driven demand': '(b) 周末：行为驱动用电',
    '(c) Weekday — share of residents in core activities': '(c) 工作日：从事核心活动的居民比例',
    '(d) Weekend — share of residents in core activities': '(d) 周末：从事核心活动的居民比例',
    '(e) Electricity per household': '(e) 每户日用电量',
    'Clock time (h)': '钟点（h）',
    'Core layer\n(all days)\n11.0 kWh\n(30.3%)': '核心层\n（全周平均）\n11.0 kWh\n（30.3%）',
    'MLGW 2025 residential sales': 'MLGW 2025 年居民售电',
    'Model': '模型',
    'Other background loads': '其他背景负荷',
    'RECS 2020 (calibration target)': 'RECS 2020（校准目标）',
    'Refrigeration': '冰箱冰柜',
    'Space conditioning': '空调与采暖',
    'W per resident aged 15+': '每位 15+ 居民功率（W）',
    'kWh per household per day': '每户每天用电量（kWh）',
    # ---- Fig5 PR 影响
    '$E_{\\mathrm{loss}}$\n(MWh)': '$E_{\\mathrm{loss}}$（MWh）',
    '$H_{\\mathrm{int}}$\n(10³ persons)': '$H_{\\mathrm{int}}$（10³ 人）',
    '$T_{\\mathrm{loss}}$\n(10³ person-h)': '$T_{\\mathrm{loss}}$（10³ 人·h）',
    '% of $T_{\\mathrm{loss}}$': '占 $T_{\\mathrm{loss}}$ 比例（%）',
    '(a) Interrupted activity time': '(a) 被打断的活动时长',
    '(b) People interrupted': '(b) 活动被打断的人数',
    '(c) Forgone activity energy': '(c) 未发生的活动用电',
    '(d) Composition of interrupted activity time': '(d) 被打断活动时长的构成',
    '90% interval': '90% 区间',
    'Clock time of warning (h)': '预警钟点（h）',
    'expected value': '期望值',
    # ---- Fig8 早期预警
    '$H_{\\mathrm{int}}$ (persons, log)': '$H_{\\mathrm{int}}$（人，对数）',
    '(a) Affected unit: trip vs planned shutdown': '(a) 故障机组：跳闸与计划停机',
    '(b) Unserved power': '(b) 缺供功率',
    '(c) Residents interrupted (warning at 19:00)': '(c) 活动被打断的居民（19:00 预警）',
    '(d) People interrupted by warning clock time': '(d) 不同预警钟点下活动被打断的人数',
    '(e) Residual impact after early warning': '(e) 早期预警后的剩余影响',
    '(f) Expected metrics relative to PR': '(f) 各指标期望值相对 PR',
    'PR (passive response)': 'PR（被动响应）',
    'SPD (static, early warning)': 'SPD（静态主动调度，早期预警）',
    'DPD (dynamic, early warning)': 'DPD（动态主动调度，早期预警）',
    'SPD (early warning: static proactive dispatch)': 'SPD（早期预警：静态主动调度）',
    'DPD (early warning: dynamic proactive dispatch)': 'DPD（早期预警：动态主动调度）',
    'Expected value, % of PR (log)': '期望值占 PR 的百分比（对数）',
    'Output of the affected unit (MW)': '故障机组出力（MW）',
    'Residents in an electricity-using\nactivity without power (log)': '用电活动中停电的居民（人，对数）',
    'Residual impact, % of PR (log)': '剩余影响占 PR 的百分比（对数）',
    'Unserved power U(t) (MW, log)': '缺供功率 U(t)（MW，对数）',
    # ---- Fig6 人群
    '(a) PR failure: intensity by group, expected over clock times': '(a) PR 故障：各人群的打断强度（各钟点期望）',
    '(b) PR failure by warning clock time': '(b) 不同预警钟点下的 PR 故障',
    '*Disability that prevents work; very small diary sample; indicative only.': '*残障指妨碍工作的残障；日志样本很少，结果仅供参考。',
    'Age 15–64': '15–64 岁', 'Age 65+': '65 岁及以上',
    'Age 15–44': '15–44 岁', 'Age 45–64': '45–64 岁', 'Men': '男性', 'Women': '女性',
    '(c) Daily core activity time by age and sex': '(c) 不同年龄与性别的每日核心活动时长',
    '(d) Daily activity-triggered electricity by age and sex': '(d) 不同年龄与性别的每日活动触发用电',
    'Core activity time (min per resident per day)': '核心活动时长（min/人·日）',
    'Activity-triggered electricity (kWh per resident per day)': '活动触发用电（kWh/人·日）',
    '(c, d) 25th–75th percentile (white line: median)': '(c, d) 第 25–75 百分位（白线：中位数）',
    '10th–90th percentile': '第 10–90 百分位', 'Weighted mean (value at right)': '加权均值（右侧数值）',
    'Overall mean': '全体均值',
    'Clock time of warning': '预警钟点',
    'Disability*': '残障*',
    'High solitude (alone ≥8 h)': '长时间独处（≥8 h）',
    'Interrupted activity (min per affected person-hour)': '被打断活动（min/受影响人时）',
    'Living alone': '独居', 'Overall': '全体',
    'Ratio to age 15–64 (90% interval)': '与 15–64 岁之比（90% 区间）',
    'min per affected person-hour': 'min/受影响人时',
    'reference': '参照',
    # ---- Fig7 历史对标
    '(a) Outage events in Shelby County, Nov 2014–Dec 2025 (EAGLE-I; marker area ∝ √duration)':
        '(a) Shelby County 停电事件，2014 年 11 月至 2025 年 12 月（EAGLE-I；点面积 ∝ √时长）',
    '(b) Interrupted activity vs customer-hours': '(b) 被打断活动时长与用户小时',
    '(c) People interrupted vs customer-hours': '(c) 活动被打断人数与用户小时',
    'Customer-hours (first 24 h)': '用户小时（前 24 h）',
    'Feb 2022 ice storm': '2022 年 2 月冰暴',
    'Feb 2025, 30-min outage\nwithout weather warning': '2025 年 2 月无天气预警的\n30 min 停电',
    'Interrupted activity, $T_{\\mathrm{loss}}$ (person-hours)': '被打断活动时长 $T_{\\mathrm{loss}}$（人时）',
    'May 2017 storms': '2017 年 5 月风暴',
    'PR: rank 164 of 431 by customer-hours,\nrank 6 by people interrupted':
        'PR：按用户小时在 431 次中排第 164，\n按活动被打断人数排第 6',
    'Peak share of customers out (%)': '停电用户峰值比例（%）',
    'People interrupted, $H_{\\mathrm{int}}$': '活动被打断人数 $H_{\\mathrm{int}}$',
    'Simulated passive-response failure: 22.2% of load for 26 min': '模拟的被动响应故障：缺电占负荷 22.2%，持续 26 min',
    'Winter Storm Elliott, Dec 2022\n(TVA-ordered rotating outages)': '2022 年 12 月冬季风暴 Elliott\n（TVA 指令轮停）',
    'Generation shortfall (rotating outages)': '发电不足（轮停）', 'Heat': '高温',
    'Heavy rain / flood': '暴雨/洪水', 'High wind': '大风', 'No weather warning': '无天气预警',
    'Thunderstorm / tornado': '雷暴/龙卷风', 'Winter storm / cold': '冬季风暴/寒潮',
}

RULES = [
    (r'^Core layer, (weekday|weekend)s \(([\d.]+) kWh\)$',
     lambda g: f"核心层，{'工作日' if g[1] == 'weekday' else '周末'}（{g[2]} kWh）"),
    (r'^Core layer: ([\d.]+) kWh per resident aged 15\+ per day\n\(([\d.]+) kWh per household\)$',
     lambda g: f'核心层：每位 15+ 居民每天 {g[1]} kWh\n（每户 {g[2]} kWh）'),
    (r'^(.+) \(n = (\d+)\)$', lambda g: f'{tr(g[1])}（n = {g[2]}）' if g[1] in EXACT else None),
    (r'^Historical, (.+) \(n=(\d+)\)$', lambda g: f'历史事件，{g[1]}（n = {g[2]}）'),
    (r'^dotted: ENS ratio (\w+) = ([\d.]+%)$', lambda g: f'点线：{g[1]} 的 ENS 比值 = {g[2]}'),
    (r'^(PR|SPD|DPD): ([\d.]+) MW, (\d+) min$', lambda g: f'{g[1]}：{g[2]} MW，{g[3]} min'),
    (r'^(PR|SPD|DPD): (\$.+\$)$', lambda g: f'{g[1]}：{g[2]}'),
]

MISSING = set()


EXACT.update({
    'SPD (static proactive dispatch, early warning)': 'SPD（预警后单次优化）',
    'DPD (dynamic proactive dispatch, early warning)': 'DPD（预警后滚动重优化）',
    'SPD (static active dispatch, early warning)': 'SPD（预警后单次优化）',
    'DPD (dynamic active dispatch, early warning)': 'DPD（预警后滚动重优化）',
    'SPD（静态主动调度，早期预警）': 'SPD（预警后单次优化）',
    'DPD（动态主动调度，早期预警）': 'DPD（预警后滚动重优化）',
})

def tr(s):
    if s in EXACT:
        return EXACT[s]
    for pat, fn in RULES:
        mm = re.match(pat, s, flags=re.S)
        if mm:
            r = fn(mm)
            if r is not None:
                return r
    plain = re.sub(r'\$[^$]*\$', '', s)
    if re.search(r'[A-Za-z]{3,}', plain) and not re.fullmatch(r'[A-Z0-9\s\-–:=*%().,+/]+|Shelby\nCounty', s):
        MISSING.add(s)
    return s


_orig_set_text = Text.set_text


PR_RX = re.compile(r'(?<![A-Za-z])PR(?![A-Za-z])')
MIN_PT = 7.5


def _set_text_cn(self, s):
    if isinstance(s, str) and s.strip():
        s = tr(s)
        s = PR_RX.sub('PRS', s)          # 正文已统一 PRS，图内不得出现 PR
    _orig_set_text(self, s)
    try:                                  # 保证终稿最小字号
        if self.get_fontsize() < MIN_PT:
            self.set_fontsize(MIN_PT)
    except Exception:
        pass


def main():
    spec = importlib.util.spec_from_file_location('figs_en', HERE / '11_paper_figures_en.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    fam = plot_spec.apply()
    print('字体：', fam)
    Text.set_text = _set_text_cn
    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob('*.png'):
        f.unlink()
    m.OUT = OUT
    for fn in ['fig2_study_area', 'fig1', 'fig2', 'fig3', 'fig4', 'fig6', 'fig7', 'fig5']:
        getattr(m, fn)()
    Text.set_text = _orig_set_text
    if MISSING:
        print('未翻译的文字：', sorted(MISSING))
    print('saved to', OUT, sorted(p.name for p in OUT.glob('*.png')))


if __name__ == '__main__':
    main()
