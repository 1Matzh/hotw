-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Contributions to HOTW are allowed under the HOTW Code Use and Contribution License.
-- See LICENSE or the packaged hotw/code-license.txt for the full terms.
local M={}
function M.authors(metadata)
 if type(metadata)~='table'then return nil end
 local source=metadata.authors
 if source==nil and type(metadata.author)=='string'then
  source={};for name in (metadata.author..'|'):gmatch('(.-)|')do source[#source+1]=name end
 end
 if type(source)~='table'or#source<1 or#source>10 then return nil end
 local result,seen={},{}
 for key in pairs(source)do if type(key)~='number'or key%1~=0 or key<1 or key>#source then return nil end end
 for _,name in ipairs(source)do
  if type(name)~='string'then return nil end
  name=name:match('^%s*(.-)%s*$')
  if#name==0 or#name>100 or seen[name]then return nil end
  seen[name]=true;result[#result+1]=name
 end
 return result
end
return M
