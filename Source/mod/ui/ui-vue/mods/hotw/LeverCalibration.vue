<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div class="hotw-body hotw-lever" :aria-busy="busy || updating">
    <p v-if="ready && !state.available" class="hotw-empty">{{state.message || 'No gear lever found in this vehicle.'}}</p>
    <template v-if="!ready || state.available">
      <h3 class="hotw-section-title" data-hotw-section="position" tabindex="-1" :data-hotw-icon="mode==='position'?'move':'rotate'"><HotwIcon :name="mode==='position'?'move':'rotate'" /><span>{{mode==='position'?'Position':'Rotation'}}</span></h3>
      <div class="hotw-setting hotw-placement-card">
        <div class="hotw-edit-toggle">
          <div class="hotw-setting hotw-setting-switch">
            <div class="hotw-setting-copy"><strong><HotwIcon name="edit" />Editing mode</strong><span>Turn on to adjust the hand position.</span></div>
            <BngSwitch :model-value="Boolean(session)" :disabled="locked || !state.available" aria-label="Enable hand editing" @update:model-value="setEditing" />
          </div>
        </div>
        <div class="hotw-setting-copy" :class="{'hotw-disabled':!session || busy}"><strong>Adjustment</strong><span>Drag the grid in any direction. Use the slider for {{mode==='position'?'depth':'twist'}}.</span></div>
        <div class="hotw-editor" :class="{'hotw-disabled':!session || busy}">
          <div class="hotw-grid-wrap">
            <HotwStickSurface ref="grid" class="hotw-grid" :disabled="!session||locked" @move="stickMove" @finish="flushSoon" :tabindex="!session || busy ? -1 : 0" :aria-disabled="!session || busy" role="group" aria-label="Hand placement grid" @keydown="keyDown" @pointerdown="startGrid" @pointermove="moveGrid" @pointerup="endGrid" @pointercancel="endGrid" @lostpointercapture="endGrid"><span class="hotw-point" :style="dotStyle"></span></HotwStickSurface>
            <div class="hotw-readout"><span>Horizontal <b>{{format(vector[axes[0]]*directions[0])}}</b></span><span>Vertical <b>{{format(vector[axes[1]]*directions[1])}}</b></span></div>
          </div>
          <HotwAxes :vector="vector" :axes="axes" :directions="directions" :extent="extent" :step="step" :rotation="mode==='rotation'" :disabled="!session||locked" :format="format" label="Hand" @axis="axisInput" @change="flushSoon" />
        </div>
      </div>
    </template>
      <h3 class="hotw-section-title" data-hotw-section="setup" tabindex="-1" data-hotw-icon="settings"><HotwIcon name="settings" /><span>Setup</span></h3>
      <slot name="placement" />
    <template v-if="state.available">
      <fieldset class="hotw-options" :disabled="!session || locked" :class="{'hotw-disabled':!session || locked}">
        <div class="hotw-setting hotw-range-row"><div class="hotw-setting-copy"><strong><HotwIcon name="hand" />Hand closure</strong><span>Open or close the hand around the lever.</span></div><div class="hotw-range"><HotwSlider :model-value="Math.round((draft[pedal]?.closure||0)*100)" min="-100" max="100" step="1" :disabled="!session || locked" aria-label="Lever hand closure" @update:model-value="closureInput" @change="flushSoon" /><output>{{Math.round((draft[pedal]?.closure||0)*100)}}%</output></div></div>
        <div class="hotw-setting"><div class="hotw-setting-copy"><strong><HotwIcon name="move" />Edit mode</strong><span>Move the contact point or adjust the grip angle.</span></div><HotwSelect v-model="mode" :options="modeOptions" :config="selectConfig" :disabled="!session || locked" aria-label="Hand edit mode" /></div>
        <div class="hotw-setting hotw-setting-switch"><div class="hotw-setting-copy"><strong><HotwIcon name="fine" />Fine adjustment</strong><span>Use smaller movement steps.</span></div><BngSwitch v-model="fine" :disabled="!session || locked" aria-label="Fine hand adjustment" /></div>
      </fieldset>
      <Teleport v-if="session" :to="footerTarget" :disabled="!footerTarget"><div v-show="active" class="hotw-actions">
        <BngButton class="hotw-reset" :accent="ACCENTS.outlined" :disabled="locked" @click="reset"><HotwIcon name="reset" /> Reset gear lever</BngButton>
        <footer class="hotw-footer"><BngButton :accent="ACCENTS.secondary" :disabled="locked" @click="close(false)"><HotwIcon name="close" /> Cancel</BngButton><BngButton :accent="ACCENTS.main" :disabled="locked" @click="close(true)"><HotwIcon name="check" /> Save</BngButton></footer>
      </div></Teleport>
    </template>
  </div>
