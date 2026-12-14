-- Checks a whole passive swap at once (effects do not simply add up, so test the set).
-- usage: runlua.py swap.lua build.xml --remove 53941,62841 --add 48836,34168 [--items items.txt --item "name" --slot "Weapon 1"]
-- Node ids come from tree.lua. --add includes the path to each node. Warns when a removal strands other nodes.
local pob = dofile((debug.getinfo(1, "S").source:sub(2):gsub("[^/\\]+$", "")) .. "pob.lua")
local pos, opt = pob.start(arg)
local print = pob.print
local build = pob.load(assert(pos[1], "usage: swap.lua build.xml --remove ids --add ids"))
local calc = pob.calculator(build, pob.loadItem(opt.items, opt.item), opt.slot)
local spec = build.spec
local base = calc()
local rem, add, nRem, nAdd = {}, {}, 0, 0
for id in (opt.remove or ""):gmatch("%d+") do
	local n = assert(spec.nodes[tonumber(id)], "no such node: " .. id)
	assert(n.alloc, "node is not allocated: " .. id .. " " .. n.dn)
	for _, d in ipairs(n.depends) do
		if not rem[d] then rem[d] = true; nRem = nRem + 1; if d ~= n then print(("warning: removing %s also drops %s (id %d)"):format(n.dn, d.dn, d.id)) end end
	end
end
for id in (opt.add or ""):gmatch("%d+") do
	local n = assert(spec.nodes[tonumber(id)], "no such node: " .. id)
	assert(n.path, "no path to node: " .. id)
	for _, p in ipairs(n.path) do
		if not add[p] and not p.alloc then add[p] = true; nAdd = nAdd + 1; print(("+ %s (id %d)"):format(p.dn, p.id)) end
		if rem[p] then print(("warning: the path to %s goes through a node being removed (%s)"):format(n.dn, p.dn)) end
	end
end
local o = calc({ removeNodes = rem, addNodes = add })
print(("points removed %d | added %d | net %+d"):format(nRem, nAdd, nAdd - nRem))
print(("1-proj DPS %.0f -> %.0f (%+.1f%%) | all-hit DPS %.0f -> %.0f (%+.1f%%) | EHP %.0f -> %.0f (%+.1f%%)"):format(base.CombinedDPS, o.CombinedDPS, (o.CombinedDPS / base.CombinedDPS - 1) * 100,
	pob.clear(base), pob.clear(o), (pob.clear(o) / pob.clear(base) - 1) * 100, base.TotalEHP or 0, o.TotalEHP or 0, ((o.TotalEHP or 0) / (base.TotalEHP or 1) - 1) * 100))
for _, k in ipairs{ "Life", "EnergyShield", "Mana", "Evasion", "Spirit", "Str", "Dex", "Int", "FireResist", "ColdResist", "LightningResist", "ChaosResist" } do
	local d = (o[k] or 0) - (base[k] or 0)
	if math.abs(d) >= 0.5 then print(("   %s %+d (now %d)"):format(k, d, o[k] or 0)) end
end
if pob.moveDiff(o, base) ~= 0 then print(("   movement speed %+d%%"):format(pob.moveDiff(o, base))) end
for _, m in ipairs(pob.missingAttrs(o, base)) do print("   WARNING: the swap leaves an attribute short for items/gems: needs " .. m) end
