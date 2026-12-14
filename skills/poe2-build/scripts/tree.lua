-- Passive tree: what each allocated node is worth (removing it) and what each nearby unallocated node is worth (adding its path).
-- usage: runlua.py tree.lua build.xml [--items items.txt --item "name" --slot "Weapon 1"] [--dist 4]
-- Output is long: write it to a file and read the top of each section.
local pob = dofile((debug.getinfo(1, "S").source:sub(2):gsub("[^/\\]+$", "")) .. "pob.lua")
local pos, opt = pob.start(arg)
local print = pob.print
local distMax = tonumber(opt.dist) or 4
local build = pob.load(assert(pos[1], "usage: tree.lua build.xml [--items f --item name --slot slot] [--dist 4]"))
local rep = pob.loadItem(opt.items, opt.item)
local calc = pob.calculator(build, rep, opt.slot)
local clear = pob.clear
local base = calc()
local keys = { "Life", "EnergyShield", "Mana", "Evasion", "Spirit", "Str", "Dex", "Int", "FireResist", "ColdResist", "LightningResist", "ChaosResist" }
local function diff(o)
	local t = {}
	t[#t + 1] = ("dps1 %+.1f%%"):format((o.CombinedDPS / base.CombinedDPS - 1) * 100)
	t[#t + 1] = ("allhit %+.1f%%"):format((clear(o) / clear(base) - 1) * 100)
	if base.TotalEHP and o.TotalEHP then t[#t + 1] = ("ehp %+.1f%%"):format((o.TotalEHP / base.TotalEHP - 1) * 100) end
	for _, k in ipairs(keys) do
		local d = (o[k] or 0) - (base[k] or 0)
		if math.abs(d) >= 0.5 then t[#t + 1] = ("%s %+d"):format(k, d) end
	end
	local ms = pob.moveDiff(o, base)
	if ms ~= 0 then t[#t + 1] = ("move %+d%%"):format(ms) end
	return table.concat(t, " | ")
end
local function desc(n) return table.concat(n.sd or {}, " / ") end
local spec = build.spec

print(("BASE: %s | dps1 %.0f | projectiles %.2f | allhit %.0f | ehp %.0f | Life %d ES %d Mana %d Eva %d | Str %d Dex %d Int %d | needs Str %d Dex %d Int %d | res F%d C%d L%d Ch%d | points %d")
	:format(rep and rep.name or "current item", base.CombinedDPS, base.ProjectileCount or 1, clear(base), base.TotalEHP or 0, base.Life, base.EnergyShield, base.Mana, base.Evasion,
		base.Str, base.Dex, base.Int, base.ReqStr or 0, base.ReqDex or 0, base.ReqInt or 0, base.FireResist, base.ColdResist, base.LightningResist, base.ChaosResist, spec:CountAllocNodes()))

print("\n=== ALLOCATED (effect of REMOVING; least missed first) ===")
print("set 1/2 = weapon-set node. 'allocated neighbours' > 1 on a node that looks like a leaf: it anchors another branch (sometimes a weapon-set one) and cannot go.")
local rows = {}
for _, n in pairs(spec.allocNodes) do
	if n.type ~= "ClassStart" and n.type ~= "AscendClassStart" then
		local o = calc({ removeNodes = { [n] = true } })
		local r = { n = n, o = o, loss = 1 - clear(o) / clear(base), deps = #n.depends, nb = 0 }
		for _, l in ipairs(n.linked or {}) do if l.alloc then r.nb = r.nb + 1 end end
		if r.deps > 1 then
			local set = {}
			for _, d in ipairs(n.depends) do set[d] = true end
			r.og = calc({ removeNodes = set })
		end
		rows[#rows + 1] = r
	end
end
table.sort(rows, function(a, b) return a.loss < b.loss end)
for _, r in ipairs(rows) do
	local n = r.n
	print(("[%s%s] %s (id %d, dependents %d, allocated neighbours %d%s) :: %s\n      remove: %s%s"):format(n.type, n.ascendancyName and "/Asc" or "", n.dn, n.id, r.deps - 1, r.nb,
		(n.allocMode or 0) ~= 0 and (", set " .. n.allocMode) or "", desc(n), diff(r.o),
		r.og and ("\n      remove with dependents (" .. r.deps .. " pts): " .. diff(r.og)) or ""))
end

print(("\n=== UNALLOCATED within %d points (effect of ADDING with its path) ==="):format(distMax))
local cand = {}
for _, n in pairs(spec.nodes) do
	if not n.alloc and n.pathDist and n.pathDist >= 1 and n.pathDist <= distMax and n.path and n.type ~= "ClassStart" and n.type ~= "AscendClassStart" and n.type ~= "Mastery"
		and (not n.ascendancyName or n.ascendancyName == spec.curAscendClassBaseName or n.ascendancyName == spec.curAscendClassName) then
		local set = {}
		for _, p in ipairs(n.path) do set[p] = true end
		local ok, o = pcall(calc, { addNodes = set })
		if ok then cand[#cand + 1] = { n = n, o = o, gain = clear(o) / clear(base) - 1, ehp = (o.TotalEHP or 0) / (base.TotalEHP or 1) - 1 } end
	end
end
local function line(c)
	local n = c.n
	return ("[%s%s] %s (id %d, dist %d) :: %s\n      add: %s | allhit/point %+.1f%% | ehp/point %+.1f%%"):format(n.type, n.ascendancyName and "/Asc" or "", n.dn, n.id, n.pathDist, desc(n), diff(c.o), c.gain / n.pathDist * 100, c.ehp / n.pathDist * 100)
end
print("--- top 25 for DEFENCE (ehp per point) ---")
table.sort(cand, function(a, b) return a.ehp / a.n.pathDist > b.ehp / b.n.pathDist end)
for i = 1, math.min(25, #cand) do print(line(cand[i])) end
print("--- everything, by DAMAGE (allhit per point) ---")
table.sort(cand, function(a, b) return a.gain / a.n.pathDist > b.gain / b.n.pathDist end)
for _, c in ipairs(cand) do
	if math.abs(c.gain) > 0.002 or math.abs(c.ehp) > 0.004 or c.n.type ~= "Normal" then print(line(c)) end
end
