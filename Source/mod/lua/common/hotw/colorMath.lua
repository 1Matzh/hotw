-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
function M.validate(value)
  assert(type(value)=='table','Invalid character color.')
  local out={mode=value.mode or 'hue'}
  assert(out.mode=='hue' or out.mode=='colorize','Invalid color effect.')
  for field,limits in pairs({hue={0,360},strength={0,1},lightness={-1,1}}) do
    local n=value[field]
    assert(type(n)=='number' and n==n and n>=limits[1] and n<=limits[2],'Color value out of range.')
    out[field]=tonumber(string.format('%.3f',n))
  end
  out.hue=out.hue%360;return out
end
function M.original() return {hue=0,strength=0,lightness=0,mode='hue'} end
function M.identity(v) return (v.strength==0 or v.mode=='hue' and v.hue==0) and v.lightness==0 end
local function channel(h)
  h=h%6
  return math.max(0,math.min(1,math.min(h,4-h)))
end
local function blend(r,g,b,rr,gg,bb,amount,lightness)
  r=r+(rr-r)*amount;g=g+(gg-g)*amount;b=b+(bb-b)*amount
  if lightness>0 then
    r=r+(255-r)*lightness;g=g+(255-g)*lightness;b=b+(255-b)*lightness
  elseif lightness<0 then local k=1+lightness;r=r*k;g=g*k;b=b*k end
  return math.floor(r+.5),math.floor(g+.5),math.floor(b+.5)
end
-- HSL hue rotation/colorization, blended at the original lightness. Alpha is
-- untouched by the caller. Always process source pixels, never a tinted copy.
function M.pixel(r,g,b,v)
  local high,low=math.max(r,g,b),math.min(r,g,b)
  local delta=high-low;local light=(high+low)/510
  local hue,sat=0,0
  if delta>0 then
    sat=delta/(255-math.abs(high+low-255))
    if high==r then hue=((g-b)/delta)%6 elseif high==g then hue=(b-r)/delta+2 else hue=(r-g)/delta+4 end
  end
  local target=v.mode=='colorize' and v.hue/60 or (hue+v.hue/60)%6
  local saturation=v.mode=='colorize' and 1 or sat
  local chroma=(1-math.abs(2*light-1))*saturation
  local base=light-chroma/2
  local rr=(base+chroma*channel((target+2)%6))*255
  local gg=(base+chroma*channel(target))*255
  local bb=(base+chroma*channel((target+4)%6))*255
  return blend(r,g,b,rr,gg,bb,v.strength,v.lightness)
end

function M.prepare(v)
  if v.mode~='colorize' then return function(r,g,b) return M.pixel(r,g,b,v) end end
  local hue=v.hue/60
  local red,green,blue=channel(hue+2),channel(hue),channel(hue+4)
  local palette={}
  -- Colorization fixes hue and saturation. The target RGB only depends on
  -- the source lightness, which has 511 possible values in an 8-bit image.
  for sum=0,510 do
    local light=sum/510
    local chroma=1-math.abs(2*light-1)
    local base=light-chroma/2
    palette[sum]={(base+chroma*red)*255,(base+chroma*green)*255,(base+chroma*blue)*255}
  end
  local amount,lightness=v.strength,v.lightness
  return function(r,g,b)
    local target=palette[math.max(r,g,b)+math.min(r,g,b)]
    return blend(r,g,b,target[1],target[2],target[3],amount,lightness)
  end
end
return M
