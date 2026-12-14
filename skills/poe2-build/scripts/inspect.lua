-- Shows where the main skill's damage comes from: damage by type, MORE multipliers, "gain as extra", active buffs, charges, conditions.
-- Use it to check that a buff/condition the player relies on is really on in the calculation.
-- usage: runlua.py inspect.lua build.xml [--items items.txt --item "name" --slot "Weapon 1"]   (the item only affects damage by type)
local pob = dofile((debug.getinfo(1, "S").source:sub(2):gsub("[^/\\]+$", "")) .. "pob.lua")
local pos, opt = pob.start(arg)
local print = pob.print
local build = pob.load(assert(pos[1], "usage: inspect.lua build.xml"))
local env, o = build.calcsTab.mainEnv, build.calcsTab.mainOutput
local ms = env.player.mainSkill
local cfg = ms.skillCfg
print("skill: " .. pob.skillName(build))
local function types(label, out)
	local src = out.MainHand or out
	local t, parts = 0, {}
	for _, dt in ipairs{ "Physical", "Lightning", "Cold", "Fire", "Chaos" } do parts[dt] = src[dt .. "HitAverage"] or 0; t = t + parts[dt] end
	local s = label .. ": "
	for _, dt in ipairs{ "Physical", "Lightning", "Cold", "Fire", "Chaos" } do s = s .. ("%s %.0f (%.1f%%)  "):format(dt, parts[dt], t > 0 and parts[dt] / t * 100 or 0) end
	print(s)
end
types("damage by type (current)", o)
local item = pob.loadItem(opt.items, opt.item)
if item then types("damage by type (" .. item.name .. ")", pob.calculator(build, item, opt.slot)()) end
print(("charges: power %s/%s | frenzy %s/%s | endurance %s/%s"):format(tostring(o.PowerCharges), tostring(o.PowerChargesMax), tostring(o.FrenzyCharges), tostring(o.FrenzyChargesMax), tostring(o.EnduranceCharges), tostring(o.EnduranceChargesMax)))
local function dump(kind, name)
	local rows = ms.skillModList:Tabulate(kind, cfg, name)
	if #rows > 0 then
		print("== " .. kind .. " " .. name)
		for _, v in ipairs(rows) do print(("   %-8s %s"):format(tostring(v.value), tostring(v.mod.source))) end
	end
end
for _, n in ipairs{ "Damage", "ElementalDamage", "PhysicalDamage", "ColdDamage", "FireDamage", "LightningDamage", "ChaosDamage", "Speed" } do dump("MORE", n) end
for _, n in ipairs{ "DamageGainAsChaos", "DamageGainAsCold", "DamageGainAsFire", "DamageGainAsLightning", "PhysicalDamageGainAsCold", "ElementalDamageGainAsChaos" } do dump("BASE", n) end
print("== active buffs")
for name in pairs(env.player.buffs or {}) do print("   " .. name) end
for _, s in ipairs(env.player.activeSkillList) do
	if s.buffList and #s.buffList > 0 then print("   skill with buff: " .. s.activeEffect.grantedEffect.name .. ((s.skillFlags and s.skillFlags.disable) and " (disabled)" or "")) end
end
print("== conditions on")
local conds = {}
for k, v in pairs(env.player.modDB.conditions or {}) do if v then conds[#conds + 1] = k end end
table.sort(conds)
print("   " .. table.concat(conds, ", "))
