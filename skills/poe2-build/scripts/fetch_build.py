"""Download a character's build from poe.ninja (PoE2) and save the Path of Building XML.
usage: python fetch_build.py <poe.ninja profile URL | account/league/character> <out.xml>
e.g.:  python fetch_build.py https://poe.ninja/poe2/profile/Account-1234/league/character/Name builds/name.xml"""
import sys, re, os, base64, zlib, urllib.request, urllib.parse, urllib.error
if len(sys.argv) != 3: sys.exit(__doc__)
src, out = sys.argv[1], sys.argv[2]
m = re.search(r"/profile/([^/]+)/([^/]+)/character/([^/?#]+)", src)
acc, league, name = (urllib.parse.unquote(g) for g in m.groups()) if m else src.split("/", 2)
url = "https://poe.ninja/poe2/pob/raw/profile/code/%s/%s/%s" % tuple(urllib.parse.quote(s) for s in (acc, league, name))
req = urllib.request.Request(url, headers={"User-Agent": "Path of Building/2"})
try: code = urllib.request.urlopen(req, timeout=30).read().decode().strip()
except urllib.error.HTTPError as e: sys.exit("poe.ninja answered HTTP %d%s" % (e.code, " (private profile)" if e.code == 401 else ""))
xml = zlib.decompress(base64.b64decode(code.replace("-", "+").replace("_", "/")))
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
open(out, "wb").write(xml)
t = xml.decode("utf8", "replace")
g = lambda k: (re.search(r'<PlayerStat stat="%s" value="([^"]+)"' % k, t) or [0, "?"])[1]
print("saved %s (%d bytes) | level %s | poe.ninja TotalDPS %s | CombinedDPS %s" % (out, len(xml), re.search(r'<Build [^>]*level="(\d+)"', t).group(1), g("TotalDPS"), g("CombinedDPS")))
