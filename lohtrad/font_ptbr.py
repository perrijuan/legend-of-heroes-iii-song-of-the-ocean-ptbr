"""Gera glifos acentuados PT-BR na fonte, substituindo katakana half-width (0xA1..).
Tambem exporta MAPA (caractere -> byte) usado pelo encoder do texto."""


from . import font

MAPA = {}  # caractere -> bytes no texto
CODIGO = {}  # caractere -> codigo do glifo na fonte (u16 little-endian dos 2 bytes SJIS)
ORDEM = 'áàâãéêíóôõúçÁÀÂÃÉÊÍÓÔÕÚÇ'
# bloco cirilico SJIS 0x8440.. (nunca usado pelo jogo); bytes simples 0xA1-0xDF sao ignorados pelo parser
for i, ch in enumerate(ORDEM):
    lead, trail = 0x84, 0x40 + i
    MAPA[ch] = bytes([lead, trail])
    CODIGO[ch] = (trail << 8) | lead

# acentos desenhados em grade (' '=0 '.'=1 '+'=2 '#'=3), ancorados pelo centro
ACENTOS = {
    'agudo': ['  .##', ' .##.', ' ##. '],
    'grave': ['##.  ', '.##. ', ' .## '],
    'circ': ['  .#.  ', ' .###. ', '.#+ +#.', '#+   +#'],
    'til': [' .##. .#', '##+####+', '#. .##. '],
}
ACENTOS_MAI = {  # versoes de 2 linhas para maiusculas
    'agudo': ['  +##', ' ##+ '],
    'grave': ['##+  ', ' +## '],
    'circ': [' .##. ', '##..##'],
    'til': ['.###.+#', '#+.###.'],
}
VAL = {' ': 0, '.': 1, '+': 2, '#': 3}
BASE_ACENTO = {
    'á': ('a', 'agudo'), 'à': ('a', 'grave'), 'â': ('a', 'circ'), 'ã': ('a', 'til'),
    'é': ('e', 'agudo'), 'ê': ('e', 'circ'), 'í': ('i', 'agudo'), 'ó': ('o', 'agudo'),
    'ô': ('o', 'circ'), 'õ': ('o', 'til'), 'ú': ('u', 'agudo'),
    'Á': ('A', 'agudo'), 'À': ('A', 'grave'), 'Â': ('A', 'circ'), 'Ã': ('A', 'til'),
    'É': ('E', 'agudo'), 'Ê': ('E', 'circ'), 'Í': ('I', 'agudo'), 'Ó': ('O', 'agudo'),
    'Ô': ('O', 'circ'), 'Õ': ('O', 'til'), 'Ú': ('U', 'agudo'),
}


def top_row(rows):
    for y, r in enumerate(rows):
        if any(r):
            return y
    return len(rows)


def stamp(rows, w, pat, y0):
    pw = max(len(s) for s in pat)
    # centro horizontal da tinta da letra
    cols = [x for x in range(w) if any(rows[y][x] for y in range(len(rows)))]
    cx = (cols[0] + cols[-1] + 1) / 2 if cols else w / 2
    x0 = int(round(cx - pw / 2))
    x0 = max(0, min(w - pw, x0)) if pw <= w else 0
    for dy, s in enumerate(pat):
        for dx, c in enumerate(s):
            x, y = x0 + dx, y0 + dy
            if 0 <= x < w and 0 <= y < len(rows) and VAL[c]:
                rows[y][x] = max(rows[y][x], VAL[c])


def make(f, ch):
    if ch in 'çÇ':
        base = 'c' if ch == 'ç' else 'C'
        w, rows = f.glyphs[ord(base)]
        rows = [r[:] for r in rows]
        bottom = max(y for y, r in enumerate(rows) if any(r))
        stamp(rows, w, [' .#. ', '  .#+', ' ##+ '], bottom + 1)
        return w, rows
    base, ac = BASE_ACENTO[ch]
    w, rows = f.glyphs[ord(base)]
    rows = [r[:] for r in rows]
    if base == 'i':  # remove o pingo do i
        t = top_row(rows)
        for y in range(t, t + 3):
            rows[y] = [0] * w
    if base.islower():
        t = top_row(rows)  # topo da letra (x-height ~ linha 4)
        pat = ACENTOS[ac]
        y0 = max(0, t - len(pat) - (0 if ac == 'til' else 0))
        stamp(rows, w, pat, y0)
    else:
        # maiuscula: comprime a letra 2 linhas para abrir espaco ao acento
        t = top_row(rows)
        b = max(y for y, r in enumerate(rows) if any(r))
        h = b - t + 1
        nh = h - 2
        src = [r[:] for r in rows[t:b + 1]]
        while len(src) > nh:  # remove a linha mais parecida com a vizinha (preserva barras horizontais)
            best, bi = None, None
            for i in range(1, len(src) - 1):
                d = sum(abs(a - c) for a, c in zip(src[i], src[i - 1])) + sum(abs(a - c) for a, c in zip(src[i], src[i + 1]))
                if best is None or d < best:
                    best, bi = d, i
            src.pop(bi)
        new = [[0] * w for _ in rows]
        for i in range(nh):
            new[b - nh + 1 + i] = src[i][:]
        pat = ACENTOS_MAI[ac]
        stamp(new, w, pat, max(0, b - nh + 1 - len(pat) - 1))
        rows = new
    return w, rows


def patch_font(f):
    for ch, code in CODIGO.items():
        f.glyphs[code] = make(f, ch)
    return f


