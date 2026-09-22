-- Original animation pose lookup. No IK or generated arm motion.
local M = {}

function M.sample(cache, angle)
  local angles = cache.angles_deg
  if angle < angles[1] or angle > angles[#angles] then return nil end
  local lo, hi = 1, #angles
  while hi - lo > 1 do
    local mid = math.floor((lo + hi) / 2)
    if angles[mid] <= angle then lo = mid else hi = mid end
  end
  local t = (angle - angles[lo]) / (angles[hi] - angles[lo])
  return cache.frames[lo], cache.frames[hi], t
end

function M.unwrap(previous, current, total)
  if not previous then return current end
  local delta = (current - previous + 180) % 360 - 180
  return total + delta
end

return M
