<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div class="hotw-body hotw-feet hotw-editor-layout" :aria-busy="busy || updating">
    <div class="hotw-editor-primary">
      <p v-if="ready && !state.available" class="hotw-empty">{{t(state.message || 'Enter a vehicle to adjust your feet.')}}</p>
      <template v-else>
        <h3 class="hotw-section-title" data-hotw-section="position" tabindex="-1" :data-hotw-icon="mode==='position'?'move':'rotate'"><HotwIcon :name="mode==='position'?'move':'rotate'" /><span>{{t(mode==='position'?'Position':'Rotation')}}</span></h3>
        <div class="hotw-setting hotw-placement-card">
          <div class="hotw-edit-toggle">
            <div class="hotw-setting hotw-setting-switch" bng-nav-priority-container>
              <div class="hotw-setting-copy"><strong><HotwIcon name="edit" />{{t("Editing mode")}}</strong><span>{{t("Turn on to adjust the foot position.")}}</span></div>
              <BngSwitch :model-value="Boolean(session)" :disabled="locked || !state.available" :aria-label="t(&quot;Enable foot editing&quot;)" @update:model-value="setEditing" />
            </div>
          </div>
          <div class="hotw-setting-copy" :class="{'hotw-disabled':!canAdjust || locked}"><strong>{{t("Adjustment")}}</strong><span>{{t('Drag the grid in any direction. Use the slider for {axis}.',{axis:t((mode==='position'?'depth':'twist')==='depth'?'Depth':'Twist')})}}</span></div>
          <div class="hotw-editor" :class="{'hotw-disabled':!canAdjust || locked}" :inert="!canAdjust">
            <div class="hotw-grid-wrap">
              <HotwStickSurface ref="grid" class="hotw-grid" :disabled="!session||locked" @move="stickMove" @finish="flushSoon" :tabindex="!session || busy || sizeBusy ? -1 : 0" :aria-disabled="!session || busy || sizeBusy" role="group" :aria-label="t(&quot;Foot placement grid&quot;)" @keydown="keyDown" @pointerdown="startGrid" @pointermove="moveGrid" @pointerup="endGrid" @pointercancel="endGrid" @lostpointercapture="endGrid"><span class="hotw-point" :style="dotStyle"></span></HotwStickSurface>
              <div class="hotw-readout"><span>{{t("Horizontal")}} <b>{{t(format(vector[axes[0]]*directions[0]))}}</b></span><span>{{t("Vertical")}} <b>{{t(format(vector[axes[1]]*directions[1]))}}</b></span></div>
            </div>
            <HotwAxes :vector="vector" :axes="axes" :directions="directions" :extent="extent" :step="step" :rotation="mode==='rotation'" :disabled="!session||locked" :format="format" :label="t(&quot;Foot&quot;)" @axis="axisInput" @change="flushSoon" />
          </div>
        </div>

      </template>
    </div>
    <div class="hotw-editor-options" v-bng-ui-nav-scroll.force="Boolean($slots.tail)">
      <template v-if="!ready || state.available">
        <h3 class="hotw-section-title" data-hotw-section="setup" tabindex="-1" data-hotw-icon="settings"><HotwIcon name="settings" /><span>{{t("Setup")}}</span></h3>
        <ScaleControl scope="feet" :active="active" :disabled="busy || dragging" @busy="sizeBusy=$event" />
        <fieldset class="hotw-options" :disabled="!session || locked" :class="{'hotw-disabled':!session || locked}">
          <div class="hotw-setting" bng-nav-priority-container><div class="hotw-setting-copy"><strong><HotwIcon name="feet" />{{t("Editing foot")}}</strong><span>{{t("Select the foot you want to place.")}}</span></div><HotwSelect v-model="side" :options="footOptions" :config="selectConfig" :disabled="!session || locked" :aria-label="t(&quot;Editing foot&quot;)" /></div>
          <div class="hotw-setting" bng-nav-priority-container><div class="hotw-setting-copy"><strong><HotwIcon name="pedal" />{{t("Editing target")}}</strong><span>{{t("Choose a pedal or the foot's resting position.")}}</span></div><HotwSelect v-model="pedal" :options="pedalOptions" :config="selectConfig" :disabled="!session || locked" :aria-label="t(&quot;Editing pedal&quot;)" /></div>
          <div class="hotw-setting" bng-nav-priority-container><div class="hotw-setting-copy"><strong><HotwIcon name="move" />{{t("Edit mode")}}</strong><span>{{t("Move or rotate the selected foot.")}}</span></div><HotwSelect v-model="mode" :options="modeOptions" :config="selectConfig" :disabled="!session || locked" :aria-label="t(&quot;Foot edit mode&quot;)" /></div>
          <div class="hotw-setting hotw-setting-switch" bng-nav-priority-container><div class="hotw-setting-copy"><strong><HotwIcon name="fine" />{{t("Fine adjustment")}}</strong><span>{{t("Use smaller movement steps.")}}</span></div><BngSwitch v-model="fine" :disabled="!session || locked" :aria-label="t(&quot;Fine foot adjustment&quot;)" /></div>
        </fieldset>
      </template>
      <slot name="tail" />
    </div>

    <Teleport v-if="session" :to="footerTarget" :disabled="!footerTarget"><div v-show="active" class="hotw-actions">
        <TargetPicker v-if="active" :kind="pedal" :editor="session" :disabled="locked" @busy="targetBusy=$event" @error="error" />
        <BngButton class="hotw-reset" :accent="ACCENTS.outlined" :disabled="locked || !canAdjust" @click="reset"><HotwIcon name="reset" /> {{t("Reset this foot")}}</BngButton>
        <footer class="hotw-footer"><BngButton :accent="ACCENTS.secondary" :disabled="locked" @click="close(false)"><HotwIcon name="close" /> {{t("Cancel")}}</BngButton><BngButton :accent="ACCENTS.main" :disabled="locked" @click="close(true)"><HotwIcon name="check" /> {{t("Save")}}</BngButton></footer>
      </div></Teleport>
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
import ScaleControl from './ScaleControl.vue'
import TargetPicker from './TargetPicker.vue'
import {BngButton,BngSwitch,ACCENTS} from '@/common/components/base'

