"""fmv_align.py: Saturn movie subtitles -> PC Engine movie frames (offline, needs numpy and ffmpeg).

The PCE movies are the Saturn's in disc order (HuVideo movie i = Saturn G{i+1:02d}), some with cuts and a slight
drift. Each Saturn cue (~/develop/gulliver-sat/text/fmv/Gxx.json) is placed by matching pictures: 24x14 grey
thumbnails of the Saturn movie (centre-cropped to the PCE's 192:112) against the PCE frames' per-tile mean
brightness, over the cue +/- 1 s, for every offset within +/- 15 s (loudness envelopes alone misplace cues under
music). Writes text/fmv/Gxx.json: [{"start": frame, "end": frame, "en": ..., "score": ..., "sat": [s, e]}].

usage: python fmv_align.py [Gxx ...]   (default: every Saturn movie with cues)"""
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import huvideo  # noqa: E402

SAT = Path.home() / "develop/gulliver-sat"
OUT = ROOT / "text/fmv"
SAT_FPS = 15
SPAN = 15.0  # seconds searched either way
STEP = 0.05
GOOD = 0.35  # mean thumbnail correlation trusted on its own


def saturn_movie(name):
    sys.path[:0] = [str(SAT / "tools/fmv"), str(SAT / "tools")]
    cwd = os.getcwd()
    os.chdir(SAT)
    try:
        import build_fmv
        return build_fmv.source(name + ".CPK")
    finally:
        os.chdir(cwd)


def saturn_thumbs(data):
    """-> (n, 14, 24) float grey thumbnails at 15 fps."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-vf", "crop=274:160,scale=24:14:flags=area,format=gray",
                          "-r", str(SAT_FPS), "-f", "rawvideo", "-"], input=data, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, 14, 24).astype(np.float32)


def pce_thumbs(d, sector, frames):
    """-> (frames, 14, 24): mean brightness of each tile (4bpp planes + 16 palettes + palette nibble per tile)."""
    bits = np.unpackbits(np.arange(256, dtype=np.uint8)[:, None], axis=1)  # byte -> 8 pixels, MSB first
    out = np.empty((frames, 14, 24), np.float32)
    for n in range(frames):
        f = np.frombuffer(huvideo.frame(d, sector, n), np.uint8)
        t = f[:huvideo.TILES].reshape(336, 2, 8, 2)  # tile, plane pair, row, plane
        idx = (bits[t[:, 0, :, 0]] | bits[t[:, 0, :, 1]] << 1 | bits[t[:, 1, :, 0]] << 2 | bits[t[:, 1, :, 1]] << 3)
        pal = f[huvideo.TILES:huvideo.TILES + huvideo.PALS].view("<u2").reshape(16, 16)
        luma = ((pal >> 6 & 7) * 0.587 + (pal >> 3 & 7) * 0.299 + (pal & 7) * 0.114) * 255 / 7
        m = f[huvideo.TILES + huvideo.PALS:huvideo.TILES + huvideo.PALS + huvideo.MAP]
        tp = np.stack([m >> 4, m & 15], 1).reshape(336)
        out[n] = luma[tp[:, None, None], idx].mean((1, 2)).reshape(14, 24)
    return out


def norm(x):
    x = x.reshape(len(x), -1)
    x = x - x.mean(1, keepdims=True)
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-6)


def place(P, S, t0, t1):
    """Saturn window [t0, t1) (s) -> (best offset s: PCE time = Saturn time + offset, mean correlation)."""
    ts = np.arange(max(0.0, t0), t1, 1 / SAT_FPS)
    si = np.clip((ts * SAT_FPS).round().astype(int), 0, len(S) - 1)
    best = (-2.0, 0.0)
    for o in np.arange(-SPAN, SPAN + STEP / 2, STEP):
        pi = ((ts + o) / huvideo.VSYNC).round().astype(int)
        ok = (pi >= 0) & (pi < len(P))
        if ok.sum() < len(ts) * 0.8:
            continue
        c = float((P[pi[ok]] * S[si[ok]]).sum(1).mean())
        best = max(best, (c, float(o)))
    return best[1], best[0]


def align(name):
    d = huvideo.ISO.read_bytes()
    sector, frames = huvideo.movies(d)[int(name[1:]) - 1]
    P, S = norm(pce_thumbs(d, sector, frames)), norm(saturn_thumbs(saturn_movie(name)))
    cues = json.loads((SAT / f"text/fmv/{name}.json").read_text())
    found = [place(P, S, c["start"] - 1, c["end"] + 1) for c in cues]
    good = [i for i, (_, sc) in enumerate(found) if sc >= GOOD]
    offs = [o if sc >= GOOD or not good else found[min(good, key=lambda j: abs(j - i))][0]
            for i, (o, sc) in enumerate(found)]  # weak picture match: the offset of the nearest confident cue
    for i in range(len(offs)):  # one cue off from both neighbours by > 0.5 s: theirs (cuts move whole runs)
        nb = sorted(offs[max(0, i - 2):i] + offs[i + 1:i + 3])
        if len(nb) >= 2 and abs(offs[i] - nb[len(nb) // 2]) > 0.5 and abs(nb[0] - nb[-1]) <= 0.5:
            offs[i] = nb[len(nb) // 2]
    out = []
    for c, o, (_, score) in zip(cues, offs, found):
        s, e = (c["start"] + o) / huvideo.VSYNC, (c["end"] + o) / huvideo.VSYNC
        if e <= 0 or s >= frames:
            continue  # cut from the PCE version
        out.append({"start": max(0, round(s)), "end": min(frames, round(e)), "en": c["en"],
                    "score": round(score, 2), "offset": round(o, 2), "sat": [c["start"], c["end"]]})
    return out


def main():
    names = sys.argv[1:] or sorted(p.stem for p in (SAT / "text/fmv").glob("G*.json"))
    OUT.mkdir(exist_ok=True)
    for n in names:
        cues = align(n)
        (OUT / f"{n}.json").write_text(json.dumps(cues, ensure_ascii=False, indent=1) + "\n")
        print(n, len(cues), "cues; offsets", [c["offset"] for c in cues], "scores", [c["score"] for c in cues],
              flush=True)


if __name__ == "__main__":
    main()
