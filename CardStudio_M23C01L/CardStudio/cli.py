#!/usr/bin/env python3
"""Headless M19 builder; for reproducible regression checks."""
import argparse,json
from pathlib import Path
from editor_core import build_files
p=argparse.ArgumentParser()
p.add_argument('--rom',type=Path,required=True)
p.add_argument('--project',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
p.add_argument('--bps',type=Path)
a=p.parse_args()
print(json.dumps(build_files(a.rom,a.project,a.out,bps_out=a.bps),ensure_ascii=False,indent=2))