</template>

<script setup>
import {ref,computed,watch,onMounted,onBeforeUnmount} from 'vue'
import {useBridge} from '@/bridge'
import HotwIcon from './HotwIcon.vue'
import HotwAxes from './HotwAxes.vue'
import HotwStickSurface from './HotwStickSurface.vue'
import HotwSelect from './HotwSelect.vue'
import HotwSlider from './HotwSlider.vue'
import {BngButton,BngSwitch,ACCENTS} from '@/common/components/base'

const emit=defineEmits(['busy','selection','status','editing'])
const props=defineProps({active:Boolean,disabled:Boolean,keepSession:Boolean,beforeSave:Function,footerTarget:Object,confirmReset:Function})
const {api,events}=useBridge()
const state=ref({available:false}),draft=ref({}),session=ref(null)
const ready=ref(false)
const mode=ref('position'),fine=ref(false),grid=ref(null),pedal=ref('lever')
const busy=ref(false),updating=ref(false),dragging=ref(false)
const locked=computed(()=>busy.value || dragging.value || props.disabled)
const selectConfig={label:p=>p?.label || '',value:p=>p?.value}
const modeOptions=[{label:'Move',value:'position'},{label:'Rotate',value:'rotation'}]
// Position stays in the cabin frame. Grip angles are stored directly: a
// matrix/Euler round trip folds twist at 90 degrees and jumps the sliders.
const vector=computed(()=>draft.value[pedal.value]?.[mode.value==='rotation'?'gripRotation':'position'] || [0,0,0])
const axes=computed(()=>mode.value==='position'?[0,2,1]:[2,0,1])
const directions=computed(()=>mode.value==='position'?[-1,1,-1]:[-1,1,-1])
const extent=computed(()=>mode.value==='position'?.5:180)
const step=computed(()=>(mode.value==='position'?.005:2)*(fine.value?.2:1))
const dotStyle=computed(()=>({left:(50+vector.value[axes.value[0]]/extent.value*46*directions.value[0])+'%',top:(50-vector.value[axes.value[1]]/extent.value*46*directions.value[1])+'%'}))
const copy=value=>JSON.parse(JSON.stringify(value)),clamp=(n,max)=>Math.max(-max,Math.min(max,n))
const format=n=>(n>=0?'+':'')+(n*(mode.value==='position'?100:1)).toFixed(mode.value==='position'?1:0)+(mode.value==='position'?' cm':'\u00b0')
let disposed=false,timer=null,frame=null,pending=null,inflight=null,revision=0,gesture=null,previewError=null

