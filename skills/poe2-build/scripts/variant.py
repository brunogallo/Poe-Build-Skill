"""Make a copy of the build XML with changed gems, to measure the effect with stats.lua.
usage: python variant.py build.xml out.xml [--add "Skill=Support"]... [--remove "Skill=Support"]... [--level "Skill=18"]... [--donor dir]
  --add     adds a support to the group whose first gem is Skill
  --remove  removes a support from that group
  --level   sets the level of gem Skill
  --donor   folder with other builds' XMLs (e.g. from ladder_fetch.py): the gem is copied from there with the right ids.
            Without a donor the gem goes in by name only; check in stats.lua that the number moved (a wrong name is silently ignored)."""
import sys, re, html, glob, os, argparse
ap = argparse.ArgumentParser()
ap.add_argument("src"); ap.add_argument("dst")
ap.add_argument("--add", action="append", default=[]); ap.add_argument("--remove", action="append", default=[])
ap.add_argument("--level", action="append", default=[]); ap.add_argument("--donor")
a = ap.parse_args()
x = open(a.src, encoding="utf8").read()
name = lambda gem: html.unescape(re.search(r'nameSpec="([^"]*)"', gem).group(1))
def group(skill):
    for m in re.finditer(r"<Skill [^>]*>.*?</Skill>", x, re.S):
        gems = re.findall(r"<Gem [^>]*/>", m.group(0))
        if gems and name(gems[0]) == skill: return m.group(0)
    sys.exit("group not found (the skill must be the first gem of its group): " + skill)
def donor_gem(n):
    for p in sorted(glob.glob(os.path.join(a.donor or "", "*.xml"))) if a.donor else []:
        for g in re.findall(r"<Gem [^>]*/>", open(p, encoding="utf8", errors="replace").read()):
            if name(g) == n: return g
    if a.donor: print("warning: %s not found in donor builds; adding it by name only" % n)
    return '<Gem enabled="true" level="1" quality="0" count="1" enableGlobal1="true" enableGlobal2="true" nameSpec="%s"/>' % html.escape(n, quote=True)
def split(s): k, v = s.split("=", 1); return k.strip(), v.strip()
for s in a.remove:
    skill, sup = split(s); g = group(skill)
    gems = [e for e in re.findall(r"\s*<Gem [^>]*/>", g) if name(e) == sup]
    if not gems: sys.exit("%s is not in %s" % (sup, skill))
    x = x.replace(g, g.replace(gems[0], "", 1)); print("removed %s from %s" % (sup, skill))
for s in a.add:
    skill, sup = split(s); g = group(skill)
    if any(name(e) == sup for e in re.findall(r"<Gem [^>]*/>", g)): sys.exit("%s is already in %s" % (sup, skill))
    x = x.replace(g, g.replace("</Skill>", "\t" + donor_gem(sup) + "\n\t\t\t</Skill>")); print("added %s to %s" % (sup, skill))
for s in a.level:
    skill, lv = split(s); g = group(skill)
    first = re.search(r"<Gem [^>]*/>", g).group(0)
    old = re.search(r'level="(\d+)"', first).group(1)
    x = x.replace(g, g.replace(first, re.sub(r'level="\d+"', 'level="%d"' % int(lv), first), 1)); print("%s level %s -> %s" % (skill, old, lv))
open(a.dst, "w", encoding="utf8").write(x)
print("saved", a.dst)
