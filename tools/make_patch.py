#!/usr/bin/env python3
"""xdelta3 patch for the data track (Track 02; every other track is unchanged), re-applied and verified, then the
release zip (patch + README.txt from docs/release_readme.txt with the hashes filled in).
usage: make_patch.py  ->  build/release/Gulliver Boy EN (Track 02).xdelta, hashes.txt, Gulliver_Boy_PCE_EN_vX.zip
Run tools/build.py first. Nothing here is published."""
import hashlib
import os
import subprocess
import zipfile
import zlib
from pathlib import Path

VERSION = "1.0.1"
ROOT = Path(__file__).resolve().parents[1]
NAME = "Kuusou Kagaku Sekai Gulliver Boy (Japan) (Rev 3) (Track 02).bin"
ORIG = ROOT / "Kso-Kagaku-Sekai-Gulliver-Boy_TurboGrafx-CD_JA_Rev-3" / NAME
NEW = ROOT / "build/en" / NAME
PATCH = "Gulliver Boy EN (Track 02).xdelta"


def hashes(p):
    """(size, crc32, md5, sha1)"""
    c, m, h = 0, hashlib.md5(), hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            c = zlib.crc32(b, c)
            m.update(b)
            h.update(b)
    return os.path.getsize(p), f"{c:08x}", m.hexdigest(), h.hexdigest()


def describe(label, p, name=None):
    size, crc, md5, sha = hashes(p)
    return f"{label}\n  {name or p.name}\n  size {size:,} bytes  CRC32 {crc}\n  MD5 {md5}\n  SHA-1 {sha}"


def main():
    out = ROOT / "build/release"
    out.mkdir(parents=True, exist_ok=True)
    patch = out / PATCH
    subprocess.run(["xdelta3", "-e", "-9", "-B", str(1 << 30), "-f", "-s", ORIG, NEW, patch], check=True)
    check = out / "verify.bin"
    subprocess.run(["xdelta3", "-d", "-B", str(1 << 30), "-f", "-s", ORIG, patch, check], check=True)
    assert hashes(check) == hashes(NEW), "re-applied patch differs from the build"
    check.unlink()
    text = describe("Track 02, original (Redump):", ORIG) + "\n\n" + describe("Track 02, patched:", NEW) + "\n"
    (out / "hashes.txt").write_text(text)
    readme = (ROOT / "docs/release_readme.txt").read_text(encoding="utf-8")
    readme = readme.replace("{version}", VERSION).replace("{hashes}", text.rstrip())
    assert "{" not in readme, "unfilled placeholder in docs/release_readme.txt"
    zpath = out / f"Gulliver_Boy_PCE_EN_v{VERSION}.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_STORED) as z:  # xdelta is already compressed
        z.writestr("README.txt", readme.replace("\n", "\r\n"))
        z.write(patch, PATCH)
    print(text)
    print(zpath, f"{zpath.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
