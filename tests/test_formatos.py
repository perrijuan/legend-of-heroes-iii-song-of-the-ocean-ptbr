"""Testes unitários dos formatos e do codec (não precisam da ISO)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lohtrad import font, font_ptbr, fox, textcodec, tyo  # noqa: E402
from lohtrad.texto import string_id, traduzivel  # noqa: E402
from tests.sintetico import fonte_sintetica  # noqa: E402


class TestTyo(unittest.TestCase):
    def test_ida_e_volta(self):
        ss = [b'HEADER', b'Ol\x84\x40', b'', b'Ol\x84\x40', b'fim<R>linha']
        b = tyo.build(ss)
        offs, out = tyo.parse(b)
        self.assertEqual(out, ss)
        self.assertEqual(offs[1], offs[3], 'strings iguais devem compartilhar offset')

    def test_magia_invalida(self):
        with self.assertRaises(AssertionError):
            tyo.parse(b'XXXX' + bytes(8))


class TestFox(unittest.TestCase):
    def test_ida_e_volta_com_alinhamento(self):
        ents = [{'id': 1, 'data': b'abc', 'unk': 7}, {'id': 0x8001, 'data': b'TYO\0' + bytes(30), 'unk': 0}]
        b = fox.build((5, 6), ents, align=0x40)
        hdr, out = fox.parse(b)
        self.assertEqual(hdr, (5, 6))
        self.assertEqual([(e['id'], e['data'], e['unk']) for e in out],
                         [(e['id'], e['data'], e['unk']) for e in ents])
        self.assertTrue(all(e['off'] % 0x40 == 0 for e in out))
        self.assertEqual(len(b) % 0x40, 0)


class TestCodec(unittest.TestCase):
    def test_acentos_viram_bloco_sjis_0x8440(self):
        self.assertEqual(textcodec.encode('á'), b'\x84\x40')
        self.assertEqual(textcodec.encode('Ç'), bytes([0x84, 0x40 + 23]))
        self.assertEqual(len(font_ptbr.ORDEM), 24)

    def test_escape_e_trocas(self):
        self.assertEqual(textcodec.encode('a\\x81\\x63b'), b'a\x81\x63b')
        self.assertEqual(textcodec.encode('\u2026'), b'\x81\x63')
        self.assertEqual(textcodec.encode('\u201cOi\u201d'), b'"Oi"')

    def test_caractere_sem_mapa(self):
        with self.assertRaises(ValueError):
            textcodec.encode('日本')

    def test_decode_orig_ida_e_volta(self):
        raw = b'Hi \x81\x63 <R>there'
        self.assertEqual(textcodec.encode(textcodec.decode_orig(raw)), raw)


class TestFonte(unittest.TestCase):
    def test_build_parse_ida_e_volta(self):
        b = fonte_sintetica()
        f = font.Font(b)
        self.assertEqual(font.Font(f.build()).glyphs, f.glyphs)

    def test_patch_cria_os_24_acentos_sem_mexer_no_ascii(self):
        f = font.Font(fonte_sintetica())
        antes = dict(f.glyphs)
        font_ptbr.patch_font(f)
        for ch, code in font_ptbr.CODIGO.items():
            self.assertIn(code, f.glyphs, ch)
            w, rows = f.glyphs[code]
            base = font_ptbr.BASE_ACENTO.get(ch, ('c' if ch == 'ç' else 'C', None))[0]
            self.assertEqual(w, antes[ord(base)][0], f'{ch} deve ter a largura de {base}')
            self.assertNotEqual(rows, antes[ord(base)][1], f'{ch} deve ter tinta a mais (acento)')
        for c in range(0x20, 0x7f):
            self.assertEqual(f.glyphs[c], antes[c])
        self.assertEqual(font.Font(f.build()).glyphs, f.glyphs)


class TestTexto(unittest.TestCase):
    def test_id_estavel(self):
        self.assertEqual(string_id(b'Hello'), 'f7ff9e8b7bb2')

    def test_traduzivel(self):
        self.assertTrue(traduzivel('Potion'))
        for s in ('dummy', 'SE', '---', 'MAP_01', 'A01', '1,2,3,4'):
            self.assertFalse(traduzivel(s), s)

    def test_frase_com_muitas_virgulas_e_traduzivel(self):
        # regressão: o filtro antigo descartava qualquer frase com 3+ vírgulas (716 falas ficaram em inglês)
        for s in ('Oh, oh, oh, man.', "We're getting started with the processing,<R>so if you're going to fight,"
                  '<R>do it somewhere else, okay?', 'For slashing, piercing, sweeping, etc.'):
            self.assertTrue(traduzivel(s), s)


if __name__ == '__main__':
    unittest.main()
