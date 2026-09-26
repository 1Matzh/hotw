<template>
  <section class="hotw-calibration">
    <h2>HandsOnTheWheels</h2>
    <p>Ajuste a pose com o volante reto. A correção acompanha a animação, inclusive ao soltar a pegada.</p>
    <button @click="refresh" :disabled="busy">Atualizar volante</button>
    <template v-if="state.available">
      <p><strong>{{ state.mesh }}</strong><br>{{ state.origin }}</p>
      <small>{{ state.key }}</small>
      <fieldset v-for="side in ['L','R']" :key="side" :disabled="busy">
        <legend>Mão {{ side === 'L' ? 'esquerda' : 'direita' }}</legend>
        <label v-for="(axis,i) in ['X · lateral','Y · profundidade','Z · altura']" :key="axis">
          {{ axis }} (cm)
          <input type="number" min="-25" max="25" step="0.1" v-model.number="draft[side].position[i]">
        </label>
        <label v-for="(axis,i) in ['X','Y','Z']" :key="'r'+axis">
          Rotação {{ axis }} (°)
          <input type="number" min="-90" max="90" step="1" v-model.number="draft[side].rotation[i]">
        </label>
      </fieldset>
      <p>Aplicar recalcula os ossos do clip. Feche o menu para conferir a pegada e o esterço.</p>
      <div class="hotw-actions">
        <button @click="apply(false)" :disabled="busy">Aplicar</button>
        <button @click="apply(true)" :disabled="busy">Aplicar e salvar</button>
        <button @click="restore" :disabled="busy">Restaurar padrão</button>
      </div>
      <p v-if="state.maxReachError > 0.001">Parte da animação excede o alcance do braço em {{ (state.maxReachError*100).toFixed(1) }} cm. Reduza o deslocamento.</p>
    </template>
    <p role="status">{{ busy ? 'Recalculando a animação…' : message }}</p>
  </section>
</template>
<script setup>
import { ref, onMounted } from 'vue'
import { useBridge } from '@/bridge'
const { api } = useBridge()
const state=ref({available:false}), draft=ref({}), busy=ref(false), message=ref('')
function call(code) { return new Promise(resolve => api.engineLua(code,resolve)) }
function accept(data) {
  if (!data) throw new Error('Sem resposta do mod.')
  message.value=data.message || ''
  if (data.success===false) return
  state.value=data
  if (data.values) {
    draft.value=JSON.parse(JSON.stringify(data.values))
    for (const side of ['L','R']) draft.value[side].position=draft.value[side].position.map(v=>Math.round(v*10000)/100)
  }
}
async function run(fn) { busy.value=true; try { accept(await fn()) } catch(e) { message.value=String(e.message || e) } finally { busy.value=false } }
function refresh() { return run(()=>call('extensions.hotw.getWheelSettings()')) }
function apply(save) {
  const v=JSON.parse(JSON.stringify(draft.value))
  for (const side of ['L','R']) {
    if ([...v[side].position,...v[side].rotation].some(n=>n==='' || n===null)) { message.value='Preencha todos os valores.'; return }
    v[side].position=v[side].position.map(n=>Number(n)/100)
    v[side].rotation=v[side].rotation.map(Number)
    if ([...v[side].position,...v[side].rotation].some(n=>!Number.isFinite(n))) { message.value='Preencha todos os valores.'; return }
  }
  // JSON is passed as data in a Lua long string with a delimiter absent from it.
  const payload=JSON.stringify({key:state.value.key,values:v,save})
  let eq='='; while(payload.includes(']'+eq+']')) eq+='='
  return run(()=>call(`(function() local p=jsonDecode([${eq}[${payload}]${eq}]); return extensions.hotw.applyWheelSettings(p.key,p.values,p.save) end)()`))
}
function restore() {
  const payload=JSON.stringify(state.value.key); let eq='='; while(payload.includes(']'+eq+']')) eq+='='
  return run(()=>call(`extensions.hotw.restoreWheelSettings(jsonDecode([${eq}[${payload}]${eq}]))`))
}
onMounted(refresh)
</script>
<style scoped>
.hotw-calibration { padding:1.2rem; color:#fff; overflow:auto; max-height:75vh; background:#202329; }
.hotw-calibration p { line-height:1.4; }
fieldset { margin:1rem 0; display:grid; grid-template-columns:1fr 1fr; gap:.7rem; border:1px solid #626976; }
label { display:flex; flex-direction:column; gap:.3rem; }
input { color:#fff; background:#11151b; border:1px solid #87909f; padding:.5rem; width:8rem; }
button { cursor:pointer; padding:.65rem; margin:.25rem; color:#fff; background:#465364; border:1px solid #8593a4; }
button:disabled { opacity:.5; } small { overflow-wrap:anywhere; }
</style>
