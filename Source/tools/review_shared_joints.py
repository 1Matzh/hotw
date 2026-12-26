# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Render isolated glove cuffs and elbows using the actual runtime skin."""
from pathlib import Path
import json, sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];MOD=ROOT/'Source/mod';WORK=ROOT/'temp/joint-finish';WORK.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(ROOT/'Source/tools/vendor'))
from lupa.luajit21 import LuaRuntime
from render_character_portraits import from_dae,render
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
    if isinstance(v,dict):return lua.table_from({k:table(x) for k,x in v.items()})
    if isinstance(v,list):return lua.table_from([table(x) for x in v])
    return v
lua.globals().jsonReadFile=lambda p:table(json.loads((MOD/p.lstrip('/')).read_text(encoding='utf-8')))
lua.globals().readFile=lambda p:(MOD/p.lstrip('/')).read_text(encoding='utf-8')
lua.execute("package.path=.....'/?.lua;'..package.path",(MOD/'lua/common').as_posix())
ik=lua.eval("require('hotw/clipIK')");body=lua.eval("require('hotw/fullBodyRig')");skin=lua.eval("require('hotw/humanoidSkin')")
cal=ik.build(table({s:{'position':[0,0,0],'rotation':[0,0,0]}for s in('L','R')}));cal=cal[0]if isinstance(cal,tuple)else cal
profile=json.loads((MOD/'hotw/humanoid/rig.json').read_text());names={n['name']:i for i,n in enumerate(profile['nodes'])}
label=sys.argv[1] if len(sys.argv)>1 else 'before'
catalog=json.loads((MOD/'hotw/characters.json').read_text())['characters']
for c in catalog:
    spec=body.prepare(cal,c['feet'],table({'body':1,'hands':1,'feet':1}),c['id'])
    for phase in ((.05,.5,.95)if c['id'] in ('ada','dummy_robot','robocop')else(.5,)):
        _,source=body.pose(spec,phase,table(np.eye(4).ravel().tolist()),None,None,0,None,None,None,None,None,None,None,False,None)
        _,world=skin.pose(spec,source)
        pose=np.array([[world[i][j] for j in range(1,17)]for i in range(1,75)]).reshape(-1,4,4)
        meshes=from_dae((MOD/c['model'].lstrip('/')).parent,pose)
        focus=pose[names['forearm.L'],:3,3]
        nearby=[]
        for mesh in meshes:
            dist=np.linalg.norm(mesh['positions']-focus,axis=1)
            tri=mesh['indices'][np.min(dist[mesh['indices']],axis=1)<.13]
            if len(tri):nearby.append({**mesh,'indices':tri})
        render(nearby,WORK/f'{label}-{c["id"]}-{phase}-elbow.png',resolution=640,focus=focus,height=.32,direction=[1,-1,.4])
        if c['id']=='default':
            hand=pose[names['hand.L'],:3,3];gloves=[m for m in meshes if 'gloves_L' in m['name']]
            render(gloves,WORK/f'{label}-gloves.png',resolution=640,focus=hand,height=.28,direction=[.3,-1,.4])
    print('JOINT REVIEW',label,c['id'],flush=True)
