-- Tries every item of a list in place of the current one and ranks them.
-- usage: runlua.py compare_items.lua build.xml items.txt [--slot "Weapon 1"] [--sort clear|dps|ehp]
-- items.txt: items in PoB text / in-game copy format, separated by blank lines (see references/items.md).
local pob = dofile((debug.getinfo(1, "S").source:sub(2):gsub("[^/\\]+$", "")) .. "pob.lua")
local pos, opt = pob.start(arg)
local print = pob.print
local slot, sort = opt.slot or "Weapon 1", opt.sort or "clear"
local build = pob.load(assert(pos[1], "usage: compare_items.lua build.xml items.txt [--slot slot] [--sort clear|dps|ehp]"))
local calc = pob.calculator(build)
local base = calc()
local function key(o) return sort == "dps" and o.CombinedDPS or sort == "ehp" and (o.TotalEHP or 0) or pob.clear(o) end
local cur = build.itemsTab.items[build.itemsTab.slots[slot].selItemId]
local rows = { { name = "[CURRENT] " .. (cur and cur.name or "empty"), o = base } }
for i, raw in ipairs(pob.blocks(pob.read(assert(pos[2], "missing the items file")))) do
	local item, err = pob.parseItem(raw)
	local r = { name = "#" .. i .. " " .. (item and item.name or raw:match("[^\n]*\n([^\n]*)") or "?") }
	if not item then r.err = err
	else
		local ok, o = pcall(calc, { repSlotName = slot, repItem = item })
		if not ok then r.err = tostring(o)
		else
			r.o = o
			local w = item.weaponData and item.weaponData[1]
			if w then r.weapon = ("weapon: physical %d-%d | elemental DPS %.1f | attacks/s %.2f | weapon DPS %.1f"):format(w.PhysicalMin or 0, w.PhysicalMax or 0, w.ElementalDPS or 0, w.AttackRate or 0, w.TotalDPS or 0) end
			local lv = item.requirements and item.requirements.level or 0
			local miss = {}
			if lv > build.characterLevel then miss[#miss + 1] = ("level %d (has %d)"):format(lv, build.characterLevel) end
			for _, m in ipairs(pob.missingAttrs(o, base)) do miss[#miss + 1] = m end
			if #miss > 0 then r.miss = "CANNOT USE YET: needs " .. table.concat(miss, ", ") end
			r.unparsed = pob.unparsed(item)
		end
	end
	rows[#rows + 1] = r
end
table.sort(rows, function(a, b) return (a.o and key(a.o) or -1) > (b.o and key(b.o) or -1) end)
print(("skill: %s | slot: %s | sorted by: %s"):format(pob.skillName(build), slot, sort))
print(("%-3s %-52s %12s %8s %6s %13s %8s %6s %8s"):format("#", "item", "1-proj DPS", "vs curr", "proj", "all-hit DPS", "vs curr", "atk/s", "EHP"))
for i, r in ipairs(rows) do
	if r.err then print(("%-3d %-52s ERROR: %s"):format(i, r.name:sub(1, 52), r.err))
	else
		local o = r.o
		print(("%-3d %-52s %12.0f %+7.1f%% %6.2f %13.0f %+7.1f%% %6.2f %+7.1f%%"):format(i, r.name:sub(1, 52), o.CombinedDPS, (o.CombinedDPS / base.CombinedDPS - 1) * 100, o.ProjectileCount or 1,
			pob.clear(o), (pob.clear(o) / pob.clear(base) - 1) * 100, o.Speed or 0, ((o.TotalEHP or 0) / (base.TotalEHP or 1) - 1) * 100))
		if r.weapon then print("      " .. r.weapon) end
		if r.miss then print("      " .. r.miss) end
		for _, l in ipairs(r.unparsed or {}) do print("      not calculated: " .. l) end
	end
end
