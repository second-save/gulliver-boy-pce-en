#!/usr/bin/env python3
"""Fit an English message to the game: retime voiced/typed text and word-wrap by pixel width.

retime: Japanese lines carry per-syllable {zNN} (typing delay per character) and {wNN} (pause) codes timed to
the voice. Translators drop them; we give each English page one typing speed so it spans the same total time
as the Japanese page (pauses above 99 per char spill into trailing {w99}s), then restore the page's final speed.
wrap: hard breaks (\\n) are kept; longer lines break at spaces to BOX_WIDTH_PX; a page over LINES_PER_BOX lines
is split into more pages ({P}).  CLI: fit.py "english" "japanese" prints the result."""
import re, sys, os, json, glob, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from en_encode import measure, BOX_WIDTH_PX, LINES_PER_BOX

TOK = re.compile(r'\{[^{}]*\}|\n|[^{\n]')
VAR_PX = 64    # shortcut: {aD} variables reserved at 64 px (≈ "Gulliver" + margin); upgrade with real name widths
ICON_PX = 12

def toks(s):
    return TOK.findall(s)

def timing(page):
    """-> (typed char time, total waits, final z or None, has timing codes)"""
    z, last, ct, wt, any_ = 0, None, 0, 0, False
    for t in toks(page):
        m = re.fullmatch(r'\{([zw])(\d\d)\}', t)
        if m:
            any_ = True
            if m[1] == 'z':
                z = last = int(m[2])
            else:
                wt += int(m[2])
        elif not t.startswith('{') and t != '\n':
            ct += z
    return ct, wt, last, any_

def retime_page(en, jp):
    ct, wt, last, any_ = timing(jp)
    if not any_ or len(re.findall(r'\{z\d\d\}', jp)) <= 2 and not re.search(r'\{w\d\d\}', jp):
        return en  # no voice timing to match (e.g. a lone {z00} before a choice): keep the translator's codes
    en = re.sub(r'\{[zw]\d\d\}', '', en)
    n = sum(1 for t in toks(en) if not t.startswith('{') and t != '\n' and t != ' ') or 1
    total = ct + wt
    k = min(99, total // n)
    rest = total - k * n
    lead = re.match(r'(?:\{[rqb]\d?\})*', en).group(0)
    out = lead + f'{{z{k:02d}}}' + en[len(lead):]
    while rest > 0:
        out += f'{{w{min(99, rest):02d}}}'; rest -= 99
    if last is not None and last != k:
        out += f'{{z{last:02d}}}'
    return out

def width(tokens):
    w = 0
    for t in tokens:
        if t.startswith(('{a', '{#')):  # {aD} variables and {#NNN} item names
            w += VAR_PX
        elif t.startswith('{g'):
            w += ICON_PX
        elif not t.startswith('{'):
            w += measure(t)
    return w

def wrap_line(line):
    """Greedy word wrap of one hard line -> list of lines."""
    words = re.split(r'(?<= )', line)  # keep the trailing space on each word
    lines, cur = [], ''
    for wd in words:
        if cur and width(toks(MARGIN + (cur + wd).rstrip(' '))) > WRAP_PX:
            lines.append(cur.rstrip(' ')); cur = wd
        else:
            cur += wd
    lines.append(cur.rstrip(' ') if lines else cur)
    return lines

WRAP_PX = BOX_WIDTH_PX - 8  # keep the last cell clear for the page-arrow (seen touching "me!" in Ymir)
MARGIN = ' '  # Latin glyphs have no left bearing: without it the text touches the box's left border

def indent(line):
    """Margin after any leading control codes (they keep their position at the line start); {aN} (variable)
    and {gNN} (icon) print text, so the margin goes before them ("{a0}'s" must not become "{a0} 's")."""
    lead = re.match(r'(?:\{(?![ag]\d)[^{}]*\})*', line).group(0)
    rest = line[len(lead):]
    return line if not rest or rest.startswith(' ') else lead + MARGIN + rest

def wrap_page(page):
    lines = []
    for hard in page.split('\n'):
        lines += wrap_line(hard)
    lines = [indent(l) for l in lines]
    pages = [lines[i:i + LINES_PER_BOX] for i in range(0, len(lines), LINES_PER_BOX)]
    return '{P}'.join('\n'.join(p) for p in pages)

BATTLE_CHUNKS = {0, 1, 2, 9, 10, 21, 22}  # battle-message chunks of BM*/D*/V* files (shared 0-2, per-enemy)

@functools.lru_cache(None)
def _multiline_chunks():
    """(file, chunk) pairs with any multi-line Japanese message: event text, not the battle box."""
    out = set()
    for f in glob.glob(os.path.expanduser('~/develop/gulliver-sat/text/*.json')):  # ids are the Saturn's
        for e in json.load(open(f, encoding='utf-8')):
            if isinstance(e, dict) and ('\n' in e['jp'] or '{P}' in e['jp']):
                out.add(tuple(e['id'].split(':')[:2]))
    return out

def battle_box(eid):
    """The one-line battle message box (no wrap, no pages): its Japanese is always a single line."""
    m = re.fullmatch(r'((?:BM|D|V)\w*):(\d+):\d+', eid or '')
    return bool(m) and int(m[2]) in BATTLE_CHUNKS and (m[1], m[2]) not in _multiline_chunks()

def fit(en, jp, eid=None):
    if battle_box(eid):
        return indent(re.sub(r' *(?:\n|\{P\}) *', ' ', en))
    ep, jpp = en.split('{P}'), jp.split('{P}')
    if len(ep) == len(jpp):
        ep = [retime_page(e, j) for e, j in zip(ep, jpp)]
    else:
        ep = [retime_page('{P}'.join(ep), '{P}'.join(jpp).replace('{P}', ''))]
    ep = '{P}'.join(ep).split('{P}')
    if '{z00}{o}' in jp:  # choices must print instantly; translators (and retime) can drop this {z00}
        ep = [p if '{o}' not in p else p.replace('{o}', '{z00}{o}', 1) if '{z00}{o}' not in p else p for p in ep]
    return '{P}'.join(wrap_page(p) for p in '{P}'.join(ep).split('{P}'))

def overflow(text):
    """Lines still wider than the box after wrapping (single words too long), for the checker."""
    return [l for p in text.split('{P}') for l in p.split('\n') if width(toks(l)) > BOX_WIDTH_PX]

if __name__ == '__main__':
    r = fit(sys.argv[1], sys.argv[2])
    print(r)
    assert not overflow(r), overflow(r)
