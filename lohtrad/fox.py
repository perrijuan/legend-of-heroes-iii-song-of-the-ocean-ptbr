"""Container FOX: 'FOX\\0', u32 ?, u32 ?, u32 count, depois count*(u32 id, u32 size, u32 ?, u32 offset)."""
import struct


def parse(b):
    assert b[:4] == b'FOX\0', b[:4]
    h1, h2, n = struct.unpack_from('<3I', b, 4)
    ents = []
    for i in range(n):
        eid, size, unk, off = struct.unpack_from('<4I', b, 16 + 16 * i)
        ents.append({'id': eid, 'size': size, 'unk': unk, 'off': off, 'data': b[off:off + size]})
    return (h1, h2), ents


def layout_info(b):
    hdr, ents = parse(b)
    offs = sorted((e['off'], e['size']) for e in ents)
    aligns = set()
    gaps = []
    for (o1, s1), (o2, s2) in zip(offs, offs[1:]):
        gaps.append(o2 - (o1 + s1))
    for o, s in offs:
        for a in (0x800, 0x100, 0x40, 0x20, 0x10, 4):
            if o % a == 0:
                aligns.add(a)
                break
    return hdr, len(ents), offs[0][0] if offs else None, min(aligns) if aligns else None, max(gaps) if gaps else 0, len(b) - (offs[-1][0] + offs[-1][1]) if offs else 0


def build(hdr, ents, align=0x10, first_off=None):
    n = len(ents)
    head = 16 + 16 * n
    pos = first_off if first_off is not None else (head + align - 1) // align * align
    table = bytearray()
    body = bytearray()
    base = pos
    for e in ents:
        pos = (pos + align - 1) // align * align
        pad = pos - (base + len(body))
        body += b'\0' * pad
        table += struct.pack('<4I', e['id'], len(e['data']), e['unk'], pos)
        body += e['data']
        pos += len(e['data'])
    out = bytearray(b'FOX\0' + struct.pack('<3I', hdr[0], hdr[1], n) + table)
    out += b'\0' * (base - len(out))
    out += body
    out += b'\0' * ((-len(out)) % align)
    return bytes(out)
