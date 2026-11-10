<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div class="hotw-body hotw-character" :aria-busy="busy || colorBusy">
    <CharacterCatalog v-if="catalogOpen" :lua="lua" :installed="installed" :busy="busy" @close="closeCatalog" @install="installCharacter" />
    <template v-else>
    <h3 class="hotw-section-title" data-hotw-section="characters" tabindex="-1" data-hotw-icon="character"><HotwIcon name="character" /><span>Characters</span></h3>
    <div class="hotw-character-grid" role="group" aria-label="Driver character">
      <div v-for="character in visibleCharacters" :key="character.id" class="hotw-character-entry">
      <button type="button" v-bng-on-ui-nav:ok.asMouse.focusRequired class="hotw-character-card"
        :class="{selected:character.id===selected,'is-focused':character.id===focused}" :aria-pressed="character.id===selected"
        @focus="focused=character.id" @blur="focused=null"
        :aria-label="character.name" :aria-describedby="character.author ? 'hotw-character-author-'+character.id : undefined" :disabled="busy || colorBusy || disabled" @click="select(character)">
        <div class="hotw-character-image">
          <img :src="character.thumbnail" :alt="character.name" width="256" height="256" loading="lazy" decoding="async">
        </div>
        <span class="hotw-character-details">
          <span class="hotw-character-name">{{character.name}}</span>
          <span v-if="character.author" :id="'hotw-character-author-'+character.id" class="hotw-character-author">by {{character.author}}</span>
        </span>
      </button>
      <div class="hotw-character-badges">
        <PassengerToggle class="hotw-passenger-choice" :model-value="Boolean(passengers.allowed[character.id])"
          :label="'Allow '+character.name+' as passenger'" :disabled="busy || colorBusy || disabled" @update:model-value="allowCharacter(character)" />
        <span v-if="character.id===selected" class="hotw-character-check" aria-hidden="true"><HotwIcon name="check" /></span>
        <BngButton v-if="character.downloaded" class="hotw-character-remove" :accent="ACCENTS.base"
          :aria-label="'Uninstall '+character.name" :disabled="busy || colorBusy || disabled" @click="uninstallCharacter(character)"><HotwIcon name="trash" /></BngButton>
      </div>
      </div>
      <button v-if="hasDownloadCard" ref="downloadCard" type="button" class="hotw-character-card hotw-character-download" v-bng-on-ui-nav:ok.asMouse.focusRequired
        :disabled="busy || colorBusy || disabled" @click="openCatalog">
        <span class="hotw-character-image"><HotwIcon name="download" /></span>
        <span class="hotw-character-details"><span class="hotw-character-name">Download more characters</span></span>
      </button>
      <div v-for="slot in emptySlots" :key="'empty-'+slot" class="hotw-character-placeholder" aria-hidden="true">
        <div class="hotw-character-image" />
        <div class="hotw-character-details" />
      </div>
    </div>
    <div v-if="pageCount>1" class="hotw-character-pages" role="group" aria-label="Character pages">
      <BngButton ref="previousPage" :accent="ACCENTS.secondary" aria-label="Previous character page"
        :disabled="page===1 || busy || colorBusy || disabled" @click="changePage(-1)"><HotwIcon name="chevron-left" /></BngButton>
      <span class="hotw-character-page-number" aria-live="polite">Page {{page}} of {{pageCount}}</span>
      <BngButton ref="nextPage" :accent="ACCENTS.secondary" aria-label="Next character page"
        :disabled="page===pageCount || busy || colorBusy || disabled" @click="changePage(1)"><HotwIcon name="chevron-right" /></BngButton>
    </div>
    <BngButton v-if="failed" :accent="ACCENTS.secondary" :disabled="busy" @click="load">Try again</BngButton>
    <section class="hotw-passengers" aria-label="Passengers">
      <h3 class="hotw-section-title" data-hotw-section="passengers" tabindex="-1" data-hotw-icon="passengers"><HotwIcon name="passengers" /><span>Passengers</span></h3>
      <p class="hotw-passenger-description">Select a seat to add or remove a passenger. The seat icon on each character controls random selection.</p>
      <div v-if="passengers.seats.length" class="hotw-seat-map" role="group" aria-label="Vehicle seats" :style="{'--seat-rows':passengers.rows}">
        <div class="hotw-car-art" aria-hidden="true"><HotwIcon name="car-top" class="hotw-car-outline" /></div>
        <button v-for="seat in passengers.seats" :key="seat.id" type="button" class="hotw-seat-button" v-bng-on-ui-nav:ok.asMouse.focusRequired
          :class="{'is-occupied':seat.enabled,'is-driver':seat.driver}" :style="{'grid-row':seat.row,'grid-column':seat.column}"
          :aria-label="seat.label+(seat.driver?' — driver':seat.blocked?' — occupied':seat.enabled?' — remove passenger':' — add passenger')"
          :aria-pressed="seat.enabled" :disabled="busy || colorBusy || disabled || seat.driver || !seat.available || seat.blocked"
          @click="toggleSeat(seat)"><HotwIcon :name="seat.driver?'wheel':'seat'" /><span>{{seat.label}}</span><small v-if="seat.character">{{seat.character}}</small></button>
      </div>
      <p v-else class="hotw-passenger-description">No passenger seats are available in this vehicle.</p>
      <div class="hotw-options"><div class="hotw-setting hotw-range-row" :class="{'hotw-disabled':disabled}">
        <div class="hotw-setting-copy"><strong><HotwIcon name="seat" />Rear passenger height</strong><span>Raise or lower passengers in the rear seats.</span></div>
        <div class="hotw-bend-controls">
          <div class="hotw-range"><HotwSlider v-model.number="rearHeight" min="-30" max="30" step="1" :disabled="disabled || busy || colorBusy" aria-label="Rear passenger height" /><output>{{rearHeight>0?'+':''}}{{rearHeight}} cm</output></div>
          <BngButton :accent="ACCENTS.secondary" :disabled="disabled || busy || colorBusy || Math.abs(rearHeight/100-(passengers.rearHeight||0))<0.00001" @click="applyRearHeight">Apply</BngButton>
        </div>
      </div></div>

    </section>
    <slot name="settings" />
    <section class="hotw-character-colors" aria-label="Character colors">
      <h3 class="hotw-section-title" data-hotw-section="colors" tabindex="-1" data-hotw-icon="palette"><HotwIcon name="palette" /><span>Colors</span></h3>
      <CharacterColors v-if="characters.length" :character="selected" :confirm-reset="confirmReset" :disabled="disabled || busy" @busy="setColorBusy" />
    </section>
    </template>
  </div>
