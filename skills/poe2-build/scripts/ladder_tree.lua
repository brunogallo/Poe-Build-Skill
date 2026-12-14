-- Compares the tree with other characters (frequencies from ladder_compare.py) and measures in PoB what is missing.
-- usage: runlua.py ladder_tree.lua build.xml freq.txt [--items items.txt --item "name" --slot "Weapon 1"]
local pob = dofile((debug.getinfo(1, "S").source:sub(2):gsub("[^/\\]+$", "")) .. "pob.lua")
local pos, opt = pob.start(arg)
local print = pob.print
local build = pob.load(assert(pos[1], "usage: ladder_tree.lua build.xml freq.txt"))
local calc = pob.calculator(build, pob.loadItem(opt.items, opt.item), opt.slot)
local spec, clear = build.spec, pob.clear
local base = calc()
-- freq.txt: N total | A id count (active in the main set) | B id count (weapon set II only) | M id (mine, active) | W id (mine, set II)
local N, A, B, M, W = 0, {}, {}, {}, {}
for line in pob.read(assert(pos[2], "missing freq.txt")):gmatch("[^\n]+") do
	local t, a, b = line:match("^(%u) (%d+) ?(%d*)")
	if t == "N" then N = tonumber(a) elseif t == "A" then A[tonumber(a)] = tonumber(b) elseif t == "B" then B[tonumber(a)] = tonumber(b)
	elseif t == "M" then M[tonumber(a)] = true elseif t == "W" then W[tonumber(a)] = true end
end
local function nm(id) local n = spec.nodes[id]; return n and (n.dn .. " (id " .. id .. ") [" .. table.concat(n.sd or {}, " / "):sub(1, 150) .. "]") or ("?" .. id) end
local function typ(id) local n = spec.nodes[id]; return n and n.type or "?" end
local function val(o) return ("allhit %+.1f%% | ehp %+.1f%%"):format((clear(o) / clear(base) - 1) * 100, ((o.TotalEHP or 0) / (base.TotalEHP or 1) - 1) * 100) end
print(("comparing with %d characters"):format(N))

print("\n== ASCENDANCY (% of the others taking each notable) ==")
for id, c in pairs(A) do
	local n = spec.nodes[id]
	if n and n.ascendancyName and n.type == "Notable" then print(("  %3d%%  %-10s %s"):format(c * 100 / N, M[id] and "(HAVE)" or "(missing)", nm(id))) end
end

print("\n== POPULAR NODES I DO NOT HAVE (notables/keystones/sockets >= 35%; small nodes >= 60%) ==")
local rows = {}
for id, c in pairs(A) do
	local n = spec.nodes[id]
	if n and not M[id] and not n.ascendancyName and n.type ~= "ClassStart" then
		local p = c * 100 / N
		if (n.type ~= "Normal" and p >= 35) or p >= 60 then rows[#rows + 1] = { id = id, p = p, n = n } end
	end
end
table.sort(rows, function(a, b) return a.p > b.p end)
for _, r in ipairs(rows) do
	local n, extra = r.n, "no path"
	if n.path and n.pathDist and n.pathDist < 50 then
		local set = {}
		for _, x in ipairs(n.path) do set[x] = true end
		local ok, o = pcall(calc, { addNodes = set })
		extra = ("costs %d pt | "):format(n.pathDist) .. (ok and val(o) or "error")
		if n.pathDist == 0 then extra = "already allocated in weapon set II (0 for the main skill); the others have it in the main set" end
	end
	print(("  %3d%% %-8s %s -> %s"):format(r.p, typ(r.id), nm(r.id), extra))
end

print("\n== MY NODES FEW OTHERS TAKE (<= 25%) ==")
rows = {}
for id in pairs(M) do
	local n = spec.nodes[id]
	if n and n.type ~= "ClassStart" and n.type ~= "AscendClassStart" then
		local p = (A[id] or 0) * 100 / N
		if p <= 25 then rows[#rows + 1] = { id = id, p = p, n = n } end
	end
end
table.sort(rows, function(a, b) return a.p < b.p end)
for _, r in ipairs(rows) do print(("  %3d%% %-8s %s -> remove: %s"):format(r.p, typ(r.id), nm(r.id), val(calc({ removeNodes = { [r.n] = true } })))) end
if #rows == 0 then print("  none") end

print("\n== WEAPON SET II: what the others allocate (>= 30%) ==")
rows = {}
for id, c in pairs(B) do if c * 100 / N >= 30 then rows[#rows + 1] = { id = id, p = c * 100 / N } end end
table.sort(rows, function(a, b) return a.p > b.p end)
for _, r in ipairs(rows) do print(("  %3d%% %-8s %-20s %s"):format(r.p, typ(r.id), W[r.id] and "(have, set II)" or (M[r.id] and "(have, main set)" or "(missing)"), nm(r.id))) end
print("\n== MY WEAPON SET II: how many of the others use each node ==")
for id in pairs(W) do print(("  in set II %3d%% | in main set %3d%% | %s"):format((B[id] or 0) * 100 / N, (A[id] or 0) * 100 / N, nm(id))) end
