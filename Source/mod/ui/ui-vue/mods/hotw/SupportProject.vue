<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div class="hotw-support">
    <div class="hotw-support-row">
      <img class="hotw-coffee-logo" src="/ui/ui-vue/mods/hotw/assets/bmc-logo.png" alt="Buy Me a Coffee" width="512" height="512">
      <div class="hotw-support-details">
        <strong>{{t("Support the project")}}</strong>
        <p>{{t("If you'd like to support the project and its development, you can buy me a coffee. Thank you!")}}</p>
      </div>
    </div>
    <div class="hotw-support-link">
      <span class="hotw-support-url">https://buymeacoffee.com/1matzh</span>
      <BngButton class="hotw-copy-link" :accent="ACCENTS.secondary" :aria-label="t('Copy the Buy Me a Coffee support link')" @click="emit('copy')" :disabled="busy">{{t("Copy link")}}</BngButton>
    </div>
  </div>
</template>

<script setup>
import {t} from './i18n.js'
import {BngButton,ACCENTS} from '@/common/components/base'
defineProps({busy:Boolean})
const emit=defineEmits(['copy'])
</script>
