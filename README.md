<p align="center">
  <img src="docs/img/banner.jpg" alt="The Legend of Heroes III: Song of the Ocean - Tradução PT-BR" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/plataforma-PSP-003791?style=for-the-badge&logo=playstation&logoColor=white" alt="PSP">
  <img src="https://img.shields.io/badge/idioma-PT--BR-009739?style=for-the-badge" alt="PT-BR">
  <img src="https://img.shields.io/badge/texto-100%25-success?style=for-the-badge" alt="100%">
  <img src="https://img.shields.io/badge/vers%C3%A3o-1.0.0-blue?style=for-the-badge" alt="1.0.0">
  <br>
  <img src="https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/depend%C3%AAncias-nenhuma-brightgreen?style=flat-square" alt="sem dependências">
  <img src="https://img.shields.io/badge/testes-unittest-informational?style=flat-square" alt="testes">
  <img src="https://img.shields.io/badge/licen%C3%A7a-MIT-lightgrey?style=flat-square" alt="MIT">
</p>

<p align="center">
  Tradução de fã para <b>português do Brasil</b> de <i>The Legend of Heroes III: Song of the Ocean</i> (PSP, ULUS-10144).<br>
  Um único script em Python aplica a tradução na <b>sua</b> ISO, sem instalar nada.
</p>

---

## Sobre o jogo

*Song of the Ocean* (英雄伝説V 海の檻歌) é o terceiro capítulo da trilogia Gagharv da Nihon Falcom, lançado no
Ocidente pela Bandai Namco para PSP em 2007. Você acompanha a Companhia McBain — o velho trovador McBain, a neta
Una e o jovem Forte — numa turnê pelo mundo em busca das Pedras de Ressonância e da lendária Melodia Perdida.

## Progresso

| Parte do jogo | Situação |
|---|---|
| Diálogos e eventos (todos os mapas) | ✅ 100% traduzido e revisado |
| Menus, sistema, mensagens de batalha | ✅ 100% |
| Itens, magias, monstros e lugares (nomes e descrições) | ✅ 100% |
| Livros do jogo (Cavaleiro Boneco, Fred, o Vigarista, Melodia da Água…) | ✅ 100% |
| História do mundo / Álbum do Luar | ✅ 100% |
| Fonte com acentos (á à â ã é ê í ó ô õ ú ç e maiúsculas) | ✅ desenhada e inserida |
| Quebra de linha automática pela largura real da fonte | ✅ |
| Textos dentro de imagens (títulos de capítulo, logo) e vídeos | ❌ continuam em inglês |

**23.749** frases únicas traduzidas (≈ **1,6 milhão** de caracteres de texto original), com revisão fina
comparando cada frase com o inglês.

## Capturas

<p align="center">
<img src="docs/img/tela-01.jpg" width="49%" alt="Forte: O amador é VOCÊ!">
  <img src="docs/img/tela-02.jpg" width="49%" alt="Una: Vamos começar o processamento">
  <img src="docs/img/tela-03.jpg" width="49%" alt="Carta do Shao: Querido Maestro">
  <img src="docs/img/tela-04.jpg" width="49%" alt="Livro Melodia da Água: 24 Pedras de Ressonância">
  <img src="docs/img/tela-05.jpg" width="49%" alt="Una conversando com a Vovó Shela">
  <img src="docs/img/tela-06.jpg" width="49%" alt="McBain: Você vai tocar melhor se tocar a cítara">
</p>

## Como aplicar

### 1. O que você precisa

- O seu dump do UMD **The Legend of Heroes III: Song of the Ocean (USA)**, ID **ULUS-10144**, em formato `.iso`
  (CSO/PBP: converta para ISO antes). Este repositório **não** contém o jogo.
