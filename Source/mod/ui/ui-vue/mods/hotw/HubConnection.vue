<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <dialog ref="dialog" class="hotw-hub-dialog" aria-labelledby="hotw-hub-title"
    v-bng-scoped-nav="{scopeId:'hotw-hub-connection',activateOnMount:true,trapPolicy:'controller-only'}"
    v-bng-on-ui-nav:back="close" @cancel.prevent="close">
    <header class="hub-dialog-header">
      <div>
        <h2 id="hotw-hub-title">HOTW Hub</h2>
        <p>{{t('Copy the connection link, open your browser, and paste the link into the address bar.')}}</p>
        <p>{{t('HOTW Hub uses a temporary connection to this game. Keep BeamNG.drive open while managing characters.')}}</p>
      </div>
      <BngButton :accent="ACCENTS.outlined" :aria-label="t('Close')" :disabled="busy" @click="close"><HotwIcon name="close" /></BngButton>
    </header>

    <section class="hub-folder-card">
      <h3>{{t('Download destination')}}</h3>
      <code>{{folder.path}}</code>
      <p v-if="folder.cacheRisk" class="hub-cache-warning" role="status">{{t('BeamNG may remove characters from this folder when you clear its cache.')}}</p>
      <div class="hub-dialog-actions">
        <BngButton :accent="ACCENTS.secondary" :disabled="busy" @click="run('openCharacterFolder')">{{t('Open characters folder')}}</BngButton>
        <BngButton v-if="folder.canChangeFolder" :accent="ACCENTS.outlined" :aria-expanded="editing" :disabled="busy" @click="editing=!editing">{{t('Change folder')}}</BngButton>
      </div>
      <p v-if="folder.customFolderUnavailable" class="hub-cache-warning" role="status">{{t('This addon uses the default folder until it is updated.')}}</p>
      <p v-if="!folder.canChangeFolder">{{t('Open HOTW Hub and select Update addon to enable custom folders.')}}</p>

      <div v-if="editing" class="hub-folder-editor">
        <label for="hotw-folder-path">{{t('New folder')}}</label>
        <input id="hotw-folder-path" v-model="draft" type="text" spellcheck="false" :disabled="busy">
        <p>{{t('Choose a folder inside the BeamNG user folder.')}}</p>
        <p v-if="preview?.cacheRisk && !folder.cacheRisk" class="hub-cache-warning" role="status">{{t('BeamNG may remove characters from this folder when you clear its cache.')}}</p>
        <div class="hub-dialog-actions">
          <BngButton :accent="ACCENTS.outlined" :disabled="busy" @click="browse('')">{{t('Browse folders')}}</BngButton>
          <BngButton :accent="ACCENTS.outlined" :disabled="busy" @click="useFolder(folder.recommended)">{{t('Use recommended folder')}}</BngButton>
        </div>
        <div v-if="browser" class="hub-folder-browser">
          <div class="hub-dialog-actions">
            <BngButton :accent="ACCENTS.outlined" :disabled="busy || !browser.relative" @click="browse(browser.parent)"><HotwIcon name="chevron-left" /> {{t('Parent folder')}}</BngButton>
            <BngButton :accent="ACCENTS.secondary" :disabled="busy || !browser.selectable" @click="useFolder(browser.relative)">{{t('Select folder')}}</BngButton>
          </div>
          <code>/{{browser.relative}}</code>
          <div class="hub-folder-list" v-bng-ui-nav-scroll.force>
            <BngButton v-for="entry in browser.entries" :key="entry" :accent="ACCENTS.outlined" :disabled="busy" @click="browse(entry)">{{entry.split('/').at(-1)}}</BngButton>
          </div>
        </div>
        <p>{{t('Installed characters will move to the new folder.')}}</p>
        <BngButton :accent="ACCENTS.main" :disabled="busy || !draft.trim()" @click="saveFolder">{{t('Save folder')}}</BngButton>
      </div>
    </section>

    <p v-if="message" :role="failed?'alert':'status'" :class="{'hub-cache-warning':failed}">{{t(message)}}</p>
    <footer class="hub-dialog-footer">
      <BngButton :accent="ACCENTS.secondary" :disabled="busy" @click="close">{{t('Close')}}</BngButton>
      <BngButton :accent="ACCENTS.main" :disabled="busy" @click="copyLink">{{t('Copy connection link')}}</BngButton>
    </footer>
  </dialog>
