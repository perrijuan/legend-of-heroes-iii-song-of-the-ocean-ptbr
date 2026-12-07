"""Leitura/escrita do formato TYO (textos do Legend of Heroes III PSP)."""
import struct


def parse(b):
    assert b[:4] == b'TYO\0', b[:4]
    n = struct.unpack_from('<I', b, 4)[0]
    offs = struct.unpack_from(f'<{n}I', b, 8)
    out = []
    for o in offs:
        e = b.index(b'\0', o)
        out.append(b[o:e])
    return offs, out


def build(strings):
    """strings: lista de bytes (sem NUL). Strings identicas compartilham offset (como no original)."""
    n = len(strings)
    base = 8 + 4 * n
    pool = bytearray()
    seen = {}
    offs = []
    for s in strings:
        if s not in seen:
            seen[s] = base + len(pool)
            pool += s + b'\0'
        offs.append(seen[s])
    return b'TYO\0' + struct.pack('<I', n) + struct.pack(f'<{n}I', *offs) + bytes(pool)
