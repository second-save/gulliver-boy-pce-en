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


COUNTS = 0x2000  # disc offset of the module sector-count table (RAM $267C): module i = sectors i*64+2 ..,
# loaded count = byte i (read by $3BDB/$5801/$5B5A; destination bank chosen by the caller)
MODULE = 0x20000  # a whole 64-sector slot; the chain (record 0 = header) ends with a 00 00 size
# Record format, from the seek routine (bank $6A $90B4, far call 05/01): every record is u16 size + size bytes,
# whatever the mode; a size of 0 ends the chain; the header is record 0, so header entry numbers are 1-based.


def chain_end(d, sector):
    """-> module offset of the chain's 00 00 terminator, or None if the walk doesn't end on one in 64 KiB."""
    res = resources(d, sector, sector * 2048 + MODULE)
    off, mode, cs = res[-1]
    e = off + 2 + cs
    return e - sector * 2048 if d[e:e + 2] == b"\0\0" else None


def lz_listed(d, sector):
    """-> resource indexes the module header lists with mode 1/2: the records known to be LZ (a first byte of
    1 or 2 alone doesn't prove it, see docs/re/README.md)."""
    res = resources(d, sector, sector * 2048 + MODULE)
    return {e[2] - 1 for e in header(d, sector) if 0 < e[2] <= len(res) and res[e[2] - 1][1] in (1, 2)}


def lz_likely(d, sector):
    """-> unlisted mode 1/2 resource indexes whose stream decodes to its exact end, best recompression saving
    first. shortcut: decoding cleanly is evidence, not proof, that the game reads them as LZ; used only to make
    a module fit (build.py), and each one is listed in the build output."""
    res = resources(d, sector, sector * 2048 + MODULE)
    out = []
    for k, (off, mode, cs) in enumerate(res):
        if mode not in (1, 2) or k in lz_listed(d, sector):
            continue
        try:
            data, over = lz.decompress(d, off + 3, off + 2 + cs, rings=mode)
        except Exception:  # noqa: BLE001 - not a valid stream
            continue
        if not over and (save := cs - 1 - len(lz.compress(data, mode))) > 0:
            out.append((save, k))
    return [k for _, k in sorted(out, reverse=True)]


def rewrite_module(iso, sector, new, grow=None, max_count=None, squeeze=()):
    """Rebuild the chain of module `sector` in `iso` (bytearray) with {resource index: decoded data} replaced.
    Later resources shift. The chain must fit the module's loaded sector count (table at COUNTS); with
    `max_count` the count may be raised up to that value (how much RAM follows each module's destination bank
    is not known yet, so callers choose). `grow` = {index: extra bytes} pads a stream on purpose (tests).
    `squeeze` = indexes of unchanged LZ records to recompress when that is smaller (lz_listed gives safe ones).
    Returns the bytes left in the loaded sectors."""
    o = sector * 2048
    end = chain_end(iso, sector)
    assert end is not None, f"module {sector:#x}: chain does not end with 00 00"
    n = iso[o] | iso[o + 1] << 8
    out = bytearray(iso[o:o + n + 2])
    for k, (off, mode, cs) in enumerate(resources(iso, sector, o + MODULE)):
        if k in new:
            raw = lz.compress(new[k], mode)
            if grow and k in grow:
                raw = lz.compress(new[k], mode, target=len(raw) + grow[k])
            out += (len(raw) + 1).to_bytes(2, "little") + bytes([mode]) + raw
        elif k in squeeze and len(raw := lz.compress(decode(iso, off, mode, cs), mode)) < cs - 1:
            out += (len(raw) + 1).to_bytes(2, "little") + bytes([mode]) + raw
        else:
            out += iso[off:off + 2 + cs]
    out += b"\0\0"
    need = -(-len(out) // 2048)
    if sector < 0x4002 and (sector - 2) % 64 == 0:  # 256-entry count table covers the 64-sector slots
        ci = COUNTS + (sector - 2) // 64
        if need > iso[ci]:
            assert max_count and need <= max_count, f"module {sector:#x} needs {need} sectors, loads {iso[ci]}"
            iso[ci] = need
        free = iso[ci] * 2048 - len(out)
    else:  # loaded by other code (battle modules from 0x4002): stay inside the sectors the chain used
        free = -(-(end + 2) // 2048) * 2048 - len(out)
        assert free >= 0, f"module {sector:#x} (no count entry) grows past its last sector by {-free} bytes"
    iso[o:o + len(out)] = out
    iso[o + len(out):o + max(end + 2, len(out))] = bytes(max(end + 2, len(out)) - len(out))
    return free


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
