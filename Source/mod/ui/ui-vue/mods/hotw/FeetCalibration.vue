<template>
  <div class="hotw-body hotw-feet" :aria-busy="busy || updating">
    <p v-if="!state.available" class="hotw-empty">{{state.message || 'Enter a vehicle to adjust your feet.'}}</p>
    <template v-else>
      <h3 class="hotw-section-title"><span>{{mode==='position'?'Position':'Rotation'}}</span></h3>
      <div class="hotw-setting hotw-placement-card">
        <div class="hotw-edit-toggle">
          <div class="hotw-setting hotw-setting-switch">
            <div class="hotw-setting-copy"><strong><BngIcon :type="icons.adjust" />Editing mode</strong><span>Turn on to adjust the foot on the selected pedal.</span></div>
            <BngSwitch :model-value="Boolean(session)" :disabled="locked" aria-label="Enable foot editing" @update:model-value="setEditing" />
          </div>
        </div>
        <div class="hotw-setting-copy"><strong>Adjustment</strong><span>Drag the grid in any direction. Use the side control for {{mode==='position'?'depth':'twist'}}.</span></div>
        <div class="hotw-editor" :class="{'hotw-disabled':!session || busy}">
          <div class="hotw-grid-wrap">
            <div ref="grid" class="hotw-grid" :tabindex="!session || busy ? -1 : 0" :aria-disabled="!session || busy" role="group" aria-label="Foot placement grid" @keydown="keyDown" @pointerdown="startGrid" @pointermove="moveGrid" @pointerup="endGrid" @pointercancel="endGrid" @lostpointercapture="endGrid"><span class="hotw-point" :style="dotStyle"></span></div>
            <div class="hotw-readout"><span>Horizontal <b>{{format(vector[axes[0]])}}</b></span><span>Vertical <b>{{format(vector[axes[1]])}}</b></span></div>
          </div>
          <div class="hotw-depth"><label for="hotw-foot-depth">{{mode==='position'?'Depth':'Twist'}}</label><div class="hotw-slider-wrap"><input id="hotw-foot-depth" class="hotw-slider" type="range" :min="-extent" :max="extent" :step="step" :value="vector[axes[2]]*directions[2]" :disabled="!session || locked" aria-label="Foot depth or twist" @input="depthInput" @change="flushSoon"></div><output>{{format(vector[axes[2]])}}</output></div>
        </div>
      </div>
      <h3 class="hotw-section-title"><span>Setup</span></h3>
      <fieldset class="hotw-options" :disabled="!session || locked" :class="{'hotw-disabled':!session || locked}">
        <div class="hotw-setting"><div class="hotw-setting-copy"><strong><BngIcon :type="icons.move" />Editing foot</strong><span>Select the foot you want to place.</span></div><BngSelect v-model="side" :options="footOptions" :config="selectConfig" :disabled="!session || locked" aria-label="Editing foot" /></div>
        <div class="hotw-setting"><div class="hotw-setting-copy"><strong><BngIcon :type="icons.move" />Editing pedal</strong><span>{{side==='L'?'Place the left foot on the clutch.':'Place the right foot on the accelerator or brake.'}}</span></div><BngSelect v-model="pedal" :options="pedalOptions" :config="selectConfig" :disabled="!session || locked" aria-label="Editing pedal" /></div>
        <div class="hotw-setting"><div class="hotw-setting-copy"><strong><BngIcon :type="icons.move" />Edit mode</strong><span>Move the contact point or rotate the foot around its toe.</span></div><BngSelect v-model="mode" :options="modeOptions" :config="selectConfig" :disabled="!session || locked" aria-label="Foot edit mode" /></div>
        <div class="hotw-setting hotw-setting-switch"><div class="hotw-setting-copy"><strong><BngIcon :type="icons.adjust" />Fine adjustment</strong><span>Use smaller movement steps.</span></div><BngSwitch v-model="fine" :disabled="!session || locked" aria-label="Fine foot adjustment" /></div>
      </fieldset>
      <div v-if="session" class="hotw-actions">
        <BngButton class="hotw-reset" :accent="ACCENTS.outlined" :icon-left="icons.restart" :disabled="locked" @click="reset">Reset this pedal</BngButton>
        <footer class="hotw-footer"><BngButton :accent="ACCENTS.secondary" :icon-left="icons.xmark" :disabled="locked" @click="close(false)">Cancel</BngButton><BngButton :accent="ACCENTS.main" :icon-left="icons.checkmark" :disabled="locked" @click="close(true)">Save</BngButton></footer>
      </div>
    </template>
  </div>
