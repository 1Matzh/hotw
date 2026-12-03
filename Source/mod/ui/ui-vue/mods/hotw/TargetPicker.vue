<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <section class="target-picker">
    <BngButton class="target-picker-toggle" :accent="ACCENTS.outlined" :disabled="disabled || busy" :aria-expanded="Boolean(session)" @click="session ? hide() : open()"><HotwIcon name="target" />{{t('Change target')}}</BngButton>
    <HotwSelect v-if="session" :model-value="selected" :options="options" :config="selectConfig" :disabled="disabled || busy" :aria-label="t('Vehicle point')" @update:model-value="preview" />
  </section>
</template>

<script setup>
import {inject,onBeforeUnmount,ref,watch} from 'vue'
import {BngButton,ACCENTS} from '@/common/components/base'
import HotwIcon from './HotwIcon.vue'
import HotwSelect from './HotwSelect.vue'
import {t} from './i18n.js'

const props=defineProps({kind:String,side:String,editor:[Number,String],disabled:Boolean})
const emit=defineEmits(['busy','opened','error'])
const request=inject('hotwMenuRequest')()
const session=ref(null),busy=ref(false),options=ref([]),selected=ref('')
const selectConfig={label:entry=>entry?.label||'',value:entry=>entry.value}
let version=0,disposed=false
watch(busy,value=>emit('busy',value),{flush:'sync'})
function checked(data){
  if(!data?.success)throw Error(data?.message?.replace(/^.*\.lua[^:]*:\d+:\s*/,'')||'Please try again.')
  return data
}
async function open(){
  if(props.disabled||busy.value)return
  const current=version
  busy.value=true
  try{
    const args=props.side?[props.kind,props.editor,props.side]:[props.kind,props.editor]
    const data=checked(await request('openTargetPicker',...args))
    if(current!==version){await request('closeTargetPicker',data.session);return}
    options.value=data.options
    selected.value=data.selected
    session.value=data.session
    emit('opened')
  }catch(error){
    if(!disposed&&current===version)emit('error',error)
  }finally{busy.value=false}
}
async function preview(value){
  if(!session.value||busy.value||value===selected.value)return
  const current=version
  busy.value=true
  try{
    checked(await request('previewTargetPicker',session.value,value))
    if(current===version){
      selected.value=value
      options.value=options.value.filter(entry=>entry.value!=='saved')
    }
  }catch(error){if(!disposed&&current===version)emit('error',error)}
  finally{busy.value=false}
}
function hide(){
  version++
  const id=session.value
  session.value=null
  if(id)request('closeTargetPicker',id).catch(()=>{})
}
watch(()=>[props.kind,props.side,props.editor],hide,{flush:'sync'})
onBeforeUnmount(()=>{
  disposed=true
  hide()
  busy.value=false
})
</script>

<style scoped>
.target-picker { display: grid; gap: .5em; margin-bottom: .65em; min-width: 0 }
.target-picker-toggle { width: 100%; --bng-button-max-width: none; --bng-button-margin: 0px }
</style>
