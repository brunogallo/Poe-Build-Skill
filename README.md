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
