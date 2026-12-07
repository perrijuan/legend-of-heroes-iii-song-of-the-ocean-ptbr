"""Arquivo GVF do jogo: GVF_TBL.BIN indexa GVF_DAT.BIN.

Layout do TBL: 'GVF\\0', u32 versão, u32 ?, u32 count[13] @0x0C, u32 off[13] @0x4C (offset no TBL
de cada grupo); cada entrada = (u32 offset_no_DAT, u32 tamanho). Recurso id = grupo << 12 | índice.
"""
import struct

from .iso import SECTOR, find_record

NGROUPS = 13
BIN = ['PSP_GAME', 'USRDIR', 'BIN']


def parse_table(t):
    assert t[:4] == b'GVF\0', 'GVF_TBL.BIN inválido'
    counts = struct.unpack_from('<13I', t, 0x0C)
    offs = struct.unpack_from('<13I', t, 0x4C)
    groups = []
    for g in range(NGROUPS):
        groups.append([struct.unpack_from('<II', t, offs[g] + 8 * i) for i in range(counts[g])])
    return counts, offs, groups


class GvfIso:
    """Acesso aos recursos do GVF direto dentro da ISO (sem extrair nada para o disco)."""

    def __init__(self, iso_path):
        self.path = iso_path
        self.f = open(iso_path, 'rb')
        _, lba_tbl, size_tbl = find_record(self.f, BIN + ['GVF_TBL.BIN'])
        _, self.lba_dat, self.size_dat = find_record(self.f, BIN + ['GVF_DAT.BIN'])
        self.f.seek(lba_tbl * SECTOR)
        self.tbl = self.f.read(size_tbl)
        self.counts, self.toffs, self.groups = parse_table(self.tbl)

    def read_at(self, off, size):
        self.f.seek(self.lba_dat * SECTOR + off)
        return self.f.read(size)

    def entry(self, g, i):
        o, s = self.groups[g][i]
        return self.read_at(o, s)

    def close(self):
        self.f.close()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()
