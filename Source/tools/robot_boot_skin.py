# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Keep rigid ankle/toe armour together before preparing the flexible calf."""
import numpy as np

def rigid_boot_skin(positions,normals,influences,names,inverse_binds,neutral):
    frames=[neutral[name]@bind for name,bind in zip(names,inverse_binds)]
    feet=[]
    for side in ('L','R'):
        ankle='DRIVER:RIG_Hill_'+side;toe='DRIVER:RIG_Foot_'+side
        if ankle in names and toe in names:feet.append((names.index(ankle),names.index(toe)))
    count=0
    for i,old_weights in enumerate(influences):
        ankle=next((a for a,t in feet if sum(w for j,w in old_weights if j in (a,t))>.1),None)
        if ankle is None or old_weights==[(ankle,1.)]:continue
        old=sum(w*frames[j]for j,w in old_weights);new=frames[ankle]
        positions[i]=np.linalg.solve(new,old@np.r_[positions[i],1])[:3]
        n=np.linalg.solve(new[:3,:3],old[:3,:3]@normals[i]);normals[i]=n/max(1e-12,np.linalg.norm(n))
        influences[i]=[(ankle,1.)];count+=1
    return count
