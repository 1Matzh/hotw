<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <BngIcon v-if="nativeIcons[name]" class="hotw-icon" :type="nativeIcons[name]" color="currentColor" aria-hidden="true" />
  <svg v-else class="hotw-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">
    <template v-if="name==='key-q'||name==='key-e'">
      <rect x="2" y="2" width="20" height="20" rx="4" fill="#f2f2f2" stroke="none" />
      <path v-if="name==='key-q'" d="M16 10.5v2a4 4 0 0 1-8 0v-2a4 4 0 0 1 8 0M13 13l4 4" stroke="#20242c" stroke-width="2" />
      <path v-else d="M16 7H9v10h7M9 12h6" stroke="#20242c" stroke-width="2" />
    </template>
    <path v-for="(d,index) in (paths[name] || paths.move)" v-else :key="index" :d="d" />
  </svg>
</template>
<script setup>
import {BngIcon,icons} from '@/common/components/base'
defineProps({name:{type:String,default:'move'}})
const nativeIcons={passengers:icons.peopleOutline,'car-top':icons.carTop}
// Original HOTW line drawings. A shared grid and stroke keep the set consistent.
const paths={
  seat:['M9 3h6a1 1 0 0 1 1 1v3H8V4a1 1 0 0 1 1-1z','M8 7l-2 3v6h12v-6l-2-3M6 16l-1 4a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1l-1-4','M9 10v3m6-3v3'],
  general:['M10 2h4v3l3 1.7 2.6-1.5 2 3.5-2.6 1.5v3.6l2.6 1.5-2 3.5-2.6-1.5-3 1.7v3h-4v-3l-3-1.7-2.6 1.5-2-3.5L5 13.8v-3.6L2.4 8.7l2-3.5L7 6.7 10 5z','M9 12a3 3 0 1 0 6 0 3 3 0 0 0-6 0'],
  body:['M9 4a3 3 0 1 0 6 0 3 3 0 0 0-6 0','M7 8l-3 7 2 1 3-4v8h3v-6h0v6h3v-8l3 4 2-1-3-7-3 1h-4z'],
  hand:['M7 13V7a1.5 1.5 0 0 1 3 0v5-8a1.5 1.5 0 0 1 3 0v8-6a1.5 1.5 0 0 1 3 0v7-3a1.5 1.5 0 0 1 3 0v6c0 4-2 6-6 6h-2c-2 0-3-1-4-3l-3-5a1.5 1.5 0 0 1 2-2z'],
  feet:['M5 3c-2 2-2 5-1 7l2 3v5c0 3 5 3 5 0l-1-6-2-3V5c0-2-2-3-3-2z','M17 3c2 2 2 5 1 7l-2 3v5c0 3-5 3-5 0l1-6 2-3V5c0-2 2-3 3-2z'],
  character:['M8 7a4 4 0 1 0 8 0 4 4 0 0 0-8 0','M4 21v-2c0-4 3-6 8-6s8 2 8 6v2','M9 14l3 3 3-3'],
  head:['M6 12V9a6 6 0 0 1 12 0v4l-2 2v5H9v-4l-3-2z','M7 9h11M9 10v3h7v-3'],
  'head-straight':['M7 21v-5l-3-3V9a6 6 0 0 1 12 0v3l-2 2v7','M13 10h9m-3-3 3 3-3 3'],
  camera:['M3 7h4l2-3h6l2 3h4v13H3z','M8 13a4 4 0 1 0 8 0 4 4 0 0 0-8 0'],
  'head-tilt':['M6 21v-5l-3-3V9a5 5 0 0 1 10 0v4l-2 2v6','M19 4v16m-3-13 3-3 3 3m-6 10 3 3 3-3'],
  settings:['M4 6h16M4 12h16M4 18h16','M8 3v6m8 0v6M10 15v6'],
  'expand-panel':['M4 5v14M8 12h12m-5-5 5 5-5 5'],
  'collapse-panel':['M4 5v14M20 12H8m5-5-5 5 5 5'],
  animation:['M3 12a9 9 0 1 0 18 0 9 9 0 0 0-18 0','M10 8l6 4-6 4z'],
  posture:['M8 3a2 2 0 1 0 4 0 2 2 0 0 0-4 0','M10 5v7l6 2 3 7M10 8l5 2 3-4M5 10v6h9'],
  'leg-posture':['M5 3v6a3 3 0 0 0 3 3h6l3 8h4','M2 5v9a3 3 0 0 0 3 3h7M5 17v4'],
  'leg-extension':['M3 5l6 4 4 9h5','M13 5l8 10m-4-1 4 1v-4M17 6l-4-1v4'],
  configurations:['M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3z','M14 18l3 3 5-7'],
  layers:['M2 8l10-5 10 5-10 5z','M2 12l10 5 10-5M2 16l10 5 10-5'],
  palette:['M12 3a9 9 0 1 0 0 18h1a2 2 0 0 0 1-4 2 2 0 0 1 1-4h3a3 3 0 0 0 3-3c0-4-4-7-9-7z','M7 8h.01M12 6h.01M17 8h.01M6 13h.01'],
  arm:['M5 3l3 1 2 6 7 3 2 5-3 3-4-6-7-3-2-6z'],
  wheel:['M3 12a9 9 0 1 0 18 0 9 9 0 0 0-18 0','M10 12a2 2 0 1 0 4 0 2 2 0 0 0-4 0','M3 10l7 1m4 0 7-1m-10 4-1 7m3-7 1 7'],
  pedal:['M8 3h8v11H8z','M10 6h4m-4 3h4m-4 3h4M12 14v5l-4 2h10'],
  shifter:['M9 5a3 3 0 1 0 6 0 3 3 0 0 0-6 0','M12 8v8','M8 16h8l3 5H5z'],
  edit:['M4 16L16 4l4 4L8 20H4z','M13 7l4 4M4 20l4-1'],
  move:['M12 3v18M3 12h18','M9 6l3-3 3 3M9 18l3 3 3-3M6 9l-3 3 3 3m12-6 3 3-3 3'],
  rotate:['M19 8a8 8 0 1 0 1 7','M19 3v5h-5'],
  fine:['M4 6h16M4 12h16M4 18h16','M8 3v6m8 0v6M10 15v6'],
  'elbow-width':['M4 7l5 7 3-2 3 2 5-7','M3 18h18m-15-3-3 3 3 3m12-6 3 3-3 3'],
  'elbow-bend':['M5 4l3 10 10 5','M10 8c5 0 8 3 8 7M15 12l3 3 3-3'],
  handbrake:['M3 19h18','M7 18l8-11 4 3-8 8','M15 7l2-3 4 3-2 3'],
  horn:['M3 10h5l7-5v14l-7-5H3z','M18 8c2 2 2 6 0 8M21 5c4 4 4 10 0 14'],
  eye:['M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z','M9 12a3 3 0 1 0 6 0 3 3 0 0 0-6 0'],
  skeleton:['M10 4a2 2 0 1 0 4 0 2 2 0 0 0-4 0','M12 6v9m-6-4 6-2 6 2m-6 4-4 6m4-6 4 6M4 13l2-2-1-4m15 6-2-2 1-4'],
  target:['M4 12a8 8 0 1 0 16 0 8 8 0 0 0-16 0','M9 12a3 3 0 1 0 6 0 3 3 0 0 0-6 0','M12 1v4m0 14v4M1 12h4m14 0h4'],
  debug:['M8 8h8v9a4 4 0 0 1-8 0z','M9 8V6a3 3 0 0 1 6 0v2M4 10l4 2m8 0 4-2M3 16h5m8 0h5M5 22l4-3m6 0 4 3M12 9v11'],
  code:['M8 6l-6 6 6 6m8-12 6 6-6 6m-3-14-2 16'],
  reset:['M4 8a9 9 0 1 1-1 8','M4 3v5h5'],
  close:['M6 6l12 12M18 6 6 18'],
  passengers:['M8 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM2 20v-2a6 6 0 0 1 12 0v2M16 5a3 3 0 0 1 0 6m0 1a6 6 0 0 1 6 6v2'],
  'car-top':['M7 2h10l2 4v12l-2 4H7l-2-4V6zM5 8l3 2h8l3-2M5 16l3-2h8l3 2M8 10v4m8-4v4'],
  check:['M4 12l5 5L20 6'],
  download:['M12 3v12m-4-4 4 4 4-4M4 16v4h16v-4'],
  trash:['M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7'],
  'chevron-left':['M15 5l-7 7 7 7'],
  'chevron-right':['M9 5l7 7-7 7']
}
</script>
<style scoped>
.hotw-icon{display:inline-block;width:1.15em;height:1.15em;flex:0 0 auto;vertical-align:-.18em}
</style>
