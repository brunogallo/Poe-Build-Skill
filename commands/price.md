---
description: Estimate how much a PoE2 build's gear costs on the trade market, from a poe.ninja profile link
argument-hint: <poe.ninja profile URL> [--all] [--only SLOT]
---

Price check this Path of Exile 2 build: $ARGUMENTS

Use the `poe2-build` skill. Run its `scripts/price_build.py` with the arguments above (`python -I`), in the background,
since it takes 5-15 minutes; tell the user it is running. If no poe.ninja profile URL was given, ask for one.

When it finishes, follow the skill's `references/price.md` to present the result: total range first, the items that
make up most of the cost, every `weak` or `NOT PRICED` row with its trade link, and what is not included.
Answer in the user's language, briefly.
