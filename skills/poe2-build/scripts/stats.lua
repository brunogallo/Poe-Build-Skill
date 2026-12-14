-- Main numbers of one or more builds; every build after the first is compared with the first.
-- usage: runlua.py stats.lua build.xml [variant.xml ...] [--items items.txt --item "name" --slot "Weapon 1"]
-- Without --item it also checks the result against the numbers poe.ninja stored in the XML (they must match).
local pob = dofile((debug.getinfo(1, "S").source:sub(2):gsub("[^/\\]+$", "")) .. "pob.lua")
local pos, opt = pob.start(arg)
local print = pob.print
assert(pos[1], "usage: stats.lua build.xml [variant.xml ...] [--items items.txt --item name --slot slot]")
local base
for _, path in ipairs(pos) do
	local xml = pob.read(path)
	local build = pob.load(path)
	local item = pob.loadItem(opt.items, opt.item)
	local o = pob.calculator(build, item, opt.slot)()
	local function pct(a, b) return (b and b ~= 0) and (" (%+.1f%%)"):format((a / b - 1) * 100) or "" end
	print(("== %s | level %d | skill %s%s"):format(path:match("[^/\\]+$"), build.characterLevel, pob.skillName(build), item and (" | " .. (opt.slot or "Weapon 1") .. " = " .. item.name) or ""))
	print(("   single-projectile DPS %.0f%s | projectiles %.2f | all-hit DPS %.0f%s | attacks/s %.2f | crit %.1f%%")
		:format(o.CombinedDPS, pct(o.CombinedDPS, base and base.CombinedDPS), o.ProjectileCount or 1, pob.clear(o), pct(pob.clear(o), base and pob.clear(base)), o.Speed or 0, o.CritChance or 0))
	print(("   EHP %.0f%s | Life %d | ES %d | Mana %d | Spirit %d | Evasion %d | Armour %d")
		:format(o.TotalEHP or 0, pct(o.TotalEHP or 0, base and base.TotalEHP), o.Life or 0, o.EnergyShield or 0, o.Mana or 0, o.Spirit or 0, o.Evasion or 0, o.Armour or 0))
	print(("   res Fire %d Cold %d Lightning %d Chaos %d | Str %d/%d Dex %d/%d Int %d/%d (has/needs)")
		:format(o.FireResist or 0, o.ColdResist or 0, o.LightningResist or 0, o.ChaosResist or 0, o.Str or 0, o.ReqStr or 0, o.Dex or 0, o.ReqDex or 0, o.Int or 0, o.ReqInt or 0))
	local miss = pob.missingAttrs(o)
	if #miss > 0 then print("   note: the build already has an attribute below requirement: needs " .. table.concat(miss, ", ") .. " (check in game whether something is disabled)") end
	if not item then
		for _, k in ipairs{ "CombinedDPS", "TotalDPS" } do
			local v = tonumber(xml:match('<PlayerStat stat="' .. k .. '" value="([^"]+)"'))
			-- the Surpassing patch does not change single-projectile DPS, so these must match exactly
			if v then print(("   check %s: poe.ninja %.0f | calculated %.0f | %s"):format(k, v, o[k] or 0, math.abs((o[k] or 0) - v) <= math.max(1, v * 0.001) and "OK" or "MISMATCH - investigate before trusting anything")) end
		end
	end
	base = base or o
end
