# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Keep the existing motion samples and evaluate the shared deformation rig."""
from pathlib import Path
import json,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];MOD=ROOT/'Source/mod';WORK=ROOT/'temp/skeleton-migration'
sys.path.insert(0,str(ROOT/'Source/tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
def table(v):
 if isinstance(v,dict):return lua.table_from({k:table(x)for k,x in v.items()})
 if isinstance(v,list):return lua.table_from([table(x)for x in v])
 return v
lua.execute("package.path=.....'/?.lua;'..package.path",str(MOD/'lua/common').replace('\\','/'))
adapter=lua.eval("require('hotw/humanoidRig')");data=json.loads((MOD/'hotw/humanoid/rig.json').read_text());spec=table({'sizes':{'body':1,'hands':1,'feet':1}});adapter.prepare(spec,table(data))
source=json.loads((ROOT/'Source/animations/Imported_Reference/motion-samples.json').read_text());motion={'nodes':data['nodes'],'clips':{}}
for name,clip in source['clips'].items():
 poses=[]
 for pose in clip['poses']:
  _,world=adapter.pose(spec,table(pose));poses.append([[world[i][j]for j in range(1,17)]for i in range(1,len(data['nodes'])+1)])
 motion['clips'][name]={'fps':clip['fps'],'poses':poses};print('MOTION',name,len(poses),flush=True)
(WORK/'shared-motion.json').write_text(json.dumps(motion,separators=(',',':')))
(ROOT/'Source/assets/hotw_driver/runtime-rig.json').write_text(json.dumps(data,separators=(',',':')))
