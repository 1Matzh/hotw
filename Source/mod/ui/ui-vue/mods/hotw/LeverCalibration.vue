<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div class="hotw-body hotw-lever hotw-editor-layout" :aria-busy="busy || updating">
    <div class="hotw-editor-primary">
      <p v-if="ready && !state.available" class="hotw-empty">{{t(state.message || 'No gear lever found in this vehicle.')}}</p>
      <div v-if="ready && !state.available" class="hotw-setting hotw-setting-switch" bng-nav-priority-container>
        <div class="hotw-setting-copy"><strong><HotwIcon name="edit" />{{t('Editing mode')}}</strong><span>{{t('Choose a different vehicle point for this control.')}}</span></div>
        <BngSwitch :model-value="targetOnly" :disabled="locked" :aria-label="t('Enable hand editing')" @update:model-value="value=>value ? emit('edit-target') : setEditing(false)" />
      </div>
      <template v-if="!ready || state.available">
        <h3 class="hotw-section-title" data-hotw-section="position" tabindex="-1" :data-hotw-icon="mode==='position'?'move':'rotate'"><HotwIcon :name="mode==='position'?'move':'rotate'" /><span>{{t(mode==='position'?'Position':'Rotation')}}</span></h3>
        <div class="hotw-setting hotw-placement-card">
          <div class="hotw-edit-toggle">
            <div class="hotw-setting hotw-setting-switch" bng-nav-priority-container>
              <div class="hotw-setting-copy"><strong><HotwIcon name="edit" />{{t("Editing mode")}}</strong><span>{{t("Turn on to adjust the hand position.")}}</span></div>
              <BngSwitch :model-value="Boolean(session)" :disabled="locked || !state.available" :aria-label="t(&quot;Enable hand editing&quot;)" @update:model-value="setEditing" />
            </div>
          </div>
          <div class="hotw-setting-copy" :class="{'hotw-disabled':!session || busy}"><strong>{{t("Adjustment")}}</strong><span>{{t('Drag the grid in any direction. Use the slider for {axis}.',{axis:t((mode==='position'?'depth':'twist')==='depth'?'Depth':'Twist')})}}</span></div>
          <div class="hotw-editor" :class="{'hotw-disabled':!session || busy}">
            <div class="hotw-grid-wrap">
              <HotwStickSurface ref="grid" class="hotw-grid" :disabled="!session||locked" @move="stickMove" @finish="flushSoon" :tabindex="!session || busy ? -1 : 0" :aria-disabled="!session || busy" role="group" :aria-label="t(&quot;Hand placement grid&quot;)" @keydown="keyDown" @pointerdown="startGrid" @pointermove="moveGrid" @pointerup="endGrid" @pointercancel="endGrid" @lostpointercapture="endGrid"><span class="hotw-point" :style="dotStyle"></span></HotwStickSurface>
              <div class="hotw-readout"><span>{{t("Horizontal")}} <b>{{t(format(vector[axes[0]]*directions[0]))}}</b></span><span>{{t("Vertical")}} <b>{{t(format(vector[axes[1]]*directions[1]))}}</b></span></div>
            </div>
            <HotwAxes :vector="vector" :axes="axes" :directions="directions" :extent="extent" :step="step" :rotation="mode==='rotation'" :disabled="!session||locked" :format="format" :label="t(&quot;Hand&quot;)" @axis="axisInput" @change="flushSoon" />
          </div>
        </div>
      </template>
    </div>
    <div class="hotw-editor-options" v-bng-ui-nav-scroll.force="Boolean($slots.tail)">
        <h3 class="hotw-section-title" data-hotw-section="setup" tabindex="-1" data-hotw-icon="settings"><HotwIcon name="settings" /><span>{{t("Setup")}}</span></h3>
        <slot name="placement" />
      <template v-if="state.available">
        <fieldset class="hotw-options" :disabled="!session || locked" :class="{'hotw-disabled':!session || locked}">
          <div v-if="kind!=='horn'" class="hotw-setting hotw-range-row" bng-nav-priority-container><div class="hotw-setting-copy"><strong><HotwIcon name="hand" />{{t("Hand closure")}}</strong><span>{{t("Open or close the hand around the lever.")}}</span></div><div class="hotw-range"><HotwSlider :model-value="Math.round((draft[pedal]?.closure||0)*100)" min="-100" max="100" step="1" :disabled="!session || locked" :aria-label="t(&quot;Lever hand closure&quot;)" @update:model-value="closureInput" @change="flushSoon" /><output>{{t(Math.round((draft[pedal]?.closure||0)*100))}}%</output></div></div>
          <div class="hotw-setting" bng-nav-priority-container><div class="hotw-setting-copy"><strong><HotwIcon name="move" />{{t("Edit mode")}}</strong><span>{{t("Move the contact point or adjust the grip angle.")}}</span></div><HotwSelect v-model="mode" :options="modeOptions" :config="selectConfig" :disabled="!session || locked" :aria-label="t(&quot;Hand edit mode&quot;)" /></div>
          <div class="hotw-setting hotw-setting-switch" bng-nav-priority-container><div class="hotw-setting-copy"><strong><HotwIcon name="fine" />{{t("Fine adjustment")}}</strong><span>{{t("Use smaller movement steps.")}}</span></div><BngSwitch v-model="fine" :disabled="!session || locked" :aria-label="t(&quot;Fine hand adjustment&quot;)" /></div>
        </fieldset>

      </template>
      <slot name="tail" />
    </div>
  </div>
