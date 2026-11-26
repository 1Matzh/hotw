<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div class="hotw-axes">
    <div class="hotw-axis">
      <label>{{t(rotation?'Twist':'Depth')}}</label>
      <div ref="track" class="hotw-axis-track" :style="{'--hotw-track-length':length+'px'}">
      <HotwSlider :key="rotation?'twist':'depth'" vertical :value="vector[axes[2]]*directions[2]" :min="-extent" :max="extent" :step="step"
        :disabled="disabled" :aria-label="label+' '+t(rotation?'Twist':'Depth')" @input="emit('axis',2,Number($event.target.value))" @change="emit('change')" />
      </div>
      <output>{{t(format(vector[axes[2]]*directions[2]))}}</output>
    </div>
  </div>
</template>
<script setup>
import {t} from './i18n.js'
import {ref,onMounted,onBeforeUnmount} from 'vue'
import HotwSlider from './HotwSlider.vue'
const props=defineProps({vector:Array,axes:Array,directions:Array,extent:Number,step:Number,disabled:Boolean,format:Function,label:String,rotation:Boolean})
const emit=defineEmits(['axis','change']),track=ref(null),length=ref(120)
let observer
onMounted(()=>{observer=new ResizeObserver(()=>{const height=track.value?.clientHeight;if(height>0)length.value=height});observer.observe(track.value)})
onBeforeUnmount(()=>observer?.disconnect())
</script>
<style>
.hotw-axes{display:flex;min-width:0;min-height:0;padding-bottom:30px}
.hotw-axis{display:flex;flex:1;flex-direction:column;align-items:center;min-height:0;gap:9px}
.hotw-axis label{color:var(--muted);font-size:10px;text-transform:uppercase}
.hotw-axis-track{position:relative;flex:1;min-height:75px;width:32px}
.hotw-axis-track>.hotw-native-slider{position:absolute;left:50%;top:50%;width:var(--hotw-track-length);transform:translate(-50%,-50%) rotate(-90deg);transform-origin:center}
.hotw-axis output{font:11px var(--fnt-mono,monospace);white-space:nowrap}
</style>
