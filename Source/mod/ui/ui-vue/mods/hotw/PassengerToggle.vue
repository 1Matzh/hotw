<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <BngButton class="hotw-passenger-toggle" :class="{'is-allowed':modelValue,'is-saving':busy&&!disabled}" :accent="ACCENTS.base"
    :aria-label="label" :aria-pressed="Boolean(modelValue)" :aria-busy="busy||undefined" :disabled="disabled||busy" @click="$emit('update:modelValue',!modelValue)"><HotwIcon name="seat" /></BngButton>
</template>
<script setup>
import {BngButton,ACCENTS} from '@/common/components/base'
import HotwIcon from './HotwIcon.vue'
defineProps({modelValue:Boolean,disabled:Boolean,busy:Boolean,label:String})
defineEmits(['update:modelValue'])
</script>
<style>
.hotw-panel :is(.hotw-passenger-toggle,.hotw-character-remove).bng-button {
  --passenger-badge-bg: #2b3b48; --passenger-badge-color: #aab7c2;
  --bng-bg-enabled: var(--passenger-badge-bg); --bng-bg-hover: var(--passenger-badge-bg); --bng-bg-focus: var(--passenger-badge-bg); --bng-bg-active: var(--passenger-badge-bg);
  --bng-bg-border-radius: 50%; --bng-bg-border-width: 0px;
  --bng-button-text-enabled-color: var(--passenger-badge-color); --bng-button-text-hover-color: var(--passenger-badge-color); --bng-button-text-focus-color: var(--passenger-badge-color); --bng-button-text-active-color: var(--passenger-badge-color);
  --bng-bg-disabled: var(--passenger-badge-bg); --bng-button-text-disabled-color: var(--passenger-badge-color);
  --bng-button-min-width: 22px; --bng-button-padding: 3px; --bng-button-padding-top: 3px; --bng-button-padding-bottom: 3px; --bng-button-margin: 0px;
  display: inline-flex; flex: 0 0 22px; align-items: center; justify-content: center;
  width: 22px; height: 22px; min-width: 22px; min-height: 22px; max-width: 22px;
  padding: 3px; margin: 0; border: 0; border-radius: 50%; color: var(--passenger-badge-color); background: var(--passenger-badge-bg);
}
.hotw-panel .hotw-passenger-toggle.is-allowed.bng-button { --passenger-badge-bg: var(--accent); --passenger-badge-color: #111; }
.hotw-panel :is(.hotw-passenger-toggle,.hotw-character-remove).bng-button:disabled:not(.is-saving) { --passenger-badge-bg: #2b3b48; --passenger-badge-color: #77828b; opacity: .45; }
.hotw-panel .hotw-passenger-toggle.bng-button.is-saving { opacity: 1; }
.hotw-panel :is(.hotw-passenger-toggle,.hotw-character-remove).bng-button .hotw-icon { display: block; width: 16px; height: 16px; flex: 0 0 16px; --bng-icon-size: 16px; --bng-icon-color: currentColor; }
</style>
