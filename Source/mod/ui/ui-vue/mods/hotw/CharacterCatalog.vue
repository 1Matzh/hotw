<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div class="hotw-character-catalog" :aria-busy="loading || busy">
    <h3 class="hotw-section-title"><HotwIcon name="download" /><span>Character Catalog</span></h3>
    <div class="hotw-catalog-actions">
      <BngButton ref="back" :accent="ACCENTS.secondary" :disabled="busy" @click="$emit('close')"><HotwIcon name="chevron-left" /> Back</BngButton>
      <BngButton class="hotw-catalog-refresh" :accent="ACCENTS.secondary" :disabled="loading || busy"
        aria-label="Refresh catalog" title="Refresh catalog" @click="load"><HotwIcon name="rotate" /></BngButton>
    </div>
    <p v-if="loading" role="status">Loading the character catalog…</p>
    <p v-else-if="error" class="hotw-passenger-description" role="alert">{{error}}</p>
    <p v-else-if="!characters.length" class="hotw-passenger-description">No characters are available.</p>
    <template v-else>
      <div class="hotw-character-grid" role="group" aria-label="Available characters">
        <button v-for="character in visible" :key="character.id" type="button" class="hotw-character-card hotw-catalog-card"
          v-bng-on-ui-nav:ok.asMouse.focusRequired :disabled="busy || installed.includes(character.id)"
          :aria-label="installed.includes(character.id)?character.name+' installed':'Download '+character.name"
          @click="$emit('install',character)">
          <div class="hotw-character-image"><img v-if="portraits[character.id]" :src="portraits[character.id]" :alt="character.name" width="256" height="256"></div>
          <span class="hotw-character-details">
            <span class="hotw-character-name">{{character.name}}</span>
            <span class="hotw-character-author">by {{character.author}}</span>
          </span>
          <span class="hotw-catalog-card-footer">
            <span class="hotw-catalog-card-action"><HotwIcon :name="installed.includes(character.id)?'check':'download'" />{{installed.includes(character.id)?'Installed':'Download'}}</span>
            <span v-if="character.sizeBytes>0" class="hotw-catalog-card-size">{{formatSize(character.sizeBytes)}} MB</span>
          </span>
        </button>
        <div v-for="slot in 6-visible.length" :key="'empty-'+slot" class="hotw-character-placeholder hotw-catalog-card" aria-hidden="true"><div class="hotw-character-image" /><div class="hotw-character-details" /><div class="hotw-catalog-card-footer" /></div>
      </div>
      <div v-if="pageCount>1" class="hotw-character-pages" role="group" aria-label="Download catalog pages">
        <BngButton ref="previous" :accent="ACCENTS.secondary" aria-label="Previous catalog page" :disabled="page===1 || busy" @click="changePage(-1)"><HotwIcon name="chevron-left" /></BngButton>
        <span class="hotw-character-page-number" aria-live="polite">Page {{page}} of {{pageCount}}</span>
        <BngButton ref="next" :accent="ACCENTS.secondary" aria-label="Next catalog page" :disabled="page===pageCount || busy" @click="changePage(1)"><HotwIcon name="chevron-right" /></BngButton>
      </div>
    </template>
  </div>
</template>

<script setup>
import {computed,nextTick,onMounted,ref,watch} from 'vue'
import {vBngOnUiNav} from '@/common/directives'
import {BngButton,ACCENTS} from '@/common/components/base'
import {useUINavState} from '@/services/uiNavState'
import {setFocus} from '@/services/uiNavFocus'
import HotwIcon from './HotwIcon.vue'
import {catalogRequest} from './characterCatalog.js'

const props=defineProps({lua:Function,installed:Array,busy:Boolean})
defineEmits(['close','install'])
const {isControllerUsed:controller}=useUINavState()
const characters=ref([]),portraits=ref({}),error=ref(''),loading=ref(false),page=ref(1),previous=ref(null),next=ref(null),back=ref(null)
const pageCount=computed(()=>Math.max(1,Math.ceil(characters.value.length/6)))
const visible=computed(()=>characters.value.slice((page.value-1)*6,page.value*6))
const sizeFormat=new Intl.NumberFormat(undefined,{maximumFractionDigits:1})
const formatSize=bytes=>sizeFormat.format(bytes/1000000)

async function load(){
  loading.value=true
  error.value=''
  try{
    const available=await catalogRequest(props.lua,'catalog')
    portraits.value={}
    characters.value=Array.isArray(available)?available:[]
    page.value=Math.min(page.value,pageCount.value)
  }catch(e){error.value=e.message}
  finally{loading.value=false}
}

async function changePage(direction){
  page.value+=direction
  if(!controller.value || (page.value!==1 && page.value!==pageCount.value))return
  await nextTick()
  const button=page.value===1 ? next.value : previous.value
  if(button?.$el)setFocus(button.$el,true,false)
}

watch(visible,(items,_,onCleanup)=>{
  let current=true
  onCleanup(()=>{current=false})
  for(const {id} of items){
    if(portraits.value[id])continue
    catalogRequest(props.lua,'portrait',id).then(portrait=>{if(current)portraits.value[id]=portrait}).catch(()=>{})
  }
})
onMounted(()=>{
  if(controller.value&&back.value?.$el)setFocus(back.value.$el,true,false)
  load()
})
</script>

<style scoped>
.hotw-character-catalog > .hotw-section-title { margin-top: 0; }
.hotw-catalog-actions { display: flex; justify-content: space-between; gap: 8px; margin-bottom: 12px; }
.hotw-catalog-refresh { --bng-button-min-width: 36px; }
.hotw-catalog-card { display: flex; flex-direction: column; }
.hotw-catalog-card .hotw-character-image { width: 100%; flex: none; }
.hotw-catalog-card .hotw-character-details { width: 100%; height: auto; min-height: 82px; flex: 1; }
.hotw-catalog-card :is(.hotw-character-name,.hotw-character-author) { display: block; overflow: visible; }
.hotw-catalog-card-footer { display: grid; align-content: center; justify-items: center; gap: 2px; width: 100%; min-height: 44px; padding: 5px 3px; border-top: 1px solid var(--border); background: var(--field); }
.hotw-catalog-card-action { display: inline-flex; align-items: center; gap: 4px; color: var(--accent); font-size: 11px; font-weight: 700; }
.hotw-catalog-card:disabled .hotw-catalog-card-action,.hotw-catalog-card-size { color: var(--muted); }
.hotw-catalog-card-size { font-size: 10px; font-variant-numeric: tabular-nums; }
</style>
