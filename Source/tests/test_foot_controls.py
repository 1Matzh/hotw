# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Actual Vue controls against independent cabin-space position/rotation oracles."""
from pathlib import Path
import json, subprocess, sys
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute("package.path=.....'/?.lua;'..package.path", str(root / 'mod/lua/common').replace('\\', '/'))
module = lua.eval("require('hotw/pedalTargets')")

def rotation(v):
    a, b, c = np.deg2rad(v)
    x = np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
    y = np.array([[np.cos(b),0,np.sin(b)],[0,1,0],[-np.sin(b),0,np.cos(b)]])
    z = np.array([[np.cos(c),-np.sin(c),0],[np.sin(c),np.cos(c),0],[0,0,1]])
    return z @ y @ x

def table(v):
    return lua.table_from(v)

cases = []
for angles in ([0,0,0], [0,0,180], [0,90,0], [90,0,0], [18,-27,43], [-75,12,130]):
    prop = rotation(angles)
    # Same native contact-frame construction as runtime, including an
    # inverted right pad and a left pad whose horizontal/depth axes swap.
    contact = lua.table_from({'position':table([0,0,0]), 'normal':table([0,1,0]), 'forward':table([0,0,1])})
    p = lua.table_from({'cabinAxes':table(prop.flatten().tolist())})
    frame = np.array(list(module.editorBasis(p, contact).values())).reshape(3,3)
    np.testing.assert_allclose(frame, prop @ np.array([[-1,0,0],[0,0,1],[0,1,0]]), atol=1e-12)
    for pose in ([0,0,0], [13,-19,24], [0,90,170], [23,-90,-12], [179,44,-151]):
        cases.append({'frame':frame.flatten().tolist(), 'position':[.04,-.03,.02], 'rotation':list(pose)})

vue = (root / 'mod/ui/ui-vue/mods/hotw/FeetCalibration.vue').read_text(encoding='utf-8')
helpers = vue[vue.index('function transpose('):vue.index('const vector=computed(')]
functions = '\n'.join(next(line for line in vue.splitlines() if line.startswith('function '+name+'(')) for name in ('setVector','keyDown','depthInput','moveGrid'))
mapping = '\n'.join(next(line for line in vue.splitlines() if line.startswith('const '+name+'=computed(')) for name in ('axes','directions'))
code = helpers + '''
const results=[],clamp=(n,max)=>Math.max(-max,Math.min(max,n));
const busy={value:false},locked={value:false},session={value:1},disposed=false;
const pedal={value:'clutch'},mode={value:'position'},step={value:.005},extent={value:.5};
const computed=getter=>({get value(){return getter()}}),draft={value:{clutch:{}}},editorBasis={value:null};
let gesture=null;
const vector={get value(){return changeFrame(draft.value.clutch[mode.value],mode.value,editorBasis.value)}};
function schedule(){}
''' + mapping + '\n' + functions + '\nconst cases=' + json.dumps(cases) + ''';
for(const c of cases){
  editorBasis.value=c.frame;
  const out={roundTrips:{},keys:{},drag:{},depth:{}};
  for(const field of ['position','rotation']){
    const v=c[field];
    out.roundTrips[field]=changeFrame(changeFrame(v,field,c.frame),field,transpose(c.frame));
    mode.value=field;step.value=field==='position'?.005:2;extent.value=field==='position'?.5:180;
    for(const key of ['ArrowRight','ArrowLeft','ArrowUp','ArrowDown']){
      draft.value.clutch[field]=[0,0,0];
      keyDown({key,preventDefault(){},stopPropagation(){}});
      out.keys[field+key]=draft.value.clutch[field];
    }
    draft.value.clutch[field]=[0,0,0];depthInput({target:{value:step.value}});out.depth[field]=draft.value.clutch[field];
    gesture={id:1,base:[0,0,0],frame:c.frame,rect:{left:0,top:0,width:200,height:200},axes:axes.value,directions:directions.value,pedal:'clutch',mode:field,extent:extent.value,fine:false};
    draft.value.clutch[field]=[0,0,0];moveGrid({pointerId:1,clientX:101,clientY:99});out.drag[field]=draft.value.clutch[field];
  }
  results.push(out);
}
process.stdout.write(JSON.stringify(results));
'''
node = Path('C:/Users/mathe/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node.exe')
results = json.loads(subprocess.run([str(node), '-'], input=code, text=True, capture_output=True, check=True).stdout)
for case, result in zip(cases, results):
    frame = np.array(case['frame']).reshape(3,3)
    np.testing.assert_allclose(result['roundTrips']['position'], case['position'], atol=1e-12)
    np.testing.assert_allclose(rotation(result['roundTrips']['rotation']), rotation(case['rotation']), atol=1e-10)
    for field in ('position','rotation'):
        axes = [0,2,1] if field=='position' else [2,0,1]
        signs = [-1,1,-1] if field=='position' else [1,1,-1]
        step = .005 if field=='position' else 2
        for key, component, direction in [('ArrowRight',0,1), ('ArrowLeft',0,-1), ('ArrowUp',1,1), ('ArrowDown',1,-1)]:
            expected = np.zeros(3);expected[axes[component]] = step * signs[component] * direction
            actual = result['keys'][field+key]
            if field=='position': np.testing.assert_allclose(frame @ actual, expected, atol=1e-12)
            else: np.testing.assert_allclose(frame @ rotation(actual) @ frame.T, rotation(expected), atol=1e-10)
        expected = np.zeros(3);expected[axes[2]] = step * signs[2]
        actual = result['depth'][field]
        if field=='position': np.testing.assert_allclose(frame @ actual, expected, atol=1e-12)
        else: np.testing.assert_allclose(frame @ rotation(actual) @ frame.T, rotation(expected), atol=1e-10)
        expected = np.zeros(3)
        expected[axes[0]] = (.5 if field=='position' else 180) / 92 * signs[0]
        expected[axes[1]] = (.5 if field=='position' else 180) / 92 * signs[1]
        actual = result['drag'][field]
        if field=='position': np.testing.assert_allclose(frame @ actual, expected, atol=1e-12)
        else: np.testing.assert_allclose(frame @ rotation(actual) @ frame.T, rotation(expected), atol=1e-10)
print('PASS: native editor frames and real Vue arrows, drag, depth/twist in 6 pad orientations; saved pose round trips, including Euler singularities.')
