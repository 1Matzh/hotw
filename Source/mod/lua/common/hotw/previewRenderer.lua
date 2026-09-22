-- Diagnostic triangle backend. Replays baked AC meshes; not final material rendering.
local playback = require('hotw/posePlayback')
local M = {}
local cache
local vertices = {}
local previous, total, identity
local stats = {}
local colors = {}

function M.load()
  cache = jsonReadFile('/hotw/ac_preview.json')
  assert(cache and cache.schema == 1 and #cache.frames == #cache.angles_deg, 'Invalid AC preview cache')
  assert(#cache.triangles == cache.triangle_count * 3, 'Invalid AC preview topology')
  vertices = {}
  for i = 1, cache.vertex_count do vertices[i] = vec3() end
  previous, total, identity = nil, nil, nil
  stats = {backend = 'baked AC diagnostic mesh', vertexCount = cache.vertex_count, triangleCount = cache.triangle_count}
  for material = 0, 1 do
    colors[material] = {}
    for shade = 0, 15 do
      local intensity = (material == 0 and 38 or 68) + shade * (material == 0 and 5 or 7)
      colors[material][shade] = color(intensity, intensity, intensity + 8, 255)
    end
  end
end

function M.reset()
  previous, total, identity = nil, nil, nil
end

function M.draw(vehicle, data, rotation, center, profile, visible)
  if not cache then return end
  local started = os.clock()
  if identity ~= data then
    M.reset()
    identity = data
  end
  local forward = vehicle:getDirectionVector()
  local vehicleUp = vehicle:getDirectionVectorUp()
  local normal = rotation * vec3(profile.normal_axis)
  if normal:dot(forward) > 0 then normal = normal * -1 end
  normal:normalize()
  local right = forward:cross(vehicleUp)
  right = right - normal * right:dot(normal)
  if right:length() < 0.0001 then return end
  right:normalize()
  local up = normal:cross(right)
  up:normalize()
  local wheelRight = rotation * vec3(profile.lateral_axis) * -1
  local angle = math.deg(math.atan2(wheelRight:dot(up), wheelRight:dot(right)))
  total = playback.unwrap(previous, angle, total)
  previous = angle
  stats.angleDeg = total
  -- First test covers small turns only; never wrap to a wrong arm pose after a full revolution.
  if not visible or math.abs(total) > 45 then
    stats.drawing = false
    return
  end
  local a, b, t = playback.sample(cache, total)
  if not a then stats.drawing = false; return end
  local scale = profile.radius_m / cache.radius_m
  local depth = profile.arms_depth_m or 0
  for i = 1, cache.vertex_count do
    local k = (i - 1) * 3
    local x = (a[k+1] + (b[k+1]-a[k+1])*t) * scale
    local y = (a[k+2] + (b[k+2]-a[k+2])*t) * scale
    local z = (a[k+3] + (b[k+3]-a[k+3])*t) * scale + depth
    vertices[i]:set(center.x + right.x*x + up.x*y + normal.x*z,
                    center.y + right.y*x + up.y*y + normal.y*z,
                    center.z + right.z*x + up.z*y + normal.z*z)
  end
  for i = 1, #cache.triangles, 3 do
    local p, q, r = vertices[cache.triangles[i]], vertices[cache.triangles[i+1]], vertices[cache.triangles[i+2]]
    local faceNormal = (q-p):cross(r-p)
    local length = faceNormal:length()
    local shade = length > 0 and math.floor(math.abs(faceNormal:dot(vehicleUp)) / length * 15 + 0.5) or 0
    local tint = colors[cache.materials[(i+2)/3]][math.min(shade,15)]
    -- Both windings avoid changing the global debug drawer culling state.
    debugDrawer:drawTriSolid(p,q,r,tint,false)
    debugDrawer:drawTriSolid(r,q,p,tint,false)
  end
  stats.drawing = true
  stats.cpuMs = (os.clock() - started) * 1000
end

function M.diagnostics() return stats end
return M
