# poe.ninja

## One character's build

- Page: `https://poe.ninja/poe2/profile/<account>/<league>/character/<character>`
- PoB code directly (works outside a browser, with User-Agent "Path of Building/2"):
  `https://poe.ninja/poe2/pob/raw/profile/code/<account>/<league>/<character>` - base64url + zlib -> XML.
  `fetch_build.py` does this from the profile URL.
- poe.ninja's HTML pages answer 403 to scripts (Cloudflare); only the endpoint above works without a browser.
- HTTP 401 = private profile. It cannot be downloaded; count how many were left out and tell the user.
- The XML carries `<PlayerStat stat="CombinedDPS" value="..."/>` etc.: the numbers poe.ninja shows, used by the `stats.lua` check.
- A profile URL contains the user's account name. Use it only with poe.ninja; do not send it to other services.

## A list of other characters (builds page)

The user sends something like `https://poe.ninja/poe2/builds/<league>?class=...&skills=...&weaponmode=...`.

1. Open it in a browser (the page only renders there). Let the Cloudflare check pass on its own.
2. Note the total ("Found N characters") and read the links of the rows: each character is a link
   `/poe2/profile/<account>/<league>/character/<character>`. Scroll if the list is longer than what is loaded.
3. Write `account/character` to `list.txt`, separated by `|` or one per line, and check the count matches N.
4. `ladder_fetch.py <league slug> list.txt <dir>` downloads them all (0.7 s between requests; skips files already there).

Interpreting:
- The user's filter may include something they do not have (e.g. a skill granted by an ascendancy notable). That is already a finding: say it.
- The others are often much higher level. `ladder_compare.py` takes a minimum level (default 75) and shows the median;
  separate "they have more levels/gear" from "they made a different choice".
- Popularity is not proof: measure in PoB (`ladder_tree.lua` already measures nodes; use `variant.py` for supports).
  It has happened that the user's choice beat the majority's.