</template>

<script setup>
import {t} from './i18n.js'
import {vBngUiNavScroll} from '@/common/directives'
import {ref,inject,computed,watch,onMounted,onBeforeUnmount} from 'vue'
import {useBridge} from '@/bridge'
import HotwIcon from './HotwIcon.vue'
import HotwAxes from './HotwAxes.vue'
import HotwStickSurface from './HotwStickSurface.vue'
import HotwSelect from './HotwSelect.vue'
import HotwSlider from './HotwSlider.vue'
import {BngSwitch} from '@/common/components/base'

const emit=defineEmits(['busy','status','edit-target'])
const props=defineProps({kind:{type:String,default:'lever'},disabled:Boolean,confirmReset:Function,targetOnly:Boolean})
const {events}=useBridge()
const variants={
  lever:{api:'Lever',name:'gear lever',restored:'Default lever grip restored. Save to keep this change.'},
  horn:{api:'Horn',name:'horn',restored:'Default horn position restored. Save to keep this change.'},
  handbrake:{api:'Handbrake',name:'handbrake',restored:'Default handbrake grip restored. Save to keep this change.'},
}
const labels=computed(()=>variants[props.kind])
const state=ref({available:false}),draft=ref({}),session=ref(null)
const ready=ref(false)
const mode=ref('position'),fine=ref(false),grid=ref(null),pedal=ref(props.kind)
const busy=ref(false),updating=ref(false),dragging=ref(false)
const locked=computed(()=>busy.value || dragging.value || props.disabled)
const selectConfig={label:p=>p?.label || '',value:p=>p?.value}
const modeOptions=[{label:'Move',value:'position'},{label:'Rotate',value:'rotation'}]
// Position stays in the cabin frame. Grip angles are stored directly: a
// matrix/Euler round trip folds twist at 90 degrees and jumps the sliders.
const vector=computed(()=>draft.value[pedal.value]?.[mode.value==='rotation'?'gripRotation':'position'] || [0,0,0])
const axes=computed(()=>mode.value==='position'?[0,2,1]:[2,0,1])
const directions=computed(()=>mode.value==='rotation'&&props.kind==='horn'?[-1,-1,-1]:[-1,1,-1])
const extent=computed(()=>mode.value==='position'?.5:180)
const step=computed(()=>(mode.value==='position'?.005:2)*(fine.value?.2:1))
const dotStyle=computed(()=>({left:(50+vector.value[axes.value[0]]/extent.value*46*directions.value[0])+'%',top:(50-vector.value[axes.value[1]]/extent.value*46*directions.value[1])+'%'}))
const copy=value=>JSON.parse(JSON.stringify(value)),clamp=(n,max)=>Math.max(-max,Math.min(max,n))
const format=n=>(n>=0?'+':'')+(n*(mode.value==='position'?100:1)).toFixed(mode.value==='position'?1:0)+(mode.value==='position'?' cm':'\u00b0')
let disposed=false,timer=null,frame=null,pending=null,inflight=null,revision=0,gesture=null,previewError=null

