"""Gulliver Boy (PC Engine CD) disc layout: modules and their resources. See docs/re/README.md.

usage: gbdisc.py ls [ISO]           list every module and resource
       gbdisc.py dump MOD IDX [ISO]  write the decoded resource to stdout

A module starts on a sector holding: u16 header length, then 3-byte entries (id, ?, resource number), ending
in FF FF. Resources follow back to back: u16 csize (counts the mode byte and the stream), u8 mode, stream.
Mode 1 = LZ (one ring), mode 2 = LZ (two interleaved rings); other modes are not decoded yet."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import lz  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "work/t02.iso"


def load(path=ISO):
    return Path(path).read_bytes()


def modules(d):
    """-> sector numbers of every module header."""
    out = []
    for s in range(len(d) // 2048):
        o = s * 2048
        n = d[o] | d[o + 1] << 8
        if 5 <= n <= 0x400 and (n - 2) % 3 == 0 and d[o + n:o + n + 2] == b"\xff\xff":
            out.append(s)
    return out


def header(d, sector):
    o = sector * 2048
    n = d[o] | d[o + 1] << 8
    return [tuple(d[o + 2 + 3 * i:o + 5 + 3 * i]) for i in range((n - 2) // 3)]


def resources(d, sector, limit=None):
    """-> list of (offset in disc, mode, csize): the chain after the header, up to `limit` (a disc offset,
    default the module's 64-sector slot) or a csize of 0 / FFFF. The header lists fewer entries than the chain
    holds (classroom module 0x7C2: 4 entries, 7+ resources)."""
    o = sector * 2048
    n = d[o] | d[o + 1] << 8
    p = o + n + 2
    end = limit or o + 64 * 2048
    out = []
    while p + 3 <= end:
        cs = d[p] | d[p + 1] << 8
        if cs in (0, 0xFFFF) or p + 2 + cs > end:
            break
        out.append((p, d[p + 2], cs))
        p += 2 + cs
    return out


def decode(d, off, mode, cs):
    if mode not in (1, 2):
        return None
    out, over = lz.decompress(d, off + 3, off + 2 + cs, rings=mode)
    assert over == 0, f"stream at {off:#x} overran by {over}"
    return out


def replace(iso, off, mode, cs, data):
    """Write `data` as the resource at disc offset `off` (bytearray iso), in place, with a stream of exactly the
    old length (padding after the stream crashed the game: it reads the chain without seeking).
    Returns the bytes the plain compressor would have saved.
    shortcut: no growth; moving the rest of the chain needs the module layout (see docs/status.md)."""
    spare = cs - 1 - len(lz.compress(data, mode))
    raw = lz.compress(data, mode, target=cs - 1)
    iso[off + 3:off + 2 + cs] = raw
    back, over = lz.decompress(iso, off + 3, off + 2 + cs, mode, size=len(data))
    assert back == bytes(data) and over == 0, over
    return spare


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "ls":
        d = load(a[1] if len(a) > 1 else ISO)
        mods = modules(d)
        for s, nxt in zip(mods, mods[1:] + [len(d) // 2048]):
            res = resources(d, s, nxt * 2048)
            print(f"{s:#07x} {len(res):3} res  modes", " ".join(str(m) for _, m, _ in res))
    elif a[0] == "dump":
        d = load(a[3] if len(a) > 3 else ISO)
        off, mode, cs = resources(d, int(a[1], 0))[int(a[2])]
        sys.stdout.buffer.write(decode(d, off, mode, cs))
