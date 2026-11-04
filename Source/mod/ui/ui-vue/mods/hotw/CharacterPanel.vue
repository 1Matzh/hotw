<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div class="hotw-body hotw-character" :aria-busy="busy || colorBusy">
    <h3 class="hotw-section-title" data-hotw-section="characters" tabindex="-1" data-hotw-icon="character"><HotwIcon name="character" /><span>Characters</span></h3>
    <div class="hotw-character-grid" role="group" aria-label="Driver character">
      <button v-for="character in characters" :key="character.id" type="button" v-bng-on-ui-nav:ok.asMouse.focusRequired class="hotw-character-card"
        :class="{selected:character.id===selected,'is-focused':character.id===focused}" :aria-pressed="character.id===selected"
        @focus="focused=character.id" @blur="focused=null"
        :aria-label="character.name" :aria-describedby="character.author ? 'hotw-character-author-'+character.id : undefined" :disabled="busy || colorBusy || disabled" @click="select(character)">
        <div class="hotw-character-image">
          <img :src="character.thumbnail" :alt="character.name" width="256" height="256" loading="lazy" decoding="async">
          <span v-if="character.id===selected" class="hotw-character-check" aria-hidden="true"><HotwIcon name="check" /></span>
        </div>
        <span class="hotw-character-details">
          <span class="hotw-character-name">{{character.name}}</span>
          <span v-if="character.author" :id="'hotw-character-author-'+character.id" class="hotw-character-author">by {{character.author}}</span>
        </span>
      </button>
    </div>
    <BngButton v-if="failed" :accent="ACCENTS.secondary" :disabled="busy" @click="load">Try again</BngButton>
    <section class="hotw-character-colors" aria-label="Character colors">
      <h3 class="hotw-section-title" data-hotw-section="colors" tabindex="-1" data-hotw-icon="palette"><HotwIcon name="palette" /><span>Colors</span></h3>
      <CharacterColors v-if="characters.length" :character="selected" :confirm-reset="confirmReset" :disabled="disabled || busy" @busy="setColorBusy" />
    </section>
  </div>
</template>

<script setup>
import {ref,onMounted,onBeforeUnmount,nextTick} from 'vue'
import {vBngOnUiNav} from '@/common/directives'
import {useBridge} from '@/bridge'
import HotwIcon from './HotwIcon.vue'
import CharacterColors from './CharacterColors.vue'
import {BngButton,ACCENTS} from '@/common/components/base'
import {useUINavState} from '@/services/uiNavState'
const props=defineProps({disabled:Boolean,confirmReset:Function})
const emit=defineEmits(['busy'])
const {api,events}=useBridge()
const characters=ref([]),selected=ref('default'),busy=ref(false),failed=ref(false)
const focused=ref(null),{isControllerUsed:controller}=useUINavState()
const colorBusy=ref(false)
let disposed=false,loadTimer=null
function lua(name,...args){const payload=JSON.stringify(args);let eq='=';while(payload.includes(']'+eq+']'))eq+='=';return new Promise((resolve,reject)=>{try{api.engineLua('(function() local a=jsonDecode(['+eq+'['+payload+']'+eq+']); return extensions.hotw.'+name+'(unpack(a)) end)()',resolve)}catch(e){reject(e)}})}
function notify(msg,type='info',persistent=false){if(!disposed)events.emit('toastrMsg',{label:'hotw-character-status',type,title:'Hands on the Wheel: '+({success:'Success',warning:'Warning',info:'Status',error:'Error'}[type]||'Status'),msg,config:{timeOut:persistent?0:type==='error'?10000:3000,closeButton:true}})}
function accept(data){if(!data||data.success===false)throw Error(data?.message||'Could not load characters.');if(disposed)return;characters.value=data.characters;selected.value=data.selected;failed.value=false}
function setBusy(value){busy.value=value;emit('busy',value || colorBusy.value)}
function setColorBusy(value){colorBusy.value=value;emit('busy',value || busy.value)}
// Reading the catalog does not mutate the driver and must not lock other tabs.
async function load(){if(busy.value)return;busy.value=true;try{const timeout=new Promise((_,reject)=>{loadTimer=setTimeout(()=>reject(Error('Could not load characters. Please try again.')),8000)});accept(await Promise.race([lua('getCharacters'),timeout]))}catch(e){if(!disposed){failed.value=true;notify(e.message,'error')}}finally{clearTimeout(loadTimer);loadTimer=null;if(!disposed)busy.value=false}}
async function select(character){if(busy.value||colorBusy.value||props.disabled||character.id===selected.value)return;const card=document.activeElement;setBusy(true);notify('Loading character, please wait...','info',true);try{await nextTick();await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));if(disposed)return;accept(await lua('selectCharacter',character.id));notify('Character applied.','success')}catch(e){notify(e.message,'error')}finally{if(!disposed){setBusy(false);await nextTick();if(controller.value&&card?.isConnected)card.focus({preventScroll:true})}}}
onMounted(load)
onBeforeUnmount(()=>{disposed=true;clearTimeout(loadTimer);emit('busy',false);events.emit('toastrClose','hotw-character-status')})
</script>

<style>
.hotw-character-colors { margin-top: 22px; }
.hotw-character-grid { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 10px; }
.hotw-character-card { appearance: none; min-width: 0; padding: 0; overflow: hidden; text-align: center; color: inherit; background: var(--card); border: 1px solid var(--border); border-radius: 7px; cursor: pointer; font: inherit; transition: border-color .15s, background .15s; }
.hotw-panel:not(.hotw-controller) .hotw-character-card:hover:not(:disabled),.hotw-controller .hotw-character-card.focus-visible:not(:disabled),.hotw-controller .hotw-character-card.is-focused:not(:disabled) { border-color: var(--muted); background: #2b3039; }
.hotw-character-card.selected { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent); }


.hotw-character-card:disabled { cursor: default; opacity: .6; }
.hotw-character-image { position: relative; aspect-ratio: 1; overflow: hidden; background: var(--field); }
.hotw-character-image img { width: 100%; height: 100%; display: block; object-fit: cover; }
.hotw-character-check { position: absolute; right: 6px; top: 6px; display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; background: var(--accent); color: #111; }
.hotw-character-check .icon-base { --bng-icon-size: 16px; --bng-icon-color: currentColor; }
.hotw-character-details { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; min-height: 78px; padding: 10px 6px; }
.hotw-character-name { font-size: 11px; line-height: 1.35; font-weight: 600; overflow-wrap: anywhere; }
.hotw-character-author { color: var(--muted); font-size: 10px; line-height: 1.35; font-weight: 400; overflow-wrap: anywhere; }
@media (max-width: 360px) { .hotw-character-grid { grid-template-columns: repeat(2,minmax(0,1fr)); } }
</style>
