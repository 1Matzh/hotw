<template>
  <section class="hotw-character-colors" aria-label="Character colors" :aria-busy="working">
    <h3 class="hotw-section-title"><span>Colors</span></h3>
    <p class="hotw-color-intro">Adjust each group independently, then Apply. Colors are saved for this character.</p>
    <div v-for="group in groups" :key="group.id" class="hotw-setting hotw-color-card">
      <div class="hotw-setting-copy"><strong><HotwIcon :name="group.icon" />{{group.label}}</strong><span>{{group.description}}</span></div>
      <template v-if="available[group.id]">
        <ColorWheel v-model="draft[group.id]" :label="group.label" :id="'hotw-color-'+group.id" :disabled="disabled || working" />
        <div class="hotw-color-effect"><label>Effect</label><HotwSelect v-model="draft[group.id].mode" :options="effects" :config="selectConfig" :disabled="disabled || working" :aria-label="group.label+' color effect'" /></div>
        <p class="hotw-color-help">{{draft[group.id].mode==='hue'?'Shift existing hues. Use Colorize to tint gray areas.':'Tint with the selected hue while keeping texture detail.'}}</p>
        <div class="hotw-color-buttons"><BngButton :accent="ACCENTS.outlined" :disabled="disabled || working || original(group.id)" :aria-label="'Restore '+group.label+' color'" @click="reset(group.id)"><HotwIcon name="reset" /> Original</BngButton><BngButton :accent="ACCENTS.secondary" :disabled="disabled || working || !changed(group.id)" :aria-label="'Apply '+group.label+' color'" @click="apply(group.id)">Apply color</BngButton></div>
      </template>
      <p v-else class="hotw-color-unavailable">This character has no {{group.id==='skin'?'skin or hair':'clothing or accessories'}}.</p>
    </div>
    <p v-if="working" class="hotw-color-status" role="status">Applying colors… {{Math.round(progress*100)}}%</p>
    <BngButton v-if="failed" :accent="ACCENTS.secondary" :disabled="working" @click="load">Try again</BngButton>
  </section>
</template>
<script setup>
import {ref,watch,onMounted,onBeforeUnmount} from 'vue'
import {useBridge} from '@/bridge'
import {BngButton,ACCENTS} from '@/common/components/base'
import HotwIcon from './HotwIcon.vue'
import HotwSelect from './HotwSelect.vue'
import ColorWheel from './ColorWheel.vue'
const props=defineProps({character:String,disabled:Boolean})
const emit=defineEmits(['busy'])
const {api,events}=useBridge()
const groups=[{id:'clothing',label:'Clothing & accessories',icon:'body',description:'Change the outfit without changing skin or hair.'},{id:'skin',label:'Skin & hair',icon:'head',description:'Change skin and hair without changing the outfit.'}]
const effects=[{value:'hue',label:'Hue shift'},{value:'colorize',label:'Colorize'}],selectConfig={value:x=>x.value,label:x=>x.label}
const base=()=>({hue:0,strength:0,lightness:0,mode:'hue'}),copy=x=>JSON.parse(JSON.stringify(x))
const draft=ref({clothing:base(),skin:base()}),saved=ref(copy(draft.value)),available=ref({clothing:true,skin:true}),working=ref(false),progress=ref(0),failed=ref(false)
let disposed=false,timer=null,serial=0,applying=false
function lua(name,...args){const payload=JSON.stringify(args);let eq='=';while(payload.includes(']'+eq+']'))eq+='=';return new Promise((resolve,reject)=>{try{api.engineLua('(function() local a=jsonDecode(['+eq+'['+payload+']'+eq+']); return extensions.hotw.'+name+'(unpack(a)) end)()',resolve)}catch(e){reject(e)}})}
function busy(value){working.value=value;emit('busy',value)}
function notify(message,type='error'){if(!disposed)events.emit('toastrMsg',{label:'hotw-color-status',type,title:type==='error'?'Hands on the Wheel: Warnings':'Hands on the Wheel: Status',msg:message,config:{timeOut:type==='error'?10000:3000,closeButton:true}})}
function check(data){if(!data||data.success===false)throw Error(data?.message||'Could not load character colors.');return data}
function changed(group){return JSON.stringify(draft.value[group])!==JSON.stringify(saved.value[group])}
function original(group){const v=saved.value[group];return v.strength===0&&v.lightness===0&&!changed(group)}
function schedule(){clearTimeout(timer);timer=setTimeout(load,180)}
async function load(){const run=++serial;try{const data=check(await lua('getCharacterColors'));if(disposed||run!==serial||data.character!==props.character)return;available.value=data.available;progress.value=data.progress;failed.value=false;if(data.busy){busy(true);schedule();return}busy(false);saved.value=copy(data.values);draft.value=copy(data.values);if(applying){applying=false;if(data.error)notify(data.error);else notify('Character colors saved.','success')}}catch(e){if(!disposed){failed.value=true;applying=false;busy(false);notify(e.message)}}}
async function apply(group){if(working.value||props.disabled)return;busy(true);applying=true;try{check(await lua('applyCharacterColor',group,copy(draft.value[group])));schedule()}catch(e){applying=false;busy(false);notify(e.message)}}
function reset(group){draft.value[group]=base();apply(group)}
watch(()=>props.character,()=>{clearTimeout(timer);applying=false;load()})
onMounted(load)
onBeforeUnmount(()=>{disposed=true;serial++;clearTimeout(timer);events.emit('toastrClose','hotw-color-status')})
</script>
<style>
.hotw-character-colors{margin-top:22px}
.hotw-color-intro{color:var(--muted);font-size:12px;line-height:1.5;margin:0 0 12px}
.hotw-color-card{margin-bottom:10px}
.hotw-color-effect{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-top:16px;color:var(--muted);font-size:12px}
.hotw-color-effect .bng-select{width:170px;--font-size:.8rem}
.hotw-color-buttons{display:flex;gap:8px;margin-top:12px;border-top:1px solid var(--border);padding-top:12px}
.hotw-color-buttons>*{flex:1;min-width:0}
.hotw-color-status,.hotw-color-unavailable{font-size:12px;color:var(--muted);line-height:1.5}
.hotw-color-help{margin:8px 0 0;font-size:11px;color:var(--muted);line-height:1.5}
</style>
