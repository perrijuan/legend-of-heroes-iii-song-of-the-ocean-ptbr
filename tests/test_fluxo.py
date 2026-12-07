"""Testes da quebra de linha, da validação e do fluxo completo numa ISO sintética (sem a ROM)."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import traduzir  # noqa: E402
from lohtrad import font, textcodec, tyo  # noqa: E402
from lohtrad.aplicar import DIALOGO_W, Medidor, modo_de, split_edges  # noqa: E402
from lohtrad.gvf import GvfIso  # noqa: E402
from lohtrad.texto import extrair, string_id  # noqa: E402
from lohtrad.validar import _embutidos, validar_traducao  # noqa: E402
from tests import sintetico  # noqa: E402


def medidor():
    return Medidor(font.Font(sintetico.fonte_sintetica()))


def ler(path, modo='r'):
    with open(path, modo, **({} if 'b' in modo else {'encoding': 'utf-8'})) as f:
        return f.read()


def gravar_json(path, obj):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False)


def rodar(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            rc = traduzir.main(argv)
        except SystemExit as e:
            rc = e.code
    return rc, buf.getvalue()


class TestReflow(unittest.TestCase):
    def test_split_edges(self):
        self.assertEqual(split_edges(b'<R><R>abc<R>'), (b'<R><R>', b'abc', b'<R>'))

    def test_rotulo_nao_muda(self):
        m = medidor()
        self.assertEqual(m.reflow(b'Espada de Ferro Muito Longa', b'Iron Sword', 'rotulo', {}), b'Espada de Ferro Muito Longa')

    def test_dialogo_quebra_por_largura_e_cria_paginas(self):
        m = medidor()
        rel = {'paginas_extras': 0, 'desc_longa': []}
        pt = b' '.join([b'palavra'] * 60)
        out = m.reflow(pt, b'short', 'dialogo', rel)
        for page in out.split(b'<P>'):
            linhas = split_edges(page)[1].split(b'<R>')
            self.assertLessEqual(len(linhas), 3)
            for l in linhas:
                self.assertLessEqual(m.width(l), DIALOGO_W)
        self.assertEqual(rel['paginas_extras'], 1)
        self.assertEqual(out.replace(b'<R><P><R>', b' ').replace(b'<R>', b' '), pt)

    def test_texto_que_cabe_fica_igual(self):
        m = medidor()
        self.assertEqual(m.reflow(b'Oi!<R>Tudo bem?', b'Hi!<R>How are you?', 'dialogo', {}), b'Oi!<R>Tudo bem?')

    def test_modo_de(self):
        self.assertEqual(modo_de('g07/0003', b'Potion'), 'rotulo')
        self.assertEqual(modo_de('g07/0004', b'x'), 'desc')
        self.assertEqual(modo_de('g07/0001', b'x'), 'dialogo')
        self.assertEqual(modo_de('g08/0001', b'Hi<R>there'), 'dialogo')
        self.assertEqual(modo_de('g08/0001', b'Hi'), 'rotulo')


class TestValidacao(unittest.TestCase):
    MASTER = {'a': {'en': 'Hi<P>Bye <C1>', 'cat': 'dialogo'}, 'b': {'en': 'Potion', 'cat': 'ITEMNAME (x)'}}

    def test_ok(self):
        erros, _ = validar_traducao(self.MASTER, {'a': 'Oi<R>!<P>Tchau <C1>', 'b': 'Poção'})
        self.assertEqual(erros, [])

    def test_detecta_tags_paginas_e_caracteres(self):
        erros, avisos = validar_traducao(self.MASTER, {'a': 'Oi Tchau', 'b': 'Poção ☆'})
        texto = '\n'.join(erros)
        self.assertIn('tags', texto)
        self.assertIn('páginas', texto)
        self.assertIn('caractere sem mapeamento', texto)

    def test_avisa_rotulo_longo_e_faltando(self):
        _, avisos = validar_traducao(self.MASTER, {'b': 'Poção de cura extremamente forte'})
        self.assertTrue(any('rótulo longo' in a for a in avisos))
        self.assertTrue(any('sem tradução' in a for a in avisos))


class TestFluxoCompletoIsoSintetica(unittest.TestCase):
    """Roda o traduzir.py de ponta a ponta numa ISO montada pelo teste."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix='loh3_teste_')
        cls.iso = os.path.join(cls.tmp, 'jogo.iso')
        cls.grupos = sintetico.montar_iso(cls.iso)
        cls.trad = {
            string_id(sintetico.DIALOGO.encode()): 'Olá, viajante! Esta cidade portuária espera um navio há muitos '
                                                   'e longos dias, e todos estão preocupados com a demora.'
                                                   '<R>Você vai nos ajudar?',
            string_id(b'Thanks!'): 'Obrigado!',
            string_id(b'Iron Sword'): 'Espada de Ferro',
            string_id(b'Potion'): 'Poção',
            string_id(b'Good morning.<P>Nice weather.'): 'Bom dia.<P>Que tempo bom.',
            string_id(b'Items'): 'Itens',
        }
        cls.json = os.path.join(cls.tmp, 'trad.json')
        gravar_json(cls.json, cls.trad)
        cls.saida = os.path.join(cls.tmp, 'saida.iso')
        cls.rc, cls.log = rodar([cls.iso, '-o', cls.saida, '-t', cls.json, '--forcar'])

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_script_termina_com_sucesso_e_verifica(self):
        self.assertEqual(self.rc, 0, self.log)
        self.assertIn('[5/5] Verificando', self.log)
        self.assertIn('  OK', self.log)
        self.assertNotIn('FALHA', self.log)

    def test_iso_original_intacta(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'de_novo.iso')
            sintetico.montar_iso(p)
            self.assertEqual(ler(p, 'rb'), ler(self.iso, 'rb'))

    def test_texto_traduzido_no_gvf(self):
        with GvfIso(self.saida) as g:
            _, itens = tyo.parse(g.entry(7, 3))
            self.assertEqual(itens[1], textcodec.encode('Poção'))
            self.assertEqual(itens[2], b'Espada de Ferro')
            _, d = tyo.parse(g.entry(8, 0))
            self.assertEqual(d[2], b'Obrigado!')
            self.assertIn(b'<R>', d[1])
            # inglês que não estava no JSON continua igual
            _, mons = tyo.parse(g.entry(7, 2))
            self.assertEqual(mons[1], b'Slime')

    def test_copias_embutidas_fox_e_zcmp_atualizadas(self):
        with GvfIso(self.saida) as g:
            achados = []
            alvo = {(8 << 12) | 0: g.entry(8, 0), (7 << 12) | 3: g.entry(7, 3)}
            for i in (2, 3):
                _embutidos(g.entry(8, i), alvo, achados)
            self.assertEqual(sorted(r for r, _ in achados), sorted(alvo))
            for rid, data in achados:
                self.assertEqual(data, alvo[rid])

    def test_fonte_ganhou_acentos(self):
        with GvfIso(self.saida) as g:
            f = font.Font(g.entry(7, 0))
        self.assertIn((0x40 << 8) | 0x84, f.glyphs)  # 'á'

    def test_extrair_ingles(self):
        out = os.path.join(self.tmp, 'en.json')
        rc, _ = rodar([self.iso, '--extrair-ingles', out, '--forcar'])
        self.assertEqual(rc, 0)
        master = json.loads(ler(out))
        self.assertIn(string_id(b'Iron Sword'), master)
        self.assertNotIn(string_id(b'HEADER'), master, 'string 0 do TYO não é texto')
        with GvfIso(self.iso) as g:
            self.assertEqual(master, extrair(g))

    def test_recusa_iso_desconhecida_sem_forcar(self):
        rc, _ = rodar([self.iso, '-o', os.path.join(self.tmp, 'x.iso'), '-t', self.json])
        self.assertNotEqual(rc, 0)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, 'x.iso')))

    def test_recusa_traducao_quebrada(self):
        ruim = os.path.join(self.tmp, 'ruim.json')
        gravar_json(ruim, {string_id(b'Good morning.<P>Nice weather.'): 'Bom dia, tempo bom.'})
        rc, log = rodar([self.iso, '-o', os.path.join(self.tmp, 'y.iso'), '-t', ruim, '--forcar'])
        self.assertNotEqual(rc, 0)
        self.assertIn('páginas', log)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, 'y.iso')))

    def test_nao_sobrescreve_a_original(self):
        rc, _ = rodar([self.iso, '-o', self.iso, '-t', self.json, '--forcar'])
        self.assertNotEqual(rc, 0)


if __name__ == '__main__':
    unittest.main()
