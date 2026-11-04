<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div ref="surface" bng-nav-item role="group" :tabindex="disabled?-1:0" :aria-disabled="disabled"
    :class="{'hotw-stick-active':active}" :data-hotw-stick-active="active"
    v-bng-scoped-nav="{scopeId,handlesOwnFocus:true,canActivate:()=>!disabled,canBubbleEvent:()=>!active}"
    v-bng-on-ui-nav:ok.focusRequired="confirm" v-bng-on-ui-nav:back.focusRequired="back"
    v-bng-on-ui-nav:focus_lr,focus_ud,focus_l,focus_r,focus_u,focus_d.focusRequired="movement"
    @activate="activated" @deactivate="deactivated" @suspend="deactivated"
    @click="click" @keydown="key" @focusout="blur"><slot /></div>
</template>
<script setup>
import {ref,watch,onBeforeUnmount,inject,getCurrentInstance} from 'vue'
import {vBngScopedNav,vBngOnUiNav} from '@/common/directives'
import {useScopedNav} from '@/services/scopedNav/api'
const props=defineProps({disabled:Boolean}),emit=defineEmits(['move','finish'])
const surface=ref(null),active=ref(false),controller=inject('hotwController',ref(false))
const scopeId='hotw-stick-'+getCurrentInstance().uid,nav=useScopedNav()
let x=0,y=0,frame=null,previous=null
const finite=value=>Number.isFinite(Number(value))?Math.max(-1,Math.min(1,Number(value))):0
function stop(){if(frame!==null)cancelAnimationFrame(frame);frame=null;previous=null;x=0;y=0}
function tick(now){
  frame=null
  if(!active.value||props.disabled){stop();return}
  const elapsed=previous===null?1/60:Math.min(.05,(now-previous)/1000);previous=now
  const length=Math.hypot(x,y),weight=Math.max(0,(Math.min(1,length)-.18)/.82)
  if(weight)emit('move',x/length*weight*elapsed*.8,y/length*weight*elapsed*.8)
  if(length>.18)frame=requestAnimationFrame(tick);else previous=null
}
function queue(){if(frame===null&&Math.hypot(x,y)>.18)frame=requestAnimationFrame(tick)}
function activated(){if(props.disabled)return;active.value=true;stop();surface.value?.focus({preventScroll:true})}
function deactivated(){const was=active.value;active.value=false;stop();if(was)emit('finish')}
function enter(){if(!props.disabled&&!active.value)nav.activateScope(scopeId)}
function exit(restoreFocus=true){if(active.value){nav.deactivateScope(scopeId,{resumePrevious:true,skipFocus:!restoreFocus});deactivated();if(restoreFocus&&!props.disabled)surface.value?.focus({preventScroll:true})}}
function confirm(){if(props.disabled)return true;if(active.value)exit();else enter();return false}
function back(){if(!active.value)return true;exit();return false}
function movement(event){return ['focus_lr','focus_ud'].includes(event.detail.name)?analog(event):direction(event)}
function analog(event){
  if(!active.value||props.disabled)return true
  if(event.detail.name==='focus_lr')x=finite(event.detail.value);else y=finite(event.detail.value)
  queue();return false
}
function direction(event){
  if(!active.value||props.disabled)return true
  const value=event.detail.value?1:0,name=event.detail.name
  if(name==='focus_l'||name==='focus_r')x=value*(name==='focus_r'?1:-1)
  else y=value*(name==='focus_u'?1:-1)
  queue();return false
}
function click(){if(controller.value)enter()}
function key(event){if(event.key==='Enter'||event.key===' '){event.preventDefault();confirm()}else if(event.key==='Escape'&&active.value){event.preventDefault();event.stopPropagation();exit()}}
function blur(event){if(!surface.value?.contains(event.relatedTarget))exit(false)}
watch(()=>props.disabled,disabled=>{if(disabled)exit(false)})
watch(controller,enabled=>{if(!enabled)exit(false)})
onBeforeUnmount(stop)
defineExpose({focus:options=>surface.value?.focus(options),getBoundingClientRect:()=>surface.value.getBoundingClientRect(),setPointerCapture:id=>surface.value.setPointerCapture(id),releasePointerCapture:id=>surface.value.releasePointerCapture(id),hasPointerCapture:id=>surface.value.hasPointerCapture(id)})
</script>
<style>
.hotw-stick-active{border-color:var(--accent)}
</style>
