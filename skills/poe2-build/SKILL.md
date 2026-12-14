---
name: poe2-build
description: Path of Exile 2 build calculator and price checker that runs the real Path of Building (PoB-PoE2) headless - DPS, projectiles, EHP, resistances, plus what the gear costs on the trade market. Use it WHENEVER the user talks about a PoE2 / Path of Exile 2 build and wants numbers or a decision - which weapon/bow/item is better, comparing a list or a trade link (pathofexile.com/trade2), "is X worth swapping for Y", passive tree review (wrong node, weak node, next node), support gem or gem level tests, checking that a buff is in the calculation, comparing the character with others on poe.ninja ("why am I weaker than them"), or how much a build costs / how much currency to copy it. Also when they paste a poe.ninja/poe2/profile or poe.ninja/poe2/builds link, a PoB code, or say "my build". Do not answer these from memory - run this skill's scripts.
---

# PoE2 build math with Path of Building

The user wants **a calculated answer**, not theory: "is this bow better?", "which node do I drop?", "how much is this
build?". Every number you give must come from PoB running the user's real build, or from the live market. Guesses go
badly wrong in this game (damage conversion, multipliers hidden in supports, weapon-set passives), and the user spends
in-game currency on what you say.

## How it runs

PoB is a Lua program. `scripts/runlua.py` loads the LuaJIT bundled with PoB and runs a Lua script against a build:

```
python <skill>/scripts/runlua.py <skill>/scripts/<script>.lua <args>
```

`<skill>` is this skill's folder (the base directory you were given when the skill loaded).

- First use: `python <skill>/scripts/setup.py` clones PoB to `~/.poe2-build/PathOfBuilding-PoE2`. Run it again after a
  game patch (it pulls). A `PathOfBuilding-PoE2` folder in the project, or `POB2_DIR`, takes precedence.
