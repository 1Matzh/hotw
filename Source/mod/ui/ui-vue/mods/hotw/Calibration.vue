<template>
  <section class="hotw-panel">
    <header class="hotw-header">
      <h2>Hand Placement</h2>
      <p>Adjust how the driver's hands sit on the steering wheel.</p>
    </header>
    <p v-show="!state.available" class="hotw-empty">{{ message || 'Enter a vehicle to get started.' }}</p>
    <div v-show="state.available" class="hotw-body">
      <div class="hotw-section-title"><span>Hand setup</span></div>
      <fieldset class="hotw-options" :disabled="locked || !session">
        <div class="hotw-setting">
          <div class="hotw-setting-copy"><strong><BngIcon :type="icons.steeringWheelCommon" />Editing hand</strong><span>Select the hand you want to place.</span></div>
          <BngSelect v-model="side" :options="handOptions" :config="selectConfig" aria-label="Editing hand" />
        </div>
        <div class="hotw-setting">
          <div class="hotw-setting-copy"><strong><BngIcon :type="icons.move" />Edit mode</strong><span>Move the hand or adjust its angle.</span></div>
          <BngSelect v-model="mode" :options="modeOptions" :config="selectConfig" aria-label="Edit mode" />
        </div>
        <div class="hotw-setting">
          <div class="hotw-setting-copy"><strong><BngIcon :type="icons.view" />View</strong><span>Choose the two axes shown on the grid.</span></div>
          <BngSelect v-model="plane" :options="viewOptions" :config="selectConfig" aria-label="Adjustment view" />
        </div>
        <div class="hotw-setting hotw-setting-switch">
          <div class="hotw-setting-copy"><strong><BngIcon :type="icons.adjust" />Fine adjustment</strong><span>Reduce pointer and keyboard movement for precision.</span></div>
          <BngSwitch v-model="fine" aria-label="Fine adjustment" />
        </div>
      </fieldset>
      <div class="hotw-section-title"><span>{{ mode === 'position' ? 'Hand position' : 'Hand rotation' }}</span></div>
      <div class="hotw-setting hotw-placement-card">
        <div class="hotw-setting-copy"><strong>{{ planeLabel }} adjustment</strong><span>Drag the grid in any direction. Use the side control for {{ mode === 'position' ? 'depth' : 'twist' }}.</span></div>
        <div class="hotw-editor" :class="{'hotw-disabled':!session || actionBusy}">
          <div class="hotw-grid-wrap">
            <div ref="grid" class="hotw-grid" tabindex="0" role="group" aria-label="Hand placement. Drag in any direction or use arrow keys." @keydown="keyDown" @pointerdown="startGrid" @pointermove="moveGrid" @pointerup="endGrid" @pointercancel="endGrid" @lostpointercapture="endGrid">
              <span class="hotw-point" :style="dotStyle"></span>
            </div>
            <div class="hotw-readout"><span>Horizontal <b>{{ format(vector[axes[0]]) }}</b></span><span>Vertical <b>{{ format(vector[axes[1]]) }}</b></span></div>
          </div>
          <div class="hotw-depth"><label for="hotw-depth-slider">{{mode==='position'?'Depth':'Twist'}}</label><div class="hotw-slider-wrap"><input id="hotw-depth-slider" class="hotw-slider" type="range" :min="-extent" :max="extent" :step="step" :value="depthControlValue" :disabled="!session || actionBusy || dragging" @input="depthInput" @change="flushSoon" aria-label="Depth or twist"></div><output>{{format(vector[axes[2]])}}</output></div>
        </div>
      </div>
      <div class="hotw-actions">
        <BngButton class="hotw-reset" :accent="ACCENTS.outlined" :icon-left="icons.restart" @click="reset" :disabled="locked || !session">Reset to default</BngButton>
        <footer class="hotw-footer">
          <BngButton :accent="ACCENTS.secondary" :icon-left="icons.xmark" @click="cancel" :disabled="locked || !session">Cancel</BngButton>
          <BngButton :accent="ACCENTS.main" :icon-left="icons.checkmark" @click="save" :disabled="locked || !session">Save</BngButton>
          <BngButton v-show="!session" class="hotw-reopen" :accent="ACCENTS.outlined" :icon-left="icons.adjust" @click="open" :disabled="actionBusy">Adjust again</BngButton>
        </footer>
      </div>
    </div>
    <p class="hotw-message" role="status">{{actionBusy?'Preparing hand placement...':message}}</p>
  </section>