function lua(name,...args){const payload=JSON.stringify(args);let eq='=';while(payload.includes(']'+eq+']'))eq+='=';return new Promise((resolve,reject)=>{try{api.engineLua('(function() local a=jsonDecode(['+eq+'['+payload+']'+eq+']); return extensions.hotw.'+name+'(unpack(a)) end)()',resolve)}catch(e){reject(e)}})}
function check(data){if(!data || data.success===false)throw Error(data?.message || 'Please try again.');return data}
function notify(text,type='info'){if(!disposed)events.emit('toastrMsg',{label:'hotw-lever-status',type,title:'Hands on the Wheel: '+({success:'Success',warning:'Warning',info:'Status',error:'Error'}[type]||'Status'),msg:text,config:{timeOut:type==='error'?10000:3000,closeButton:true}})}
function error(e){notify(e.message || String(e),'error')}
function accept(data){check(data);if(disposed)return;ready.value=true;state.value=data;emit('status',data);if(data.values)draft.value=copy(data.values);if(!data.pedals?.some(p=>p.value===pedal.value))pedal.value=data.pedals?.[0]?.value || 'lever'}
function setVector(values,selected=pedal.value,field=mode.value){draft.value[selected][field==='rotation'?'gripRotation':field]=values.map(n=>clamp(n,field==='position'?.5:180));schedule()}
// A parent's disabled flag is not work owned by this hidden editor.
watch(()=>busy.value||dragging.value,value=>emit('busy',value))
watch(session,value=>emit('editing',Boolean(value)))
async function open(){if(disposed || locked.value)return;busy.value=true;try{const data=check(await lua('openLeverEditor'));if(disposed){if(data.session)await lua('closeLeverEditor',data.session,false);return}if(!data.session)throw Error(data.message || 'Could not start gear lever editing.');accept(data);session.value=data.session;previewError=null;if(pedal.value!==data.selected)schedule();notify('Hand editing is ready.')}catch(e){error(e)}finally{if(!disposed)busy.value=false}}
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
async function close(save,force=false){if(disposed || (!force && locked.value) || !session.value)return;busy.value=true;const id=session.value;try{if(save){await flush();if(props.beforeSave)await props.beforeSave()}else{dropPending();if(inflight)await inflight}if(disposed)return;const data=check(await lua('closeLeverEditor',id,save));session.value=null;accept(data);notify(save?'Hand configuration saved.':'Changes discarded.',save?'success':'info')}catch(e){error(e)}finally{if(!disposed)busy.value=false}}
async function reset(){if(disposed || locked.value || !session.value)return;const id=session.value,selected=pedal.value;if(!props.confirmReset||!await props.confirmReset('gear lever')||disposed||session.value!==id||pedal.value!==selected)return;busy.value=true;dropPending();try{if(inflight)await inflight;if(disposed)return;accept(await lua('resetLeverEditor',session.value,pedal.value));previewError=null;notify('Default lever grip restored. Save to keep this change.')}catch(e){error(e)}finally{if(!disposed)busy.value=false}}
watch(pedal,value=>{emit('selection',value);if(session.value && !busy.value)schedule()},{immediate:true})
// Keep the component/data warm between tabs, but discard its editor lease.
async function setActive(active){if(!session.value||disposed)return;await flush();accept(check(await lua('setLeverEditorActive',session.value,active)))}
watch([()=>props.active,()=>props.keepSession],async ([active])=>{if(!session.value)return;if(active||props.keepSession){try{await setActive(active)}catch(e){error(e)}return}await close(false,true)})
function startGrid(e){if(disposed || busy.value || !session.value || e.button!==0)return;e.preventDefault();grid.value.focus();grid.value.setPointerCapture(e.pointerId);gesture={id:e.pointerId,rect:grid.value.getBoundingClientRect(),base:[...vector.value],x:e.clientX,y:e.clientY,axes:[...axes.value],directions:[...directions.value],pedal:pedal.value,mode:mode.value,extent:extent.value,fine:fine.value};dragging.value=true;moveGrid(e)}
function moveGrid(e){const g=gesture;if(!g || g.id!==e.pointerId)return;const values=[...g.base],sx=g.rect.width*.46,sy=g.rect.height*.46;values[g.axes[0]]=clamp(g.fine?g.base[g.axes[0]]+(e.clientX-g.x)/sx*g.extent*.2*g.directions[0]:(e.clientX-g.rect.left-g.rect.width/2)/sx*g.extent*g.directions[0],g.extent);values[g.axes[1]]=clamp(g.fine?g.base[g.axes[1]]-(e.clientY-g.y)/sy*g.extent*.2*g.directions[1]:-(e.clientY-g.rect.top-g.rect.height/2)/sy*g.extent*g.directions[1],g.extent);setVector(values,g.pedal,g.mode)}
function endGrid(e){if(!gesture || (e && e.pointerId!==gesture.id))return;gesture=null;dragging.value=false;flushSoon()}
function stickMove(x,y){if(disposed||locked.value||!session.value)return;const values=[...vector.value],amount=extent.value*(fine.value?.2:1);for(const [axis,delta]of [[0,x],[1,y]])values[axes.value[axis]]=clamp(values[axes.value[axis]]+delta*amount*directions.value[axis],extent.value);setVector(values)}
function axisInput(axis,value){if(disposed||locked.value||!session.value)return;const values=[...vector.value];values[axes.value[axis]]=clamp(value*directions.value[axis],extent.value);setVector(values)}
function keyDown(e){const keys={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[1,1],ArrowDown:[1,-1]};if(!keys[e.key] || busy.value || !session.value)return;e.preventDefault();e.stopPropagation();const [component,direction]=keys[e.key],values=[...vector.value];values[axes.value[component]]=clamp(values[axes.value[component]]+direction*step.value*directions.value[component],extent.value);setVector(values)}
async function refresh(){if(disposed || busy.value || updating.value || pending || gesture)return;try{const data=check(await lua('getLeverSettings'));if(disposed)return;if(data.key!==state.value.key || data.vehicleId!==state.value.vehicleId || data.side!==state.value.side || data.available!==state.value.available){const id=session.value;session.value=null;dropPending();accept(data);if(id)await lua('closeLeverEditor',id,false)}else if(!session.value)accept(data);else state.value={...state.value,pedals:data.pedals}}catch(e){error(e)}}
defineExpose({open,close,session,setActive})
onMounted(()=>{refresh();timer=setInterval(refresh,1000)})
onBeforeUnmount(()=>{disposed=true;clearInterval(timer);dropPending();gesture=null;emit('busy',false);events.emit('toastrClose','hotw-lever-status');const id=session.value;if(id)Promise.resolve(inflight).catch(()=>{}).then(()=>lua('closeLeverEditor',id,false)).catch(()=>{})})
</script>
