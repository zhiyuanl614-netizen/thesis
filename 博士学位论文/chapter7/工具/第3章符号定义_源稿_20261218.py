#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
第3章（S3-②）：为 5 处缺「式中」符号定义的公式补首次出现定义

第3章 19 个公式均已编号（3-1…3-19）且与附录编号体系一致，但下列 5 个公式的符号
未在首次出现处给出定义（部分符号直到 3.3.4／3.5.3 才定义）：

  (3-1)  V、Q_makeup、E、B、D        —— E/B/D 的定义原在式（3-6）
  (3-10) f_PB、p_ref、Δp
  (3-13) P_i,k、D_n、s_n,k、f_l,k
  (3-17) y、ŷ、Y、s、s̃
  (3-19) n_tel（n_crit 已在 3.5.3 后定义，n_tel 始终未定义）

补充方式：在该公式首个说明段内插入一句「式中，……」，不改动任何既有表述与数值。

用法：
    python 第3章符号定义_源稿_20261218.py            # 干跑
    python 第3章符号定义_源稿_20261218.py --write    # 落盘（先备份）
"""
import glob, shutil, sys, datetime
from pathlib import Path
from docx import Document

ROOT = Path(__file__).resolve().parents[2]
SRC = next(p for p in (ROOT / 'chapter3' / '手稿').glob('第3章*.docx') if '补充' not in p.name)
WRITE = '--write' in sys.argv
BACKUP = ROOT / 'chapter3' / '手稿' / f'同步前备份_第3章符号定义_{datetime.date.today():%Y%m%d}'

PATCHES = [
    ('式(3-1) V/Q_makeup/E/B/D',
     '本章场景在 t₀ = 0 后令补水流量为零。',
     '本章场景在 t₀ = 0 后令补水流量为零。式中，V 为集水池蓄水量（m³），Q_makeup 为外来补水流量，'
     'E、B、D 分别为蒸发、排污与飘滴损失流量，其计算见式（3-6）。'),

    ('式(3-10) f_PB/p_ref/Δp',
     '式（3-10）的 P_avail 是按额定容量计算的热力出力上限',
     '式中，f_PB 为背压修正系数，p_ref 为参考背压（kPa(a)），Δp = p_b − p_ref 为背压相对参考值的偏差（kPa）。'
     '式（3-10）的 P_avail 是按额定容量计算的热力出力上限'),

    ('式(3-13) P_i,k/D_n/s_n,k/f_l,k',
     '式中，𝒢_n 为接于节点 n 的机组集合',
     '式中，P_i,k 为机组 i 在时段 k 的有功出力，D_n 为节点 n 的有功负荷，s_n,k 为节点 n 在时段 k 的切负荷量，'
     'f_l,k 为支路 l 的有功潮流，𝒢_n 为接于节点 n 的机组集合'),

    ('式(3-17) y/ŷ/Y/s/s̃',
     '式（3-17）给出已配置量的理想呈现关系',
     '式中，y(t) 为物理量，ŷ(t) 为其实时呈现值，Y 为已配置遥测的物理量集合；s(t) 与 s̃(t) 分别为离散事件的'
     '物理记录与呈现记录。式（3-17）给出已配置量的理想呈现关系'),

    ('式(3-19) n_tel',
     '式中，n_crit 为本文指定的七类关键量总数：',
     '式中，n_tel 为已配置遥测的关键量类别数，n_crit 为本文指定的七类关键量总数：'),
]


def patch_para(p, old, new):
    """优先在单个 run 内替换，保持同段其余 run（含引注、斜体）不动。"""
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new, 1)
            return 'run'
    if old in p.text:                                  # 跨 run：整段重写（保留首 run 格式）
        txt = p.text.replace(old, new, 1)
        p.runs[0].text = txt
        for r in p.runs[1:]:
            r._r.getparent().remove(r._r)
        return 'para'
    return None


def main():
    doc = Document(SRC)
    log = []
    for name, old, new in PATCHES:
        hits = [p for p in doc.paragraphs if old in p.text]
        if not hits:
            log.append(('×', f'{name}：未找到锚点 {old[:22]!r}'))
            continue
        p = hits[0]
        if new in p.text:
            log.append(('=', f'{name}：已存在，跳过'))
            continue
        how = patch_para(p, old, new)
        log.append(('✓' if how else '×', f'{name}：{how or "未改写"}' + f'（+{len(new) - len(old)} 字）'))

    print(f'源稿：{SRC.relative_to(ROOT)}')
    for f, m in log:
        print(f'  [{f}] {m}')
    if not WRITE:
        print('\n（干跑：未落盘。加 --write 落盘。）')
        return
    BACKUP.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC, BACKUP / SRC.name)
    doc.save(SRC)
    print(f'\n已落盘：{SRC.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
