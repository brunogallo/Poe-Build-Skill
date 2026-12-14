"""Run a Lua script inside the LuaJIT that ships with Path of Building PoE2 (runtime/lua51.dll), with cwd = <PoB>/src.
usage: python runlua.py script.lua [args...]

Path of Building is looked up in this order:
  1. the POB2_DIR environment variable
  2. a PathOfBuilding-PoE2 folder in the current directory or any parent of it
  3. ~/.poe2-build/PathOfBuilding-PoE2   (where setup.py puts it)
Windows only: it loads PoB's own lua51.dll."""
import ctypes, os, sys

HOME_POB = os.path.join(os.path.expanduser("~"), ".poe2-build", "PathOfBuilding-PoE2")

def ok(c): return c and os.path.isfile(os.path.join(c, "src", "HeadlessWrapper.lua")) and os.path.isfile(os.path.join(c, "runtime", "lua51.dll"))

def find_pob():
    cands = [os.environ.get("POB2_DIR")]
    d = os.getcwd()
    while True:
        cands.append(os.path.join(d, "PathOfBuilding-PoE2"))
        up = os.path.dirname(d)
        if up == d: break
        d = up
    cands.append(HOME_POB)
    for c in cands:
        if ok(c): return c
    sys.exit("Path of Building PoE2 not found. Run:  python " + os.path.join(os.path.dirname(os.path.abspath(__file__)), "setup.py")
             + "\n(or clone https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2 and point POB2_DIR at it)")

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    if os.name != "nt": sys.exit("runlua.py needs Windows: it loads Path of Building's bundled lua51.dll.")
    pob = find_pob()
    rt = os.path.join(pob, "runtime")
    script = os.path.abspath(sys.argv[1])
    args = [os.path.abspath(a) if os.path.exists(a) else a for a in sys.argv[2:]]  # paths become absolute: cwd changes below
    os.add_dll_directory(rt)
    os.environ["PATH"] = rt + os.pathsep + os.environ["PATH"]
    os.chdir(os.path.join(pob, "src"))
    L = ctypes.CDLL(os.path.join(rt, "lua51.dll"))
    L.luaL_newstate.restype = ctypes.c_void_p
    L.lua_tolstring.restype = ctypes.c_char_p
    st = ctypes.c_void_p(L.luaL_newstate())
    L.luaL_openlibs(st)
    q = lambda s: "[==[" + s + "]==]"
    boot = (
        "package.path = '../runtime/lua/?.lua;../runtime/lua/?/init.lua;' .. package.path\n"
        "package.cpath = '../runtime/?.dll;' .. package.cpath\n"
        "arg = {" + ",".join(q(a) for a in args) + "}\n"
        "local ok, err = xpcall(function() dofile(" + q(script) + ") end, debug.traceback)\n"
        "io.stdout:flush()\n"
        "if not ok then error(err, 0) end\n"
    )
    rc = L.luaL_loadstring(st, boot.encode()) or L.lua_pcall(st, 0, 0, 0)
    if rc:
        sys.stderr.write((L.lua_tolstring(st, -1, None) or b"?").decode(errors="replace") + "\n")
        sys.exit(1)
