"""Reconstrói GVF_DAT/GVF_TBL com os recursos substituídos e grava a ISO nova.

Cada substituição vale para a entrada direta no GVF e para TODAS as cópias embutidas
(containers FOX, ZCMP->FOX, recursivo), como o jogo guarda várias cópias do mesmo texto.
"""
import os
import struct
import time
import zlib

from . import fox
from .gvf import BIN
from .iso import SECTOR, find_record


def fox_align(ents):
    offs = [e['off'] for e in ents if e['size']]
    a = SECTOR
    while a > 4 and any(o % a for o in offs):
        a //= 2
    return a, min(offs) if offs else None


def patch_blob(b, repl, stats):
    """Retorna os bytes novos do blob (ou None se nada mudou)."""
    if b[:4] == b'ZCMP':
        inner = zlib.decompress(b[8:])
        new = patch_blob(inner, repl, stats)
        if new is None:
            return None
        stats['zcmp'] += 1
        return b'ZCMP' + struct.pack('<I', len(new)) + zlib.compress(new, 9)
    if b[:4] != b'FOX\0':
        return None
    hdr, ents = fox.parse(b)
    changed = False
    for e in ents:
        if e['id'] in repl and e['data'][:4] == repl[e['id']][:4]:
            if e['data'] != repl[e['id']]:
                e['data'] = repl[e['id']]
                changed = True
                stats['emb'] += 1
        elif e['data'][:4] in (b'FOX\0', b'ZCMP'):
            nd = patch_blob(e['data'], repl, stats)
            if nd is not None:
                e['data'] = nd
                changed = True
    if not changed:
        return None
    align, first = fox_align(ents)
    stats['fox'] += 1
    return fox.build(hdr, ents, align=align, first_off=first)


def construir(gvf, repl, iso_out, log=print):
    """gvf: GvfIso da ISO original; repl: {id_recurso: bytes}. Grava iso_out."""
    t0 = time.time()
    tbl = bytearray(gvf.tbl)
    stats = {'zcmp': 0, 'fox': 0, 'emb': 0, 'direto': 0}
    items = sorted((o, g, i, s) for g, ents in enumerate(gvf.groups) for i, (o, s) in enumerate(ents))
    tmp = iso_out + '.dat.tmp'
    placed, newpos = {}, {}
    with open(tmp, 'wb') as w:
        w.write(gvf.read_at(0, SECTOR))  # cabeçalho do DAT
        for o, g, i, s in items:
            eid = (g << 12) | i
            if o < SECTOR:  # entradas dummy que apontam para o cabeçalho
                newpos[(g, i)] = (o, s)
                continue
            b = gvf.read_at(o, s)
            nb = None
            if eid in repl:
                nb = repl[eid]
                stats['direto'] += 1
            elif s and b[:4] in (b'FOX\0', b'ZCMP'):
                nb = patch_blob(b, repl, stats)
            key = (o, s) if nb is None else ('novo', g, i)
            if key in placed:
                newpos[(g, i)] = placed[key]
                continue
            data = b if nb is None else nb
            pos = w.tell()
            w.write(data)
            w.write(b'\0' * ((-w.tell()) % SECTOR))
            placed[key] = newpos[(g, i)] = (pos, len(data))
        datsize = w.tell()
    for g, ents in enumerate(gvf.groups):
        for i in range(len(ents)):
            struct.pack_into('<II', tbl, gvf.toffs[g] + 8 * i, *newpos[(g, i)])
    log(f'  GVF_DAT novo: {datsize / 1e6:.1f} MB {stats} ({time.time() - t0:.0f}s)')
    try:
        _write_iso(gvf, iso_out, bytes(tbl), tmp, datsize)
    finally:
        os.remove(tmp)
    return stats


def _write_iso(gvf, iso_out, tbl, dat_tmp, datsize):
    src = gvf.f
    rec_dat, lba_dat, size_dat = find_record(src, BIN + ['GVF_DAT.BIN'])
    _, lba_tbl, size_tbl = find_record(src, BIN + ['GVF_TBL.BIN'])
    assert len(tbl) == size_tbl
    if lba_tbl > lba_dat:
        raise RuntimeError('layout de ISO inesperado: GVF_TBL depois do GVF_DAT')
    total = os.path.getsize(gvf.path)
    end_dat = lba_dat * SECTOR + ((size_dat + SECTOR - 1) // SECTOR) * SECTOR
    tail = total - end_dat
    src.seek(end_dat)
    for c in iter(lambda: src.read(16 << 20), b''):
        if c.strip(b'\0'):
            raise RuntimeError('a ISO tem dados depois do GVF_DAT; este construtor não sabe preservá-los')
    with open(iso_out, 'wb') as out:
        src.seek(0)
        remaining = lba_dat * SECTOR
        while remaining:
            n = min(remaining, 64 << 20)
            out.write(src.read(n))
            remaining -= n
        with open(dat_tmp, 'rb') as d:
            while True:
                c = d.read(64 << 20)
                if not c:
                    break
                out.write(c)
        out.write(b'\0' * tail)
        new_total = out.tell()
        out.seek(lba_tbl * SECTOR)  # TBL no mesmo lugar
        out.write(tbl)
        out.seek(rec_dat + 10)  # tamanho do DAT no registro de diretório (both-endian)
        out.write(struct.pack('<I', datsize) + struct.pack('>I', datsize))
        sectors = new_total // SECTOR  # PVD: tamanho do volume
        out.seek(16 * SECTOR + 80)
        out.write(struct.pack('<I', sectors) + struct.pack('>I', sectors))
