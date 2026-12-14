"""Download the builds of many characters from poe.ninja, for comparison.
usage: python ladder_fetch.py <league slug as in the poe.ninja URL> <list.txt> <out_dir>
list.txt: "account/character" entries separated by | or newlines (as in the /character/ links of the builds page)."""
import sys, time, base64, zlib, urllib.request, urllib.parse, urllib.error, os, re
if len(sys.argv) != 4: sys.exit(__doc__)
league, lst, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
chars = [c.strip() for c in re.split(r"[|\n]", open(lst, encoding="utf8").read()) if c.strip()]
ok = 0
for i, c in enumerate(chars):
    acc, name = c.split("/", 1)
    dst = os.path.join(out, "%02d.xml" % (i + 1))
    if os.path.exists(dst): ok += 1; continue
    url = "https://poe.ninja/poe2/pob/raw/profile/code/%s/%s/%s" % (urllib.parse.quote(acc), urllib.parse.quote(league), urllib.parse.quote(name))
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Path of Building/2"})
        code = urllib.request.urlopen(req, timeout=30).read().decode().strip()
        open(dst, "wb").write(zlib.decompress(base64.b64decode(code.replace("-", "+").replace("_", "/")))); ok += 1
    except Exception as e:
        print("failed", i + 1, c, type(e).__name__, str(e)[:80])  # HTTP 401 = private profile
    time.sleep(0.7)
print("ok", ok, "of", len(chars))