const callMenu=inject('hotwMenuRequest')()
function lua(name,...args){return callMenu(name.replace('Lever',labels.value.api),...args)}
function check(data){if(!data || data.success===false)throw Error(data?.message || 'Please try again.');return data}
function notify(text,type='info'){if(!disposed)events.emit('toastrMsg',{label:'hotw-lever-status',type,title:'Hands on the Wheel: '+t({success:'Success',warning:'Warning',info:'Status',error:'Error'}[type]||'Status'),msg:t(text),config:{timeOut:type==='error'?10000:3000,closeButton:true}})}
function error(e){notify(e.message || String(e),'error')}
function accept(data){check(data);if(disposed)return;ready.value=true;state.value=data;emit('status',data);if(data.values)draft.value=copy(data.values);if(!data.pedals?.some(p=>p.value===pedal.value))pedal.value=data.pedals?.[0]?.value || props.kind}
function setVector(values,selected=pedal.value,field=mode.value){draft.value[selected][field==='rotation'?'gripRotation':field]=values.map(n=>clamp(n,field==='position'?.5:180));schedule()}
// A parent's disabled flag is not work owned by this hidden editor.
watch(()=>busy.value||dragging.value,value=>emit('busy',value))
async function open(){if(disposed || locked.value)return;busy.value=true;try{const data=check(await lua('openLeverEditor'));if(disposed){if(data.session)await lua('closeLeverEditor',data.session,false);return}if(!data.session)throw Error(data.message || 'Could not start editing.');accept(data);session.value=data.session;previewError=null;if(pedal.value!==data.selected)schedule();notify('Hand editing is ready.')}catch(e){error(e)}finally{if(!disposed)busy.value=false}}
function setEditing(enabled){if(enabled)open();else notify('Save or cancel your changes before leaving editing mode.','warning')}
function queue(){if(frame===null && !disposed)frame=requestAnimationFrame(()=>{frame=null;pump()})}
function closureInput(value){if(!session.value||locked.value||disposed)return;draft.value[pedal.value].closure=Math.max(-1,Math.min(1,Number(value)/100));schedule()}
function schedule(){if(!session.value || disposed)return;pending={id:session.value,values:copy(draft.value),pedal:pedal.value,revision:++revision};queue()}
function pump(){
  if(disposed || inflight || !pending)return
  const item=pending;pending=null;updating.value=true
  const run=lua('previewLeverEditor',item.id,item.values,item.pedal).then(check).then(data=>{previewError=null;if(!disposed && session.value===item.id && revision===item.revision)accept(data)}).catch(e=>{previewError=e;error(e)}).finally(()=>{if(inflight===run)inflight=null;if(!disposed){updating.value=false;if(pending)queue()}})
  inflight=run
}
async function flush(){if(frame!==null){cancelAnimationFrame(frame);frame=null}pump();while(inflight){await inflight;if(pending)pump()}if(previewError)throw previewError}
function flushSoon(){flush().catch(()=>{})}
function dropPending(){pending=null;if(frame!==null){cancelAnimationFrame(frame);frame=null}}
async function close(save,force=false){
  if(disposed||(!force&&locked.value)||!session.value)return false
  busy.value=true
  const id=session.value
  try {
    if(save)await flush()
    else {dropPending();if(inflight)await inflight}
    if(disposed)return false
    const data=check(await lua('closeLeverEditor',id,save))
    session.value=null
    accept(data)
    notify(save?'Hand configuration saved.':'Changes discarded.',save?'success':'info')
    return true
  }catch(e){error(e);return false}
  finally{if(!disposed)busy.value=false}
}
async function reset(){if(disposed || locked.value || !session.value)return;const id=session.value,selected=pedal.value;if(!props.confirmReset||!await props.confirmReset(labels.value.name)||disposed||session.value!==id||pedal.value!==selected)return;busy.value=true;dropPending();try{if(inflight)await inflight;if(disposed)return;accept(await lua('resetLeverEditor',session.value,pedal.value));previewError=null;notify(labels.value.restored)}catch(e){error(e)}finally{if(!disposed)busy.value=false}}
// Keep the component/data warm between tabs, but discard its editor lease.
async function setActive(active){if(!session.value||disposed)return;await flush();accept(check(await lua('setLeverEditorActive',session.value,active)))}
function startGrid(e){if(disposed || busy.value || !session.value || e.button!==0)return;e.preventDefault();grid.value.focus();grid.value.setPointerCapture(e.pointerId);gesture={id:e.pointerId,rect:grid.value.getBoundingClientRect(),base:[...vector.value],x:e.clientX,y:e.clientY,axes:[...axes.value],directions:[...directions.value],pedal:pedal.value,mode:mode.value,extent:extent.value,fine:fine.value};dragging.value=true;moveGrid(e)}
function moveGrid(e){const g=gesture;if(!g || g.id!==e.pointerId)return;const values=[...g.base],sx=g.rect.width*.46,sy=g.rect.height*.46;values[g.axes[0]]=clamp(g.fine?g.base[g.axes[0]]+(e.clientX-g.x)/sx*g.extent*.2*g.directions[0]:(e.clientX-g.rect.left-g.rect.width/2)/sx*g.extent*g.directions[0],g.extent);values[g.axes[1]]=clamp(g.fine?g.base[g.axes[1]]-(e.clientY-g.y)/sy*g.extent*.2*g.directions[1]:-(e.clientY-g.rect.top-g.rect.height/2)/sy*g.extent*g.directions[1],g.extent);setVector(values,g.pedal,g.mode)}
function endGrid(e){if(!gesture || (e && e.pointerId!==gesture.id))return;gesture=null;dragging.value=false;flushSoon()}
function stickMove(x,y){if(disposed||locked.value||!session.value)return;const values=[...vector.value],amount=extent.value*(fine.value?.2:1);for(const [axis,delta]of [[0,x],[1,y]])values[axes.value[axis]]=clamp(values[axes.value[axis]]+delta*amount*directions.value[axis],extent.value);setVector(values)}
function axisInput(axis,value){if(disposed||locked.value||!session.value)return;const values=[...vector.value];values[axes.value[axis]]=clamp(value*directions.value[axis],extent.value);setVector(values)}
function keyDown(e){const keys={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[1,1],ArrowDown:[1,-1]};if(!keys[e.key] || busy.value || !session.value)return;e.preventDefault();e.stopPropagation();const [component,direction]=keys[e.key],values=[...vector.value];values[axes.value[component]]=clamp(values[axes.value[component]]+direction*step.value*directions.value[component],extent.value);setVector(values)}
async function refresh(){if(disposed || busy.value || updating.value || pending || gesture)return;try{const data=check(await lua('getLeverSettings'));if(disposed)return;if(data.key!==state.value.key || data.vehicleId!==state.value.vehicleId || data.side!==state.value.side || data.available!==state.value.available){const id=session.value;session.value=null;dropPending();accept(data);if(id)await lua('closeLeverEditor',id,false)}else if(!session.value)accept(data);else state.value={...state.value,pedals:data.pedals}}catch(e){error(e)}}
defineExpose({open,close,reset,session,setActive})
onMounted(()=>{refresh();timer=setInterval(refresh,1000)})
onBeforeUnmount(()=>{disposed=true;clearInterval(timer);dropPending();gesture=null;emit('busy',false);events.emit('toastrClose','hotw-lever-status');const id=session.value;if(id)Promise.resolve(inflight).catch(()=>{}).then(()=>lua('closeLeverEditor',id,false)).catch(()=>{})})
</script>
