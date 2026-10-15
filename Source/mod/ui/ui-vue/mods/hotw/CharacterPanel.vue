<template>
  <div class="hotw-body hotw-character" :aria-busy="busy">
    <div class="hotw-skin-grid" role="group" aria-label="Driver character">
      <button v-for="skin in skins" :key="skin.id" type="button" class="hotw-skin-card"
        :class="{selected:skin.id===selected}" :aria-pressed="skin.id===selected"
        :aria-label="skin.name" :aria-describedby="skin.author ? 'hotw-character-author-'+skin.id : undefined" :disabled="busy || disabled" @click="select(skin)">
        <div class="hotw-skin-image">
          <img :src="skin.thumbnail" :alt="skin.name" width="256" height="256" loading="lazy" decoding="async">
          <span v-if="skin.id===selected" class="hotw-skin-check" aria-hidden="true"><BngIcon :type="icons.checkmark" /></span>
        </div>
        <span class="hotw-skin-details">
          <span class="hotw-skin-name">{{skin.name}}</span>
          <span v-if="skin.author" :id="'hotw-character-author-'+skin.id" class="hotw-skin-author">by {{skin.author}}</span>
        </span>
      </button>
    </div>
    <BngButton v-if="failed" :accent="ACCENTS.secondary" :disabled="busy" @click="load">Try again</BngButton>
  </div>
</template>

<script setup>
import {ref,onMounted,onBeforeUnmount,nextTick} from 'vue'
import {useBridge} from '@/bridge'
import {BngButton,BngIcon,ACCENTS,icons} from '@/common/components/base'
const props=defineProps({disabled:Boolean})
const emit=defineEmits(['busy'])
const {api,events}=useBridge()
const skins=ref([]),selected=ref('default'),busy=ref(false),failed=ref(false)
let disposed=false
function lua(name,...args){const payload=JSON.stringify(args);let eq='=';while(payload.includes(']'+eq+']'))eq+='=';return new Promise((resolve,reject)=>{try{api.engineLua('(function() local a=jsonDecode(['+eq+'['+payload+']'+eq+']); return extensions.hotw.'+name+'(unpack(a)) end)()',resolve)}catch(e){reject(e)}})}
function notify(msg,type='info',persistent=false){if(!disposed)events.emit('toastrMsg',{label:'hotw-skin-status',type,title:type==='error'?'Hands on the Wheel: Warnings':'Hands on the Wheel: Status',msg,config:{timeOut:persistent?0:type==='error'?10000:3000,closeButton:true}})}
function accept(data){if(!data||data.success===false)throw Error(data?.message||'Could not load characters.');if(disposed)return;skins.value=data.skins;selected.value=data.selected;failed.value=false}
function setBusy(value){busy.value=value;emit('busy',value)}
async function load(){if(busy.value)return;setBusy(true);try{accept(await lua('getSkins'))}catch(e){if(!disposed){failed.value=true;notify(e.message,'error')}}finally{if(!disposed)setBusy(false)}}
async function select(skin){if(busy.value||props.disabled||skin.id===selected.value)return;setBusy(true);notify('Loading character, please wait...','info',true);try{await nextTick();await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));if(disposed)return;accept(await lua('selectSkin',skin.id));notify('Character applied.','success')}catch(e){notify(e.message,'error')}finally{if(!disposed)setBusy(false)}}
onMounted(load)
onBeforeUnmount(()=>{disposed=true;events.emit('toastrClose','hotw-skin-status')})
</script>

<style>
.hotw-skin-grid { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 10px; }
.hotw-skin-card { appearance: none; min-width: 0; padding: 0; overflow: hidden; text-align: center; color: inherit; background: var(--card); border: 1px solid var(--border); border-radius: 7px; cursor: pointer; font: inherit; transition: border-color .15s, background .15s; }
.hotw-skin-card:hover:not(:disabled) { border-color: var(--muted); background: #2b3039; }
.hotw-skin-card.selected { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent); }
.hotw-skin-card:focus-visible { outline: 2px solid var(--accent); outline-offset: 3px; }
.hotw-skin-card:disabled { cursor: default; opacity: .6; }
.hotw-skin-image { position: relative; aspect-ratio: 1; overflow: hidden; background: var(--field); }
.hotw-skin-image img { width: 100%; height: 100%; display: block; object-fit: cover; }
.hotw-skin-check { position: absolute; right: 6px; top: 6px; display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; background: var(--accent); color: #111; }
.hotw-skin-check .icon-base { --bng-icon-size: 16px; --bng-icon-color: currentColor; }
.hotw-skin-details { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; min-height: 78px; padding: 10px 6px; }
.hotw-skin-name { font-size: 11px; line-height: 1.35; font-weight: 600; overflow-wrap: anywhere; }
.hotw-skin-author { color: var(--muted); font-size: 10px; line-height: 1.35; font-weight: 400; overflow-wrap: anywhere; }
@media (max-width: 360px) { .hotw-skin-grid { grid-template-columns: repeat(2,minmax(0,1fr)); } }
</style>
