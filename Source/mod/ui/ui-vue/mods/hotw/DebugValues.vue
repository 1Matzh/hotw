<!--
Hands on the Wheel (HOTW)
Copyright (c) 2026 1Matzh. All rights reserved.
Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
-->
<template>
  <div class="hotw-debug-values" :aria-label="t(&quot;Current mod values&quot;)">
    <p v-if="error" role="status">{{t(error)}}</p>
    <section v-for="group in groups" :key="group.title" class="hotw-value-group">
      <h4>{{t(group.title)}}</h4>
      <dl><template v-for="row in group.rows" :key="row[0]"><dt>{{t(row[0])}}</dt><dd>{{t(row[1])}}</dd></template></dl>
    </section>
  </div>
</template>

<script setup>
import {t} from './i18n.js'
import {ref,computed,onMounted,onBeforeUnmount} from 'vue'
import {useBridge} from '@/bridge'
const {api}=useBridge(),snapshot=ref(null),error=ref('')
let timer,disposed=false,busy=false
async function refresh(){
  if(disposed||busy)return
  busy=true
  try{
    const data=await new Promise((resolve,reject)=>{try{api.engineLua('extensions.hotw.getDebugValues()',resolve)}catch(e){reject(e)}})
    if(!disposed){if(!data?.success)throw new Error(data?.error||'Values unavailable.');snapshot.value=data;error.value=''}
  }catch(e){if(!disposed)error.value=e.message||'Values unavailable.'}finally{busy=false}
}
const yes=value=>value?'On':'Off'
const vector=(v,rotation=false)=>Array.isArray(v)?v.map(n=>`${(Number(n)*(rotation?1:100)).toFixed(rotation?1:2)}${rotation?'°':' cm'}`).join(' / '):'—'
const groups=computed(()=>{
  const s=snapshot.value;if(!s)return []
  const out=[],add=(title,rows)=>out.push({title,rows}),pair=(rows,label,v)=>{
    if(!v)return
    rows.push([t('Position: {label}',{label:t(label)}),vector(v.position)],[t('Rotation: {label}',{label:t(label)}),vector(v.rotation,true)])
  }
  const wheel=s.wheel||{},arms=wheel.values?.arms,body=[]
  pair(body,'Body',arms)
  if(arms)body.push(['Natural elbows',yes(arms.natural)],['Elbow bend',`${(arms.bend*100).toFixed(1)} cm`],['Elbow width',`${(arms.elbowWidth*100).toFixed(1)} cm`])
  const sizes=s.sizes?.values||{}
  add('Body',[['Vehicle',wheel.vehicleKey||'—'],['Size',`${Math.round((sizes.body||1)*100)}%`],...body])
  const hands=[['Steering wheel',wheel.key||'—'],['Size',`${Math.round((sizes.hands||1)*100)}%`]]
  pair(hands,'Left hand',wheel.values?.L);pair(hands,'Right hand',wheel.values?.R);add('Steering wheel',hands)
  for(const [key,title,gesture] of [['lever','Gear lever',s.shift],['handbrake','Handbrake',s.handbrakeGesture]]){
    const control=s[key]||{},grip=control.values?.[key]
    const rows=[[title,control.key||'Not found'],['Hand',control.side==='L'?'Left':control.side==='R'?'Right':'—']]
    pair(rows,'Grip',grip)
    if(grip)rows.push(['Grip pitch / twist / yaw',vector(grip.gripRotation||[0,0,0],true)])
    rows.push(['Gesture',gesture?.stage||'Idle'],['Contact weight',`${Math.round((gesture?.weight||0)*100)}%`]);add(title,rows)
  }
  const feet=s.feet||{},pedals=[['Foot size',`${Math.round((sizes.feet||1)*100)}%`]]
  for(const pedal of feet.pedals||[]){const label=pedal.resting?(pedal.value==='clutch'?'Left resting foot':'Right resting foot'):pedal.label;pedals.push([label,pedal.mesh||'Not found']);pair(pedals,label,feet.values?.[pedal.value])}
  add('Pedals',pedals.length?pedals:[['Pedals','Not found']])
  const character=s.character||{},colors=s.colors||{},appearance=[['Character',character.name||character.id||'—'],['Author',character.author||'—']]
  for(const [key,label]of [['clothing','Clothing & accessories'],['skin','Skin & hair']]){
    const c=colors[key];if(c)appearance.push([label,`Hue ${Number(c.hue||0).toFixed(1)}° / Strength ${Number(c.strength||0).toFixed(2)} / Brightness ${Number(c.lightness||0).toFixed(2)}`])
  }
  add('Character',appearance)
  const settings=s.interface||{},visibility=settings.visibility||{},flags=[]
  for(const [key,label]of [['enabled','Mod'],['motionBlurMask','Motion blur mask'],['limitLimbStretch','Limit limb stretching']])flags.push([label,yes(settings.general?.[key])])
  for(const [key,label]of [['hands','Hands'],['arms','Arms'],['body','Body'],['upperBody','Upper body'],['lowerBody','Lower body'],['head','Head']])flags.push([label,yes(visibility[key])])
  const animation=settings.animation||{}
  for(const [key,label]of [['eyes','Eye animation'],['headStraight','Look straight ahead'],['headMovement','Head follows camera'],['steering','Steering animation'],['pedals','Pedal animation'],['shifting','Gear shift animation'],['handbrake','Handbrake animation']])flags.push([label,yes(animation[key])])
  flags.push(['Head tilt',`${animation.headTilt||0}°`],['Leg extension',`${Math.round((animation.legExtension||0)*100)}%`])
  for(const [key,label]of [['enabled','Debug'],['skeleton','IK skeleton'],['targets','Hand targets'],['values','Technical values'],['wheel','Wheel reference'],['mask','Mask overlay']])flags.push([label,yes(settings.debug?.[key])])
  add('Options',flags)
  const mask=s.motionBlur||{}
  add('Motion blur mask',[['Active',yes(mask.active)],['Overlay',yes(mask.overlay)],['Actors',String(mask.actors||0)],['Live pose bounds',yes(mask.livePose)],['Ground cutoff',yes(mask.ground)],['Edge feather',`${mask.feather||0} px`],['Edge expansion',`${mask.expansion||0} px`],['Error',mask.error||'None']])
  return out
})
onMounted(()=>{refresh();timer=setInterval(refresh,1000)})
onBeforeUnmount(()=>{disposed=true;clearInterval(timer)})
</script>

<style scoped>
.hotw-debug-values{display:flex;flex-direction:column;gap:12px}
.hotw-value-group{background:var(--field);border:1px solid var(--border);border-radius:7px;padding:14px}
h4{margin:0 0 12px;color:#f2f2f2;font:700 14px var(--fnt-defs,'Noto Sans')}
dl{display:grid;grid-template-columns:minmax(100px,1fr) minmax(0,2fr);gap:8px 14px;margin:0;font:11px/1.55 var(--fnt-mono,monospace)}
dt{color:var(--muted)}dd{margin:0;text-align:right;color:#f2f2f2;overflow-wrap:anywhere}
p{color:var(--muted)}
</style>
