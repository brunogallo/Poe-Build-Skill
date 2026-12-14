-- Shared library for the scripts: boots Path of Building headless, loads builds and items,
-- and patches lines PoB does not understand yet.
--
-- At the top of every script (before anything else):
--   local pob = dofile((debug.getinfo(1, "S").source:sub(2):gsub("[^/\\]+$", "")) .. "pob.lua")
--   local pos, opt = pob.start(arg)      -- pos = positional args, opt = {key = value} from "--key value"
--   local print = pob.print              -- the global print is muted (PoB logs a lot while loading)
local M = {}
M.print = print

-- PoB does not parse "Bow Attacks have +N% Surpassing chance to fire an additional Projectile" (bows and passive tree).
-- Without the prefix it becomes PoB's own SurpassingProjectileChance mod. It is applied globally, which is only right
-- for builds that attack with a bow.
local PAT = "Bow Attacks have (%+(%d+)%% Surpassing chance to fire an additional Projectile)"

function M.read(p) local f = assert(io.open(p, "rb")); local s = f:read("*a"); f:close(); return s end

-- Copies the arguments (HeadlessWrapper wipes the global `arg`), boots PoB, returns pos, opt.
function M.start(argv)
	local pos, opt, i = {}, {}, 1
	argv = argv or {}
	while i <= #argv do
		local k = argv[i]:match("^%-%-(.+)$")
		if k then opt[k] = argv[i + 1] or ""; i = i + 2 else pos[#pos + 1] = argv[i]; i = i + 1 end
	end
	print = function() end
	dofile("HeadlessWrapper.lua")
	return pos, opt
end

function M.fixItemRaw(raw) return (raw:gsub(PAT, "%1")) end

function M.fixTree(build)
	for _, node in pairs(build.spec.nodes) do
		-- node modLists are reused when another build is loaded in the same process:
		-- the mark lives on the modList so the bonus is never added twice
		if node.modList and not node.modList._surpassFixed then
			for _, line in ipairs(node.sd or {}) do
				local _, num = line:match(PAT)
				if num then
					node.modList:AddMod(modLib.createMod("SurpassingProjectileChance", "BASE", tonumber(num), "Tree:" .. node.id))
					node.modList._surpassFixed = true
				end
			end
		end
	end
	build.buildFlag = true
	runCallback("OnFrame")
end

-- Loads a build XML into the global `build`, with the patches applied to equipped items (their text is inside the XML) and the tree.
function M.load(xmlPath)
	loadBuildFromXML(M.fixItemRaw(M.read(xmlPath)), "build")
	M.fixTree(build)
	return build
end

-- Splits an item file into blocks (blank line or "====" between items).
function M.blocks(text)
	local out, cur = {}, {}
	local function flush() if #cur > 0 then out[#out + 1] = table.concat(cur, "\n"); cur = {} end end
	for line in (text:gsub("\r", "") .. "\n"):gmatch("(.-)\n") do
		if line:match("^%s*$") or line:match("^%s*===+%s*$") then flush() else cur[#cur + 1] = line end
	end
	flush()
	return out
end

-- Item text -> PoB Item. Returns item, or nil + reason.
function M.parseItem(raw)
	local ok, item = pcall(function() return new("Item"):Item(M.fixItemRaw(raw)) end)   -- new("Item", raw) errors
	if not ok then return nil, tostring(item) end
	if not item.base then return nil, "unknown base type (use the real base name, e.g. Obliterator Bow)" end
	item:BuildModList()
	return item
end

-- Item lines PoB turned into no mod (or only partly): they are NOT in the calculation.
function M.unparsed(item)
	local out = {}
	for _, list in ipairs{ item.enchantModLines, item.runeModLines, item.implicitModLines, item.explicitModLines } do
		for _, ml in ipairs(list or {}) do
			if ml.extra or not ml.modList or #ml.modList == 0 then out[#out + 1] = ml.line end
		end
	end
	return out
end

-- First item in the file whose text contains `pat` (plain text). Without --items/--item returns nil.
function M.loadItem(listPath, pat)
	if not listPath or not pat then return nil end
	for _, raw in ipairs(M.blocks(M.read(listPath))) do
		if raw:find(pat, 1, true) then return assert(M.parseItem(raw)) end
	end
	error("item not found in " .. listPath .. ": " .. pat)
end

-- calc(override) -> PoB output, with the test item (if any) already in the slot.
-- override accepts addNodes = {[node]=true}, removeNodes = {[node]=true}, repSlotName/repItem.
function M.calculator(build, repItem, slot)
	local calcFunc = build.calcsTab:GetMiscCalculator()
	return function(o)
		o = o or {}
		if repItem and not o.repItem then o.repSlotName = slot or "Weapon 1"; o.repItem = repItem end
		return calcFunc(o)
	end
end

-- DPS if every projectile hits: single-projectile DPS x projectiles per attack.
-- This is our arithmetic, not a PoB number (PoB shows the damage of one projectile).
function M.clear(o) return (o.CombinedDPS or 0) * math.max(o.ProjectileCount or 1, 1) end

-- Attributes missing in `o` beyond what was already missing in `base` (exported builds are sometimes a few points short).
function M.missingAttrs(o, base)
	local miss = {}
	for _, a in ipairs{ "Str", "Dex", "Int" } do
		local d = (o["Req" .. a] or 0) - (o[a] or 0)
		local d0 = base and math.max(0, (base["Req" .. a] or 0) - (base[a] or 0)) or 0
		if d > d0 then miss[#miss + 1] = ("%s %d (has %d)"):format(a, o["Req" .. a], o[a]) end
	end
	return miss
end

function M.moveDiff(o, base)
	return math.floor(((o.EffectiveMovementSpeedMod or 1) - (base.EffectiveMovementSpeedMod or 1)) * 100 + 0.5)
end

function M.skillName(build)
	local ms = build.calcsTab.mainEnv.player.mainSkill
	return ms and ms.activeEffect.grantedEffect.name or "?"
end

return M
