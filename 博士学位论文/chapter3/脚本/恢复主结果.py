#!/usr/bin/env python3
"""Restore the original selected-run JSON file from its lossless XZ archive."""
import hashlib, lzma
from pathlib import Path
R = Path(__file__).resolve().parents[1]
items = {
 '结果/IEEE30_DCOPF/ieee30_selected_run.json': 'ac473269f0b6df4280b6ae20ec5fb5d5887df081c3262026075e590bd6a4c330',
}
for name, expected in items.items():
 p = R / name; archive = p.with_name(p.name + '.xz')
 if p.exists():
  if hashlib.sha256(p.read_bytes()).hexdigest() != expected: raise RuntimeError(f'Existing file differs; not overwritten: {p}')
  print('Already restored:', p); continue
 raw = lzma.decompress(archive.read_bytes())
 if hashlib.sha256(raw).hexdigest() != expected: raise RuntimeError(f'Archive checksum mismatch: {archive}')
 p.write_bytes(raw); print('Restored:', p)
