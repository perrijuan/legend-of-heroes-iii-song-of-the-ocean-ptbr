#!/usr/bin/env python3
"""Tradução PT-BR de The Legend of Heroes III: Song of the Ocean (PSP, USA) — faz tudo automaticamente.

Uso:
    python traduzir.py "Legend of Heroes III, The - Song of the Ocean (USA).iso"
    python traduzir.py JOGO.iso -o "LoH3 PT-BR.iso"
    python traduzir.py JOGO.iso --extrair-ingles ingles.json   # texto original p/ quem quer revisar/traduzir

Passos: 1) confere a ISO de entrada  2) valida a tradução contra o texto da ISO  3) aplica (fonte com
acentos + quebra de linha por pixels)  4) reconstrói GVF_DAT/GVF_TBL e grava a ISO nova  5) verifica a
ISO gerada (estrutura, todas as cópias do texto, resto da ISO intacto). A ISO original não é alterada.
Só precisa de Python 3.9+, sem instalar nada.
"""
import argparse
import hashlib
import json
import os
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from lohtrad import __version__  # noqa: E402
from lohtrad.aplicar import aplicar  # noqa: E402
from lohtrad.construir import construir  # noqa: E402
from lohtrad.gvf import GvfIso  # noqa: E402
from lohtrad.texto import extrair  # noqa: E402
from lohtrad.validar import validar_traducao, verificar_iso  # noqa: E402

TRADUCAO = os.path.join(AQUI, 'traducao', 'ptbr.json')
# SHA-1 do GVF_TBL.BIN da versão USA (ULUS-10144) — identifica a ISO certa
TBL_USA = '4dd62a6530b480caad6189b5d08307c4685ceb0b'
GAME_ID = b'ULUS-10144'


def sha1_arquivo(path):
    h = hashlib.sha1()
    with open(path, 'rb') as f:
        for c in iter(lambda: f.read(16 << 20), b''):
            h.update(c)
    return h.hexdigest()


def conferir_entrada(gvf, forcar):
    tbl_sha = hashlib.sha1(gvf.tbl).hexdigest()
    gvf.f.seek(0)
    cabeca = gvf.f.read(0x20000)
    print(f'  GVF_TBL sha1 {tbl_sha}')
    if tbl_sha != TBL_USA:
        msg = ('esta ISO não é a The Legend of Heroes III: Song of the Ocean (USA) original sem modificações '
               '(GVF_TBL diferente). Já foi traduzida/modificada?')
        if not forcar:
            raise SystemExit('ERRO: ' + msg + ' Use --forcar para tentar mesmo assim.')
        print('  AVISO:', msg)
    elif GAME_ID not in cabeca:
        print('  AVISO: id ULUS-10144 não encontrado no início da ISO (seguindo pelo GVF_TBL, que confere)')
    else:
        print('  ULUS-10144 (USA) reconhecida')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('iso', help='ISO original USA do jogo (o seu dump)')
    ap.add_argument('-o', '--saida', help='ISO de saída (padrão: "<original> (PT-BR).iso" na mesma pasta)')
    ap.add_argument('-t', '--traducao', default=TRADUCAO, help='JSON {id: texto PT} (padrão: traducao/ptbr.json)')
    ap.add_argument('--extrair-ingles', metavar='JSON', help='só grava o texto original {id: {en, cat, arq}} e sai')
    ap.add_argument('--so-validar', action='store_true', help='valida a tradução contra a ISO e sai')
    ap.add_argument('--sem-verificar', action='store_true', help='pula a verificação final da ISO gerada')
    ap.add_argument('--forcar', action='store_true', help='aceita ISO que não confere com a USA original')
    ap.add_argument('-v', '--verbose', action='store_true', help='lista todos os avisos')
    a = ap.parse_args(argv)

    t0 = time.time()
    iso_in = os.path.abspath(a.iso)
    if not os.path.isfile(iso_in):
        raise SystemExit(f'ERRO: ISO não encontrada: {iso_in}')
    saida = os.path.abspath(a.saida) if a.saida else os.path.splitext(iso_in)[0] + ' (PT-BR).iso'
    if not (a.extrair_ingles or a.so_validar) and os.path.abspath(saida) == iso_in:
        raise SystemExit('ERRO: a saída não pode ser a própria ISO original')

    print(f'LoH3 PT-BR v{__version__}')
    print(f'[1/5] Conferindo a ISO: {iso_in}')
    with GvfIso(iso_in) as gvf:
        conferir_entrada(gvf, a.forcar)
        master = extrair(gvf)
        print(f'  {len(master)} strings de texto encontradas')
        if a.extrair_ingles:
            with open(a.extrair_ingles, 'w', encoding='utf-8', newline='\n') as f:
                json.dump(master, f, ensure_ascii=False, indent=1)
            print(f'Texto original gravado em {a.extrair_ingles}')
            return 0

        print(f'[2/5] Validando a tradução: {a.traducao}')
        with open(a.traducao, encoding='utf-8') as f:
            trad = json.load(f)
        erros, avisos = validar_traducao(master, trad)
        cobertas = len(set(trad) & set(master))
        print(f'  {cobertas}/{len(master)} strings traduzidas | {len(erros)} erros | {len(avisos)} avisos')
        for m in (avisos if a.verbose else avisos[:5]):
            print('  aviso:', m)
        if len(avisos) > 5 and not a.verbose:
            print(f'  ... (+{len(avisos) - 5} avisos, use -v)')
        for m in erros[:30]:
            print('  ERRO:', m)
        if erros:
            raise SystemExit(f'ERRO: {len(erros)} problemas na tradução; corrija o JSON e rode de novo.')
        if a.so_validar:
            print('Tradução OK.')
            return 0

        print('[3/5] Aplicando o texto e gerando a fonte com acentos')
        repl, rel = aplicar(gvf, trad)
        if rel['erros']:
            raise SystemExit('ERRO ao codificar: ' + '; '.join(rel['erros'][:5]))

        print(f'[4/5] Gravando a ISO traduzida: {saida}')
        construir(gvf, repl, saida)

    if a.sem_verificar:
        print('[5/5] Verificação pulada (--sem-verificar)')
    else:
        print('[5/5] Verificando a ISO gerada')
        prob, info = verificar_iso(saida, repl, iso_in)
        print(f"  {info['diretos']} recursos + {info['embutidos']} cópias embutidas conferidos")
        if prob:
            for m in prob[:20]:
                print('  FALHA:', m)
            raise SystemExit(f'ERRO: a ISO gerada não passou na verificação ({len(prob)} problemas).')
        print('  OK')
    print(f'Pronto em {time.time() - t0:.0f}s. ISO traduzida: {saida}')
    print(f'  sha1 {sha1_arquivo(saida)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