- [Python 3.9 ou mais novo](https://www.python.org/downloads/). Não precisa instalar nenhuma biblioteca.

### 2. Baixe e rode

```bash
git clone https://github.com/perrijuan/legend-of-heroes-iii-song-of-the-ocean-ptbr.git
cd legend-of-heroes-iii-song-of-the-ocean-ptbr
python traduzir.py "Legend of Heroes III, The - Song of the Ocean (USA).iso"
```

(Ou baixe o ZIP pelo botão **Code → Download ZIP**.) No Windows use o Prompt de Comando ou o PowerShell na
pasta do repositório; troque `python` por `py` se for o seu caso.

O script faz tudo sozinho e mostra cada etapa:

```
[1/5] Conferindo a ISO        -> reconhece a versão USA original (recusa ISO já modificada)
[2/5] Validando a tradução    -> confere tags, páginas e caracteres de cada frase contra o texto da sua ISO
[3/5] Aplicando o texto       -> fonte com acentos + quebra de linha por largura em pixels
[4/5] Gravando a ISO traduzida -> "<nome original> (PT-BR).iso" na mesma pasta
[5/5] Verificando a ISO gerada -> estrutura, todas as cópias do texto e o resto da ISO intacto
```

A ISO original **não é alterada**. Para escolher o nome da saída: `python traduzir.py JOGO.iso -o "LoH3 PT-BR.iso"`.

Partindo do dump USA correto, a ISO gerada tem este SHA-1:

```
592ccb7f2c8fc29294749a9a12b611712ff431a9  LoH3 PT-BR v1.0.0
```

### 3. Jogue

- **PPSSPP** (PC, Android, etc.): abra a ISO `(PT-BR)` normalmente.
- **PSP com CFW**: copie a ISO para `ISO/` no Memory Stick.

## Problemas conhecidos

- Os cartões de capítulo ("Overture", "Travelers' Prelude"…), a logo e os vídeos são imagens e ficaram em inglês.
- Alguns nomes de itens e magias foram abreviados para caber nas colunas dos menus.

Achou um erro? Abra uma [issue](../../issues) com print e a frase em inglês, ou mande um PR (veja abaixo).

## Para tradutores e revisores

```bash
python traduzir.py JOGO.iso --extrair-ingles ingles.json   # texto original da SUA ISO, com ids
python traduzir.py JOGO.iso --so-validar -v                # valida traducao/ptbr.json sem gerar ISO
python -m unittest -v                                      # testes (sem a ROM)
LOH3_ISO="caminho/JOGO.iso" python -m unittest -v          # + teste completo com a ISO real
```

- `traducao/ptbr.json` — toda a tradução (`{id: texto}`, id = SHA-1 da frase original).
- `traducao/glossario.json` — termos fixos (inglês → português).
- `lohtrad/` — leitura da ISO e dos formatos do jogo (GVF, FOX, ZCMP, TYO, fonte 2bpp), codificação do texto,
  quebra de linha e reconstrução da ISO.
- Guia completo: [CONTRIBUINDO.md](CONTRIBUINDO.md).

### Como funciona (resumo técnico)

O texto fica em tabelas `TYO` dentro do arquivo `GVF_DAT.BIN`, várias delas duplicadas dentro de containers
`FOX` e `FOX` comprimidos (`ZCMP`, zlib). O script troca cada tabela no `GVF` e em **todas** as cópias embutidas,
remonta o `GVF_DAT.BIN`/`GVF_TBL.BIN` e regrava a ISO. Os acentos usam o bloco cirílico SJIS (`0x8440`–`0x8457`),
que o jogo nunca usa: os glifos são gerados a partir das letras da própria fonte do jogo.

## Créditos

- Tradução, revisão, ferramentas e fonte PT-BR: **perrijuan**.
- *The Legend of Heroes III: Song of the Ocean* © Nihon Falcom. Publicado no Ocidente por Bandai Namco Games.

## Aviso legal

Projeto de fã, sem fins lucrativos e sem relação com a Nihon Falcom ou a Bandai Namco. Este repositório não
distribui o jogo, a ISO nem o script original em inglês: o patch só funciona sobre um dump feito a partir do
seu próprio UMD. Se gostou, apoie a série comprando os jogos oficiais.