</template>

<script setup>
import {computed,ref,onMounted,onBeforeUnmount,nextTick} from 'vue'
import {vBngOnUiNav} from '@/common/directives'
import {useBridge} from '@/bridge'
import HotwIcon from './HotwIcon.vue'
import CharacterColors from './CharacterColors.vue'
import CharacterCatalog from './CharacterCatalog.vue'
import {catalogRequest} from './characterCatalog.js'
import {openConfirmation,confirmCancelButtons} from '@/services/popup'
import PassengerToggle from './PassengerToggle.vue'
import HotwSlider from './HotwSlider.vue'
import {BngButton,ACCENTS} from '@/common/components/base'
import {useUINavState} from '@/services/uiNavState'
import {setFocus} from '@/services/uiNavFocus'
const props=defineProps({disabled:Boolean,confirmReset:Function})
const emit=defineEmits(['busy','passenger-state','catalog-open'])
const {api,events}=useBridge()
const characters=ref([]),selected=ref('default'),busy=ref(false),failed=ref(false)
const catalogOpen=ref(false),downloadCard=ref(null)
const installed=computed(()=>characters.value.map(character=>character.id))
const pageSize=6
const page=ref(1),previousPage=ref(null),nextPage=ref(null)
const pageCount=computed(()=>Math.max(1,Math.ceil((characters.value.length+1)/pageSize)))
const visibleCharacters=computed(()=>characters.value.slice((page.value-1)*pageSize,page.value*pageSize))
const hasDownloadCard=computed(()=>characters.value.length>0&&page.value===pageCount.value)
const gridSlots=computed(()=>characters.value.length+1<=3 ? 3 : pageSize)
const emptySlots=computed(()=>characters.value.length ? gridSlots.value-visibleCharacters.value.length-Number(hasDownloadCard.value) : 0)
const focused=ref(null),{isControllerUsed:controller}=useUINavState()
const colorBusy=ref(false)
const passengers=ref({seats:[],rows:0,allowed:{},rearHeight:0}),rearHeight=ref(0)
let rearHeightLoaded=false
let disposed=false,loadTimer=null,passengerTimer=null,passengerLoading=false,passengerRevision=0
let removalConfirmation=null
function lua(name,...args){const payload=JSON.stringify(args);let eq='=';while(payload.includes(']'+eq+']'))eq+='=';return new Promise((resolve,reject)=>{try{api.engineLua('(function() local a=jsonDecode(['+eq+'['+payload+']'+eq+']); return extensions.hotw.'+name+'(unpack(a)) end)()',resolve)}catch(e){reject(e)}})}
function notify(msg,type='info',persistent=false){if(!disposed)events.emit('toastrMsg',{label:'hotw-character-status',type,title:'Hands on the Wheel: '+({success:'Success',warning:'Warning',info:'Status',error:'Error'}[type]||'Status'),msg,config:{timeOut:persistent?0:type==='error'?10000:3000,closeButton:true}})}
function accept(data){
  if(!data||data.success===false)throw Error(data?.message||'Could not load characters.')
  if(disposed)return
  const firstLoad=characters.value.length===0
  characters.value=data.characters
  selected.value=data.selected
  if(firstLoad){
    const index=characters.value.findIndex(character=>character.id===selected.value)
    page.value=index<0 ? 1 : Math.floor(index/pageSize)+1
  }else page.value=Math.min(page.value,pageCount.value)
  failed.value=false
}
async function changePage(direction){
  const target=page.value+direction
  if(busy.value||colorBusy.value||props.disabled||target<1||target>pageCount.value)return
  page.value=target
  if(!controller.value || (target!==1 && target!==pageCount.value))return
  await nextTick()
  const button=target===1 ? nextPage.value : previousPage.value
  if(button?.$el)setFocus(button.$el,true,false)
}
function openCatalog(){
  catalogOpen.value=true
  emit('catalog-open')
}
async function closeCatalog(){
  catalogOpen.value=false
  page.value=pageCount.value
  await nextTick()
  if(controller.value&&downloadCard.value)setFocus(downloadCard.value,true,false)
}
function setBusy(value){busy.value=value;emit('busy',value || colorBusy.value)}
function setColorBusy(value){colorBusy.value=value;emit('busy',value || busy.value)}
// Reading the catalog does not mutate the driver and must not lock other tabs.
async function load(){if(busy.value)return;busy.value=true;try{const timeout=new Promise((_,reject)=>{loadTimer=setTimeout(()=>reject(Error('Could not load characters. Please try again.')),8000)});accept(await Promise.race([lua('getCharacters'),timeout]));await refreshPassengers()}catch(e){if(!disposed){failed.value=true;notify(e.message,'error')}}finally{clearTimeout(loadTimer);loadTimer=null;if(!disposed)setBusy(false)}}
function acceptPassengers(data){if(!data||data.success===false)throw Error(data?.message||'Could not load passengers.');if(!disposed){const pending=rearHeightLoaded&&Math.abs(rearHeight.value/100-(passengers.value.rearHeight||0))>0.00001;if(!pending){rearHeight.value=Math.round((data.rearHeight||0)*100);rearHeightLoaded=true}passengers.value=data;emit('passenger-state',data)}}
async function refreshPassengers(){if(disposed||passengerLoading)return;const revision=passengerRevision;passengerLoading=true;try{const data=await lua('getPassengers');if(revision===passengerRevision)acceptPassengers(data)}finally{passengerLoading=false}}
async function passengerAction(name,args,message){if(disposed||busy.value||colorBusy.value||props.disabled)return;const control=document.activeElement;passengerRevision++;setBusy(true);try{await nextTick();await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));if(disposed)return;acceptPassengers(await lua(name,...args));notify(message,'success')}catch(e){notify(e.message,'error')}finally{if(!disposed){setBusy(false);await nextTick();if(controller.value&&control?.isConnected)setFocus(control,true,false)}}}
function applyRearHeight(){return passengerAction('setRearPassengerHeight',[rearHeight.value/100],'Rear passenger height applied.')}
function toggleSeat(seat){return passengerAction('setPassengerSeat',[seat.id,!seat.enabled],seat.enabled?'Passenger removed.':'Passenger added.')}
function allowCharacter(character){const enabled=!passengers.value.allowed[character.id];return passengerAction('setPassengerCharacterAllowed',[character.id,enabled],enabled?'Character allowed as passenger.':'Character excluded from passenger selection.')}
async function select(character){if(busy.value||colorBusy.value||props.disabled||character.id===selected.value)return;const card=document.activeElement;setBusy(true);notify('Loading character, please wait...','info',true);try{await nextTick();await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));if(disposed)return;accept(await lua('selectCharacter',character.id));notify('Character applied.','success')}catch(e){notify(e.message,'error')}finally{if(!disposed){setBusy(false);await nextTick();if(controller.value&&card?.isConnected)card.focus({preventScroll:true})}}}
async function updateDownload(character,operation){
  if(disposed || busy.value || colorBusy.value || props.disabled)return
  setBusy(true)
  const removing=operation==='uninstall'
  notify(removing?'Removing character…':'Downloading '+character.name+'…','info',true)
  try{
    await catalogRequest(lua,operation,character.id)
    accept(await lua('refreshCharacterDownloads',...(removing?[character.id]:[])))
    if(!removing&&!installed.value.includes(character.id))throw Error('The downloaded files are unavailable in BeamNG.')
    await refreshPassengers()
    notify(removing?'Character removed.':'Character installed.','success')
  }catch(e){notify(e.message,'error')}
  finally{if(!disposed)setBusy(false)}
}
function installCharacter(character){return updateDownload(character,'install')}
async function uninstallCharacter(character){
  if(removalConfirmation)return
  try{
    removalConfirmation=openConfirmation('Uninstall '+character.name+'?','You can download this character again from the catalog.',
      confirmCancelButtons({confirmLabel:'Uninstall',cancelLabel:'Cancel',destructive:true,outsideCancel:false}),'',false)
    if(await removalConfirmation)await updateDownload(character,'uninstall')
  }finally{removalConfirmation=null}
}
onMounted(()=>{load();passengerTimer=setInterval(()=>{if(!busy.value&&!colorBusy.value&&!props.disabled)refreshPassengers().catch(()=>{})},1500)})
onBeforeUnmount(()=>{disposed=true;removalConfirmation?.close(false);clearTimeout(loadTimer);clearInterval(passengerTimer);emit('busy',false);events.emit('toastrClose','hotw-character-status')})
</script>

