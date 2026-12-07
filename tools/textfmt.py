#!/usr/bin/env python3
"""Gulliver Boy text codec, copied from the Saturn repo (~/develop/gulliver-sat/docs/re/script.md).
PC Engine differences: a line break is a bare 'n' (no 00 after it), pages have no 00 terminator and the bank
format is survey.parse_bank / bank_bytes (build_messages / parse_messages below are the Saturn's, unused).

Saturn notes:

Message chunk (decompressed): messages back to back, then 00 00.
  message = u8 page count, then per page: u8 len (counts the page bytes INCLUDING the 00 terminator), bytes, 00.
Inside a page: byte >= 0x80 = 2-byte Shift-JIS; 'a'..'z' and '{' = control code + fixed number of argument bytes
(ARGS); other bytes < 0x80 = half-width ASCII glyphs. 'n' is always followed by 00 in message chunks.

Tag text: Shift-JIS decoded as cp932; "\n" = 'n' 00 (line break); "{P}" = page break (message text only);
"{n}" = bare 'n'; "{c4}" = code + its argument bytes; "{#123}" = the '{' code (sound effect 123);
"{$xx}" / "{$xxxx}" = raw bytes that have no other spelling."""
import re

ARGS = {**dict.fromkeys('dehilnoqru', 0), **dict.fromkeys('abckptv', 1),
        **dict.fromkeys('fgjswxyz', 2), 'm': 4, '{': 3}
MAX_PAGE = 254          # page bytes without the terminator (len byte is u8 and counts the 00)
MAX_CHUNK = 0x4000      # 'MESDEC OVER' if a decompressed message chunk is larger (1ST_READ 0x060180F4)


def decode(b, page_breaks=False):
    """bytes of one page / string (no terminator) -> tag text."""
    out, i = [], 0
    while i < len(b):
        c = b[i]
        if c >= 0x80:
            pair = b[i:i + 2]
            try:
                t = pair.decode('cp932')
                ok = len(pair) == 2 and len(t) == 1 and t.encode('cp932') == pair and t not in '{}\n'
            except UnicodeError:
                ok = False
            out.append(t if ok else '{$%s}' % pair.hex())
            i += 2
        elif c == 0x6E and i + 1 < len(b) and b[i + 1] == 0:
            out.append('\n'); i += 2
        elif 0x61 <= c <= 0x7B:
            a = b[i + 1:i + 1 + ARGS[chr(c)]]
            i += 1 + len(a)
            if len(a) == ARGS[chr(c)] and all(0x20 <= x < 0x7B and x != 0x7D for x in a):
                out.append('{%s%s}' % ('#' if c == 0x7B else chr(c), a.decode()))
            else:
                out.append('{$%s}' % b[i - 1 - len(a):i].hex())
        elif 0x20 <= c <= 0x60:
            out.append(chr(c)); i += 1
        else:
            out.append('{$%02x}' % c); i += 1
    return ''.join(out)


def sjis(s):
    """default plain-run encoder; refuses ASCII bytes the game would read as codes."""
    bad = [ch for ch in s if ch < ' ' or 'a' <= ch <= '\x7f']
    if bad:
        raise ValueError(f'{bad[0]!r} is a control code byte; write it as a tag: {s!r}')
    return s.encode('cp932')


TAG = re.compile(r'\{([^{}]*)\}|\n')


def encode(text, plain=None):
    """tag text -> bytes. plain(str)->bytes encodes runs of ordinary text (default cp932)."""
    plain = plain or sjis
    out, pos = bytearray(), 0
    for m in TAG.finditer(text):
        if m.start() > pos:
            out += plain(text[pos:m.start()])
        pos = m.end()
        t = m.group(1)
        if t is None:
            out += b'n'  # PCE: bare n (Saturn: n 00)
        elif t.startswith('$'):
            out += bytes.fromhex(t[1:])
        elif t[:1] == '#' and len(t) == 4:
            out += b'{' + t[1:].encode()
        elif t[:1] in ARGS and t[:1] != '{' and len(t) == 1 + ARGS[t[0]]:
            out += t.encode('ascii')
        else:
            raise ValueError(f'bad tag {{{t}}} in {text!r}')
    if pos < len(text):
        out += plain(text[pos:])
    return bytes(out)


def parse_messages(b):
    """decompressed chunk -> list of messages (list of page bytes without terminator), or None if not a
    message chunk (must parse exactly and end with 00 00)."""
    i, msgs = 0, []
    while i < len(b) and b[i]:
        n, i, pages = b[i], i + 1, []
        for _ in range(n):
            if i >= len(b):
                return None
            l = b[i]
            if l == 0 or i + l >= len(b) or b[i + l] != 0:
                return None
            pages.append(b[i + 1:i + l]); i += 1 + l
        msgs.append(pages)
    return msgs if msgs and b[i:] == b'\0\0' else None


def build_messages(msgs):
    out = bytearray()
    for pages in msgs:
        assert 0 < len(pages) < 256, 'page count'
        out.append(len(pages))
        for p in pages:
            assert len(p) <= MAX_PAGE, f'page too long ({len(p)} > {MAX_PAGE} bytes)'
            out += bytes((len(p) + 1,)) + p + b'\0'
    out += b'\0\0'
    assert len(out) <= MAX_CHUNK, f'message chunk too big ({len(out):#x} > {MAX_CHUNK:#x})'
    return bytes(out)


def msg_to_text(pages):
    return '{P}'.join(decode(p) for p in pages)


def text_to_msg(text, plain=None):
    return [encode(p, plain) for p in text.split('{P}')]


if __name__ == '__main__':
    for s in ['よう！{P}ガリバー！\nどう{z00}{o}{c4}はい{i}', '{a0}は{#048}{n}{$7c}A B']:
        assert msg_to_text(text_to_msg(s)) == s, s
    print('ok')
