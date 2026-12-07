"""Monta uma ISO9660 mínima com a estrutura do jogo (GVF_TBL/GVF_DAT) para testes sem a ROM."""
import struct
import zlib

from lohtrad import font, fox, tyo

SECTOR = 0x800


def _both32(v):
    return struct.pack('<I', v) + struct.pack('>I', v)


def _dirrec(name, lba, size, is_dir):
    nm = name if name in (b'\0', b'\1') else name
    ln = 33 + len(nm)
    ln += ln % 2
    r = bytearray(ln)
    r[0] = ln
    r[2:10] = _both32(lba)
    r[10:18] = _both32(size)
    r[25] = 2 if is_dir else 0
    r[28:32] = struct.pack('<H', 1) + struct.pack('>H', 1)
    r[32] = len(nm)
    r[33:33 + len(nm)] = nm
    return bytes(r)


def _dir(self_lba, parent_lba, entries):
    d = bytearray(_dirrec(b'\0', self_lba, SECTOR, True) + _dirrec(b'\1', parent_lba, SECTOR, True))
    for e in entries:
        d += e
    assert len(d) <= SECTOR
    return bytes(d) + b'\0' * (SECTOR - len(d))


def fonte_sintetica():
    """Fonte 2bpp altura 16 com glifos simples para ASCII (largura 6, espaço 4)."""
    head = bytearray(b'GVF\0' + bytes(8))
    head[0x0A] = 16
    f = font.Font(bytes(head) + b'\xff' * (8192 * 4))
    for c in range(0x20, 0x7f):
        w = 4 if c == 0x20 else 6
        rows = [[0] * w for _ in range(16)]
        if c != 0x20:
            top = 3 if chr(c).isupper() or chr(c) in 'bdfhklt' else 6
            for y in range(top, 13):
                rows[y][1] = rows[y][w - 2] = 3
            rows[top][2] = rows[top][3] = 3
            if c == ord('i'):
                rows[3][2] = 3
        f.glyphs[c] = (w, rows)
    f.glyphs[(0x63 << 8) | 0x81] = (12, [[0] * 12 for _ in range(16)])  # reticências SJIS
    return f.build()


def tyo_de(textos):
    return tyo.build([b'HEADER'] + [t.encode('latin-1') for t in textos])


def fox_de(ents):
    return fox.build((1, 0), [{'id': i, 'data': d, 'unk': 0} for i, d in ents], align=0x10)


def zcmp_de(b):
    return b'ZCMP' + struct.pack('<I', len(b)) + zlib.compress(b, 9)


# textos em inglês usados pelo teste (id = sha1 dos bytes)
DIALOGO = ('Hello there, traveler! This harbor town has been waiting for a ship for many long days now.'
           '<R>Will you help us?')
TEXTOS_G07 = {
    1: ['Save complete.', 'Do you want to quit?'],
    2: ['Slime', 'Giant Crab'],
    3: ['Potion', 'Iron Sword'],
    4: ['Restores 50 HP.'],
    5: ['Fire'],
    6: ['Burns one enemy.'],
    7: ['Port of Mooth'],
    9: ['Take this!'],
    10: ['Year 943'],
    11: ['Long ago, the sea was calm.'],
    13: ['Items', 'Magic'],
    14: ['The Doll Knight smiled.'],
}
TEXTOS_G08 = [[DIALOGO, 'Thanks!'], ['Good morning.<P>Nice weather.']]


def montar_gvf():
    """Retorna (tbl, dat, grupos) — grupos[g] = lista de bytes de cada entrada."""
    g07 = [fonte_sintetica()] + [tyo_de(TEXTOS_G07.get(i, ['dummy'])) if i in TEXTOS_G07 else b'BIN\0xx'
                                 for i in range(1, 15)]
    t08 = [tyo_de(t) for t in TEXTOS_G08]
    # entrada FOX com cópia do g08/0000 e um ZCMP->FOX com cópia do g07/0003 (nomes de itens)
    g08 = t08 + [fox_de([((8 << 12) | 0, t08[0]), (999, b'OTHERDATA')]),
                 zcmp_de(fox_de([((7 << 12) | 3, g07[3]), (998, b'X' * 40)]))]
    grupos = [[] for _ in range(13)]
    grupos[7], grupos[8] = g07, g08
    grupos[0] = [b'MISC' * 100]
    dat = bytearray(b'GVFDATHEADER' + bytes(SECTOR - 12))
    ents = []
    for g in grupos:
        lst = []
        for b in g:
            lst.append((len(dat), len(b)))
            dat += b + b'\0' * ((-len(b)) % SECTOR)
        ents.append(lst)
    counts = [len(e) for e in ents]
    offs, pos = [], 0x80
    for e in ents:
        offs.append(pos)
        pos += 8 * len(e)
    tbl = bytearray(b'GVF\0' + struct.pack('<II', 1, 0) + struct.pack('<13I', *counts)
                    + bytes(0x4C - 0x40) + struct.pack('<13I', *offs))
    tbl += bytes(0x80 - len(tbl))
    for e in ents:
        for o, s in e:
            tbl += struct.pack('<II', o, s)
    return bytes(tbl), bytes(dat), grupos


def montar_iso(path):
    tbl, dat, grupos = montar_gvf()
    lba_root, lba_psp, lba_usr, lba_bin, lba_tbl = 18, 19, 20, 21, 22
    lba_dat = lba_tbl + (len(tbl) + SECTOR - 1) // SECTOR
    lba_fim = lba_dat + (len(dat) + SECTOR - 1) // SECTOR
    total = lba_fim + 2  # padding de zeros depois do DAT, como na ISO real
    img = bytearray(total * SECTOR)
    pvd = bytearray(SECTOR)
    pvd[0] = 1
    pvd[1:6] = b'CD001'
    pvd[6] = 1
    pvd[40:72] = b'PSP GAME'.ljust(32)
    pvd[80:88] = _both32(total)
    pvd[156:190] = _dirrec(b'\0', lba_root, SECTOR, True)
    img[16 * SECTOR:17 * SECTOR] = pvd
    img[17 * SECTOR] = 255
    img[17 * SECTOR + 1:17 * SECTOR + 6] = b'CD001'
    img[18 * SECTOR:19 * SECTOR] = _dir(lba_root, lba_root, [_dirrec(b'PSP_GAME', lba_psp, SECTOR, True)])
    img[19 * SECTOR:20 * SECTOR] = _dir(lba_psp, lba_root, [_dirrec(b'USRDIR', lba_usr, SECTOR, True)])
    img[20 * SECTOR:21 * SECTOR] = _dir(lba_usr, lba_psp, [_dirrec(b'BIN', lba_bin, SECTOR, True)])
    img[21 * SECTOR:22 * SECTOR] = _dir(lba_bin, lba_usr, [
        _dirrec(b'GVF_DAT.BIN;1', lba_dat, len(dat), False),
        _dirrec(b'GVF_TBL.BIN;1', lba_tbl, len(tbl), False)])
    img[lba_tbl * SECTOR:lba_tbl * SECTOR + len(tbl)] = tbl
    img[lba_dat * SECTOR:lba_dat * SECTOR + len(dat)] = dat
    img[0x20:0x20 + 10] = b'ULUS-10144'
    with open(path, 'wb') as f:
        f.write(img)
    return grupos
