"""Fonte do Legend of Heroes III PSP (g07/0000.gvf), conforme a rotina de lookup em 0x08877B0C.

Layout:
  0x00 'GVF\\0' | 0x04 u32 | 0x08 u8 | 0x09 u8 | 0x0A u8 altura | 0x0B u8
  0x0C  u32 T[8192]   (indice = code >> 3; 0xFFFFFFFF = bloco vazio)
  0x800C dados: bloco = u8 mascara (bit k => code (base|k) existe) + glifos em ordem
         glifo = u8 largura + ceil(largura*altura*2/8) bytes, 2bpp, pixels em sequencia LSB-first
"""
import struct

DATA = 0x800C


class Font:
    def __init__(self, b):
        assert b[:4] == b'GVF\0'
        self.head = bytearray(b[:0x0C])
        self.h = b[0x0A]
        self.glyphs = {}  # code -> (w, [[px]*w]*h)
        tab = struct.unpack_from('<8192I', b, 0x0C)
        for blk, off in enumerate(tab):
            if off == 0xFFFFFFFF:
                continue
            p = DATA + off
            mask = b[p]
            p += 1
            for k in range(8):
                if not (mask >> k) & 1:
                    continue
                w = b[p]
                n = (w * self.h * 2 + 7) // 8
                data = b[p + 1:p + 1 + n]
                self.glyphs[(blk << 3) | k] = (w, self._unpack(data, w))
                p += 1 + n
        self.tail = b'' # nada alem dos blocos e relevante

    def _unpack(self, data, w):
        px = []
        for i in range(w * self.h):
            px.append((data[i >> 2] >> ((i & 3) * 2)) & 3)
        return [px[r * w:(r + 1) * w] for r in range(self.h)]

    def _pack(self, rows, w):
        flat = [v for r in rows for v in r]
        out = bytearray((len(flat) * 2 + 7) // 8)
        for i, v in enumerate(flat):
            out[i >> 2] |= (v & 3) << ((i & 3) * 2)
        return bytes(out)

    def build(self):
        tab = [0xFFFFFFFF] * 8192
        data = bytearray()
        blocks = {}
        for code in sorted(self.glyphs):
            blocks.setdefault(code >> 3, []).append(code)
        for blk in sorted(blocks):
            tab[blk] = len(data)
            mask = 0
            for c in blocks[blk]:
                mask |= 1 << (c & 7)
            data.append(mask)
            for c in sorted(blocks[blk]):
                w, rows = self.glyphs[c]
                data.append(w)
                data += self._pack(rows, w)
        return bytes(self.head) + struct.pack('<8192I', *tab) + bytes(data)

    def ascii(self, code):
        w, rows = self.glyphs[code]
        return '\n'.join(''.join(' .+#'[v] for v in r) for r in rows)
