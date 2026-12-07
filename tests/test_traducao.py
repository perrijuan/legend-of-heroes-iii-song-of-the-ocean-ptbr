"""Testes do arquivo de tradução (traducao/ptbr.json) e, se houver o dump, da ISO real.

Para rodar o teste com a ISO real:
    LOH3_ISO="caminho/Legend of Heroes III, The - Song of the Ocean (USA).iso" python -m unittest -v
Opcional: LOH3_SHA1="<sha1 esperado da ISO traduzida>" confere o resultado byte a byte.
"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import traduzir  # noqa: E402
from lohtrad import textcodec, tyo  # noqa: E402
from lohtrad.gvf import GvfIso  # noqa: E402
from lohtrad.texto import extrair  # noqa: E402
from lohtrad.validar import validar_traducao  # noqa: E402

with open(os.path.join(RAIZ, 'traducao', 'ptbr.json'), encoding='utf-8') as _f:
    TRAD = json.load(_f)
TAG = re.compile(r'<[^>]*>')


class TestArquivoDeTraducao(unittest.TestCase):
    def test_ids_e_textos(self):
        self.assertGreater(len(TRAD), 23000)
        for k, v in TRAD.items():
            self.assertRegex(k, r'^[0-9a-f]{12}$')
            self.assertIsInstance(v, str)
            self.assertTrue(v.strip(), k)

    def test_tudo_codificavel_para_a_fonte_do_jogo(self):
        ruins = []
        for k, v in TRAD.items():
            try:
                textcodec.encode(v)
            except ValueError as e:
                ruins.append((k, str(e)[:80]))
        self.assertEqual(ruins, [])

    def test_tags_bem_formadas(self):
        for k, v in TRAD.items():
            self.assertEqual(v.count('<'), v.count('>'), k)
            for t in TAG.findall(v):
                self.assertNotIn(' ', t.strip('<>').strip(), f'{k}: tag estranha {t}')

    def test_glossario(self):
        with open(os.path.join(RAIZ, 'traducao', 'glossario.json'), encoding='utf-8') as f:
            g = json.load(f)
        self.assertGreater(len(g), 1000)


@unittest.skipUnless(os.environ.get('LOH3_ISO'), 'defina LOH3_ISO com o caminho do dump USA para este teste')
class TestIsoReal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.iso = os.environ['LOH3_ISO']
        cls.tmp = tempfile.mkdtemp(prefix='loh3_real_')
        cls.saida = os.path.join(cls.tmp, 'ptbr.iso')
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                cls.rc = traduzir.main([cls.iso, '-o', cls.saida])
            except SystemExit as e:
                cls.rc = e.code
        cls.log = buf.getvalue()

    @classmethod
    def tearDownClass(cls):
        import shutil
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_traducao_cobre_todo_o_texto_da_iso_sem_erros(self):
        with GvfIso(self.iso) as g:
            master = extrair(g)
        erros, _ = validar_traducao(master, TRAD)
        self.assertEqual(erros, [])
        self.assertEqual(set(master) - set(TRAD), set())

    def test_gera_e_verifica(self):
        self.assertEqual(self.rc, 0, self.log)
        self.assertIn('ULUS-10144 (USA) reconhecida', self.log)
        self.assertIn('[5/5] Verificando a ISO gerada', self.log)
        self.assertNotIn('FALHA', self.log)

    def test_menu_traduzido(self):
        with GvfIso(self.saida) as g:
            _, menu = tyo.parse(g.entry(7, 13))
        with GvfIso(self.iso) as g:
            _, orig = tyo.parse(g.entry(7, 13))
        self.assertEqual(len(menu), len(orig))
        self.assertNotEqual(menu, orig)

    def test_sha1_esperado(self):
        esperado = os.environ.get('LOH3_SHA1')
        if not esperado:
            self.skipTest('defina LOH3_SHA1 para conferir byte a byte')
        h = traduzir.sha1_arquivo(self.saida)
        self.assertEqual(h, esperado)


if __name__ == '__main__':
    unittest.main()