const emit=defineEmits(['busy','selection','editing'])
const props=defineProps({active:Boolean,footerTarget:Object,confirmReset:Function})
const {events}=useBridge()
const state=ref({available:false}),draft=ref({}),session=ref(null)
const ready=ref(false)
const side=ref('L'),rightPedal=ref('throttle'),mode=ref('position'),fine=ref(false),grid=ref(null)
const pedal=computed({get:()=>side.value==='L'?'clutch':rightPedal.value,set:value=>{if(value==='clutch')side.value='L';else{side.value='R';rightPedal.value=value}}})
const footOptions=[{label:'Left foot',value:'L'},{label:'Right foot',value:'R'}]
const missingLabels={clutch:'Clutch',throttle:'Accelerator',brake:'Brake'}
const pedalOptions=computed(()=>(side.value==='L'?['clutch']:['throttle','brake']).map(value=>
  state.value.pedals?.find(p=>p.value===value) || {value,label:missingLabels[value]}))
const canAdjust=computed(()=>Boolean(session.value && draft.value[pedal.value]))
const busy=ref(false),updating=ref(false),dragging=ref(false),sizeBusy=ref(false),targetBusy=ref(false)
const locked=computed(()=>busy.value || dragging.value || sizeBusy.value || targetBusy.value)
const selectConfig={label:p=>p?.label || '',value:p=>p?.value}
const modeOptions=[{label:'Move',value:'position'},{label:'Rotate',value:'rotation'}]
// Display cabin axes for every pedal; preserve the saved prop-local values.
const identity=[1,0,0,0,1,0,0,0,1]
const editorBasis=computed(()=>state.value.pedals?.find(p=>p.value===pedal.value)?.editorBasis || identity)
function transpose(a){return [a[0],a[3],a[6],a[1],a[4],a[7],a[2],a[5],a[8]]}
function multiply(a,b){return Array.from({length:9},(_,n)=>{const r=Math.floor(n/3)*3,c=n%3;return a[r]*b[c]+a[r+1]*b[c+3]+a[r+2]*b[c+6]})}
function apply(a,v){return [0,3,6].map(r=>a[r]*v[0]+a[r+1]*v[1]+a[r+2]*v[2])}
function eulerMatrix(v){const [a,b,c]=v.map(n=>n*Math.PI/180),sa=Math.sin(a),ca=Math.cos(a),sb=Math.sin(b),cb=Math.cos(b),sc=Math.sin(c),cc=Math.cos(c);return [cc*cb,cc*sb*sa-sc*ca,cc*sb*ca+sc*sa,sc*cb,sc*sb*sa+cc*ca,sc*sb*ca-cc*sa,-sb,cb*sa,cb*ca]}
function matrixEuler(r){const sine=Math.max(-1,Math.min(1,-r[6])),b=1-Math.abs(sine)<1e-12?Math.sign(sine)*Math.PI/2:Math.asin(sine),stable=Math.abs(Math.cos(b))>1e-7;return [stable?Math.atan2(r[7],r[8]):0,b,stable?Math.atan2(r[3],r[0]):Math.atan2(-r[1],r[4])].map(n=>n*180/Math.PI)}
function changeFrame(v,field,frame){return field==='position'?apply(frame,v):matrixEuler(multiply(multiply(frame,eulerMatrix(v)),transpose(frame)))}
const vector=computed(()=>changeFrame(draft.value[pedal.value]?.[mode.value] || [0,0,0],mode.value,editorBasis.value))
const axes=computed(()=>mode.value==='position'?[0,2,1]:[2,0,1])
const directions=computed(()=>mode.value==='position'?[-1,1,-1]:[1,1,-1])
const extent=computed(()=>mode.value==='position'?.5:180)
const step=computed(()=>(mode.value==='position'?.005:2)*(fine.value?.2:1))
const dotStyle=computed(()=>({left:(50+vector.value[axes.value[0]]/extent.value*46*directions.value[0])+'%',top:(50-vector.value[axes.value[1]]/extent.value*46*directions.value[1])+'%'}))
const copy=value=>JSON.parse(JSON.stringify(value)),clamp=(n,max)=>Math.max(-max,Math.min(max,n))
const format=n=>(n>=0?'+':'')+(n*(mode.value==='position'?100:1)).toFixed(mode.value==='position'?1:0)+(mode.value==='position'?' cm':'\u00b0')
let disposed=false,timer=null,frame=null,pending=null,inflight=null,revision=0,gesture=null,previewError=null

