# Poe Build Skill

**A Path of Exile 2 build calculator for Claude.** Paste your poe.ninja link and ask in plain words: *"which of these
bows is better for mapping?"*, *"which passive should I drop?"*, *"why do other Ice Shot players do twice my damage?"*,
*"how much would this build cost?"*. Claude runs the real [Path of Building](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2)
engine on your character and answers with numbers instead of guesses.

> 🇧🇷 [Resumo em português](#português) no fim da página.

---

## What it can do

| Ask something like | What happens |
|---|---|
| "my build: `poe.ninja/poe2/profile/...`" | Downloads the character, recalculates it in PoB and checks the result matches poe.ninja to the point. |
| "which of these is better?" + a trade link, a list, or a description | Swaps every item into your build and ranks them by DPS, all-projectile DPS or EHP. Warns about level/attribute requirements and mods PoB can't calculate. |
| "review my passive tree" | Measures what every allocated node is worth and what every nearby node would give, then verifies a full swap before recommending it. |
| "should I take Acceleration or Beastial Skin?" | Prices both in points, damage and survivability. |
| "add Execute III" / "what if my gem were level 18?" | Builds a variant of your build and compares. |
| "compare me with the others on this poe.ninja builds page" | Downloads the ladder, compares stats, supports, gem levels, items and tree, and measures the gap in PoB. |
| `/poe-build:price <poe.ninja link>` | Prices every equipped item and jewel on the live trade market and totals the build in divine/exalted (takes 5-15 minutes). |

Example answer:

```
Storm Wing is only slightly better for clearing (+6%); the real gain is single target (+19%).
You can't equip it yet: it needs 163 Dex, you have 143.

| Bow               | 1-proj DPS   | Arrows | All-hit DPS | Attacks/s |
|-------------------|--------------|--------|-------------|-----------|
| Storm Wing (6 div)| 274k (+19%)  | 3.1    | 850k (+6%)  | 2.20      |
| Pain Volley       | 230k         | 3.5    | 803k        | 1.94      |
```

## Abyss and Breach farming

Ask for three tablets within one total budget, e.g. *"Find a Breach setup for 30 chaos in Conquerors of Wraeclast."*
The [abyss skill](skills/abyss/SKILL.md) compares distinct offers for ten maps and rechecks the chosen listings.
It reports the price per map excluding Waystones. Prices depend on the sampled offers and exchange rates.

The plugin includes both skills. For manual installation, copy [skills/abyss](skills/abyss) or extract
[abyss.zip](abyss.zip). For text-only assistants, paste [the portable instructions](abyss-portatil.md)
and supply listings if the assistant cannot access Trade. The guide and script output are in Portuguese.

Live searches only require Python 3.9+ and internet access. Run from the repository root and specify your league.

```sh
python -I -X utf8 skills/abyss/scripts/abyss.py 5 div --league "Conquerors of Wraeclast"
python -I -X utf8 skills/abyss/scripts/abyss.py 30 chaos --farm breach --league "Conquerors of Wraeclast"
```

## Install

### As a Claude Code plugin (recommended)

```
/plugin marketplace add brunogallo/Poe-Build-Skill
/plugin install poe-build@poe-build
```

or from a terminal:

```
claude plugin marketplace add brunogallo/Poe-Build-Skill
claude plugin install poe-build@poe-build
```

This installs the `poe2-build` skill (Claude uses it automatically when you talk about a PoE2 build) and the
`/poe-build:price` command.

### Manually (Claude Code or any agent that reads skills)

Copy `skills/poe2-build` into your skills folder:

- Claude Code, all projects: `~/.claude/skills/poe2-build`
- Claude Code, one project: `<project>/.claude/skills/poe2-build`

Optional: copy `commands/price.md` to `~/.claude/commands/poe2-price.md` for a `/poe2-price` command.

### Requirements

- **Windows** for the build calculations (they load the Lua runtime bundled with Path of Building).
  The price check and the downloads are plain Python and work on any OS.
- **Python 3.8+** and **git**.
- Path of Building PoE2 itself. The first time, Claude runs `skills/poe2-build/scripts/setup.py`, which clones it to
  `~/.poe2-build/PathOfBuilding-PoE2`. Run it again after a game patch to update PoB's data. You can also point
  `POB2_DIR` at an existing clone.

No API keys, no login. Your poe.ninja profile has to be public.

## Using it

Just talk to Claude:

```
my build: https://poe.ninja/poe2/profile/<account>/<league>/character/<name>
I'm mapping, I want packs to die faster. Which of these bows should I buy?
https://www.pathofexile.com/trade2/search/poe2/...
```

```
analyse my passive tree: anything wasted, anything better nearby?
```

```
look at the bow + wand Acolyte of Chayula players here and tell me what makes me weaker than them:
https://poe.ninja/poe2/builds/<league>?class=...&skills=...
```

```
/poe-build:price https://poe.ninja/poe2/profile/<account>/<league>/character/<name>
```

Reading trade-site searches needs a browser tool (e.g. Claude in Chrome) and you logged in on pathofexile.com.
Without one, paste the items as text (Ctrl+C on an item in game) or describe them.

### Price check output

```
slot           rarity  item                                        low      typical found conf  matched
Weapon 1       RARE    Pain Volley, Obliterator Bow             6.0 ex     0.12 div     6 weak  3 of 6 mods (7 on item, 2 key)
Weapon 2       UNIQUE  Adonia's Ego, Siphoning Wand           0.58 div     1.00 div     9 ok    unique
Body Armour    RARE    Havoc Suit, Runeforged Hardleather Coat 1.00 div    1.00 div     5 ok    4 of 5 mods (5 on item)
Amulet         UNIQUE  Yoke of Suffering, Bloodstone Amulet   2.00 div    14.00 div     8 ok    unique
...
TOTAL                  (14 of 14 items priced)                4.67 div    17.64 div

- Weapon 1: no listing has all its key mods; the price is a floor - the item is probably worth more.
```

Plus a trade search link for every item, so you can check the estimate yourself. `--only "Weapon 1"` prices a single
slot in a minute or two.

## How it works

```
poe.ninja ──PoB code──▶ build.xml ──▶ Path of Building (headless, LuaJIT) ──▶ numbers ──▶ Claude's answer
                                         ▲
                     items / passives / gems to test
```

- **Builds** come from poe.ninja's public Path of Building export of your character.
- **Calculations** are Path of Building's own calc engine, run without its window by `scripts/runlua.py`.
  Every analysis first checks that the recalculated DPS equals what poe.ninja shows; if it doesn't, Claude stops and investigates.
- **Prices** come from the public trade API (anonymous searches, online sellers) and poe.ninja's currency rates.

Scripts, all under [`skills/poe2-build/scripts`](skills/poe2-build/scripts):

| Script | Does |
|---|---|
| `setup.py` | Installs / updates Path of Building PoE2 |
| `fetch_build.py` | poe.ninja profile → build XML |
| `stats.lua` | Main numbers of one or more builds, with the poe.ninja check |
| `inspect.lua` | Where the damage comes from: buffs, charges, multipliers, damage types |
| `compare_items.lua` | Ranks a list of items in a slot |
| `tree.lua` / `swap.lua` | Passive tree value per node / verify a whole swap |
| `variant.py` | Copy of the build with gems added, removed or levelled |
| `ladder_fetch.py` / `ladder_compare.py` / `ladder_tree.lua` | Compare with other characters |
| `price_build.py` | Market price of the build's gear |

The agent instructions are in [`skills/poe2-build/SKILL.md`](skills/poe2-build/SKILL.md), with details in
[`references/`](skills/poe2-build/references).

## Accuracy and limits

- **1-projectile DPS** is Path of Building's number. **All-projectile DPS** (DPS × projectiles) is simple arithmetic
  added for clear speed; it overstates single-target damage, and Claude says so.
- Path of Building doesn't understand every new mod yet. The scripts flag every item line that isn't in the
  calculation, and patch the ones known to matter (e.g. bows' *Surpassing chance to fire an additional Projectile*).
- Results are only as current as your poe.ninja profile and your Path of Building clone. Update both after changes and patches.
- The price check is an estimate: rares are matched on their key mods (skill levels, extra projectiles, movement speed)
  plus most of their other mods, uniques ignore rolls, and gems/runes aren't counted. A rare so good that nothing like it
  is listed can only be priced as a floor. Rows marked `weak` deserve a look at the search link.
- Claude never buys, whispers sellers or acts on the trade site for you.

## Fair use

The scripts use only public endpoints, with no login or cookies, identify themselves with this repository's URL, and
stay inside the trade API's rate limits, including the unpublished ~20 searches per 10 minutes (a full price check
deliberately takes 5-15 minutes, and searches you make on the trade website at the same time count too). Please don't modify them to hammer poe.ninja or pathofexile.com.

## Credits

- [Path of Building Community (PoE2)](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2): the calculation engine.
- [poe.ninja](https://poe.ninja): build exports and currency rates.
- Grinding Gear Games: Path of Exile 2 and the trade API.

This project is not affiliated with or endorsed by Grinding Gear Games, poe.ninja or Path of Building Community.

## License

[MIT](LICENSE)

---

## Português

**Calculadora de builds de Path of Exile 2 para o Claude.** Mande o link do seu personagem no poe.ninja e pergunte do seu
jeito: *"qual desses arcos é melhor para limpar mapa?"*, *"que ponto da árvore eu tiro?"*, *"por que os outros fazem o dobro
do meu dano?"*, *"quanto custa essa build?"*. O Claude roda o Path of Building de verdade com a sua build e responde com números.

**Instalar (Claude Code):**

```
/plugin marketplace add brunogallo/Poe-Build-Skill
/plugin install poe-build@poe-build
```

Ou copie `skills/poe2-build` para `~/.claude/skills/`.

**Precisa de:** Windows (para os cálculos; o preço roda em qualquer sistema), Python 3.8+ e git. Na primeira vez o
Claude instala o Path of Building sozinho (`setup.py`). Perfil do poe.ninja público.

**Preço da build:** `/poe-build:price <link do poe.ninja>`. Busca cada item no trade, converte com as cotações do
poe.ninja e soma em divine/exalted. Demora 5-15 minutos por causa do limite de pedidos do trade (`--only "Weapon 1"`
precifica um slot só). É uma estimativa: as linhas `weak` merecem conferência no link de busca.

O Claude responde no seu idioma. Ele nunca compra nem fala com vendedor por você.

## Abyss e Breach

A skill [abyss](skills/abyss/SKILL.md) procura **três tablets para dez mapas** no PoE Trade. Informe o farm, a liga e o orçamento total. Ela compara ofertas de compra imediata, converte moedas com o poe.ninja e mostra o total, o saldo, o custo por mapa e os links das buscas. Waystones e outros consumíveis ficam fora do cálculo.

### Exemplos de pedidos

- “Use $abyss para montar Abyss com até 1 Divine no total.”
- “Tenho 30 Chaos para Breach. Quero farmar amuletos. Mostre os tablets e como configurar a Genesis Tree.”
- “Use $abyss para procurar os três tablets das imagens com 5 Divines, sem reduzir os valores.”

### Como usar em outras IAs

[Baixe o pacote completo](abyss.zip) e extraia a pasta `abyss`. Para usar em um chat que aceita apenas texto, copie [as instruções e o guia em um único arquivo](abyss-portatil.md) e acrescente seu pedido no final.

Copie a pasta inteira [`abyss`](skills/abyss) para a pasta de skills do assistente ou anexe seu conteúdo à conversa. Se a IA não reconhecer skills, envie o [SKILL.md](skills/abyss/SKILL.md) e o [guia dos dois farms](skills/abyss/references/farms.md) como instruções. Peça para seguir o roteiro manual ou envie o resultado do comando abaixo. Acesso a preços ao vivo depende de internet e acesso ao Trade. A IA pode comparar anúncios que você fornecer quando não tiver essas ferramentas.

### Como rodar sem IA

Use Python 3.9 ou superior com a biblioteca padrão. Na raiz do projeto, rode um dos exemplos. Em sistemas com o comando `python3`, use-o no lugar de `python`.

```sh
python -I -X utf8 skills/abyss/scripts/abyss.py 1,5 div
python -I -X utf8 skills/abyss/scripts/abyss.py 30 chaos --farm breach
python -I -X utf8 skills/abyss/scripts/abyss.py 100 ex --farm hiveblood
python -I -X utf8 skills/abyss/scripts/abyss.py 5 div --strict
```

| Opção | Uso |
|---|---|
| `--farm abyss` | Dois Abyss e um Irradiated, com prioridade para os sufixos do guia. Padrão. |
| `--farm triple` | Três Abyss, quando preferir substituir o Irradiated. |
| `--farm breach` | Três Breach com quantidade de Wombgifts. |
| `--farm hiveblood` | Três Breach com quantidade de Hiveblood. |
| `--strict` | Em Abyss, exige os valores das três imagens. Em Breach, exige pelo menos 50% do recurso escolhido e dois bônus por tablet. |
| `--fast` | Usa só as buscas econômicas para reduzir a espera. |
| `--league "Conquerors of Wraeclast"` | Substitua o nome da liga padrão para pesquisar outra. |
| `--save ofertas.json` | Grava uma amostra local com preços, filtros e cotações. |
| `--input ofertas.json` | Testa outro orçamento na amostra salva, sem rede. Mantém o farm da consulta original. |

As cotações e o estoque mudam. A ferramenta compara uma amostra, respeita limites de consulta e não compra itens. Se a API responder com HTTP 429, espere o tempo indicado. Para escolher os bônus e preparar o mapa, consulte o [guia de Abyss e Breach](skills/abyss/references/farms.md) baseado nos vídeos do ChibaTTV.
