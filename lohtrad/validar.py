"""Validação da tradução (antes de aplicar) e da ISO gerada (depois de construir)."""
import re
import zlib

from . import fox, tyo
from .gvf import GvfIso
from .iso import SECTOR, find_record
from .textcodec import encode

TAG = re.compile(r'<[^>]*>')
ESC = re.compile(r'\\x[0-9a-fA-F]{2}')
ROTULOS = ('MENU', 'ITEMNAME', 'MAGNAME', 'MONSNAME', 'TOWNNAME')


def validar_traducao(master, trad):
    """master: {id: {'en','cat',...}} extraído da ISO; trad: {id: pt}.

    Retorna (erros, avisos): listas de strings. Erros impedem a aplicação.
    """
    erros, avisos = [], []
    for i, pt in trad.items():
        if i not in master:
            avisos.append(f'id {i} não existe nesta ISO (ignorado)')
            continue
        en = master[i]['en']
        if not isinstance(pt, str) or not pt.strip():
            erros.append(f'{i}: tradução vazia')
            continue
        t_en = [t for t in TAG.findall(en) if t != '<R>']
        t_pt = [t for t in TAG.findall(pt) if t != '<R>']
        if t_en != t_pt:
            erros.append(f'{i}: tags {t_en} != {t_pt} | {pt[:80]!r}')
        if en.count('<P>') != pt.count('<P>'):
            erros.append(f'{i}: número de páginas <P> diferente | {pt[:80]!r}')
        if sorted(ESC.findall(en)) != sorted(ESC.findall(pt)):
            avisos.append(f'{i}: escapes \\xNN diferentes do original | {pt[:60]!r}')
        try:
            encode(pt)
        except ValueError as ex:
            erros.append(f'{i}: {ex}')
        if master[i]['cat'].startswith(ROTULOS):
            lim = max(len(en) + 4, int(len(en) * 1.35))
            if len(pt) > lim:
                avisos.append(f'{i}: rótulo longo {en!r} -> {pt!r} (máx {lim})')
    faltando = set(master) - set(trad)
    if faltando:
        avisos.append(f'{len(faltando)} strings sem tradução (ficam em inglês)')
    return erros, avisos


def _embutidos(b, alvo, achados):
    """Percorre FOX/ZCMP recursivamente e coleta (id, data) das entradas cujo id está em alvo."""
    if b[:4] == b'ZCMP':
        b = zlib.decompress(b[8:])
    if b[:4] != b'FOX\0':
        return
    _, ents = fox.parse(b)
    for e in ents:
        if e['id'] in alvo and e['data'][:4] == alvo[e['id']][:4]:
            achados.append((e['id'], e['data']))
        elif e['data'][:4] in (b'FOX\0', b'ZCMP'):
            _embutidos(e['data'], alvo, achados)


def verificar_iso(iso_out, repl, iso_in=None):
    """Confere a ISO gerada. Retorna lista de problemas (vazia = OK).

    - estrutura ISO9660/GVF íntegra e tamanho do volume = tamanho do arquivo;
    - toda entrada do GVF cabe dentro do GVF_DAT;
    - cada recurso substituído está no GVF e em todas as cópias embutidas (FOX/ZCMP);
    - todos os TYO de texto continuam legíveis;
    - (com iso_in) o resto da ISO antes do GVF_DAT ficou idêntico.
    """
    import os
    import struct
    prob = []
    with GvfIso(iso_out) as g:
        g.f.seek(16 * SECTOR + 80)
        vol = struct.unpack('<I', g.f.read(4))[0]
        if vol * SECTOR != os.path.getsize(iso_out):
            prob.append(f'tamanho do volume no PVD ({vol} setores) != tamanho do arquivo')
        diretos = embutidos = 0
        for gi, ents in enumerate(g.groups):
            for i, (o, s) in enumerate(ents):
                if o + s > g.size_dat:
                    prob.append(f'entrada g{gi:02d}/{i:04d} fora do GVF_DAT')
                    continue
                eid = (gi << 12) | i
                if eid in repl:
                    if g.read_at(o, s) != repl[eid]:
                        prob.append(f'g{gi:02d}/{i:04d}: conteúdo diferente do esperado')
                    diretos += 1
                    continue
                if s and g.read_at(o, 4) in (b'FOX\0', b'ZCMP'):
                    achados = []
                    _embutidos(g.read_at(o, s), repl, achados)
                    for rid, data in achados:
                        embutidos += 1
                        if data != repl[rid]:
                            prob.append(f'cópia embutida de {rid >> 12:02d}/{rid & 0xfff:04d} em '
                                        f'g{gi:02d}/{i:04d} não foi atualizada')
        if diretos != len(repl):
            prob.append(f'{len(repl) - diretos} recursos substituídos não encontrados')
        for eid, data in repl.items():
            if data[:4] == b'TYO\0':
                try:
                    tyo.parse(data)
                except Exception as ex:  # noqa: BLE001
                    prob.append(f'TYO {eid:#x} ilegível: {ex}')
        lba_dat = g.lba_dat
    if iso_in:
        with open(iso_in, 'rb') as a, open(iso_out, 'rb') as b:
            _, lba_tbl, size_tbl = find_record(a, ['PSP_GAME', 'USRDIR', 'BIN', 'GVF_TBL.BIN'])
            rec_dat, _, _ = find_record(a, ['PSP_GAME', 'USRDIR', 'BIN', 'GVF_DAT.BIN'])
            fim = lba_dat * SECTOR
            pos = 0
            a.seek(0)
            b.seek(0)
            ignorar = [(16 * SECTOR + 80, 16 * SECTOR + 88), (rec_dat + 10, rec_dat + 18),
                       (lba_tbl * SECTOR, lba_tbl * SECTOR + size_tbl)]
            while pos < fim:
                n = min(fim - pos, 16 << 20)
                x, y = bytearray(a.read(n)), bytearray(b.read(n))
                for ini, fi in ignorar:
                    lo, hi = max(ini, pos), min(fi, pos + n)
                    if lo < hi:
                        x[lo - pos:hi - pos] = y[lo - pos:hi - pos]
                if x != y:
                    prob.append(f'área fora do GVF mudou perto do byte {pos:#x}')
                    break
                pos += n
    return prob, {'diretos': diretos, 'embutidos': embutidos}
