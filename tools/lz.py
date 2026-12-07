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


def decompress(data, pos, end, rings=1):
    """Decode raw bytes data[pos:end] -> (output, bytes of `end` overrun: 0 when the stream ends exactly)."""
    z = Decoder(data, pos, rings)
    out = bytearray()
    while z.p < end or any(z.copy):
        out.append(z.byte())
    return bytes(out), z.p - end