</template>

<script setup>
import {inject,onMounted,ref,watch} from 'vue'
import {vBngOnUiNav,vBngScopedNav,vBngUiNavScroll} from '@/common/directives'
import {BngButton,ACCENTS} from '@/common/components/base'
import HotwIcon from './HotwIcon.vue'
import {t} from './i18n.js'

const props=defineProps({info:{type:Object,required:true}})
const emit=defineEmits(['close'])
const request=inject('hotwMenuRequest')()
const dialog=ref(null),folder=ref({...props.info}),draft=ref(props.info.relative||'')
const preview=ref(null),browser=ref(null),editing=ref(false),busy=ref(false),message=ref(props.info.message||''),failed=ref(Boolean(props.info.message))
onMounted(()=>dialog.value.showModal())
function close(){if(!busy.value){dialog.value.close();emit('close')}return false}
async function run(action,...args){
  if(busy.value)return
  busy.value=true
  message.value=''
  failed.value=false
  try{
    const result=await request(action,...args)
    if(!result?.success)throw Error(result?.message||'Could not connect HOTW Hub to BeamNG.drive.')
    return result
  }catch(e){failed.value=true;message.value=e.message}
  finally{busy.value=false}
}
watch(draft,async value=>{
  preview.value=null
  try{
    const result=await request('previewCharacterFolder',value)
    if(draft.value===value && result?.success)preview.value=result
  }catch{}
})
function useFolder(relative){draft.value=relative;browser.value=null}
async function browse(relative){const result=await run('browseCharacterFolders',relative);if(result)browser.value=result}
async function saveFolder(){
  const result=await run('changeCharacterFolder',draft.value)
  if(!result)return
  folder.value={...folder.value,...result}
  draft.value=result.relative
  editing.value=false
  browser.value=null
  preview.value=null
  failed.value=Boolean(result.message)
  message.value=result.message||'Characters folder saved. Copy a new connection link to use this folder in HOTW Hub.'
}
async function copyLink(){const result=await run('copyCharacterHubLink');if(result)message.value=result.message||'HOTW Hub link copied. Keep BeamNG.drive open.'}
</script>

<style>
.hotw-hub-dialog {
  --border: rgba(174,180,188,.18);
  width: min(570px, calc(100vw - 40px)); max-height: calc(100vh - 48px); overflow: auto;
  padding: 22px; border: 1px solid var(--border); border-radius: 9px;
  background: #1b2028; color: #f2f2f2; font: 14px/1.45 var(--fnt-defs,'Noto Sans');
}
.hotw-hub-dialog::backdrop { background: #0a0c11b3; }
.hub-dialog-header { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; }
.hub-dialog-header h2,.hub-folder-card h3 { margin: 0; }
.hotw-hub-dialog p { margin: 8px 0; color: #b9c1cb; }
.hotw-hub-dialog .hub-cache-warning { color: #ffbb71; }
.hub-folder-card { margin-top: 16px; padding: 14px; background: #141920; border: 1px solid var(--border); border-radius: 7px; }
.hub-folder-card code { display: block; padding: 8px 0; user-select: text; overflow-wrap: anywhere; }
.hub-dialog-actions,.hub-dialog-footer { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.hub-dialog-footer { margin-top: 14px; justify-content: flex-end; }
.hub-folder-editor { margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border); }
.hub-folder-editor label { display: block; margin-bottom: 6px; font-weight: 600; }
.hub-folder-editor input { box-sizing: border-box; width: 100%; padding: 8px; border: 1px solid var(--border); border-radius: 4px; background: #1b2028; color: inherit; font: inherit; }
.hub-folder-editor input:focus-visible { outline: 2px solid #f60; }
.hub-folder-browser { margin: 10px 0; }
.hub-folder-list { display: flex; flex-direction: column; max-height: 140px; overflow: auto; scrollbar-width: thin; }
</style>
