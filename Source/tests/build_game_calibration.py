from pathlib import Path
import zipfile
root=Path(__file__).resolve().parents[2]
with zipfile.ZipFile(root/'Dist/handsonthewheels-calibration-test.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in (root/'Source/mod').rglob('*'):
        if not p.is_file(): continue
        name=p.relative_to(root/'Source/mod').as_posix(); data=p.read_bytes()
        if name=='lua/ge/extensions/hotw.lua':
            data=data.decode().replace('return M',"local test=require('hotw/gameCalibrationTest'); local update=M.onUpdate; M.onUpdate=function(dt) update(dt); test.update(dt) end; M.calibrationTestUI=test.ui; return M").encode()
        z.writestr(name,data)
    z.writestr('lua/common/hotw/gameCalibrationTest.lua',(root/'Source/tests/game_calibration.lua').read_bytes())
    z.writestr('ui/ui-vue/mods/hotw/index.js', '''import { getComponent } from '@/services/modManager/compiler'
import { useBridge } from '@/bridge'
export async function onLoad() {
 const data=await getComponent('/ui/ui-vue/mods/hotw/Calibration.vue');
 useBridge().api.engineLua('extensions.hotw.calibrationTestUI('+(!data.error && !!data.component)+')');
}
''')
print('Built calibration integration test.')