</template>
<script setup>
import {ref,computed,watch,onMounted,onBeforeUnmount} from 'vue'
import {useBridge} from '@/bridge'
import {BngButton,BngIcon,BngSelect,BngSwitch,ACCENTS,icons} from '@/common/components/base'
const {api}=useBridge()
const selectConfig={label:option=>option.label,value:option=>option.value}
const handOptions=[{label:'Left hand',value:'L'},{label:'Right hand',value:'R'}]
const modeOptions=[{label:'Move',value:'position'},{label:'Rotate',value:'rotation'}]
const viewOptions=[{label:'Front',value:'front'},{label:'Side',value:'side'},{label:'Top',value:'top'}]
const empty=()=>({L:{position:[0,0,0],rotation:[0,0,0]},R:{position:[0,0,0],rotation:[0,0,0]}})
const copy=value=>JSON.parse(JSON.stringify(value))
const state=ref({available:false}),draft=ref(empty()),session=ref(null),message=ref('')
const side=ref('L'),mode=ref('position'),plane=ref('front'),fine=ref(false),grid=ref(null)
const actionBusy=ref(false),updating=ref(false),dragging=ref(false)
const locked=computed(()=>actionBusy.value || dragging.value)
const axes=computed(()=>(mode.value==='rotation'?{front:[2,0,1],side:[2,1,0],top:[1,0,2]}:{front:[0,2,1],side:[1,2,0],top:[0,1,2]})[plane.value])
const directions=computed(()=>(mode.value==='rotation'?{front:[-1,-1,-1],side:[-1,-1,-1],top:[1,-1,1]}:{front:[-1,1,-1],side:[-1,1,-1],top:[-1,-1,1]})[plane.value])
const planeLabel=computed(()=>viewOptions.find(option=>option.value===plane.value)?.label || 'Front')
const extent=computed(()=>mode.value==='position' ? .25 : 180)
const step=computed(()=>(mode.value==='position' ? .005 : 2)*(fine.value ? .2 : 1))
const vector=computed(()=>draft.value[side.value][mode.value])
const depthControlValue=computed(()=>vector.value[axes.value[2]]*directions.value[2])
const dotStyle=computed(()=>({left:(50+vector.value[axes.value[0]]/extent.value*46*directions.value[0])+'%',top:(50-vector.value[axes.value[1]]/extent.value*46*directions.value[1])+'%'}))
const format=n=>(n>=0?'+':'')+(n*(mode.value==='position'?100:1)).toFixed(mode.value==='position'?1:0)+(mode.value==='position'?' cm':'°')
let disposed=false,frameRequest=null,pollTimer=null,pending=null,inflight=null,revision=0,gesture=null
function lua(name,...args){const payload=JSON.stringify(args);let eq='=';while(payload.includes(']'+eq+']'))eq+='=';return new Promise((resolve,reject)=>{try{api.engineLua('(function() local a=jsonDecode(['+eq+'['+payload+']'+eq+']); return extensions.hotw.'+name+'(unpack(a)) end)()',resolve)}catch(e){reject(e)}})}
function check(data){if(!data || data.success===false)throw Error(data?.message || 'Please try again.');return data}
function accept(data){check(data);if(disposed)return;state.value=data;if(data.values)draft.value=copy(data.values);message.value=data.message || ''}
function error(e){if(!disposed)message.value=e.message || String(e)}
async function open(){if(disposed || actionBusy.value)return;actionBusy.value=true;try{const data=check(await lua('openHandEditor'));if(disposed){if(data.session)await lua('closeHandEditor',data.session,false);return}accept(data);session.value=data.session || null;if(session.value && (side.value!=='L' || mode.value!=='position'))schedule()}catch(e){error(e)}finally{if(!disposed)actionBusy.value=false}}
// Coalesce pointer events once per displayed frame. The backend request only
// scrubs native animation threads and performs no model/file rebuild.
function queuePump(){if(frameRequest!==null || disposed)return;frameRequest=requestAnimationFrame(()=>{frameRequest=null;pump()})}
function schedule(){if(disposed || !session.value)return;pending={id:session.value,values:copy(draft.value),side:side.value,mode:mode.value,revision:++revision};state.value={...state.value,origin:'Unsaved changes',dirty:true};message.value='';queuePump()}
function pump(){if(disposed || inflight || !pending)return;const item=pending;pending=null;updating.value=true;const run=(async()=>{const data=check(await lua('previewHandEditor',item.id,item.values,item.side,item.mode));if(!disposed && session.value===item.id && revision===item.revision)accept(data)})();const tracked=run.catch(error).finally(()=>{if(inflight===tracked)inflight=null;if(!disposed){updating.value=false;if(pending)queuePump()}});inflight=tracked}
async function flush(){if(frameRequest!==null){cancelAnimationFrame(frameRequest);frameRequest=null}pump();while(inflight){await inflight;if(pending)pump()}if(pending)return flush()}
function flushSoon(){flush().catch(error)}
const clamp=(n,max)=>Math.max(-max,Math.min(max,n))
function startGrid(e){if(disposed || actionBusy.value || !session.value || e.button!==0)return;e.preventDefault();grid.value.focus();grid.value.setPointerCapture(e.pointerId);const rect=grid.value.getBoundingClientRect();gesture={id:e.pointerId,rect,base:[...vector.value],x:e.clientX,y:e.clientY,axes:[...axes.value],directions:[...directions.value],side:side.value,mode:mode.value,extent:extent.value,fine:fine.value};dragging.value=true;moveGrid(e)}
function moveGrid(e){const g=gesture;if(!g || g.id!==e.pointerId)return;const values=draft.value[g.side][g.mode],sx=g.rect.width*.46,sy=g.rect.height*.46;values[g.axes[0]]=clamp(g.fine?g.base[g.axes[0]]+(e.clientX-g.x)/sx*g.extent*.2*g.directions[0]:(e.clientX-g.rect.left-g.rect.width/2)/sx*g.extent*g.directions[0],g.extent);values[g.axes[1]]=clamp(g.fine?g.base[g.axes[1]]-(e.clientY-g.y)/sy*g.extent*.2*g.directions[1]:-(e.clientY-g.rect.top-g.rect.height/2)/sy*g.extent*g.directions[1],g.extent);schedule()}
function endGrid(e){if(!gesture || (e && e.pointerId!==gesture.id))return;gesture=null;dragging.value=false;flushSoon()}
function depthInput(e){if(disposed || actionBusy.value || !session.value)return;vector.value[axes.value[2]]=clamp(Number(e.target.value)*directions.value[2],extent.value);schedule()}
function keyDown(e){const keys={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[1,1],ArrowDown:[1,-1]};if(!keys[e.key] || actionBusy.value || !session.value)return;e.preventDefault();e.stopPropagation();const [component,direction]=keys[e.key];vector.value[axes.value[component]]=clamp(vector.value[axes.value[component]]+direction*step.value*directions.value[component],extent.value);schedule()}
async function close(saveChanges){if(actionBusy.value || !session.value)return;actionBusy.value=true;const id=session.value;try{if(saveChanges)await flush();else{pending=null;if(frameRequest!==null){cancelAnimationFrame(frameRequest);frameRequest=null}if(inflight)await inflight.catch(()=>{})}if(disposed)return;accept(await lua('closeHandEditor',id,saveChanges));session.value=null}catch(e){error(e)}finally{if(!disposed)actionBusy.value=false}}
const save=()=>close(true),cancel=()=>close(false)
async function reset(){if(actionBusy.value || !session.value)return;actionBusy.value=true;pending=null;if(frameRequest!==null){cancelAnimationFrame(frameRequest);frameRequest=null}try{if(inflight)await inflight;if(disposed)return;accept(await lua('resetHandEditor',session.value))}catch(e){error(e)}finally{if(!disposed)actionBusy.value=false}}
watch([side,mode],()=>{if(session.value && !disposed)schedule()})
onMounted(()=>{open();pollTimer=setInterval(async()=>{if(disposed || actionBusy.value || updating.value || pending || gesture)return;try{const data=check(await lua('getWheelSettings'));if(disposed)return;if(data.key!==state.value.key || data.available!==state.value.available){const id=session.value;session.value=null;accept(data);if(id)await lua('closeHandEditor',id,false);if(!disposed && data.available)await open()}}catch(e){error(e)}},1000)})
onBeforeUnmount(()=>{disposed=true;if(frameRequest!==null)cancelAnimationFrame(frameRequest);clearInterval(pollTimer);pending=null;gesture=null;const id=session.value;if(id)Promise.resolve(inflight).catch(()=>{}).then(()=>lua('closeHandEditor',id,false)).catch(()=>{})})
</script>
<style scoped>
.hotw-panel{--accent:var(--bng-orange-400,#f60);--muted:var(--bng-cool-gray-300,#adb3bb);--card:rgba(39,43,51,.9);--field:var(--bng-cool-gray-900,#14171b);box-sizing:border-box;width:100%;min-width:290px;max-width:460px;color:var(--bng-off-white,#f2f2f2);font:14px/1.35 'Segoe UI',Arial,sans-serif;overflow:hidden}.hotw-panel *{box-sizing:border-box}.hotw-header{padding:5px 4px 16px}.hotw-header h2{font-size:25px;line-height:1.1;margin:0 0 7px;font-weight:750}.hotw-header p{margin:0;color:var(--muted);font-size:14px}.hotw-body{padding:0 4px}.hotw-section-title{font-size:17px;font-weight:700;margin:10px 0;padding-bottom:7px;border-bottom:1px solid var(--accent)}.hotw-options{display:flex;flex-direction:column;gap:8px;border:0;padding:0;margin:0 0 18px}.hotw-setting{background:var(--card);border-radius:4px;padding:12px 14px}.hotw-options .hotw-setting{display:grid;grid-template-columns:minmax(0,1fr) 145px;align-items:center;gap:14px}.hotw-setting-copy{min-width:0}.hotw-setting-copy strong{display:flex;align-items:center;gap:8px;font-size:15px;line-height:1.2}.hotw-setting-copy strong :deep(svg){color:var(--accent)}.hotw-setting-copy span{display:block;color:var(--muted);font-size:12px;margin-top:5px}.hotw-setting :deep(.bng-select){width:100%;--font-size:.85rem}.hotw-setting-switch :deep(.bng-switch){justify-self:end}.hotw-placement-card{padding:14px}.hotw-editor{display:grid;grid-template-columns:minmax(0,1fr) 48px;gap:14px;align-items:stretch;margin-top:14px}.hotw-grid{position:relative;aspect-ratio:1;overflow:hidden;cursor:crosshair;touch-action:none;border:1px solid var(--bng-cool-gray-500,#59616c);border-radius:3px;background-color:var(--field);background-image:linear-gradient(rgba(174,180,188,.08) 1px,transparent 1px),linear-gradient(90deg,rgba(174,180,188,.08) 1px,transparent 1px),linear-gradient(rgba(174,180,188,.2) 1px,transparent 1px),linear-gradient(90deg,rgba(174,180,188,.2) 1px,transparent 1px);background-size:10% 10%,10% 10%,50% 50%,50% 50%}.hotw-grid:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.hotw-point{position:absolute;transform:translate(-50%,-50%);width:18px;height:18px;border-radius:50%;background:var(--bng-off-white,#f2f2f2);border:3px solid var(--accent);pointer-events:none}.hotw-readout{display:flex;justify-content:space-between;gap:8px;color:var(--muted);font-size:10px;margin-top:7px}.hotw-readout b{color:var(--bng-off-white,#f2f2f2);display:block;font:11px Consolas,monospace}.hotw-depth{display:flex;flex-direction:column;align-items:center;gap:7px;min-height:0;padding-bottom:25px}.hotw-depth label{font-size:10px;text-transform:uppercase;color:var(--muted)}.hotw-slider-wrap{position:relative;flex:1;min-height:75px;width:28px;display:flex;align-items:center;justify-content:center}.hotw-slider{appearance:slider-vertical;-webkit-appearance:slider-vertical;width:25px;height:100%;position:absolute;accent-color:var(--accent);cursor:ns-resize}.hotw-depth output{font:10px Consolas,monospace;white-space:nowrap}.hotw-actions{padding-top:13px}.hotw-reset{width:100%}.hotw-footer{display:flex;flex-wrap:wrap;gap:10px;padding-top:10px}.hotw-footer>*{flex:1}.hotw-footer .hotw-reopen{flex-basis:100%}.hotw-message,.hotw-empty{padding:8px 5px 0;margin:0;color:var(--muted);font-size:11px;min-height:23px}.hotw-disabled{opacity:.5;pointer-events:none}@media(max-width:360px){.hotw-options .hotw-setting{grid-template-columns:1fr}.hotw-editor{grid-template-columns:minmax(0,1fr) 42px}}
</style>
