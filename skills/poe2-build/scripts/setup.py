"""Install or update Path of Building PoE2 for the scripts of this skill.
usage: python setup.py [--dir PATH]
Default location: ~/.poe2-build/PathOfBuilding-PoE2 (runlua.py looks there). Needs git.
Run it again after a game patch: it pulls the latest PoB data."""
import os, sys, subprocess, argparse
ap = argparse.ArgumentParser(); ap.add_argument("--dir", default=os.path.join(os.path.expanduser("~"), ".poe2-build", "PathOfBuilding-PoE2"))
d = ap.parse_args().dir
url = "https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2"
if os.path.isdir(os.path.join(d, ".git")):
    print("updating", d); subprocess.check_call(["git", "-C", d, "pull", "--ff-only"])
else:
    os.makedirs(os.path.dirname(d), exist_ok=True)
    print("cloning", url, "->", d); subprocess.check_call(["git", "clone", "--depth", "1", url, d])
ok = os.path.isfile(os.path.join(d, "src", "HeadlessWrapper.lua")) and os.path.isfile(os.path.join(d, "runtime", "lua51.dll"))
print("ready" if ok else "clone finished but expected files are missing - check the repository layout")
if os.path.normcase(d) != os.path.normcase(os.path.join(os.path.expanduser("~"), ".poe2-build", "PathOfBuilding-PoE2")):
    print("custom location: set POB2_DIR=%s so runlua.py finds it" % d)
sys.exit(0 if ok else 1)
