<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div v-if="state.available" class="hotw-options hotw-size">
    <div class="hotw-setting hotw-range-row" :class="{'hotw-disabled':disabled}">
      <div class="hotw-setting-copy"><strong><HotwIcon :name="icon" />{{t(title)}}</strong><span>{{t(description)}}</span></div>
      <div class="hotw-bend-controls">
        <div class="hotw-range"><HotwSlider v-model.number="draft"  min="50" max="150" step="1" :disabled="disabled || busy" :aria-label="title" /><output>{{t(draft)}}%</output></div>
        <BngButton :accent="ACCENTS.secondary" :disabled="disabled || busy || !pending" @click="apply">{{t("Apply")}}</BngButton>
      </div>
    </div>
  </div>
</template>
<script setup>
import {t} from './i18n.js'
import {ref,computed,watch,onMounted,onBeforeUnmount} from 'vue'
import {useBridge} from '@/bridge'
import {BngButton,ACCENTS} from '@/common/components/base'
import HotwSlider from './HotwSlider.vue'
import HotwIcon from './HotwIcon.vue'
const props=defineProps({scope:String,active:Boolean,disabled:Boolean}),emit=defineEmits(['busy'])
const {api,events}=useBridge(),state=ref({available:false}),draft=ref(100),saved=ref(100),busy=ref(false)
const title=computed(()=>({body:'Body size',hands:'Hand size',feet:'Foot size'})[props.scope])
const icon=computed(()=>({body:'body',hands:'hand',feet:'feet'})[props.scope])
const description=computed(()=>({body:'Make the character smaller or larger.',hands:'Make both hands smaller or larger.',feet:'Make both feet smaller or larger.'})[props.scope])
const pending=computed(()=>draft.value!==saved.value)
let disposed=false,timer
function lua(name,...args){const payload=JSON.stringify(args);let eq='=';while(payload.includes(']'+eq+']'))eq+='=';return new Promise((resolve,reject)=>{try{api.engineLua('(function() local a=jsonDecode(['+eq+'['+payload+']'+eq+']); return extensions.hotw.'+name+'(unpack(a)) end)()',resolve)}catch(e){reject(e)}})}
function accept(data){if(!data||data.success===false)throw Error(data?.message||'Could not update size.');const changed=data.key!==state.value.key,wasPending=pending.value;state.value={...data,available:data.available&&(props.scope!=='hands'||data.handsAvailable)};if(data.values){saved.value=Math.round(data.values[props.scope]*100);if(changed||!wasPending)draft.value=saved.value}}
function notify(message,type='info'){if(!disposed)events.emit('toastrMsg',{label:'hotw-size-status',type,title:'Hands on the Wheel: '+t({success:'Success',warning:'Warning',info:'Status',error:'Error'}[type]||'Status'),msg:t(message),config:{timeOut:type==='error'?10000:3000,closeButton:true}})}
function error(e){notify(e.message||String(e),'error')}
async function refresh(){if(disposed||!props.active||busy.value)return;try{const data=await lua('getSizeSettings');if(!disposed)accept(data)}catch(e){error(e)}}
async function apply(){if(disposed||busy.value||props.disabled||!pending.value)return;busy.value=true;emit('busy',true);try{const data=await lua('applySizeSettings',props.scope,draft.value/100,state.value.key);if(!disposed){accept(data);draft.value=saved.value;notify(title.value+' applied.','success')}}catch(e){error(e)}finally{if(!disposed){busy.value=false;emit('busy',false)}}}
watch(()=>props.active,active=>{if(active)refresh();else draft.value=saved.value})
onMounted(()=>{refresh();timer=setInterval(refresh,1000)})
onBeforeUnmount(()=>{disposed=true;clearInterval(timer);emit('busy',false)})
</script>
