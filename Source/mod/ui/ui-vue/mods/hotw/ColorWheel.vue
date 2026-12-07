<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div class="hotw-color-picker" :class="{'hotw-disabled':disabled}">
    <HotwStickSurface class="hotw-color-disc" :disabled="disabled" :aria-label="t('{group} color',{group:t(label)})" @move="stickMove"
      @pointerdown="start" @pointermove="move" @pointerup="end" @pointercancel="end" @lostpointercapture="end" @keydown="key">
      <span class="hotw-color-dot" :style="dot" />
    </HotwStickSurface>
    <div class="hotw-color-lightness">
      <label :for="id">{{t("Brightness")}}</label>
      <HotwSlider :id="id"  min="-1" max="1" step=".01" :value="modelValue.lightness" :disabled="disabled" :aria-label="t('{group} brightness',{group:t(label)})" @input="update({lightness:Number($event.target.value)})" />
      <output>{{t(Math.round(modelValue.lightness*100))}}%</output>
    </div>
    <div class="hotw-color-readout"><span>{{t("Selected color")}}</span><span class="hotw-color-swatch" :style="{background:swatch}" aria-hidden="true" /></div>
  </div>
</template>
<script setup>
import {t} from './i18n.js'
import HotwSlider from './HotwSlider.vue'
import HotwStickSurface from './HotwStickSurface.vue'
import {computed} from 'vue'
const props=defineProps({modelValue:{type:Object,required:true},disabled:Boolean,label:{type:String,required:true},id:{type:String,required:true}})
const emit=defineEmits(['update:modelValue'])
let pointer=null
function update(value){if(!props.disabled)emit('update:modelValue',{...props.modelValue,...value,mode:'colorize'})}
function stickMove(dx,dy){const angle=props.modelValue.hue*Math.PI/180;let x=-Math.sin(angle)*props.modelValue.strength+dx,y=Math.cos(angle)*props.modelValue.strength-dy;const length=Math.hypot(x,y);if(length>1){x/=length;y/=length}update({hue:(Math.atan2(-x,y)*180/Math.PI+360)%360,strength:Math.min(1,length)})}
const dot=computed(()=>{const h=props.modelValue.hue*Math.PI/180,s=props.modelValue.strength;return {left:(50-Math.sin(h)*s*48)+'%',top:(50+Math.cos(h)*s*48)+'%'}})
const swatch=computed(()=>`hsl(${props.modelValue.hue} ${props.modelValue.strength*100}% ${50+props.modelValue.lightness*50}%)`)
function position(event){const r=event.currentTarget.getBoundingClientRect(),x=(event.clientX-r.left-r.width/2)/(r.width/2),y=(event.clientY-r.top-r.height/2)/(r.height/2);update({hue:(Math.atan2(-x,y)*180/Math.PI+360)%360,strength:Math.min(1,Math.hypot(x,y))})}
function start(event){if(props.disabled||event.button!==0)return;event.preventDefault();pointer=event.pointerId;event.currentTarget.setPointerCapture(pointer);position(event)}
function move(event){if(pointer===event.pointerId)position(event)}
function end(event){if(pointer!==event.pointerId)return;pointer=null;if(event.currentTarget.hasPointerCapture(event.pointerId))event.currentTarget.releasePointerCapture(event.pointerId)}
function key(event){let value;switch(event.key){case 'ArrowLeft':value={hue:(props.modelValue.hue+359)%360};break;case 'ArrowRight':value={hue:(props.modelValue.hue+1)%360};break;case 'ArrowUp':value={strength:Math.min(1,props.modelValue.strength+.02)};break;case 'ArrowDown':value={strength:Math.max(0,props.modelValue.strength-.02)};break;case 'Home':value={strength:0};break;case 'End':value={strength:1};break;default:return}event.preventDefault();update(value)}
</script>
<style>
.hotw-color-picker{display:grid;grid-template-columns:minmax(0,1fr);gap:14px;max-width:310px;margin:18px auto 0}
.hotw-color-disc{position:relative;aspect-ratio:1;border-radius:50%;touch-action:none;cursor:crosshair}
.hotw-color-disc::after{content:'';position:absolute;inset:0;border-radius:50%;clip-path:circle(50% at 50% 50%);pointer-events:none;background:radial-gradient(circle,white 0%,rgba(255,255,255,0) 70.7%),conic-gradient(from 180deg,#f00,#ff0,#0f0,#0ff,#00f,#f0f,#f00)}
.hotw-color-disc:hover,.hotw-color-disc.focus-visible,.hotw-color-disc.hotw-stick-active{box-shadow:0 0 0 2px var(--accent)}
.hotw-color-dot{z-index:1;position:absolute;width:12px;height:12px;border:2px solid white;border-radius:50%;box-shadow:0 0 0 1px #14171b,0 1px 4px #111;transform:translate(-50%,-50%);pointer-events:none}
.hotw-color-lightness{display:flex;flex-direction:column;align-items:center;gap:8px;min-height:0}
.hotw-color-lightness label{color:var(--muted);font-size:10px}
.hotw-color-lightness output{color:var(--muted);font:11px var(--fnt-mono,monospace)}
.hotw-color-readout{grid-column:1/-1;display:flex;align-items:center;gap:18px;margin-top:10px;padding:12px;border:1px solid var(--border);border-radius:6px;background:var(--field);color:var(--muted);font-size:11px}
.hotw-color-swatch{width:24px;height:24px;margin-left:auto;border:1px solid var(--border);border-radius:5px}
.hotw-color-lightness{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center}
.hotw-color-lightness label{grid-column:1/-1;justify-self:start}
</style>
