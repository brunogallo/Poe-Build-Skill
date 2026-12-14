"""Estimate what a Path of Exile 2 build's gear costs on the trade market right now.

usage: python price_build.py <poe.ninja profile URL | build.xml> [--league "League Name"] [--all] [--json out.json]

  <poe.ninja profile URL>  https://poe.ninja/poe2/profile/<account>/<league>/character/<name>
  build.xml                a Path of Building (PoE2) XML; needs --league
  --league                 trade league name (default: taken from the URL)
  --all                    also price flasks and charms (skipped by default: cheap, and they cost requests)
  --json                   also write the full result as JSON

How it prices (rough by design - read the notes it prints):
  unique  -> cheapest online listings of the same unique (rolls, sockets and corruption are ignored)
  rare    -> online listings of the same item class that have most of the same explicit mods at >= 85% of the value
  The estimate is the median of the 10 cheapest matches; "low" is the 2nd cheapest.
Uses only public endpoints, anonymously: pathofexile.com/api/trade2 (search) and poe.ninja (currency rates).
No login, no cookies. It obeys the trade API rate limit headers, so a full build takes a few minutes."""
import sys, re, json, time, html, zlib, base64, argparse, statistics, urllib.request, urllib.parse, urllib.error

UA = "poe2-build-skill/1.0"
TRADE = "https://www.pathofexile.com/api/trade2"
MIN_FACTOR = 0.85

def log(*a): print(*a, file=sys.stderr, flush=True)

