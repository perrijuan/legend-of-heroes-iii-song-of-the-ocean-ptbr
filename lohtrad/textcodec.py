"""Codifica texto PT-BR para os bytes do jogo (ASCII + SJIS + acentos remapeados em 0xA1..)."""


from .font_ptbr import MAPA

TROCAS = {
    '\u2026': '\x81\x63',  # reticencias -> SJIS (ja usado no original)
    '\u201c': '"', '\u201d': '"', '\u2018': "'", '\u2019': "'", '\u2014': '-', '\u2013': '-',
    '\u00a0': ' ', 'ü': 'u', 'Ü': 'U', 'è': 'e', 'ì': 'i', 'ò': 'o', 'ù': 'u', 'ñ': 'n',
    'ë': 'e', 'ï': 'i', 'ö': 'o', 'ä': 'a', 'å': 'a', 'È': 'E', 'Ò': 'O', 'Ù': 'U', 'Ì': 'I',
    'º': 'o', 'ª': 'a', '°': 'o',
}


def encode(s):
    """s: str (texto traduzido). Sequencias \\xNN (bytes originais SJIS escapados) sao preservadas."""
    out = bytearray()
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == '\\' and s[i + 1:i + 2] == 'x' and i + 4 <= len(s):
            out.append(int(s[i + 2:i + 4], 16))
            i += 4
            continue
        if ch in MAPA:
            out += MAPA[ch]
        elif ch in TROCAS:
            out += TROCAS[ch].encode('latin-1')
        elif ord(ch) < 0x80:
            out.append(ord(ch))
        else:
            raise ValueError(f'caractere sem mapeamento: {ch!r} (U+{ord(ch):04X}) em {s!r}')
        i += 1
    return bytes(out)


def decode_orig(b):
    """bytes originais -> str editavel (bytes >= 0x80 viram \\xNN para round-trip)."""
    return ''.join(chr(c) if c < 0x80 else f'\\x{c:02x}' for c in b)
