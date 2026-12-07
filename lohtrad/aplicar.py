"""Aplica a tradução nos TYO do jogo: codifica, re-quebra as linhas por largura em pixels e gera a fonte PT-BR.

Resultado: {id_recurso: bytes_novos} (id = grupo << 12 | índice), pronto para construir.py.
"""
import re

from . import font, font_ptbr, textcodec, tyo
from .texto import FONTE, arquivos_texto, string_id

TAG = re.compile(rb'<[^>]*>')

DIALOGO_W = 418  # largura útil da caixa de diálogo (px)
DESC_W = 414     # largura útil das descrições de item/magia (px)


class Medidor:
    def __init__(self, fonte):
        self.fonte = fonte

    def glyph_w(self, code):
        g = self.fonte.glyphs.get(code)
        return g[0] if g else 0

    def width(self, b):
        b = TAG.sub(b'', b)
        w = i = 0
        while i < len(b):
            c = b[i]
            if (0x81 <= c <= 0x9f or 0xe0 <= c <= 0xfc) and i + 1 < len(b):
                w += self.glyph_w((b[i + 1] << 8) | c)
                i += 2
            else:
                w += self.glyph_w(c)
                i += 1
        return w

    def wrap(self, core, W):
        """core: bytes de uma página sem <R> nas pontas. Retorna a lista de linhas."""
        words = [w for w in core.replace(b'<R>', b' ').split(b' ') if w != b'']
        lines, cur = [], b''
        for w in words:
            cand = w if not cur else cur + b' ' + w
            if cur and self.width(cand) > W:
                lines.append(cur)
                cur = w
            else:
                cur = cand
        if cur:
            lines.append(cur)
        return lines

    def reflow(self, pt, en, modo, rel):
        """pt/en: bytes. modo: 'dialogo' | 'desc' | 'rotulo'."""
        if modo == 'rotulo':
            return pt
        W = DIALOGO_W if modo == 'dialogo' else DESC_W
        en_lines = [l for page in en.split(b'<P>') for l in split_edges(page)[1].split(b'<R>')]
        W = max(W, max(self.width(l) for l in en_lines))
        maxl = max(len(split_edges(p)[1].split(b'<R>')) for p in en.split(b'<P>'))
        L = max(3, maxl) if modo == 'dialogo' else max(2, maxl)
        out_pages = []
        for page in pt.split(b'<P>'):
            pre, core, suf = split_edges(page)
            lines = core.split(b'<R>')
            if all(self.width(l) <= W for l in lines) and len(lines) <= L:
                out_pages.append(page)
                continue
            nl = self.wrap(core, W)
            if len(nl) <= L:
                out_pages.append(pre + b'<R>'.join(nl) + suf)
            elif modo == 'dialogo':  # não cabe: cria páginas extras de L linhas
                parts = [nl[i:i + L] for i in range(0, len(nl), L)]
                out_pages.append(pre + b'<R><P><R>'.join(b'<R>'.join(p) for p in parts) + suf)
                rel['paginas_extras'] += 1
            else:
                out_pages.append(pre + b'<R>'.join(nl) + suf)
                rel['desc_longa'].append(pt.decode('latin-1')[:120])
        return b'<P>'.join(out_pages)


def split_edges(page):
    """Separa prefixo/sufixo de <R> de uma página."""
    pre = b''
    while page.startswith(b'<R>'):
        pre += b'<R>'
        page = page[3:]
    suf = b''
    while page.endswith(b'<R>'):
        suf += b'<R>'
        page = page[:-3]
    return pre, page, suf


def modo_de(arq, s_en):
    if arq.startswith('g07'):
        i = int(arq[4:])
        if i in (2, 3, 5, 7, 13, 10):
            return 'rotulo'
        if i in (4, 6):
            return 'desc'
        return 'dialogo'
    return 'dialogo' if b'<R>' in s_en or len(s_en) > 40 else 'rotulo'


def fonte_ptbr(gvf):
    return font_ptbr.patch_font(font.Font(gvf.entry(*FONTE)))


def aplicar(gvf, trad, log=print):
    """gvf: GvfIso da ISO original; trad: {id: texto PT}. Retorna (substituicoes, relatorio)."""
    fonte = fonte_ptbr(gvf)
    med = Medidor(fonte)
    rel = {'strings': 0, 'arquivos': 0, 'paginas_extras': 0, 'desc_longa': [], 'rotulo_largo': [], 'erros': []}
    repl = {}
    for arq, g, i in arquivos_texto(gvf):
        _, ss = tyo.parse(gvf.entry(g, i))
        new = list(ss)
        for k, s in enumerate(ss):
            if k == 0:
                continue
            key = string_id(s)
            if key not in trad:
                continue
            try:
                pt = textcodec.encode(trad[key])
            except ValueError as e:
                rel['erros'].append(str(e)[:150])
                continue
            m = modo_de(arq, s)
            pt = med.reflow(pt, s, m, rel)
            if m == 'rotulo' and med.width(pt) > max(med.width(s) * 1.4, med.width(s) + 30):
                rel['rotulo_largo'].append((arq, s.decode('latin-1'), trad[key]))
            new[k] = pt
            rel['strings'] += 1
        if new != list(ss):
            repl[(g << 12) | i] = tyo.build(new)
            rel['arquivos'] += 1
    repl[(FONTE[0] << 12) | FONTE[1]] = fonte.build()
    log(f"  strings aplicadas: {rel['strings']} | arquivos de texto alterados: {rel['arquivos']} | "
        f"páginas extras: {rel['paginas_extras']} | erros: {len(rel['erros'])}")
    return repl, rel
