<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <BngSelect :model-value="modelValue" :options="options" :config="translatedConfig" :disabled="disabled" @update:model-value="value=>emit('update:modelValue',value)">
    <template #previousButton="slot">
      <BngButton bng-no-nav="true" :accent="ACCENTS.text" :disabled="disabled || slot.disabled" data-testid="previous-btn" :aria-label="t(&quot;Previous option&quot;)" @click="slot.click"><HotwIcon name="chevron-left" /></BngButton>
    </template>
    <template #nextButton="slot">
      <BngButton bng-no-nav="true" :accent="ACCENTS.text" :disabled="disabled || slot.disabled" data-testid="next-btn" :aria-label="t(&quot;Next option&quot;)" @click="slot.click"><HotwIcon name="chevron-right" /></BngButton>
    </template>
  </BngSelect>
</template>
<script setup>
import {t} from './i18n.js'
import {computed} from 'vue'
import {BngSelect,BngButton,ACCENTS} from '@/common/components/base'
import HotwIcon from './HotwIcon.vue'
const props=defineProps({modelValue:[String,Number,Boolean,Object],options:{type:Array,required:true},config:Object,disabled:Boolean})
const translatedConfig=computed(()=>({...props.config,label:option=>t(props.config?.label?props.config.label(option):option?.label||'')}))
const emit=defineEmits(['update:modelValue'])
</script>
