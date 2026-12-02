// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
import {ref} from 'vue'
const language=ref({selected:'en-US',locale:'en-US',languages:[],messages:{}})
export function setHotwLanguage(value){if(value?.messages)language.value=value}
export function t(value,parameters){
  if(typeof value!=='string')return value
  const translated=language.value.messages[value]||value
  return parameters?translated.replace(/\{(\w+)\}/g,(match,key)=>parameters[key]??match):translated
}
export function useHotwLanguage(){return language}
export function formatAuthors(character){
  const names=character.authors||String(character.author||'').split('|').map(name=>name.trim()).filter(Boolean)
  return new Intl.ListFormat(language.value.locale.replaceAll('_','-'),{style:'long',type:'conjunction'}).format(names)
}