const lua=inject('hotwMenuRequest')()
function check(data){if(!data || data.success===false)throw Error(data?.message || 'Please try again.');return data}
function notify(text,type='info'){if(!disposed)events.emit('toastrMsg',{label:'hotw-feet-status',type,title:'Hands on the Wheel: '+t({success:'Success',warning:'Warning',info:'Status',error:'Error'}[type]||'Status'),msg:t(text),config:{timeOut:type==='error'?10000:3000,closeButton:true}})}
function error(e){notify(e.message || String(e),'error')}
function accept(data){check(data);if(disposed)return;ready.value=true;state.value=data;if(data.values)draft.value=copy(data.values)}
function setVector(values,selected=pedal.value,field=mode.value,frame=editorBasis.value){if(!draft.value[selected])return;draft.value[selected][field]=changeFrame(values,field,transpose(frame)).map(n=>clamp(n,field==='position'?.5:180));schedule()}
watch(locked,value=>emit('busy',value))
watch(session,value=>emit('editing',Boolean(value)))
async function open(){if(disposed || locked.value)return;busy.value=true;try{const data=check(await lua('openFootEditor'));if(disposed){if(data.session)await lua('closeFootEditor',data.session,false);return}if(!data.session)throw Error(data.message || 'Could not start foot editing.');accept(data);session.value=data.session;previewError=null;if(pedal.value!==data.selected)schedule();notify('Foot editing is ready.')}catch(e){error(e)}finally{if(!disposed)busy.value=false}}
function setEditing(enabled){if(enabled)open();else notify('Save or cancel your changes before leaving editing mode.','warning')}
function queue(){if(frame===null && !disposed)frame=requestAnimationFrame(()=>{frame=null;pump()})}
function schedule(){if(!session.value || disposed)return;pending={id:session.value,values:copy(draft.value),pedal:pedal.value,revision:++revision};queue()}
function pump(){
  if(disposed || inflight || !pending)return
  const item=pending;pending=null;updating.value=true
  const run=lua('previewFootEditor',item.id,item.values,item.pedal).then(check).then(data=>{previewError=null;if(!disposed && session.value===item.id && revision===item.revision)accept(data)}).catch(e=>{previewError=e;error(e)}).finally(()=>{if(inflight===run)inflight=null;if(!disposed){updating.value=false;if(pending)queue()}})
  inflight=run
}
async function flush(){if(frame!==null){cancelAnimationFrame(frame);frame=null}pump();while(inflight){await inflight;if(pending)pump()}if(previewError)throw previewError}
function flushSoon(){flush().catch(()=>{})}
function dropPending(){pending=null;if(frame!==null){cancelAnimationFrame(frame);frame=null}}
async function close(save){if(disposed || locked.value || !session.value)return;busy.value=true;const id=session.value;try{if(save)await flush();else{dropPending();if(inflight)await inflight}if(disposed)return;const data=check(await lua('closeFootEditor',id,save));session.value=null;accept(data);notify(save?'Foot configuration saved.':'Changes discarded.',save?'success':'info')}catch(e){error(e)}finally{if(!disposed)busy.value=false}}
async function reset(){if(disposed || locked.value || !session.value)return;const id=session.value,selected=pedal.value;if(!props.confirmReset||!await props.confirmReset('this foot')||disposed||session.value!==id||pedal.value!==selected)return;busy.value=true;dropPending();try{if(inflight)await inflight;if(disposed)return;accept(await lua('resetFootEditor',session.value,pedal.value));previewError=null;notify('Default foot placement restored. Save to keep this change.')}catch(e){error(e)}finally{if(!disposed)busy.value=false}}
watch(pedal,value=>{emit('selection',value);if(session.value && !busy.value)schedule()},{immediate:true})
// Keep the component/data warm between tabs, but discard its editor lease.
watch(()=>props.active,async active=>{if(active || !session.value)return;busy.value=true;dropPending();const id=session.value;try{if(inflight)await inflight;if(!disposed){accept(await lua('closeFootEditor',id,false));session.value=null}}catch(e){error(e)}finally{if(!disposed)busy.value=false}})
function startGrid(e){if(disposed || busy.value || sizeBusy.value || !session.value || e.button!==0)return;e.preventDefault();grid.value.focus();grid.value.setPointerCapture(e.pointerId);gesture={id:e.pointerId,rect:grid.value.getBoundingClientRect(),base:[...vector.value],frame:[...editorBasis.value],x:e.clientX,y:e.clientY,axes:[...axes.value],directions:[...directions.value],pedal:pedal.value,mode:mode.value,extent:extent.value,fine:fine.value};dragging.value=true;moveGrid(e)}
function moveGrid(e){const g=gesture;if(!g || g.id!==e.pointerId)return;const values=[...g.base],sx=g.rect.width*.46,sy=g.rect.height*.46;values[g.axes[0]]=clamp(g.fine?g.base[g.axes[0]]+(e.clientX-g.x)/sx*g.extent*.2*g.directions[0]:(e.clientX-g.rect.left-g.rect.width/2)/sx*g.extent*g.directions[0],g.extent);values[g.axes[1]]=clamp(g.fine?g.base[g.axes[1]]-(e.clientY-g.y)/sy*g.extent*.2*g.directions[1]:-(e.clientY-g.rect.top-g.rect.height/2)/sy*g.extent*g.directions[1],g.extent);setVector(values,g.pedal,g.mode,g.frame)}
function endGrid(e){if(!gesture || (e && e.pointerId!==gesture.id))return;gesture=null;dragging.value=false;flushSoon()}
function stickMove(x,y){if(disposed||locked.value||!session.value)return;const values=[...vector.value],amount=extent.value*(fine.value?.2:1);for(const [axis,delta]of [[0,x],[1,y]])values[axes.value[axis]]=clamp(values[axes.value[axis]]+delta*amount*directions.value[axis],extent.value);setVector(values)}
function axisInput(axis,value){if(disposed||locked.value||!session.value)return;const values=[...vector.value];values[axes.value[axis]]=clamp(value*directions.value[axis],extent.value);setVector(values)}
function keyDown(e){const keys={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[1,1],ArrowDown:[1,-1]};if(!keys[e.key] || busy.value || sizeBusy.value || !session.value)return;e.preventDefault();e.stopPropagation();const [component,direction]=keys[e.key],values=[...vector.value];values[axes.value[component]]=clamp(values[axes.value[component]]+direction*step.value*directions.value[component],extent.value);setVector(values)}
async function refresh(){if(disposed || busy.value || updating.value || pending || gesture)return;try{const data=check(await lua('getPedalSettings'));if(disposed)return;if(data.key!==state.value.key || data.available!==state.value.available){const id=session.value;session.value=null;dropPending();accept(data);if(id)await lua('closeFootEditor',id,false)}else if(!session.value)accept(data);else state.value={...state.value,pedals:data.pedals}}catch(e){error(e)}}
onMounted(()=>{refresh();timer=setInterval(refresh,1000)})
onBeforeUnmount(()=>{disposed=true;clearInterval(timer);dropPending();gesture=null;emit('busy',false);events.emit('toastrClose','hotw-feet-status');const id=session.value;if(id)Promise.resolve(inflight).catch(()=>{}).then(()=>lua('closeFootEditor',id,false)).catch(()=>{})})
</script>