<style>
.hotw-character-colors { margin-top: 22px; }
.hotw-character-grid { display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); gap: 10px; }
.hotw-character-entry { position: relative; min-width: 0; display: flex; }
.hotw-character-card { appearance: none; width: 100%; min-width: 0; padding: 0; overflow: hidden; text-align: center; color: inherit; background: var(--card); border: 1px solid var(--border); border-radius: 7px; cursor: pointer; font: inherit; transition: border-color .15s, background .15s; }
.hotw-panel:not(.hotw-controller) .hotw-character-card:hover:not(:disabled),.hotw-controller .hotw-character-card.focus-visible:not(:disabled),.hotw-controller .hotw-character-card.is-focused:not(:disabled) { border-color: var(--muted); background: #2b3039; }
.hotw-character-card.selected { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent); }


.hotw-character-card:disabled { cursor: default; opacity: .6; }
.hotw-character-placeholder { visibility: hidden; min-width: 0; border: 1px solid transparent; }
.hotw-character-pages { display: flex; align-items: center; justify-content: center; gap: 12px; margin-top: 10px; }
.hotw-character-pages .bng-button { --bng-button-min-width: 36px; }
.hotw-character-page-number { color: var(--muted); font-size: 12px; font-variant-numeric: tabular-nums; }
.hotw-character-image { position: relative; aspect-ratio: 1; overflow: hidden; background: var(--field); }
.hotw-character-image img { width: 100%; height: 100%; display: block; object-fit: cover; }
.hotw-character-badges { position: absolute; right: 7px; top: 7px; display: flex; flex-direction: column; align-items: center; gap: 6px; pointer-events: none; }
.hotw-character-badges .bng-button { pointer-events: auto; }
.hotw-character-check { display: grid; place-items: center; width: 22px; height: 22px; border-radius: 50%; background: var(--accent); color: #111; }
.hotw-character-check .icon-base { --bng-icon-size: 16px; --bng-icon-color: currentColor; }
.hotw-character-details { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px; height: 82px; padding: 8px 6px; }
.hotw-character-name { font-size: 11px; line-height: 1.35; font-weight: 600; overflow-wrap: anywhere; }
.hotw-character-author { color: var(--muted); font-size: 10px; line-height: 1.35; font-weight: 400; overflow-wrap: anywhere; }
.hotw-character-name,.hotw-character-author { display: -webkit-box; -webkit-box-orient: vertical; overflow: hidden; -webkit-line-clamp: 1; }
.hotw-character-name { -webkit-line-clamp: 3; }
.hotw-character-download { border-style: dashed; color: var(--muted); }
.hotw-character-download .hotw-character-image { display: grid; place-items: center; font-size: 26px; }
.hotw-passenger-description { color: var(--muted); font-size: 12px; line-height: 1.5; }
.hotw-seat-map { position: relative; display: grid; grid-template-columns: repeat(3,minmax(0,1fr)); grid-template-rows: repeat(var(--seat-rows),minmax(84px,auto)); gap: 26px 6px; padding: 54px 24px; max-width: 320px; margin: 18px auto; }
.hotw-car-art { position: absolute; inset: 0; overflow: hidden; pointer-events: none; }
.hotw-car-outline.hotw-icon { position: absolute; left: 50%; top: 50%; transform: translate(-50%,-50%) scaleX(1.35); width: auto; height: auto; font-size: calc(210px + var(--seat-rows)*80px); --bng-icon-size: 1em; --bng-icon-color: var(--muted); opacity: .18; pointer-events: none; }
.hotw-seat-button { position: relative; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 5px; min-width: 0; padding: 6px 2px; color: var(--muted); background: transparent; border: 1px solid transparent; border-radius: 6px; cursor: pointer; font: inherit; }
.hotw-seat-button .hotw-icon { width: 32px; height: 32px; --bng-icon-size: 32px; --bng-icon-color: currentColor; }
.hotw-seat-button.is-occupied svg.hotw-icon { fill: currentColor; fill-opacity: .22; }
.hotw-seat-button.is-occupied .hotw-icon { color: #f2f2f2; }
.hotw-seat-button.is-driver .hotw-icon { color: var(--accent); }
.hotw-seat-button span,.hotw-seat-button small { font-size: 10px; line-height: 1.25; overflow-wrap: anywhere; text-align: center; }
.hotw-panel:not(.hotw-controller) .hotw-seat-button:hover:not(:disabled),.hotw-seat-button.focus-visible { background: #2b3039; border-color: var(--muted); color: #fff; }
.hotw-seat-button:disabled { cursor: default; }
@media (max-width: 360px) { .hotw-character-grid { grid-template-columns: repeat(2,minmax(0,1fr)); } }
</style>