- The Lua scripts need **Windows** (they load PoB's `lua51.dll`). `price_build.py`, `fetch_build.py` and the ladder
  Python scripts work anywhere. On another OS, say so instead of improvising numbers.
- Run Python that reads downloaded files with `python -I`. Run from any folder; relative paths are fine.
- Keep builds and item lists in a `builds/` folder of the user's project. Variants and long outputs go in the session's
  temporary/scratch folder, with a new name each run: an old output from another build is easy to mistake for the new one.

## Always start here: download the build and verify it

```
python <skill>/scripts/fetch_build.py <poe.ninja profile URL> builds/<character>.xml
python <skill>/scripts/runlua.py <skill>/scripts/stats.lua builds/<character>.xml
```

`stats.lua` prints `check ... OK` when the local calculation matches what poe.ninja published. **If it says MISMATCH,
stop and find out why** before comparing anything - every later number inherits the error. Download again whenever the
user says they changed something (poe.ninja takes a little while to update). poe.ninja details (endpoint, private
profiles, listing other characters): `references/poeninja.md`.

The build comes with the configuration poe.ninja exported (charges, buffs). If the user says "X must be active", check
with `inspect.lua build.xml` (buffs, charges, MORE multipliers, "gain as extra", damage by type) instead of assuming. If
it is not active, turn it on in the XML (`<Config>` section) and show before/after.

## Tasks

### Which item is better (list or trade link)

1. Write the items to a text file in PoB format, one block each. How to read a trade page and the exact format: `references/items.md`.
2. `runlua.py compare_items.lua build.xml items.txt [--slot "Weapon 1"] [--sort clear|dps|ehp]`
3. Read every item's warning lines too:
   - `CANNOT USE YET` - level or attribute missing (only what the item adds; what the build already lacked is shown by `stats.lua`). Say it together with the recommendation, not after they buy.
   - `not calculated` - PoB did not understand that mod. Decide whether it matters for the user's skill. If it does,
     either teach PoB (as `pob.lua` does for "Surpassing chance") or warn that the item is worth more than the table shows.
     A mod for another kind of skill (e.g. "Bow Rain Skills..." on every Obliterator Bow, for an Ice Shot user) is noise.
   - `weapon: ... weapon DPS` - must match the listing; if it does not, you transcribed it wrong.

Slots: `Weapon 1`, `Weapon 2`, `Helmet`, `Body Armour`, `Gloves`, `Boots`, `Amulet`, `Ring 1`, `Ring 2`, `Belt`.

### Passive tree

```
runlua.py tree.lua build.xml [--items items.txt --item "name" --slot "Weapon 1"] [--dist 4] > out.txt
runlua.py swap.lua build.xml --remove id,id --add id,id [--items ... --item ...]
```

`tree.lua` measures every allocated node (removing it) and every nearby node (adding its path). The output runs past a
thousand lines: save it and read the top of each section (allocated; top 25 for defence; everything by damage). For a
node the user named, search for its name (raise `--dist` if it is missing). Before suggesting a swap, run `swap.lua`
with the whole set - effects do not add up, and it warns when a removal strands other nodes or an attribute falls short.

If the user is switching weapons, analyse the tree **with the new weapon** (`--items/--item`); node values change with it.

Options on different axes (one gives damage, the other defence) or with different costs: show both with their point cost
and gain, and recommend by the user's goal - there is no single formula. The export does not say how many unspent points
the character has: talk about "the next point" or about swaps, or ask.

### Compare with other characters ("what do they have that I don't")

```
python <skill>/scripts/ladder_fetch.py <league slug> list.txt builds/ladder/<name>
python -I <skill>/scripts/ladder_compare.py builds/ladder/<name> build.xml freq.txt [min_level]
runlua.py ladder_tree.lua build.xml freq.txt [--items ... --item ...]
```

`ladder_compare.py` compares stats, each skill's supports and items per slot; `ladder_tree.lua` shows ascendancy and the
popular nodes the user lacks, with the gain measured in PoB. How to build `list.txt` from a builds page: `references/poeninja.md`.
The biggest gap is usually **not** in the tree (level, a missing support, gem level, resistances): look at everything before answering.

### Gems

```
python <skill>/scripts/variant.py build.xml var.xml --add "Ice Shot=Execute III" --level "Ice Shot=18" [--remove "Skill=Support"] [--donor builds/ladder/<name>]
runlua.py stats.lua build.xml var.xml [--items ... --item ...]
```

`stats.lua` with several XMLs compares each with the first. Use `--donor` when you have downloaded builds: the gem comes with the right ids.

### How much does a build cost

```
python -I <skill>/scripts/price_build.py <poe.ninja profile URL> [--all] [--only "Weapon 1"] [--json out.json]
```

Prices every equipped item and jewel on the public trade API (no login) and converts with poe.ninja's currency rates.
It takes 5-15 minutes because the trade site allows only ~20 searches per 10 minutes - run it in the background and
tell the user. `--only` prices one slot (or every slot starting with that text) in a minute or two. Read
`references/price.md` before presenting the result: it is an estimate, and the `weak` rows need the search link checked.

## Reading the numbers

- **1-proj DPS** (`CombinedDPS`): PoB's number. Already includes attack speed, crit and hit chance. What matters against a boss / single target.
- **Projectiles**: how many fire per attack (fraction = chance).
- **All-hit DPS** = 1-proj DPS x projectiles. **This is our arithmetic, not PoB's.** Good for clearing packs; overstates
  single-target damage. Use the user's goal (or ask) and sort by it (`--sort`).
- **EHP**: how much damage the character survives, including evasion/resistances. Good for comparing defence between options.

## Mistakes already made (do not repeat)

- **"Fixing" gear that looked wrong.** A wand next to a bow looked like a mistake; it was the Arcane Archery keystone.
  Before touching the user's setup, find the keystone/unique that explains it - or ask.
- **Calling nodes useless because they give 0 DPS.** Weapon set II nodes give 0 to the main skill on purpose (they serve
  the skill used in the other set). Compare with the ladder before saying they are wrong.
- **Suggesting removing a node that looks like a leaf.** It may anchor a weapon-set branch ("allocated neighbours" > 1 in `tree.lua`). Confirm with `swap.lua`.
- **Item/tree line ignored by PoB** (e.g. extra arrow chance on bows). The table comes out wrong without warning. Always read `not calculated`.
  A patch must cover three places: list items, equipped items (their text is inside the XML) and the tree - `pob.load` does all three.
  The `check OK` only compares single-projectile DPS; it does not prove the projectile count is right.
  Quick test: the equipped item, copied into the list, must give exactly the same row as `[CURRENT]`.
- **Made-up base types** are not recognised. Use the real base name from the listing.
- **Adding effects up by hand.** Supports and nodes interact; build the variant and run it.

## Answering

Short, in the user's language. Lead with the conclusion ("X is best, +N%"), then a small table (only the columns that
decide), then what they need so they do not get it wrong: missing requirement, uncalculated line, which number is your
arithmetic and not PoB's, how many characters/items were left out and why. If you changed your mind about something you
said earlier, say so plainly. Never buy, never message a seller, never click anything on the trade site beyond reading -
buying is the user's call.