</template>

<script setup>
import {ref,computed,watch,onMounted,onBeforeUnmount} from 'vue'
import {useBridge} from '@/bridge'
import {BngButton,BngIcon,BngSelect,BngSwitch,ACCENTS,icons} from '@/common/components/base'

const emit=defineEmits(['busy','selection'])
const {api,events}=useBridge()
const state=ref({available:false}),draft=ref({}),session=ref(null)
const side=ref('R'),rightPedal=ref('throttle'),mode=ref('position'),fine=ref(false),grid=ref(null)
const pedal=computed({get:()=>side.value==='L'?'clutch':rightPedal.value,set:value=>{if(value==='clutch')side.value='L';else{side.value='R';rightPedal.value=value}}})
const footOptions=computed(()=>[{label:'Right foot',value:'R'},...(state.value.pedals?.some(p=>p.value==='clutch')?[{label:'Left foot',value:'L'}]:[])])
const pedalOptions=computed(()=>state.value.pedals?.filter(p=>side.value==='L'?p.value==='clutch':p.value!=='clutch') || [])
const busy=ref(false),updating=ref(false),dragging=ref(false)
const locked=computed(()=>busy.value || dragging.value)
const selectConfig={label:p=>p.label,value:p=>p.value}
const modeOptions=[{label:'Move',value:'position'},{label:'Rotate',value:'rotation'}]
const vector=computed(()=>draft.value[pedal.value]?.[mode.value] || [0,0,0])
const axes=computed(()=>mode.value==='position'?[0,1,2]:[2,0,1])
const directions=computed(()=>mode.value==='position'?[-1,1,-1]:[-1,-1,-1])
const extent=computed(()=>mode.value==='position'?.5:180)
const step=computed(()=>(mode.value==='position'?.005:2)*(fine.value?.2:1))
const dotStyle=computed(()=>({left:(50+vector.value[axes.value[0]]/extent.value*46*directions.value[0])+'%',top:(50-vector.value[axes.value[1]]/extent.value*46*directions.value[1])+'%'}))
const copy=value=>JSON.parse(JSON.stringify(value)),clamp=(n,max)=>Math.max(-max,Math.min(max,n))
const format=n=>(n>=0?'+':'')+(n*(mode.value==='position'?100:1)).toFixed(mode.value==='position'?1:0)+(mode.value==='position'?' cm':'°')
let disposed=false,timer=null,frame=null,pending=null,inflight=null,revision=0,gesture=null,previewError=null

