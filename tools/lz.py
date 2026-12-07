"""Gulliver Boy (PC Engine CD) LZSS, as read by the game's byte reader $4015 (live code in card RAM).

Single stream (resource mode 1): 256-byte ring cleared to 0, write position starts at 0. Flag byte MSB first,
1 = literal. A reference is one byte of absolute ring offset plus a 4-bit length (+2); the lengths are packed two
per byte, high nibble first, the byte read when the first of the pair is needed. Same codec as Tengai Makyou II's
kernel ($3C8D there, write position $EF).

Dual stream (mode 2): $4015 alternates between two decoders ($41D2: ring $5F00, then $4183: ring $5E00), so even
output bytes come from decoder B and odd bytes from decoder A. Each has its own ring, write position and pending
copy; the raw stream, the flag bits and the length nibbles are shared. For Shift-JIS text, lead bytes and trail
bytes end up in separate rings. Verified: both modes consume exactly the stored compressed size."""


class Decoder:
    def __init__(self, data, pos, rings=1):
        self.d, self.p = data, pos
        self.n = rings
        self.ring = [bytearray(256) for _ in range(rings)]
        self.w = [0] * rings
        self.r = [0] * rings
        self.copy = [0] * rings
        self.nib = None
        self.flags = 0
        self.nbits = 0
        self.k = 0

    def _raw(self):
        b = self.d[self.p]
        self.p += 1
        return b

    def byte(self):
        k = self.k
        self.k = (k + 1) % self.n
        ring = self.ring[k]
        if self.copy[k]:
            b = ring[self.r[k]]
            self.r[k] = (self.r[k] + 1) & 0xFF
            self.copy[k] -= 1
        else:
            if not self.nbits:
                self.flags = self._raw()
                self.nbits = 8
            lit = self.flags & 0x80
            self.flags = (self.flags << 1) & 0xFF
            self.nbits -= 1
            if lit:
                b = self._raw()
            else:
                self.r[k] = self._raw()
                if self.nib is None:
                    self.nib = self._raw()
                    n = self.nib >> 4
                else:
                    n = self.nib & 0x0F
                    self.nib = None
                b = ring[self.r[k]]
                self.r[k] = (self.r[k] + 1) & 0xFF
                self.copy[k] = n + 1
        ring[self.w[k]] = b
        self.w[k] = (self.w[k] + 1) & 0xFF
        return b


def decompress(data, pos, end, rings=1, size=None):
    """Decode raw bytes data[pos:end] -> (output, bytes of `end` overrun: 0 when the stream ends exactly).
    With `size`, decode exactly that many bytes. Original streams often end with a copy still pending (the game
    reads as many bytes as its data says), so without `size` the pending copies are flushed."""
    z = Decoder(data, pos, rings)
    out = bytearray()
    if size is not None:
        while len(out) < size:
            out.append(z.byte())
        return bytes(out), z.p - end
    while z.p < end or z.copy[z.k]:
        out.append(z.byte())
    return bytes(out), z.p - end


