# For AI agents

For Grand Expedition farming and its tablet searches, follow [the Expedition skill](skills/poe2-expedicao/SKILL.md).

For Abyss or Breach farming and tablet budgets, follow [the abyss skill](skills/abyss/SKILL.md).
 If a user asks you anything about a Path of Exile 2 build (items, passive tree, gems,
comparing with other characters, build price), read and follow [`skills/poe2-build/SKILL.md`](skills/poe2-build/SKILL.md);
the scripts it uses are in `skills/poe2-build/scripts`. Do not answer from memory.

If you are changing this repository:
- Keep every number traceable to Path of Building or to the market; label any arithmetic of your own.
- Test Lua scripts with `python skills/poe2-build/scripts/runlua.py skills/poe2-build/scripts/stats.lua <build.xml>`:
  the `check` lines must say OK on an unmodified poe.ninja export.
- Keep `price_build.py` within the trade API rate limits; never add authentication or cookies.