function lua(name,...args){const payload=JSON.stringify(args);let eq='=';while(payload.includes(']'+eq+']'))eq+='=';return new Promise((resolve,reject)=>{try{api.engineLua('(function() local a=jsonDecode(['+eq+'['+payload+']'+eq+']); return extensions.hotw.'+name+'(unpack(a)) end)()',resolve)}catch(e){reject(e)}})}
function check(data){if(!data || data.success===false)throw Error(data?.message || 'Please try again.');return data}
function notify(text,type='success'){if(!disposed)events.emit('toastrMsg',{label:'hotw-feet-status',type,title:type==='error'?'Hands on the Wheel: Warnings':'Hands on the Wheel: Status',msg:text,config:{timeOut:type==='error'?10000:3000,closeButton:true}})}
function error(e){notify(e.message || String(e),'error')}
function accept(data){check(data);if(disposed)return;state.value=data;if(data.values)draft.value=copy(data.values);if(!data.pedals?.some(p=>p.value===pedal.value))pedal.value=data.pedals?.[0]?.value || 'throttle'}
watch(locked,value=>emit('busy',value))
async function open(){if(disposed || locked.value)return;busy.value=true;try{const data=check(await lua('openFootEditor'));if(disposed){if(data.session)await lua('closeFootEditor',data.session,false);return}if(!data.session)throw Error(data.message || 'Could not start foot editing.');accept(data);session.value=data.session;previewError=null;if(pedal.value!==data.selected)schedule();notify('Foot editing is ready.')}catch(e){error(e)}finally{if(!disposed)busy.value=false}}
function setEditing(enabled){if(enabled)open();else close(false)}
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
async function close(save){if(disposed || locked.value || !session.value)return;busy.value=true;const id=session.value;try{if(save)await flush();else{dropPending();if(inflight)await inflight}if(disposed)return;const data=check(await lua('closeFootEditor',id,save));session.value=null;accept(data);notify(save?'Foot configuration saved.':'Changes discarded.')}catch(e){error(e)}finally{if(!disposed)busy.value=false}}
async function reset(){if(disposed || locked.value || !session.value)return;busy.value=true;dropPending();try{if(inflight)await inflight;if(disposed)return;accept(await lua('resetFootEditor',session.value,pedal.value));previewError=null;notify('Default foot placement restored. Save to keep this change.')}catch(e){error(e)}finally{if(!disposed)busy.value=false}}
watch(pedal,value=>{emit('selection',value);if(session.value && !busy.value)schedule()},{immediate:true})
function startGrid(e){if(disposed || busy.value || !session.value || e.button!==0)return;e.preventDefault();grid.value.focus();grid.value.setPointerCapture(e.pointerId);gesture={id:e.pointerId,rect:grid.value.getBoundingClientRect(),base:[...vector.value],x:e.clientX,y:e.clientY,axes:[...axes.value],directions:[...directions.value],pedal:pedal.value,mode:mode.value,extent:extent.value,fine:fine.value};dragging.value=true;moveGrid(e)}
function moveGrid(e){const g=gesture;if(!g || g.id!==e.pointerId)return;const values=draft.value[g.pedal][g.mode],sx=g.rect.width*.46,sy=g.rect.height*.46;values[g.axes[0]]=clamp(g.fine?g.base[g.axes[0]]+(e.clientX-g.x)/sx*g.extent*.2*g.directions[0]:(e.clientX-g.rect.left-g.rect.width/2)/sx*g.extent*g.directions[0],g.extent);values[g.axes[1]]=clamp(g.fine?g.base[g.axes[1]]-(e.clientY-g.y)/sy*g.extent*.2*g.directions[1]:-(e.clientY-g.rect.top-g.rect.height/2)/sy*g.extent*g.directions[1],g.extent);schedule()}
function endGrid(e){if(!gesture || (e && e.pointerId!==gesture.id))return;gesture=null;dragging.value=false;flushSoon()}
function depthInput(e){if(disposed || locked.value || !session.value)return;vector.value[axes.value[2]]=clamp(Number(e.target.value)*directions.value[2],extent.value);schedule()}
function keyDown(e){const keys={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[1,1],ArrowDown:[1,-1]};if(!keys[e.key] || busy.value || !session.value)return;e.preventDefault();e.stopPropagation();const [component,direction]=keys[e.key];vector.value[axes.value[component]]=clamp(vector.value[axes.value[component]]+direction*step.value*directions.value[component],extent.value);schedule()}
async function refresh(){if(disposed || busy.value || updating.value || pending || gesture)return;try{const data=check(await lua('getPedalSettings'));if(disposed)return;if(data.key!==state.value.key || data.available!==state.value.available){const id=session.value;session.value=null;dropPending();accept(data);if(id)await lua('closeFootEditor',id,false)}else if(!session.value)accept(data);else state.value={...state.value,pedals:data.pedals}}catch(e){error(e)}}
onMounted(()=>{refresh();timer=setInterval(refresh,1000)})
onBeforeUnmount(()=>{disposed=true;clearInterval(timer);dropPending();gesture=null;emit('busy',false);events.emit('toastrClose','hotw-feet-status');const id=session.value;if(id)Promise.resolve(inflight).catch(()=>{}).then(()=>lua('closeFootEditor',id,false)).catch(()=>{})})
</script>
