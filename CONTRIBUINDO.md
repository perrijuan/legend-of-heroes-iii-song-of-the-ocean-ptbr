# Como contribuir com a tradução

Toda a tradução está em `traducao/ptbr.json`: um objeto `{ "<id>": "<texto em PT-BR>" }`.
O `<id>` são os 12 primeiros dígitos hexadecimais do SHA-1 dos bytes da frase original em inglês, então o
mesmo texto tem sempre o mesmo id, em qualquer arquivo do jogo.

## Ver o texto original

O inglês não fica no repositório. Gere a partir do seu dump:

    python traduzir.py "Legend of Heroes III, The - Song of the Ocean (USA).iso" --extrair-ingles ingles.json

`ingles.json` = `{ "<id>": {"en": "...", "cat": "categoria", "arq": "arquivo do jogo"} }`.

## Corrigir uma frase

1. Ache o id em `ingles.json` (busque pelo texto em inglês) e edite o mesmo id em `traducao/ptbr.json`.
2. Valide: `python traduzir.py JOGO.iso --so-validar -v`
3. Rode os testes: `python -m unittest -v` (com `LOH3_ISO=caminho/da.iso` roda também o teste com a ISO real).
4. Gere a ISO e confira no emulador: `python traduzir.py JOGO.iso`

## Regras de formato (o validador checa)

- Preserve todas as tags `<...>` na mesma ordem: `<P>` (nova página), `<C31>`/`<C>` (cor), `<E02>` (expressão do
  rosto), `<I>` (nome de item inserido pelo jogo) etc. O número de `<P>` precisa ser igual ao original.
- `<R>` é quebra de linha e pode ser movida: o script refaz a quebra pela largura real da fonte (418 px nos
  diálogos) e cria páginas extras quando o texto não cabe em 3 linhas.
- Sequências `\x81\x63` são bytes especiais do original (ex.: reticências japonesas): copie literalmente.
- Caracteres aceitos: ASCII, `á à â ã é ê í ó ô õ ú ç` (e maiúsculas), `…` e aspas curvas. Sem `ü ñ è — –`.
- Nomes de item, magia, monstro, lugar e menu: no máximo ~35% maiores que o original (a tela é pequena).

## Padrões da tradução

- Nomes próprios ficam como no inglês (Forte, Una, McBain, Aria, Racos Palma, Weltluna...); títulos e partes
  descritivas são traduzidos ("Captain Thomas" → "Capitão Thomas", "Port of Mooth" → "Porto de Mooth").
- Termos fixos: veja `traducao/glossario.json` (inglês → PT) e a lista abaixo.
  - The McBain Company → Companhia McBain · Water Tribe → Tribo da Água · Resonance Stone → Pedra de Ressonância
  - Resonance Spells → Magias de Ressonância · Doll Knight → Cavaleiro Boneco · Dark Sun → Sol Negro
  - Lullaby → Acalanto · Birth → Nascimento · Bind → Prisão · Vessel → Receptáculo · Karma → Carma
  - Swing Gang → Gangue Swing · Grumble (navio) → Resmungo · Moonlight Album → Álbum do Luar
