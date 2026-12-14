# Build price check (price_build.py)

## What it does

1. Downloads the build from poe.ninja (or reads a local XML with `--league`).
2. Lists the equipped items of the active item set (both weapon sets) and the jewels socketed in the tree. Flasks and charms only with `--all`.
3. For each item, searches the public trade API (`/api/trade2/search`, anonymous, online sellers, sorted by price):
   - **Unique**: same name and base, any rolls.
   - **Rare**: same item class, "count" group with the item's explicit mods at >= 85% of their values. Starts by
     requiring all but one mod and drops one at a time (down to half) until there are 5+ listings.
4. Fetches the 10 cheapest, converts every price with poe.ninja's currency rates (`/poe2/api/economy/exchange/current/overview`)
   and reports `low` (2nd cheapest) and `typical` (median of those 10), plus totals in divine and exalted.
5. Prints a trade search link per item.

## How to present it

- Lead with the total range (low - typical) in the currency the user thinks in (usually divine; exalted for cheap builds).
- Name the 2-3 items that make up most of the cost: that is what decides whether the build is affordable.
- `conf = weak` rows (fewer than 5 matches, or several mods dropped) and rows marked `NOT PRICED`: say so, and give the
  search link so the user can judge. Never present them as solid numbers.
- Say what is **not** included: skill gems, runes/soul cores in sockets, flasks/charms (unless `--all`), and that these
  are asking prices of online sellers right now, not sale prices.

## Known weaknesses

- Every mod weighs the same. A rare whose value is in one or two mods (a +skill-level, a huge damage roll) can come out
  far too cheap; one with many average mods can come out too dear. The trade link is the real check.
- Base type, item level, quality, sockets, runes and implicits are ignored for rares.
- Uniques ignore rolls and corruption; a perfectly rolled or corrupted unique can be worth many times the typical price.
- Mods the trade site has no stat for are listed as "mod not searchable" and left out.

## Rate limits

The trade API allows a handful of searches per minute per IP and answers with multi-minute timeouts when exceeded. The
script spaces requests from the `X-Rate-Limit-*` headers and waits on 429s, so a full build takes ~3-6 minutes.
If another tool on the same connection uses the trade site at the same time, it will wait longer. If it says the limit is
used up for a long time, stop and tell the user to try later - do not hammer the API.
