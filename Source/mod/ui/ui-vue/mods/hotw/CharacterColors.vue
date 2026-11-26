<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div class="hotw-color-settings" :aria-busy="working">
    <p class="hotw-color-intro">{{t("Choose a color, then Apply. Each choice is saved for this character.")}}</p>
    <div v-for="group in groups" :key="group.id" class="hotw-setting hotw-color-card">
      <div class="hotw-setting-copy"><strong><HotwIcon :name="group.icon" />{{t(group.label)}}</strong><span>{{t(group.description)}}</span></div>
      <template v-if="available[group.id]">
        <ColorWheel v-model="draft[group.id]" :label="group.label" :id="'hotw-color-'+group.id" :disabled="disabled || working" />
        <div class="hotw-color-buttons"><BngButton :accent="ACCENTS.outlined" :disabled="disabled || working || original(group.id)" :aria-label="'Restore '+group.label+' color'" @click="reset(group.id)"><HotwIcon name="reset" /> {{t("Original")}}</BngButton><BngButton :accent="ACCENTS.secondary" :disabled="disabled || working || !changed(group.id)" :aria-label="'Apply '+group.label+' color'" @click="apply(group.id)">{{t("Apply color")}}</BngButton></div>
      </template>
      <p v-else class="hotw-color-unavailable">{{t(group.id==='skin'?'This character has no skin or hair.':'This character has no clothing or accessories.')}}</p>
    </div>
    <BngButton v-if="failed" :accent="ACCENTS.secondary" :disabled="working" @click="load">{{t("Try again")}}</BngButton>
  </div>
</template>
<script setup>
import {t} from './i18n.js'
import {ref,watch,onMounted,onBeforeUnmount} from 'vue'
import {useBridge} from '@/bridge'
import {BngButton,ACCENTS} from '@/common/components/base'
import HotwIcon from './HotwIcon.vue'
import ColorWheel from './ColorWheel.vue'
const props=defineProps({character:String,disabled:Boolean,confirmReset:Function})
const emit=defineEmits(['busy'])
const {api,events}=useBridge()
const groups=[{id:'clothing',label:'Clothing & accessories',icon:'body',description:'Change the outfit without changing skin or hair.'},{id:'skin',label:'Skin & hair',icon:'head',description:'Change skin and hair without changing the outfit.'}]
const base=()=>({hue:0,strength:0,lightness:0,mode:'colorize'}),copy=x=>JSON.parse(JSON.stringify(x))
const draft=ref({clothing:base(),skin:base()}),saved=ref(copy(draft.value)),available=ref({clothing:true,skin:true}),working=ref(false),failed=ref(false)
let disposed=false,timer=null,serial=0,applying=false
function lua(name,...args){const payload=JSON.stringify(args);let eq='=';while(payload.includes(']'+eq+']'))eq+='=';return new Promise((resolve,reject)=>{try{api.engineLua('(function() local a=jsonDecode(['+eq+'['+payload+']'+eq+']); return extensions.hotw.'+name+'(unpack(a)) end)()',resolve)}catch(e){reject(e)}})}
function busy(value){working.value=value;emit('busy',value)}
function notify(message,type='error'){if(!disposed)events.emit('toastrMsg',{label:'hotw-color-status',type,title:'Hands on the Wheel: '+t({success:'Success',warning:'Warning',info:'Status',error:'Error'}[type]||'Status'),msg:t(message),config:{timeOut:type==='error'?10000:3000,closeButton:true}})}
function check(data){if(!data||data.success===false)throw Error(data?.message||'Could not load character colors.');return data}
function changed(group){return JSON.stringify(draft.value[group])!==JSON.stringify(saved.value[group])}
function original(group){const v=saved.value[group];return v.strength===0&&v.lightness===0&&!changed(group)}
function schedule(){clearTimeout(timer);timer=setTimeout(load,180)}
async function load(){const run=++serial;try{const data=check(await lua('getCharacterColors'));if(disposed||run!==serial||data.character!==props.character)return;available.value=data.available;failed.value=false;if(data.busy){busy(true);schedule();return}busy(false);saved.value=copy(data.values);draft.value=copy(data.values);if(applying){applying=false;if(data.error)notify(data.error);else notify('Character colors saved.','success')}}catch(e){if(!disposed){failed.value=true;applying=false;busy(false);notify(e.message)}}}
async function apply(group){if(working.value||props.disabled)return;busy(true);applying=true;try{check(await lua('applyCharacterColor',group,copy(draft.value[group])));schedule()}catch(e){applying=false;busy(false);notify(e.message)}}
async function reset(group){if(working.value||props.disabled)return;const character=props.character,label=groups.find(item=>item.id===group)?.label.toLowerCase()+' colors';if(!props.confirmReset||!await props.confirmReset(label)||disposed||props.character!==character)return;draft.value[group]=base();await apply(group)}
watch(()=>props.character,()=>{clearTimeout(timer);applying=false;load()})
onMounted(load)
onBeforeUnmount(()=>{disposed=true;serial++;clearTimeout(timer);events.emit('toastrClose','hotw-color-status')})
</script>
<style>
.hotw-color-intro{color:var(--muted);font-size:12px;line-height:1.5;margin:0 0 12px}
.hotw-color-card{margin-bottom:10px}
.hotw-color-buttons{display:flex;gap:8px;margin-top:12px;border-top:1px solid var(--border);padding-top:12px}
.hotw-color-buttons>*{flex:1;min-width:0}
.hotw-color-unavailable{font-size:12px;color:var(--muted);line-height:1.5}
</style>
