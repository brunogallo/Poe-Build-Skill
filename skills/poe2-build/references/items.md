# Items: reading the trade site and writing PoB format

## Reading a trade page (pathofexile.com/trade2)

- Searches only open when the user is logged in. Open the link in their browser (if you have browser tools); if it asks
  for a login, ask the user to log in and tell you. Never type a password. If a Cloudflare "Just a moment..." page shows
  up, wait - do not click it.
- Read the page text. Each result has name, base, quality, damage, attacks/s, requirements, mods, price.
- Do not click "Whisper", "Travel to Hideout" or anything that contacts the seller.
- Listings disappear fast. If the user takes a while to decide, re-read the page before sending a link to an item.
- The DPS shown on a listing is normalised to 20% quality. To check your transcription against the listing, compare it
  with the `weapon DPS` that `compare_items.lua` prints using `Quality: 20`; for the real calculation use the item's true quality.

## Item described in chat or in a screenshot

Build the block yourself in the format below from what the user wrote. There is no listing to check against, so show
them the `weapon DPS` and attacks/s that came out, so they can confirm it is the same item.

## Item format (one block; blocks separated by a blank line)

```
Rarity: RARE
Pain Volley (8 div)
Obliterator Bow
Quality: 20
Implicits: 3
{enchant}{rune}Bow Attacks fire an additional Arrow
{enchant}{rune}Bonded: 20% increased Projectile Speed
Bow Rain Skills fire 50% increased number of Projectiles
57% increased Physical Damage
+149 to Accuracy Rating
35% reduced Attribute Requirements
Bow Attacks have +100% Surpassing chance to fire an additional Projectile
55% increased Physical Damage
Adds 19 to 40 Physical Damage
+2 to Level of all Attack Skills
```

- Line 2 = name. Put the price in parentheses in the name: it shows up in the result table.
- Line 3 = the real base, exactly as on the listing (unknown base = "unknown base type").
- `Implicits: N` = how many of the following lines are implicit. **Runes and enchantments count here** and take the
  `{enchant}{rune}` prefix; then comes the base implicit (if any). The rest are explicit mods, one per line, in English.
- Unique: `Rarity: UNIQUE`. Corrupted: add a `Corrupted` line at the end.
- Do not write damage, attacks/s or requirements: PoB computes them from base, quality and mods.
- Text copied in game with Ctrl+C over an item also works as a block.
- No need to add the current item: the `[CURRENT]` row is always in the table.

## Checking

After `compare_items.lua`, for each item: do `weapon DPS` and attacks/s match the listing? Is there a `not calculated`
line that matters for the skill? Any `ERROR`? Only then trust the ranking.
