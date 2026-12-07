"""rammap.py DUMPDIR [ISO]: which disc sectors sit in which RAM 2 KiB block (CD RAM = banks 80-87, card RAM = 68-7F)."""
import sys
from pathlib import Path

d = Path(sys.argv[1])
iso = open(sys.argv[2] if len(sys.argv) > 2 else "work/t02.iso", "rb").read()
idx = {}
for s in range(len(iso) // 2048):
    idx.setdefault(iso[s * 2048:s * 2048 + 2048], s)
for name, bank0 in (("pceCdromRam.bin", 0x80), ("pceCardRam.bin", 0x68)):
    ram = (d / name).read_bytes()
    runs = []
    for k in range(len(ram) // 2048):
        blk = ram[k * 2048:k * 2048 + 2048]
        s = idx.get(blk) if blk.count(blk[0]) != 2048 else None
        if runs and s is not None and runs[-1][2] is not None and s == runs[-1][2] + runs[-1][1] and runs[-1][0] + runs[-1][1] == k:
            runs[-1][1] += 1
        else:
            runs.append([k, 1, s])
    for k, cnt, s in runs:
        addr = bank0 * 0x2000 + k * 2048
        print(f"{name[3:-7]:9} bank {addr >> 13:02X}+{addr & 0x1fff:04X} x{cnt:3}  ->", f"sector {s:#07x}" if s is not None else "-")
