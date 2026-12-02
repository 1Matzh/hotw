-- Hands on the Wheel (HOTW)
-- Copyright (c) 2026 1Matzh. All rights reserved.
-- Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
-- Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
local M={}
local data
local function load()if not data then data=assert(jsonReadFile('/hotw/languages.json'))end;return data end
function M.normalize(value)
  local key=tostring(value or''):gsub('_','-'):lower()
  local aliases={['zh-cn']='zh_Hans',['zh-tw']='zh_Hant',['zh-hk']='zh_Hant',['es-mx']='es_419'}
  if aliases[key]then return aliases[key]end
  for _,language in ipairs(load().languages)do if language.value:gsub('_','-'):lower()==key then return language.value end end
  for _,language in ipairs(load().languages)do if language.value:sub(1,2):lower()==key:sub(1,2)then return language.value end end
  return 'en-US'
end
function M.valid(value)
  if value=='auto'then return value end
  for _,language in ipairs(load().languages)do if value==language.value then return value end end
  return 'en-US'
end
function M.state(selected)
  local game=M.normalize(settings and settings.getValue and(settings.getValue('uiLanguage')or settings.getValue('userLanguage')))
  local locale=selected=='auto'and game or M.normalize(selected)
  local source=load()
  return {selected=selected,locale=locale,languages=deepcopy(source.languages),messages=source.messages[locale]or{}}
end
return M
