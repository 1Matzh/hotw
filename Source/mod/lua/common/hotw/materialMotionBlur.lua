-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M = {}
local effect, shader, owned, originalBin
local elapsed = 0
local appliedStrength
local velocityOnlyBin = "HotwVelocityOnly"

local function stockEffect()
  return scenetree.findObject("PostFxMotionBlur")
end

local function restore()
  if effect then effect:disable() end
  if owned then
    local stock=stockEffect()
    if stock==owned then
      stock:disable()
      stock:setField("renderBin", 0, originalBin)
      if settings.getValue("PostFXMotionBlurEnabled") then stock:enable() end
    end
    owned,originalBin=nil,nil
  end
end

local function create()
  shader = assert(createObject("ShaderData"))
  shader.DXComputShaderName = "shaders/common/postFx/hotw/depthWeightedMaterialMotionBlur.cs.hlsl"
  shader.pixVersion = 5.0
  shader:registerObject("HotwMaterialMotionBlurShader")

  effect = assert(createObject("PostEffect"))
  effect.isEnabled = false
  effect.allowReflectPass = false
  effect:setField("renderTime", 0, "PFXBeforeBin")
  effect:setField("renderBin", 0, "OverlayRender")
  effect:setField("shader", 0, "HotwMaterialMotionBlurShader")
  effect:setField("stateBlock", 0, "PFX_DefaultStateBlock")
  effect:setField("texture", 0, "$backBuffer")
  effect:setField("texture", 1, "#VelocityBuffer")
  effect:setField("texture", 2, "#prepass[RT0]")
  effect:setField("texture", 3, "#prepass[Depth]")
  effect:setField("target", 0, "$backBuffer")
  effect:registerObject("HotwMaterialMotionBlur")
end

local function refresh()
  local stock = stockEffect()
  local adapter = Engine.Render.getAdapterType()
  local available = stock and be:getPlayerVehicle(0) and (adapter == "Direct3D12" or adapter == "Vulkan")
    and settings.getValue("GraphicLightingQuality") ~= "Lowest"
    and settings.getValue("PostFXMotionBlurEnabled")
  if not available then
    if owned then restore() end
    return
  end
  local strength = tonumber(settings.getValue("PostFXMotionBlurStrength")) or 1
  if strength <= 0 then
    if owned then restore() end
    return
  end
  if not effect then create() end
  if strength ~= appliedStrength then
    effect:setShaderConst("$blurStrength", strength)
    appliedStrength = strength
  end
  if owned~=stock then
    if owned then restore() end
    extensions.hook("onMaterialMotionBlurAcquire", "hotw")
    originalBin=stock:getField("renderBin", 0)
    effect:enable()
    owned=stock
  end
  -- PostEffectMotionBlur still draws with the generic skip flags. Bind its
  -- color pass to a bin the renderer never draws. Keeping the effect enabled
  -- preserves the vehicle velocity repaint and the player vehicle preference.
  if stock:getField("renderBin", 0)~=velocityOnlyBin then
    stock:disable()
    stock:setField("renderBin", 0, velocityOnlyBin)
  end
  if not stock:isEnabled() then stock:enable() end
end

function M.update(dt)
  elapsed = elapsed + dt
  if elapsed < 0.25 then return end
  elapsed = 0
  refresh()
end

function M.stop()
  restore()
  elapsed = 0
end

function M.clear()
  M.stop()
  if effect then effect:delete(); effect = nil end
  if shader then shader:delete(); shader = nil end
  appliedStrength = nil
end

return M
