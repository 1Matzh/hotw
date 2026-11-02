<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <BngSelect :model-value="modelValue" :options="options" :config="config" :disabled="disabled" @update:model-value="value=>emit('update:modelValue',value)">
    <template #previousButton="slot">
      <BngButton bng-no-nav="true" :accent="ACCENTS.text" :disabled="disabled || slot.disabled" data-testid="previous-btn" aria-label="Previous option" @click="slot.click"><HotwIcon name="chevron-left" /></BngButton>
    </template>
    <template #nextButton="slot">
      <BngButton bng-no-nav="true" :accent="ACCENTS.text" :disabled="disabled || slot.disabled" data-testid="next-btn" aria-label="Next option" @click="slot.click"><HotwIcon name="chevron-right" /></BngButton>
    </template>
  </BngSelect>
</template>
<script setup>
import {BngSelect,BngButton,ACCENTS} from '@/common/components/base'
import HotwIcon from './HotwIcon.vue'
defineProps({modelValue:[String,Number,Boolean,Object],options:{type:Array,required:true},config:Object,disabled:Boolean})
const emit=defineEmits(['update:modelValue'])
</script>
