# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Read the actual source wheel pivot, orientation and rim extent; no hand-path fit."""
from pathlib import Path
import numpy as np
from read_kn5 import read

def wheel_reference():
    path = Path(r'G:\SteamLibrary\steamapps\common\assettocorsa\content\cars\bmw_1m\bmw_1m.kn5')
    model = read(path)
    world, below = {}, set()
    meshes = []
    for node in model['nodes']:
        local = np.array(node['matrix']).reshape(4,4).T if node['kind']==1 else np.eye(4)
        world[node['name']] = world.get(node['parent'],np.eye(4)) @ local
        if node['name']=='STEER_HR' or node['parent'] in below:
            below.add(node['name'])
            if node['kind']==2:
                meshes.append(node)
    pivot = world['STEER_HR']
    inverse = np.linalg.inv(pivot)
    vertices=[]
    for node in meshes:
        points=np.array([list(v[:3])+[1] for v in node['vertices']])
        vertices.extend((points @ (inverse @ world[node['name']]).T)[:,:3])
    assert vertices, 'Source wheel has no geometry'
    points=np.array(vertices)
    # Diameter of the mesh in the steering plane excludes its axial depth.
    radius=float(max(np.ptp(points[:,0]),np.ptp(points[:,1]))/2)
    assert .15 < radius < .25, f'Unexpected source wheel radius: {radius}'
    conversion=np.array([[1,0,0],[0,0,-1],[0,1,0]])
    center=conversion@pivot[:3,3]
    basis=conversion@pivot[:3,:3]@np.diag([-1,1,-1])
    assert np.allclose(basis.T@basis,np.eye(3),atol=1e-5)
    assert np.linalg.det(basis) > .999
    return center,basis,radius,{'file':str(path),'node':'STEER_HR','center_m':center.tolist(),
                               'basis':basis.tolist(),'radius_m':radius}
