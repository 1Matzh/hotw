<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <BngSlider ref="slider" class="hotw-native-slider" :model-value="Number(modelValue ?? value ?? 0)" :min="min" :max="max" :step="step"
    v-bng-on-ui-nav:focus_lr,focus_ud,focus_l,focus_r,focus_u,focus_d.focusRequired="leaveAxis"
    :disabled="disabled" :ui-nav-focus="{direction:vertical?'vertical':'horizontal'}" :debounce="0" @update:model-value="update" />
</template>
<script setup>
import {BngSlider} from '@/common/components/base'
import {ref} from 'vue'
import {vBngOnUiNav} from '@/common/directives'
import {useScopedNav} from '@/services/scopedNav/api'
import {handleUINavEvent} from '@/services/crossfire'
const props=defineProps({modelValue:[Number,String],value:[Number,String],min:[Number,String],max:{type:[Number,String],required:true},step:[Number,String],disabled:Boolean,vertical:Boolean})
const emit=defineEmits(['update:modelValue','input','change'])
const slider=ref(null),nav=useScopedNav()
function update(value){emit('update:modelValue',value);emit('input',{target:{value}});emit('change',value)}
function leaveAxis(event){
  const name=event.detail.name,root=slider.value?.$el
  const perpendicular=props.vertical?['focus_lr','focus_l','focus_r']:['focus_ud','focus_u','focus_d']
  if(!root?.contains(document.activeElement)||!perpendicular.includes(name))return true
  if(Math.abs(Number(event.detail.value)||0)>=.5){const scope=nav.getScopeForElement(root);if(scope&&nav.isActiveScope(scope.scopeId))nav.deactivateScope(scope.scopeId)}
  handleUINavEvent(event,root.closest('.hotw-panel'));return false
}
</script>
<style>
.hotw-native-slider{min-width:0;width:100%;margin:0}
</style>