def _tokens(data):
    """Optimal LZ parse of one ring's byte sequence -> [(None, byte) | (ring_offset, length)].
    The ring starts zeroed with write position 0, so out[i] sits in slot i & 0xFF and 'positions' before 0 read
    as zero bytes; a copy may overlap the bytes it writes (distance 1..256)."""
    n = len(data)
    at = lambda j: data[j] if j >= 0 else 0  # noqa: E731
    heads = {}
    toks = []
    maxl = [0] * n
    maxj = [0] * n
    i = 0
    while i < n:
        best_l, best_j = 1, 0
        lim = min(17, n - i)
        if lim >= 2:
            cands = heads.get(data[i:i + 2], [])
            # no references into never-written ring slots: the game's ring is not cleared between resources
            cand_set = [j for j in reversed(cands) if i - j <= 256]
            for j in cand_set:
                l = 0
                while l < lim and data[i + l] == at(j + l):
                    l += 1
                if l > best_l:
                    best_l, best_j = l, j
                    if l == lim:
                        break
        maxl[i], maxj[i] = (best_l, best_j) if best_l >= 2 else (0, 0)
        if i + 1 < n:
            lst = heads.setdefault(data[i:i + 2], [])
            lst.append(i)
            if len(lst) > 64:
                del lst[0]
        i += 1
    # optimal parse: a literal costs 9 bits (flag + byte), a reference 13 (flag + offset + length nibble)
    INF = 1 << 60
    cost = [INF] * (n + 1)
    choice = [0] * (n + 1)
    cost[n] = 0
    for i in range(n - 1, -1, -1):
        cost[i] = cost[i + 1] + 9
        choice[i] = 1
        for ln in range(2, maxl[i] + 1):
            c = cost[i + ln] + 13
            if c < cost[i]:
                cost[i], choice[i] = c, ln
    i = 0
    while i < n:
        if choice[i] == 1:
            toks.append((None, data[i]))
            i += 1
        else:
            toks.append((maxj[i] & 0xFF, choice[i]))
            i += choice[i]
    return toks


def compress(data, rings=1, target=None):
    """-> raw stream that `Decoder(stream, 0, rings)` turns back into `data` (exactly len(data) bytes).
    With `target`, the stream is exactly that long (matches are split into literals until it is); the game reads
    the resource chain without seeking, so a resource rewritten in place must keep its stream length."""
    data = bytes(data)
    subs = [_tokens(data[k::rings]) for k in range(rings)]
    raw = _encode(data, subs, rings)
    if target is None or len(raw) == target:
        return raw
    assert len(raw) < target, f"stream {len(raw)} > target {target}"
    # Lengthen by weakening references (shorten by one + a literal, or all literals) until the length is exact.
    # Byte counts move in steps that depend on flag/nibble packing, so retry in other orders when stuck.
    import random
    rng = random.Random(0)
    base = [list(s) for s in subs]
    for attempt in range(40):
        subs = [list(s) for s in base]
        cur = len(raw) if attempt == 0 else len(_encode(data, subs, rings))
        while cur < target:
            refs = [(k, t) for k in range(rings) for t, (o, _) in enumerate(subs[k]) if o is not None]
            if attempt:
                rng.shuffle(refs)
            else:
                refs.reverse()
            for k, t in refs:
                off, ln = subs[k][t]
                pos = sum(1 if o is None else l for o, l in subs[k][:t])
                sub = data[k::rings]
                for repl in ([(off, ln - 1), (None, sub[pos + ln - 1])] if ln > 2 else None,
                             [(None, sub[pos + i]) for i in range(ln)]):
                    if repl is None:
                        continue
                    trial = subs[k][:t] + repl + subs[k][t + 1:]
                    others = subs[:k] + [trial] + subs[k + 1:]
                    n2 = len(_encode(data, others, rings))
                    if n2 <= target:
                        subs, cur = others, n2
                        break
                else:
                    continue
                break
            else:
                break  # stuck: try another order
        if cur == target:
            return _encode(data, subs, rings)
    raise ValueError(f"cannot reach target {target} (at {len(raw)})")


def _encode(data, subs, rings):
    idx = [0] * rings
    pend = [0] * rings
    out = bytearray()
    flag_at, nbits = None, 8
    nib_at = None
    for t in range(len(data)):
        k = t % rings
        if pend[k]:
            pend[k] -= 1
            continue
        tok = subs[k][idx[k]]
        idx[k] += 1
        if nbits == 8:
            flag_at, nbits = len(out), 0
            out.append(0)
        if tok[0] is None:
            out[flag_at] |= 0x80 >> nbits
            out.append(tok[1])
        else:
            off, ln = tok
            out.append(off)
            if nib_at is None:
                nib_at = len(out)
                out.append((ln - 2) << 4)
            else:
                out[nib_at] |= ln - 2
                nib_at = None
            pend[k] = ln - 1
        nbits += 1
    return bytes(out)
