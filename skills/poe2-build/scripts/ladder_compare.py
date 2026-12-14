"""Compare my build with the ones downloaded by ladder_fetch.py: stats, gems, items; writes node frequencies for ladder_tree.lua.
usage: python ladder_compare.py <others_dir> <mine.xml> <freq_out.txt> [min_level=75]"""
import sys, re, glob, os, collections, html, statistics
if len(sys.argv) < 4: sys.exit(__doc__)
others_dir, mine_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
MINLV = int(sys.argv[4]) if len(sys.argv) > 4 else 75

def parse(p):
    x = open(p, encoding="utf8", errors="replace").read()
    d = {}
    b = re.search(r"<Build [^>]*>", x).group(0)
    d["level"] = int(re.search(r'level="(\d+)"', b).group(1))
    st = dict(re.findall(r'<PlayerStat stat="([^"]+)" value="([^"]+)"', x))
    d["stat"] = {k: float(v) for k, v in st.items() if re.match(r"^-?[\d.]+(e[+-]?\d+)?$", v)}
    act = re.search(r'<Tree activeSpec="(\d+)"', x)
    specs = re.findall(r"<Spec .*?</Spec>", x, re.S)
    sp = specs[int(act.group(1)) - 1] if act and int(act.group(1)) <= len(specs) else specs[0]
    ids = lambda s: set(int(i) for i in s.split(",") if i)
    d["nodes"] = ids(re.search(r'<Spec [^>]*nodes="([^"]*)"', sp).group(1))
    m1 = re.search(r'<WeaponSet1 nodes="([^"]*)"', sp); m2 = re.search(r'<WeaponSet2 nodes="([^"]*)"', sp)
    d["ws1"] = ids(m1.group(1)) if m1 else set(); d["ws2"] = ids(m2.group(1)) if m2 else set()
    groups = []
    for g in re.findall(r"<Skill [^>]*>.*?</Skill>", x, re.S):
        gems = [html.unescape(n) for n in re.findall(r'<Gem [^>]*nameSpec="([^"]*)"', g)]
        lv = re.findall(r'<Gem [^>]*level="(\d+)"', g)
        if gems: groups.append((gems, lv))
    d["groups"] = groups
    items = {}
    for iid, body in re.findall(r'<Item id="(\d+)"[^>]*>(.*?)</Item>', x, re.S):
        L = [l.strip() for l in body.strip().split("\n") if l.strip()]
        items[iid] = (L[0].replace("Rarity: ", ""), html.unescape(L[1]), html.unescape(L[2]) if len(L) > 2 else "")
    slots = {}
    m = re.search(r'<ItemSet [^>]*>(.*?)</ItemSet>', x, re.S)
    for iid, name in re.findall(r'<Slot [^>]*itemId="(\d+)"[^>]*name="([^"]*)"', m.group(1) if m else ""):
        if iid != "0" and iid in items: slots[name] = items[iid]
    d["slots"] = slots
    return d

mine = parse(mine_path)
others = [o for o in (parse(p) for p in sorted(glob.glob(os.path.join(others_dir, "*.xml")))) if o["level"] >= MINLV]
N = len(others)
if not N: sys.exit("no character at level >= %d in %s" % (MINLV, others_dir))
print("comparable characters (level >= %d): %d" % (MINLV, N))
print("median level", statistics.median(o["level"] for o in others), "| mine", mine["level"])
for k in ["TotalDPS", "CombinedDPS", "Life", "EnergyShield", "Evasion", "Armour", "CritChance", "FireResist", "ColdResist", "LightningResist", "ChaosResist", "Spirit", "Mana", "Str", "Dex", "Int", "TotalEHP"]:
    v = sorted(o["stat"].get(k, 0) for o in others)
    print("%-16s median %10.0f | p25 %10.0f | p75 %10.0f | mine %10.0f" % (k, statistics.median(v), v[N // 4], v[3 * N // 4], mine["stat"].get(k, 0)))
act = lambda d: d["nodes"] - d["ws2"]
f1, f2 = collections.Counter(), collections.Counter()
for o in others: f1.update(act(o)); f2.update(o["ws2"])
with open(out, "w") as f:
    f.write("N %d\n" % N)
    for i, c in f1.items(): f.write("A %d %d\n" % (i, c))
    for i, c in f2.items(): f.write("B %d %d\n" % (i, c))
    for i in act(mine): f.write("M %d\n" % i)
    for i in mine["ws2"]: f.write("W %d\n" % i)
print("weapon-set points: set I median", statistics.median(len(o["ws1"]) for o in others), "| set II median", statistics.median(len(o["ws2"]) for o in others), "| mine", len(mine["ws1"]), len(mine["ws2"]))

def group(d, skill):
    for gems, lv in d["groups"]:
        if gems[0] == skill: return gems, lv
    return None
common = collections.Counter()
for o in others: common.update(set(g[0][0] for g in o["groups"]))
mine_skills = [g[0][0] for g in mine["groups"]]
skills = [g[0][0] for g in mine["groups"] if len(g[0]) > 1] + [k for k, v in common.most_common(40) if v * 2 >= N and k not in mine_skills]
for skill in dict.fromkeys(skills):
    c = collections.Counter(); n = 0; lv = []
    for o in others:
        g = group(o, skill)
        if g: n += 1; c.update(g[0][1:]); lv.append(int(g[1][0]))
    mg = group(mine, skill)
    print("\n[%s] used by %d/%d | median gem level %s | mine: %s (lv %s)" % (skill, n, N, statistics.median(lv) if lv else "-", ", ".join(mg[0][1:]) if mg else "DON'T HAVE", mg[1][0] if mg else "-"))
    print("   supports: " + ", ".join("%s %d%%" % (k, 100 * v // max(n, 1)) for k, v in c.most_common(9)))
print("\nmost common skills:")
print("   " + ", ".join("%s %d%%%s" % (k, 100 * v // N, "" if k in mine_skills else " (DON'T HAVE)") for k, v in common.most_common(28) if k))
print("\nitems by slot (unique name / rare base):")
for slot in ["Weapon 1", "Weapon 2", "Helmet", "Body Armour", "Gloves", "Boots", "Amulet", "Ring 1", "Ring 2", "Belt"]:
    c = collections.Counter()
    for o in others:
        it = o["slots"].get(slot)
        if it: c[(it[1] if it[0] == "UNIQUE" else "(rare) " + it[2])] += 1
    mi = mine["slots"].get(slot)
    print("   %-11s mine: %-34s | others: %s" % (slot, (mi[1] if mi and mi[0] == "UNIQUE" else "(rare) " + mi[2]) if mi else "-", ", ".join("%s %d%%" % (k, 100 * v // N) for k, v in c.most_common(5))))
