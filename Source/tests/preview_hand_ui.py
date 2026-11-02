# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Local UI fixture: actual component + game-supplied Vue, mocked Lua transport."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json,re
root=Path(__file__).resolve().parents[1]
mod=root/'mod/ui/ui-vue/mods/hotw'
vue=Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/ui/lib/ext/vue3/vue.global.js')
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  path=self.path.split('?')[0]
  if path=='/vue.js': data=vue.read_bytes(); mime='text/javascript'
  elif path.startswith('/ui/ui-vue/mods/hotw/icons/'):
   data=(mod/'icons'/Path(path).name).read_bytes(); mime='image/svg+xml'
  elif path.startswith('/ui/ui-vue/mods/hotw/assets/'):
   asset=(mod/'assets'/path.split('/assets/',1)[1]).resolve()
   if not asset.is_relative_to((mod/'assets').resolve()):self.send_error(404);return
   data=asset.read_bytes(); mime='image/png'
  elif path=='/reference': data=(root/'references/hand-placement.html').read_bytes(); mime='text/html'
  else:
   s=(mod/'CalibrationMain.vue').read_text(encoding='utf-8')
   template=s.split('<script setup>',1)[0].split('<template>',1)[1].rsplit('</template>',1)[0]
   script=s.split('<script setup>')[1].split('</script>')[0]
   script=re.sub(r'^import .*$', '', script, flags=re.M)
   css=':root{--fnt-defs: "Segoe UI",sans-serif;}\n'+s.split('<style>')[1].split('</style>')[0]
   names='state draft session message side mode fine grid panel tab tabs feetBusy FeetCalibration characterBusy CharacterPanel pedalStatus armMode armFine interfaceSettings actionBusy updating dragging locked activeScope activeMode activeFine activeAxes activeDirections activeExtent activeStep activeVector depthControlValue dotStyle format vectorText ACCENTS BngButton HotwIcon HotwSelect BngSwitch SettingRow handOptions modeOptions selectConfig copySupport supportBusy open setEditing interfaceChanged armOptionChanged startGrid moveGrid endGrid depthInput keyDown reset save cancel flushSoon bendDraft bendPending bendInput applyBend widthDraft widthPending widthInput applyWidth'
   fixture=(root/'tests/hand_ui_fixture.js').read_text()
   stubs='''
const ACCENTS={main:'main',secondary:'secondary',outlined:'outlined'};
const BngButton={props:['accent','disabled'],emits:['click'],template:'<button :disabled="disabled" @click="$emit(\\'click\\',$event)"><slot/></button>'};
const BngSelect={props:['modelValue','options','config','disabled'],emits:['update:modelValue'],template:'<select :disabled="disabled" :value="modelValue" @change="$emit(\\'update:modelValue\\',$event.target.value)"><option v-for="option in options" :value="config.value(option)">{{config.label(option)}}</option></select>'};
const BngSwitch={props:['modelValue','disabled'],emits:['update:modelValue'],template:'<input type="checkbox" :disabled="disabled" :checked="modelValue" @change="$emit(\\'update:modelValue\\',$event.target.checked)">'};
'''
   icon=(mod/'HotwIcon.vue').read_text(encoding='utf-8')
   icon_template=icon.split('<template>',1)[1].split('</template>',1)[0]
   icon_paths=icon.split('const paths=',1)[1].split('</script>',1)[0]
   stubs+='\nconst HotwIcon={props:{name:{type:String,default:"move"}},template:'+json.dumps(icon_template)+',setup(){const paths='+icon_paths+';return {paths}}};const HotwSelect=BngSelect;\n'
   css+='\n'+icon.split('<style scoped>',1)[1].split('</style>',1)[0]
   feet=(mod/'FeetCalibration.vue').read_text(encoding='utf-8')
   feet_template=feet.split('<script setup>',1)[0].split('<template>',1)[1].rsplit('</template>',1)[0]
   feet_script=re.sub(r'^import .*$', '', feet.split('<script setup>')[1].split('</script>')[0],flags=re.M)
   feet_script=feet_script.replace("const emit=defineEmits(['busy','selection'])",'const emit=context.emit').replace('const props=defineProps({active:Boolean})','const props=Vue.reactive(properties)')
   feet_names='state ready draft session side footOptions pedalOptions pedal mode fine grid busy updating dragging locked selectConfig modeOptions vector axes directions extent step dotStyle format ACCENTS setEditing keyDown startGrid moveGrid endGrid depthInput flushSoon reset close'
   stubs+='\nconst FeetCalibration={template:'+json.dumps(feet_template)+",emits:['busy','selection'],props:['active'],components:{BngButton,HotwIcon,HotwSelect,BngSwitch},setup(properties,context){const {ref,computed,watch,onMounted,onBeforeUnmount}=Vue;"+feet_script+';return {'+','.join(feet_names.split())+'}}};\n'
   wheel=(mod/'ColorWheel.vue').read_text(encoding='utf-8')
   wheel_template=wheel.split('<template>',1)[1].split('</template>',1)[0]
   wheel_script=re.sub(r'^import .*$', '',wheel.split('<script setup>')[1].split('</script>')[0],flags=re.M)
   wheel_script=re.sub(r'const props=defineProps\([^\n]+\)', 'const props=Vue.reactive(properties)',wheel_script)
   wheel_script=wheel_script.replace("const emit=defineEmits(['update:modelValue'])",'const emit=context.emit')
   stubs+='\nconst ColorWheel={template:'+json.dumps(wheel_template)+",props:['modelValue','disabled','label','id'],emits:['update:modelValue'],setup(properties,context){const {computed}=Vue;"+wheel_script+';return {props,update,dot,swatch,start,move,end,key}}};\n'
   css+='\n'+wheel.split('<style>')[1].split('</style>')[0]
   colors=(mod/'CharacterColors.vue').read_text(encoding='utf-8')
   colors_template=colors.split('<template>',1)[1].rsplit('</template>',1)[0]
   colors_script=re.sub(r'^import .*$', '',colors.split('<script setup>')[1].split('</script>')[0],flags=re.M)
   colors_script=colors_script.replace('const props=defineProps({character:String,disabled:Boolean})','const props=Vue.reactive(properties)').replace("const emit=defineEmits(['busy'])",'const emit=context.emit')
   stubs+='\nconst CharacterColors={template:'+json.dumps(colors_template)+",props:['character','disabled'],emits:['busy'],components:{BngButton,HotwIcon,ColorWheel},setup(properties,context){const {ref,watch,onMounted,onBeforeUnmount}=Vue;"+colors_script+';return {groups,draft,saved,available,working,failed,changed,original,reset,apply,load,ACCENTS}}};\n'
   css+='\n'+colors.split('<style>')[1].split('</style>')[0]
   character=(mod/'CharacterPanel.vue').read_text(encoding='utf-8')
   character_template=character.split('<script setup>',1)[0].split('<template>',1)[1].rsplit('</template>',1)[0]
   character_script=re.sub(r'^import .*$', '',character.split('<script setup>')[1].split('</script>')[0],flags=re.M)
   character_script=character_script.replace("const emit=defineEmits(['busy'])",'const emit=context.emit').replace('const props=defineProps({disabled:Boolean})','const props=Vue.reactive(properties)')
   css+='\n'+character.split('<style>')[1].split('</style>')[0]
   stubs+='\nconst CharacterPanel={template:'+json.dumps(character_template)+",emits:['busy'],props:['disabled'],components:{BngButton,HotwIcon,CharacterColors},setup(properties,context){const {ref,onMounted,onBeforeUnmount,nextTick}=Vue;"+character_script+';return {characters,selected,busy,colorBusy,failed,ACCENTS,select,load,setColorBusy}}};\n'
   stubs+='\nconst fixtureCharacterCatalog='+json.dumps(json.loads((root/'mod/hotw/characters.json').read_text())['characters'])+';\n'
   body='<html><head><meta charset="utf-8"><style>body{margin:0;background:#0b0e12;color:white;font-family:Segoe UI}#host{width:440px;margin:16px}.fixture-bng-icon{display:inline-block;margin-right:7px;color:#f60}select{padding:7px;background:#14171b;color:white}#results{position:fixed;left:480px;top:30px;white-space:pre-wrap;font:14px monospace;max-width:600px}'+css+'</style></head><body><div id="host"></div><pre id="results">UI fixture ready</pre><button id="run-tests" style="position:fixed;left:480px;top:150px">Run interaction tests</button><script src="/vue.js"></script><script>'+stubs+fixture+'\nconst Component={template:'+json.dumps(template)+',components:{BngButton,HotwIcon,HotwSelect,BngSwitch},setup(){const {ref,computed,watch,onMounted,onBeforeUnmount}=Vue;'+script+';return {'+','.join(names.split())+'}}}; mount(); document.querySelector("#run-tests").addEventListener("click",()=>runTests().catch(console.error));</script></body></html>'
   body=body.replace('const {ref,computed,watch,onMounted,onBeforeUnmount}=Vue;', 'const {ref,computed,watch,onMounted,onBeforeUnmount,defineComponent,h,nextTick}=Vue;')
   # The production SFC compiler registers setup components; this runtime
   # fixture explicitly registers the row component returned by setup().
   body=body.replace('mount(); document.querySelector', "const rawSetup=Component.setup;Component.setup=function(){const result=rawSetup();Component.components.SettingRow=result.SettingRow;Component.components.CharacterPanel=CharacterPanel;return result}; mount(); document.querySelector")
   data=body.encode(); mime='text/html'
  self.send_response(200); self.send_header('Content-Type',mime+'; charset=utf-8'); self.end_headers();self.wfile.write(data)
 def log_message(self,*a):pass
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('--port',type=int,default=4178)
 ThreadingHTTPServer(('127.0.0.1',parser.parse_args().port),Handler).serve_forever()