class Limiter:
    """Client-side pacing from the X-Rate-Limit-* headers of one policy (search and fetch have separate ones).
    Requests are spaced so the strictest window up to 10 minutes is never exceeded; going over a window
    means a timeout of several minutes, so being slow on purpose is cheaper."""
    def __init__(self, default): self.rules, self.last, self.wait_until = default, 0.0, 0.0
    def interval(self): return max([p / m for m, p in self.rules if p <= 600] or [1]) * 1.1
    def before(self):
        wait = max(self.wait_until, self.last + self.interval()) - time.time()
        if wait > 15: log("   (trade API rate limit: waiting %ds)" % wait)
        if wait > 0: time.sleep(wait)
        self.last = time.time()
    def after(self, headers):
        try:
            rules = [tuple(int(x) for x in r.split(":")) for r in headers.get("X-Rate-Limit-Ip", "").split(",") if r]
            state = [tuple(int(x) for x in r.split(":")) for r in headers.get("X-Rate-Limit-Ip-State", "").split(",") if r]
        except ValueError: return
        if rules: self.rules = [(r[0], r[1]) for r in rules]
        for r, st in zip(rules, state):
            until = 0
            if st[2] > 0: until = st[2] + 1                       # already in a timeout
            elif st[0] >= r[0] - 1: until = r[1] + 1              # window almost full (other tools on this IP count too)
            if until > 1800: sys.exit("The trade API limit for this IP is used up for the next %d minutes. Try again later." % (until // 60))
            if until: self.wait_until = max(self.wait_until, time.time() + until)

SEARCH, FETCH = Limiter([(5, 10), (15, 60), (30, 300)]), Limiter([(12, 4), (16, 12)])

def http(url, data=None, limiter=None, tries=3):
    for attempt in range(tries):
        if limiter: limiter.before()
        req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                     headers={"User-Agent": UA, "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                if limiter: limiter.after(r.headers)
                return r.read()
        except urllib.error.HTTPError as e:
            if limiter: limiter.after(e.headers)
            if e.code == 429 and attempt < tries - 1:
                wait = int(e.headers.get("Retry-After", "60")) + 1
                log("   (429 from the trade API: waiting %ds)" % wait); time.sleep(wait); continue
            raise
    raise RuntimeError("unreachable")

def get_json(url, **kw): return json.loads(http(url, **kw))

# ---------------------------------------------------------------- build
def download_build(url):
    m = re.search(r"/profile/([^/]+)/([^/]+)/character/([^/?#]+)", url)
    if not m: sys.exit("not a poe.ninja profile URL: " + url)
    acc, slug, name = (urllib.parse.unquote(g) for g in m.groups())
    raw = "https://poe.ninja/poe2/pob/raw/profile/code/%s/%s/%s" % tuple(urllib.parse.quote(s) for s in (acc, slug, name))
    req = urllib.request.Request(raw, headers={"User-Agent": "Path of Building/2"})
    try: code = urllib.request.urlopen(req, timeout=40).read().decode().strip()
    except urllib.error.HTTPError as e: sys.exit("poe.ninja answered HTTP %d (401 = private profile)" % e.code)
    return zlib.decompress(base64.b64decode(code.replace("-", "+").replace("_", "/"))).decode("utf8", "replace"), slug, name

HEADER = re.compile(r"^(Unique ID|Item Level|LevelReq|Quality|Sockets|Rune|Implicits|Crafted|Prefix|Suffix|Selected Variant|Variant|League|Source|Radius|Limited to|Spirit|Armour|Evasion|Energy Shield|Ward|Charm Slots|Catalyst|CatalystQuality|Talisman Tier|Has Alt Variant|Selected Alt Variant|Requires|Evasion:|ArmourBasePercentile|EvasionBasePercentile|EnergyShieldBasePercentile|Elder Item|Shaper Item)\b[^:]*:")
FLAGS = {"Corrupted", "Mirrored", "Unidentified", "Sanctified", "Doubly Corrupted", "Twice Corrupted"}

def parse_item(body):
    lines = [html.unescape(l.strip()) for l in body.split("\n")]
    lines = [l for l in lines if l and not l.startswith("<")]
    it = {"rarity": lines[0].split(":")[-1].strip().upper(), "name": lines[1], "base": "", "mods": [], "implicits": [], "corrupted": False}
    rest = lines[2:]
    if it["rarity"] in ("RARE", "UNIQUE") and rest and not HEADER.match(rest[0]): it["base"] = rest.pop(0)
    n_impl = None
    for l in rest:
        if l in FLAGS: it["corrupted"] = it["corrupted"] or "Corrupted" in l; continue
        m = re.match(r"^Implicits: (\d+)", l)
        if m: n_impl = int(m.group(1)); continue
        if HEADER.match(l): continue
        tags = re.findall(r"\{([^}]*)\}", l); text = re.sub(r"\{[^}]*\}", "", l).strip()
        if n_impl is None: continue                      # still in the header
        if n_impl > 0: n_impl -= 1; it["implicits"].append(text); continue
        kind = "fractured" if "fractured" in tags else "desecrated" if "desecrated" in tags else "explicit"
        if any(t in ("rune", "enchant", "implicit") for t in tags): it["implicits"].append(text)
        else: it["mods"].append((kind, text))
    return it

def read_build(xml, include_all):
    items = {i: parse_item(b) for i, b in re.findall(r'<Item id="(\d+)"[^>]*>(.*?)</Item>', xml, re.S)}
    out = []
    sets = re.findall(r"<ItemSet [^>]*>.*?</ItemSet>", xml, re.S)
    active = re.search(r'<Items [^>]*activeItemSet="(\d+)"', xml)
    chosen = next((s for s in sets if active and re.match(r'<ItemSet [^>]*\bid="%s"' % active.group(1), s)), sets[0] if sets else "")
    for slot_tag in re.findall(r"<Slot [^>]*/>", chosen):
        iid = re.search(r'itemId="(\d+)"', slot_tag); slot = html.unescape(re.search(r'name="([^"]*)"', slot_tag).group(1))
        if not iid or iid.group(1) == "0" or iid.group(1) not in items: continue
        if not include_all and re.match(r"(Flask|Charm)", slot): continue
        out.append((slot, items[iid.group(1)]))
    spec = re.findall(r"<Spec .*?</Spec>", xml, re.S)
    act = re.search(r'<Tree [^>]*activeSpec="(\d+)"', xml)
    if spec:
        s = spec[int(act.group(1)) - 1] if act and int(act.group(1)) <= len(spec) else spec[0]
        for n, iid in enumerate(re.findall(r'<Socket [^>]*itemId="(\d+)"', s), 1):
            if iid in items: out.append(("Jewel %d" % n, items[iid]))
    return out

SLOT_CAT = {"Helmet": "armour.helmet", "Body Armour": "armour.chest", "Gloves": "armour.gloves", "Boots": "armour.boots", "Amulet": "accessory.amulet",
            "Ring": "accessory.ring", "Belt": "accessory.belt", "Jewel": "jewel", "Flask": "flask", "Charm": "flask.charm"}
BASE_CAT = [("Crossbow", "weapon.crossbow"), ("Bow", "weapon.bow"), ("Quarterstaff", "weapon.warstaff"), ("Staff", "weapon.staff"), ("Wand", "weapon.wand"),
            ("Sceptre", "weapon.sceptre"), ("Spear", "weapon.spear"), ("Focus", "armour.focus"), ("Buckler", "armour.buckler"), ("Shield", "armour.shield"),
            ("Quiver", "armour.quiver"), ("Talisman", "weapon.talisman"), ("Flail", "weapon.flail"), ("Dagger", "weapon.dagger"), ("Claw", "weapon.claw")]

def category(slot, base):
    for k, v in SLOT_CAT.items():
        if slot.startswith(k): return v
    for k, v in BASE_CAT:
        if re.search(r"\b%s\b" % k, base): return v
    return None

# ---------------------------------------------------------------- trade stats
class Stats:
    def __init__(self):
        self.by = {}
        for g in get_json(TRADE + "/data/stats")["result"]:
            d = self.by.setdefault(g["id"], {})
            for e in g["entries"]: d.setdefault(e["text"].lower().replace("\n", " "), e["id"])
    def find(self, kind, text, cat):
        """mod line -> (stat id, min, max) or None. Value = average of the numbers in the line (how the trade site counts 'Adds # to #')."""
        nums = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", text)]
        tpl = re.sub(r"[+-]?\d+(?:\.\d+)?", "#", text).lower()
        val = sum(nums) / len(nums) if nums else None
        d = self.by.get(kind, {})
        local_ok = cat and (cat.startswith("weapon") or (cat.startswith("armour") and re.search(r"armour|evasion|energy shield", tpl)))
        for t, sign in ((tpl, 1), (tpl.replace("reduced", "increased"), -1), (tpl.replace("less", "more"), -1)):
            if sign == -1 and t == tpl: continue
            for cand in ([t + " (local)"] if local_ok else []) + [t]:
                if cand in d:
                    if val is None: return d[cand], None, None
                    v = round(val * MIN_FACTOR, 1)
                    return (d[cand], v, None) if sign == 1 else (d[cand], None, -v)
        return None

# ---------------------------------------------------------------- pricing
def search(league, query):
    r = get_json("%s/search/poe2/%s" % (TRADE, urllib.parse.quote(league)), data={"query": query, "sort": {"price": "asc"}}, limiter=SEARCH)
    return r.get("id"), r.get("result", []), r.get("total", 0)

def listings(qid, ids, rates):
    if not ids: return []
    r = get_json("%s/fetch/%s?query=%s" % (TRADE, ",".join(ids[:10]), qid), limiter=FETCH)
    out = []
    for x in r.get("result", []):
        p = (x or {}).get("listing", {}).get("price") or {}
        if p.get("amount") and p.get("currency") in rates: out.append((p["amount"] * rates[p["currency"]], "%g %s" % (p["amount"], p["currency"])))
    return sorted(out)

def price_item(league, slot, it, stats, rates):
    res = {"slot": slot, "name": it["name"], "base": it["base"], "rarity": it["rarity"], "notes": []}
    cat = category(slot, it["base"] or it["name"])
    if it["rarity"] == "UNIQUE":
        q = {"status": {"option": "online"}, "name": it["name"], "type": it["base"], "stats": [{"type": "and", "filters": []}]}
        qid, ids, total = search(league, q)
        res["notes"].append("same unique, any rolls")
    else:
        filters, unmatched, seen = [], [], {}
        for kind, text in it["mods"]:
            m = stats.find(kind, text, cat)
            if not m: unmatched.append(text); continue
            sid, mn, mx = m
            if sid in seen:                                # same stat twice on the item (hybrid mods): the trade site sums them
                f = seen[sid]
                if mn is not None and "min" in f.get("value", {}): f["value"]["min"] = round(f["value"]["min"] + mn, 1)
                continue
            f = {"id": sid}
            if mn is not None: f["value"] = {"min": mn}
            if mx is not None: f["value"] = {"max": mx}
            seen[sid] = f; filters.append(f)
        res["mods_total"], res["unmatched"] = len(it["mods"]), unmatched
        if not filters or not (cat or it["base"]):
            res["error"] = "no searchable mods" if not filters else "unknown item class"; return res
        tf = {"rarity": {"option": "nonunique"}}
        q = {"status": {"option": "online"}, "filters": {"type_filters": {"filters": tf}}}
        if cat: tf["category"] = {"option": cat}
        else: q["type"] = it["base"]
        n = len(filters)
        # loosen one mod at a time until there are enough listings to price from
        for k in range(n - 1 if n >= 3 else n, max(1, (n + 1) // 2) - 1, -1):
            q["stats"] = [{"type": "count", "value": {"min": k}, "filters": filters}]
            qid, ids, total = search(league, q)
            res["mods_required"], res["mods_matched"] = k, n
            if total >= 5: break
        res["notes"].append("%s with at least %d of its %d searchable mods at >= %d%% of the value" % (cat or it["base"], res["mods_required"], n, MIN_FACTOR * 100))
    res["listings_found"] = total
    weak = total < 5 or (it["rarity"] != "UNIQUE" and res["mods_required"] < res["mods_matched"] - 1)
    res["confidence"] = "weak" if weak else "ok"
    res["search_url"] = "https://www.pathofexile.com/trade2/search/poe2/%s/%s" % (urllib.parse.quote(league), qid) if qid else None
    ls = listings(qid, ids, rates)
    if not ls: res["error"] = "no online listing matches"; return res
    vals = [v for v, _ in ls]
    res["cheapest"] = [t for _, t in ls[:5]]
    res["low"] = vals[1] if len(vals) >= 3 else vals[0]
    res["typical"] = statistics.median(vals)
    if it["corrupted"]: res["notes"].append("item is corrupted (not filtered)")
    return res

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("build"); ap.add_argument("--league"); ap.add_argument("--all", action="store_true"); ap.add_argument("--json")
    a = ap.parse_args()
    leagues = [l["id"] for l in get_json(TRADE + "/data/leagues")["result"]]
    if re.match(r"https?://", a.build):
        xml, slug, char = download_build(a.build)
        league = a.league or next((l for l in leagues if re.sub(r"[^a-z0-9]", "", l.lower()) == re.sub(r"[^a-z0-9]", "", slug.lower())), None)
        if not league: sys.exit("could not map '%s' to a trade league (%s). Pass --league." % (slug, ", ".join(leagues)))
    else:
        xml, char, league = open(a.build, encoding="utf8", errors="replace").read(), a.build, a.league
        if not league: sys.exit("a local XML needs --league. Trade leagues: " + ", ".join(leagues))
    if league not in leagues: sys.exit("unknown league '%s'. Trade leagues: %s" % (league, ", ".join(leagues)))

    cur = get_json("https://poe.ninja/poe2/api/economy/exchange/current/overview?league=%s&type=Currency" % urllib.parse.quote(league))
    rates = {l["id"]: l["primaryValue"] for l in cur["lines"] if l.get("primaryValue")}      # value of 1 unit, in the primary currency
    primary = cur["core"]["primary"]; rates[primary] = 1.0
    ex_per = cur["core"]["rates"].get("exalted")
    stats = Stats()
    gear = read_build(xml, a.all)
    log("%s | league %s | %d items | 1 %s = %s exalted" % (char, league, len(gear), primary, ex_per))
    results = []
    for slot, it in gear:
        log(" - %s: %s" % (slot, it["name"]))
        try: results.append(price_item(league, slot, it, stats, rates))
        except Exception as e: results.append({"slot": slot, "name": it["name"], "base": it["base"], "rarity": it["rarity"], "error": "%s: %s" % (type(e).__name__, e), "notes": []})

    fmt = lambda v: ("%.2f %s" % (v, primary[:3])) if v >= 0.1 or not ex_per else ("%.1f ex" % (v * ex_per))
    print("\nBuild cost estimate - %s - league %s - 1 %s = %s exalted" % (char, league, primary, ex_per))
    print("%-14s %-7s %-44s %12s %12s %5s %-5s %s" % ("slot", "rarity", "item", "low", "typical", "found", "conf", "matched"))
    lo = ty = 0.0; missing = []
    for r in results:
        nm = (r["name"] + (", " + r["base"] if r.get("base") else ""))[:44]
        if "low" not in r:
            print("%-14s %-7s %-44s %12s %12s %5s %-5s %s" % (r["slot"], r["rarity"], nm, "-", "-", r.get("listings_found", "-"), "-", "NOT PRICED: " + r.get("error", "?"))); missing.append(r["slot"]); continue
        lo += r["low"]; ty += r["typical"]
        how = "unique" if r["rarity"] == "UNIQUE" else "%d of %d mods (%d on item)" % (r["mods_required"], r["mods_matched"], r["mods_total"])
        print("%-14s %-7s %-44s %12s %12s %5s %-5s %s" % (r["slot"], r["rarity"], nm, fmt(r["low"]), fmt(r["typical"]), r["listings_found"], r["confidence"], how))
    print("%-14s %-7s %-44s %12s %12s" % ("TOTAL", "", "(%d of %d items priced)" % (len(results) - len(missing), len(results)), fmt(lo), fmt(ty)))
    if ex_per: print("%-67s %12s %12s" % ("", "%.0f ex" % (lo * ex_per), "%.0f ex" % (ty * ex_per)))
    print("\nNotes")
    print("- low = 2nd cheapest match, typical = median of the 10 cheapest. Asking prices of online sellers, not sales.")
    print("- Rares are matched by item class + most explicit mods; base type, quality, sockets, runes and implicits are ignored.")
    print("  Every mod counts the same, so a rare whose value is in one or two mods can come out far too cheap (or too dear).")
    print("  conf = weak: fewer than 5 matches or several mods dropped. Open the search link and judge those by eye.")
    print("- Not included: skill gems, runes/soul cores in sockets" + ("" if a.all else ", flasks and charms (use --all)") + ".")
    if missing: print("- Not priced: " + ", ".join(missing))
    for r in results:
        for u in r.get("unmatched") or []: print("- %s: mod not searchable, left out: %s" % (r["slot"], u))
    print("\nSearch links")
    for r in results:
        if r.get("search_url"): print("- %s: %s" % (r["slot"], r["search_url"]))
    if a.json:
        json.dump({"character": char, "league": league, "primary": primary, "exalted_per_primary": ex_per, "total_low": lo, "total_typical": ty, "items": results}, open(a.json, "w", encoding="utf8"), indent=1)

if __name__ == "__main__": main()
