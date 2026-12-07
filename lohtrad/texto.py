"""Quais strings do jogo são texto traduzível, e como extraí-las da ISO."""
import hashlib
import re

from . import textcodec, tyo

# grupo 07: tabelas de texto do sistema (índice -> descrição)
G07 = {1: 'SYSMSG (mensagens do sistema/nomes)', 2: 'MONSNAME (nomes de monstros)', 3: 'ITEMNAME (nomes de itens)',
       4: 'ITEMTEXT (descricao de itens, max 2 linhas)', 5: 'MAGNAME (nomes de magias)',
       6: 'MAGTEXT (descricao de magias, max 2 linhas)', 7: 'TOWNNAME (nomes de lugares)',
       9: 'BATTLEMSG (falas de batalha)', 10: 'HISTORY0 (datas/titulos de historia)',
       11: 'HISTORY1 (textos de historia)', 13: 'MENU (itens de menu, curtos)', 14: 'BOOK (livros Doll Knight)'}
NOMES = (13, 2, 3, 5, 7)
FONTE = (7, 0)  # g07/0000 = fonte do jogo

SKIP = re.compile(r'^(dummy\.?|Dummy|a|_|SE|TEST|NONE|\?+|[-\d\s,.]*)$')
IDENT = re.compile(r'^[A-Za-z0-9_]+$')


def string_id(raw):
    """Id estável de uma string = sha1 dos bytes originais (12 hex)."""
    return hashlib.sha1(raw).hexdigest()[:12]


def traduzivel(s):
    if SKIP.match(s):
        return False
    if '_' in s:  # identificadores internos (M_057, S_MP171C)
        return False
    if IDENT.match(s) and (s.upper() == s and any(ch.isdigit() for ch in s)):
        return False
    return any(ch.isalpha() for ch in s)


def arquivos_texto(gvf):
    """Lista [(nome, grupo, indice)] dos TYO com texto: g07 (tabelas) + todos os TYO do g08 (mapas)."""
    out = [(f'g07/{i:04d}', 7, i) for i in G07]
    for i, (o, s) in enumerate(gvf.groups[8]):
        if s >= 4 and gvf.read_at(o, 4) == b'TYO\0':
            out.append((f'g08/{i:04d}', 8, i))
    return out


def categoria(nome):
    if nome.startswith('g07'):
        return G07[int(nome[4:])]
    return 'dialogo/eventos (mapa)'


def extrair(gvf):
    """Retorna {id: {'en', 'cat', 'arq'}} com todas as strings traduzíveis únicas (ordem do jogo)."""
    ordem07 = list(NOMES) + [1, 4, 6, 9, 10, 11, 14]
    arqs = arquivos_texto(gvf)
    g07 = {n: (g, i) for n, g, i in arqs if g == 7}
    ordenados = [(f'g07/{i:04d}',) + g07[f'g07/{i:04d}'] for i in ordem07] + [a for a in arqs if a[1] == 8]
    master = {}
    for nome, g, i in ordenados:
        _, ss = tyo.parse(gvf.entry(g, i))
        for k, s in enumerate(ss):
            if k == 0:
                continue
            txt = textcodec.decode_orig(s)
            if not traduzivel(txt):
                continue
            key = string_id(s)
            if key not in master:
                master[key] = {'en': txt, 'cat': categoria(nome), 'arq': nome}
    return master
