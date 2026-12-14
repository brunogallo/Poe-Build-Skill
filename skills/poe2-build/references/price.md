# Build price check (price_build.py)

## What it does

1. Downloads the build from poe.ninja (or reads a local XML with `--league`).
2. Lists the equipped items of the active item set (both weapon sets) and the jewels socketed in the tree. Flasks and charms only with `--all`.
3. For each item, searches the public trade API (`/api/trade2/search`, anonymous, online sellers, sorted by price):
   - **Unique**: same name and base, any rolls.
   - **Rare**: same item class (or the exact base when the class is unknown), every **key mod** required (skill levels,
     extra arrows/projectiles, movement speed - they set a rare's price on their own) and a "count" group with the other
     explicit mods at >= 85% of their values: all but one of them, then all but two if that finds fewer than 5
     listings, then half if it still finds none.
     If no listing has every key mod, it allows one missing and flags the price as a floor.
     Desecrated and fractured mods are searched as plain explicit mods.
4. Fetches the 10 cheapest, converts every price with poe.ninja's currency rates (`/poe2/api/economy/exchange/current/overview`)
   and reports `low` (2nd cheapest) and `typical` (median of those 10), plus totals in divine and exalted.
5. Prints a trade search link per item.

## How to present it

- Lead with the total range (low - typical) in the currency the user thinks in (usually divine; exalted for cheap builds).
  If an item is priced as a floor ("no listing has all its key mods"), the total is a floor too: say "at least".
- Name the 2-3 items that make up most of the cost: that is what decides whether the build is affordable.
- `conf = weak` rows (fewer than 5 matches, or several mods dropped) and rows marked `NOT PRICED`: say so, and give the
  search link so the user can judge. Never present them as solid numbers.
- Say what is **not** included: skill gems, runes/soul cores in sockets, flasks/charms (unless `--all`), and that these
  are asking prices of online sellers right now, not sale prices.

## Known weaknesses

- Apart from the key mods, every mod weighs the same. A rare whose value is in a huge damage roll can come out too cheap;
  one with many average mods can come out too dear. A rare good enough that nothing like it is listed can only be priced
  as a floor. The trade link is the real check.
- Base type, item level, quality, sockets, runes and implicits are ignored for rares.
- Uniques ignore rolls and corruption; a perfectly rolled or corrupted unique can be worth many times the typical price.
- Mods the trade site has no stat for are listed as "mod not searchable" and left out.

## Rate limits

Besides the limits in its `X-Rate-Limit-*` headers, the trade search has an unpublished one: about 20 searches per
10 minutes per IP, then a 10-minute block (HTTP 429, "Rate limit exceeded", no rate-limit headers). The script keeps
to 16 searches per 10 minutes, one every 12 s at most, and logs them in `~/.poe2-build/trade_search_log.json` so
back-to-back runs share the budget and respect a block. A full build needs 15-25 searches: 5-15 minutes. Searches the
user makes on the trade website from the same connection count too. To price a single slot use `--only "Weapon 1"`
(or `Ring`, `Jewel`, ...). If it says the limit is used up for a long time, stop and tell the user to try later.
If another tool on the same connection uses the trade site at the same time, it will wait longer. If it says the limit is
used up for a long time, stop and tell the user to try later - do not hammer the API.
