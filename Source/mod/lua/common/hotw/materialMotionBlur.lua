-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M = {}
local effect, shader, owned
local elapsed = 0
local appliedStrength

local function stockEffect()
  return scenetree.findObject("PostFxMotionBlur")
end

local function restore()
  if effect then effect:disable() end
  if owned then
    local stock = stockEffect()
    if stock and settings.getValue("PostFXMotionBlurEnabled") then stock:enable() end
    owned = false
  end
end

local function create()
  shader = assert(createObject("ShaderData"))
  shader.DXComputShaderName = "shaders/common/postFx/hotw/materialBlurMatteRenamed.cs.hlsl"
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
  effect:setField("target", 0, "$backBuffer")
  effect:registerObject("HotwMaterialMotionBlur")
end

local function refresh()
  local stock = stockEffect()
  local available = stock and be:getPlayerVehicle(0) and Engine.Render.getAdapterType() == "Direct3D12"
    and settings.getValue("GraphicLightingQuality") ~= "Lowest"
    and settings.getValue("PostFXMotionBlurEnabled")
  if not available then
    if owned then restore() end
    return
  end
  if not effect then create() end
  local strength = tonumber(settings.getValue("PostFXMotionBlurStrength")) or 1
  if strength ~= appliedStrength then
    effect:setShaderConst("$blurStrength", strength)
    appliedStrength = strength
  end
  if not owned then
    effect:enable()
    owned = true
  end
  if stock:isEnabled() then stock:disable() end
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
