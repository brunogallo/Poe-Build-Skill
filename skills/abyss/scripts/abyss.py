"""Select three distinct PoE 2 tablets within one total budget. Python 3.9+."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_FLOOR
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import re
import sys
import time
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

TRADE = "https://www.pathofexile.com"
API = TRADE + "/api/trade2"
STATE = Path.home() / ".poe2-build" / "trade_search_log.json"
ALIASES = {"div": "divine", "divines": "divine", "c": "chaos", "ex": "exalted",
           "exalt": "exalted", "exalts": "exalted", "chances": "chance"}
# Trade IDs and labels. The targets depend on the tablet profile.
MODS = {
    "pack": (2017682521, "Pack size"),
    "monster": (4142653832, "Raridade de monstros"),
    "pit": (664606484, "Eficácia por pit fechado"),
    "abyss": (2890355696, "Chance de quatro Abysses extras"),
    "items": (2306002879, "Raridade de itens"),
    "random": (588512487, "Mods aleatórios extras"),
    "shrine": (689816330, "Chance aumentada de santuários"),
    "rare": (3793155082, "Monstros raros"),
    "eff": (2065500219, "Eficácia de monstros"),
    "abyssmod": (2789248444, "Modificadores abissais"),
    "extra": (1070816711, "Abismo adicional"),
    "way": (2777224821, "Waystones"),
    "gifts": (472809816, "Wombgifts"),
    "blood": (2778285247, "Hiveblood"),
    "breacheff": (2895378479, "Eficácia de raros de Breach"),
    "stable": (3762913035, "Raro ao estabilizar"),
}
PREFIX = {"pack": 7, "rare": 35, "items": 12, "monster": 20, "eff": 15}
BREACH = {"gifts": 60, "blood": 60, "rare": 35, "breacheff": 20,
          "eff": 15, "items": 12, "stable": 1}
# The three original screenshot profiles, used in strict Abyss searches.
PROFILES = [
    ("Abyss Tablet", {"pack": 7, "abyss": 29, "pit": 10, "monster": 19}),
    ("Abyss Tablet", {"abyss": 31, "items": 12, "pack": 6, "random": 2}),
    ("Irradiated Tablet", {"pack": 6, "monster": 18, "shrine": 87, "random": 2}),
]


def number(value):
    return Fraction(Decimal(str(value).replace(",", ".")))


def display(value, rounding=ROUND_CEILING, precision="0.0001"):
    # Round costs upward so a nonzero amount never appears free.
    dec = Decimal(value.numerator) / Decimal(value.denominator)
    return format(dec.quantize(Decimal(precision), rounding=rounding), "f").rstrip("0").rstrip(".")


def currency(text):
    key = text.lower().strip()
    return ALIASES.get(key, key)


def request(url, body=None):
    req = Request(url, data=json.dumps(body).encode() if body else None,
                  headers={"User-Agent": "abyss-tablets/1.0", "Content-Type": "application/json"})
    with urlopen(req, timeout=30) as res:
        return json.load(res)


def state():
    if not STATE.exists():
        return {}
    return json.loads(STATE.read_text(encoding="utf8"))


def save_state(data):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(data), encoding="utf8")


def trade(path, body=None):
    # Share the search window with poe2-build when both tools are installed.
    st = state()
    now = time.time()
    times = sorted(t for t in st.get("searches", []) if t > now - 600)
    until = st.get("blocked_until", 0)
    if body and len(times) >= 16:
        until = max(until, times[-16] + 601)
    if until > now:
        raise RuntimeError(f"Limite do Trade. Tente novamente em {int(until-now)+1} s.")
    if body:
        if times:
            time.sleep(max(0, times[-1] + 12 - now))
        st["searches"] = times + [time.time()]
        save_state(st)
    else:
        time.sleep(3)
    try:
        return request(API + path, body)
    except HTTPError as exc:
        if exc.code != 429:
            raise
        delay = exc.headers.get("Retry-After", "")
        delay = max(1, int(delay)) if delay.isdigit() else 600
        st["blocked_until"] = time.time() + delay + 1
        save_state(st)
        raise RuntimeError(f"Trade HTTP 429. Aguarde pelo menos {delay+1} s.") from exc


def exchange(league):
    data = request("https://poe.ninja/poe2/api/economy/exchange/current/overview?" +
                   urlencode({"league": league, "type": "Currency"}))
    core = data["core"]
    rates = {x["id"]: str(x["primaryValue"]) for x in data["lines"] if x.get("primaryValue")}
    rates[core["primary"]] = "1"
    for key, value in core.get("rates", {}).items():
        if value and key not in rates:
            rates[key] = str(Decimal(1) / Decimal(str(value)))
    return rates


def plans(farm, strict, fast):
    if farm in ("breach", "hiveblood"):
        yield 0, "premium" if strict else "standard"
        if not strict and not fast:
            yield 0, "premium"
        return
    if strict:
        for index in range(3):
            yield index, "exact"
        return
    yield 0, "core"
    yield 1, "core"
    if farm == "abyss":
        yield 2, "core"
    if not fast:
        yield 0, "premium"
        yield 1, "premium"
        if farm == "abyss":
            yield 2, "premium"


def query(index, mode, farm):
    base, targets = PROFILES[index]
    filters = [{"id": "pseudo.pseudo_number_of_uses_remaining", "value": {"min": 10}}]
    groups = [{"type": "and", "filters": filters}]

    def stat(key, minimum=0):
        f = {"id": "explicit.stat_" + str(MODS[key][0])}
        if minimum:
            f["value"] = {"min": minimum}
        return f

    def count(keys, n):
        groups.append({"type": "count", "value": {"min": n},
                       "filters": [stat(k) for k in keys]})

    premium = mode == "premium"
    if farm in ("breach", "hiveblood"):
        base = "Breach Tablet"
        main = "gifts" if farm == "breach" else "blood"
        filters.append(stat(main, 50 if premium else 0))
        count([k for k in BREACH if k != main], 2)
    elif mode == "exact":
        filters.extend(stat(k, v) for k, v in targets.items())
    else:
        count(PREFIX, 2 if premium else 1)
        if index != 2:
            filters.append(stat("abyss"))
            if index == 0:
                filters.append(stat("pit"))
            elif premium:
                filters.append(stat("random", 2))
        elif premium:
            filters.append(stat("random", 2))
        else:
            count(["random", "way", "shrine"], 1)
    return {"query": {"status": {"option": "securable"}, "type": base,
                      "filters": {"type_filters": {"filters": {"rarity": {"option": "rare"}}}},
                      "stats": groups}, "sort": {"price": "asc"}}


def search(league, index, mode, farm):
    result = trade("/search/poe2/" + quote(league, safe=""), query(index, mode, farm))
    return {"key": result["id"], "ids": result["result"][:10], "total": result["total"]}


def fetch(search_result, ids):
    if not ids:
        return []
    path = "/fetch/" + ",".join(ids) + "?" + urlencode({"query": search_result["key"]})
    return trade(path)["result"]


def parse(row, source):
    if not row or not row.get("item", {}).get("verified"):
        return None
    item = row["item"]
    price = row["listing"].get("price") or {}
    if not price.get("amount") or not price.get("currency") or price.get("amount") <= 0:
        return None
    implicit = " ".join(m["description"] for m in item.get("implicitMods", []))
    uses = re.search(r"(\d+)\s+uses? remaining", implicit, re.I)
    if not uses or int(uses[1]) != 10 or item.get("rarity","").lower() != "rare":
        return None
    values, lines = {}, []
    for m in item["explicitMods"]:
        line = re.sub(r"\[([^\]]+)\]", lambda x: x[1].split("|")[-1], m["description"])
        lines.append(line)
        for key, (stat, _) in MODS.items():
            if m["hash"].endswith("stat_" + str(stat)):
                match = re.search(r"\d+", line)
                values[key] = int(match[0]) if match else 1
    return dict(id=row["id"], name=item["name"], base=item["typeLine"], uses=10,
                amount=price["amount"], currency=price["currency"], mods=values,
                lines=lines, source=source)


def score(row, index, strict=False, farm="abyss"):
    v = row["mods"]
    if row["uses"] != 10:
        return None
    def ratio(k, target):
        return min(Fraction(v.get(k, 0), target), 1)
    if farm in ("breach", "hiveblood"):
        main = "gifts" if farm == "breach" else "blood"
        if row["base"] != "Breach Tablet" or v.get(main, 0) < (50 if strict else 1):
            return None
        bonuses = [k for k in BREACH if k != main and v.get(k)]
        if len(bonuses) < 2:
            return None
        return v[main], sum(ratio(k, BREACH[k]) for k in bonuses)
    if strict:
        base, targets = PROFILES[index]
        if row["base"] != base or any(v.get(k, 0) < n for k, n in targets.items()):
            return None
        return 1, 1
    prefixes = [ratio(k, n) for k, n in PREFIX.items() if v.get(k)]
    if not prefixes:
        return None
    if index == 2 and farm == "abyss":
        if row["base"] != "Irradiated Tablet" or not any(v.get(k) for k in ("random","shrine","way")):
            return None
        suffix = ratio("random", 2) + max(ratio("shrine", 100), ratio("way", 40))
    else:
        if row["base"] != "Abyss Tablet" or not v.get("abyss"):
            return None
        if index == 0 and not v.get("pit"):
            return None
        other = ratio("pit", 12) if index == 0 else max(
            ratio("random", 2), ratio("abyssmod", 30), ratio("extra", 1))
        suffix = ratio("abyss", 40) + other
    return suffix, sum(prefixes)


def choose(rows, rates, unit, budget, strict=False, farm="abyss"):
    groups = [[], [], []]
    ignored = Counter()
    for row in rows:
        cur = currency(row["currency"])
        if cur == unit:
            cost = number(row["amount"])
        elif cur in rates and unit in rates and number(rates[cur]) > 0 and number(rates[unit]) > 0:
            cost = number(row["amount"]) * number(rates[cur]) / number(rates[unit])
        else:
            ignored[cur] += 1
            continue
        if cost <= 0:
            continue
        for index, group in enumerate(groups):
            points = score(row, index, strict, farm)
            if points:
                group.append((row, cost, points))
    best = minimum = rank = None
    for combo in product(*groups):
        if len({r[0]["id"] for r in combo}) != 3:
            continue
        cost = sum(r[1] for r in combo)
        if minimum is None or cost < minimum:
            minimum = cost
        if cost > budget:
            continue
        quality = (sum(r[2][0] for r in combo), sum(r[2][1] for r in combo), -cost)
        if rank is None or quality > rank:
            best, rank = combo, quality
    return best, minimum, ignored


def link(league, key):
    return TRADE + "/trade2/search/poe2/" + quote(league, safe="") + "/" + quote(key, safe="")


def collect(league, strict, fast, farm):
    try:
        rates = exchange(league)
    except (OSError, ValueError, KeyError) as exc:
        print(f"Cotação indisponível ({exc}). Usando apenas a moeda pedida.", file=sys.stderr)
        rates = {}
    searches, listings = [], {}
    for index, mode in plans(farm, strict, fast):
        result = search(league, index, mode, farm)
        source = len(searches)
        searches.append(result)
        print(f"Perfil {index+1} ({mode}) — {result['total']} anúncios", file=sys.stderr)
        for raw in fetch(result, result["ids"]):
            row = parse(raw, source)
            if row:
                listings.setdefault(row["id"], row)
    return dict(league=league, farm=farm, rates=rates, searches=searches, rows=list(listings.values()),
                time=datetime.now(timezone.utc).isoformat(timespec="seconds"))


def verify(data, unit, budget, strict):
    # Reprice only the chosen offers. Discard vanished IDs and re-run the selection.
    rows = {x["id"]: x for x in data["rows"]}
    checked = set()
    for _ in range(3):
        best, _, _ = choose(rows.values(), data["rates"], unit, budget, strict, data["farm"])
        if not best:
            break
        pending = [x for x, _, _ in best if x["id"] not in checked]
        if not pending:
            break
        for item in pending:
            source = item["source"]
            item_id = item["id"]
            rows.pop(item_id)
            for raw in fetch(data["searches"][source], [item_id]):
                fresh = parse(raw, source)
                if fresh and fresh["id"] == item_id:
                    rows[item_id] = fresh
                    checked.add(item_id)
    data["rows"] = list(rows.values())
    best, _, _ = choose(data["rows"], data["rates"], unit, budget, strict, data["farm"])
    if best and any(x["id"] not in checked for x, _, _ in best):
        raise RuntimeError("Os anúncios mudaram durante a conferência. Repita a busca.")


def report(data, unit, budget, strict, offline):
    best, minimum, ignored = choose(data["rows"], data["rates"], unit, budget, strict, data["farm"])
    print(f"{data['farm']} | {data['league']} | {data['time']} | {'amostra salva, sem revalidação' if offline else 'consulta online'}")
    print(f"Orçamento total de {display(budget)} {unit} | {len(data['rows'])} anúncios distintos")
    if ignored:
        print("Ignorados por falta de cotação", dict(ignored))
    if not best:
        print("Nenhum trio dentro do teto na amostra.")
        if minimum is not None:
            print(f"Menor custo encontrado na amostra ≈ {display(minimum)} {unit}")
            print(f"Faltam ≈ {display(minimum - budget)} {unit}")
        for s in data["searches"]:
            print(link(data["league"], s["key"]))
        return
    total = sum(x[1] for x in best)
    print(f"Total ≈ {display(total)} {unit} | custo por mapa ≈ {display(total/10)} {unit}")
    print("Saldo estimado", display(budget - total, ROUND_FLOOR), unit)
    for index, (item, cost, _) in enumerate(best):
        key = data["searches"][item["source"]]["key"]
        print(f"\n{index+1}. {item['name']} — {item['base']} — {item['uses']} usos")
        print(f"{item['amount']} {item['currency']} ≈ {display(cost)} {unit}")
        print(link(data["league"], key))
        for line in item["lines"]:
            print("  ", line)
        if data["farm"] != "abyss":
            continue
        for mod, target in PROFILES[index][1].items():
            value = item["mods"].get(mod)
            if value is None or value < target:
                print(f"  {MODS[mod][1]} — {value if value is not None else 'ausente'} (alvo {target})")
    print("Conversão usada, em unidades da moeda do orçamento por unidade de origem")
    for cur in sorted({x[0]["currency"] for x in best} - {unit}):
        print(cur, display(number(data["rates"][cur]) / number(data["rates"][unit]), precision="0.00000001"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("budget", help="Teto total para os três tablets")
    parser.add_argument("currency", help="div, chaos, ex, chance ou código do poe.ninja")
    parser.add_argument("--league", help="Nome completo da liga")
    parser.add_argument("--farm", choices=("abyss", "triple", "breach", "hiveblood"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--strict", action="store_true", help="Exigir as imagens de Abyss ou 50%%+ no Breach")
    mode.add_argument("--fast", action="store_true", help="Somente buscas econômicas")
    parser.add_argument("--save", type=Path, help="Salvar amostra sem dados dos vendedores")
    parser.add_argument("--input", type=Path, help="Recalcular amostra local, sem rede")
    args = parser.parse_args()
    try:
        budget = number(args.budget)
    except (ValueError, InvalidOperation, OverflowError):
        parser.error("Orçamento inválido")
    if budget <= 0:
        parser.error("O orçamento precisa ser positivo")
    unit = currency(args.currency)
    if args.strict and args.farm == "triple":
        parser.error("As imagens incluem um Irradiated. Use --farm abyss --strict.")
    if args.input:
        data = json.loads(args.input.read_text(encoding="utf8"))
        if (args.farm and data["farm"] != args.farm) or (args.strict and data["farm"] == "triple"):
            parser.error("Farm incompatível com a amostra")
        if args.league and args.league != data["league"]:
            parser.error("A amostra pertence a outra liga")
    else:
        data = collect(args.league or "Conquerors of Wraeclast", args.strict, args.fast, args.farm or "abyss")
        verify(data, unit, budget, args.strict)
    if args.save:
        args.save.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    report(data, unit, budget, args.strict, bool(args.input))


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, KeyError, ValueError, InvalidOperation, TypeError) as error:
        sys.exit(f"Busca interrompida — {error}")
