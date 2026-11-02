# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Match glove cuffs and sleeves to one continuous forearm/wrist deformation."""
import numpy as np

def wrist_skin(positions,normals,influences,names,inverse_binds,neutral):
    frames=[neutral[name]@bind for name,bind in zip(names,inverse_binds)]
    arms=[]
    for side in ('L','R'):
        fore,end,hand=('DRIVER:RIG_'+part+'_'+side for part in ('ForeArm','ForeArm_END','HAND'))
        if not all(n in names for n in (fore,end,hand)):continue
        elbow=neutral[fore][:3,3];wrist=neutral[hand][:3,3]
        axis=wrist-elbow;axis/=np.linalg.norm(axis)
        arms.append((names.index(fore),names.index(end),names.index(hand),wrist,axis))
    changed=0
    for i,original in enumerate(influences):
        old=sum(weight*frames[j]for j,weight in original)
        posed=(old@np.r_[positions[i],1])[:3]
        weights=dict(original)
        for fore,end,hand,wrist,axis in arms:
            total=sum(weights.get(j,0)for j in (fore,end,hand))
            if total<.7:continue
            distance=float((posed-wrist)@axis)
            if distance<-.20 or distance>.035:continue
            # Proximal gauntlets stay with the forearm; only the short wrist
            # band blends into the hand. Identical locations on the sleeve
            # and cuff receive identical weights, even across separate meshes.
            t=float(np.clip((distance+.045)/.075,0,1));t=t*t*(3-2*t)
            for j in (fore,end,hand):weights.pop(j,None)
            weights[fore]=total*(1-t);weights[hand]=total*t
        current=[(j,w)for j,w in weights.items()if w>1e-7]
        current=sorted(current,key=lambda item:(-item[1],item[0]))[:4]
        total=sum(w for _,w in current);current=[(j,w/total)for j,w in current]
        if dict(current)==dict(original):continue
        new=sum(weight*frames[j]for j,weight in current)
        positions[i]=np.linalg.solve(new,old@np.r_[positions[i],1])[:3]
        n=np.linalg.solve(new[:3,:3],old[:3,:3]@normals[i]);normals[i]=n/max(1e-12,np.linalg.norm(n))
        influences[i]=current;changed+=1
    return changed
