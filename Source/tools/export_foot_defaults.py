# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Convert an approved pedal edit to canonical pad-relative default poses."""
from pathlib import Path
import argparse,json
import numpy as np
ROOT=Path(__file__).resolve().parents[1]

def basis(contact):
    up=np.array(contact['normal'],dtype=float);up/=np.linalg.norm(up)
    forward=np.array(contact['forward'],dtype=float);forward-=up*(forward@up);forward/=np.linalg.norm(forward)
    return np.column_stack((np.cross(forward,up),forward,up))

def rotation(angles):
    a,b,c=np.deg2rad(angles)
    rx=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
    ry=np.array([[np.cos(b),0,np.sin(b)],[0,1,0],[-np.sin(b),0,np.cos(b)]])
    rz=np.array([[np.cos(c),-np.sin(c),0],[np.sin(c),np.cos(c),0],[0,0,1]])
    return rz@ry@rx

def export(reference,contacts):
    poses={}
    for signal,entry in reference['poses'].items():
        _,mesh,kind=entry['key'].split('::');assert kind==signal
        pad=contacts[mesh];value=entry['value'];frame=basis(pad);edited=basis(value['contact'])
        toe=np.array(value['contact']['position'])+edited@np.array(value['position'])
        orientation=frame.T@edited@rotation(value['rotation'])
        assert np.allclose(orientation.T@orientation,np.eye(3),atol=1e-7)
        poses[signal]={'position':(frame.T@(toe-np.array(pad['position']))).tolist(),
                       'rotation':orientation.ravel().tolist(),'width':pad['width'],'length':pad['length'],'area':pad['area']}
    assert set(poses)=={'throttle','brake','clutch'}
    return {'schema':1,'reference':reference['vehicle'],'poses':poses}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--settings',type=Path)
    parser.add_argument('--vehicle',default='/vehicles/sbr/')
    args=parser.parse_args()
    path=ROOT/'assets/foot_reference/sbr-pedals.json'
    if args.settings:
        document=json.loads(args.settings.read_text(encoding='utf-8'));poses={}
        for key,value in document.get('poses',{}).items():
            vehicle,mesh,signal=key.split('::')
            if vehicle==args.vehicle:
                assert signal not in poses,'Multiple equipped references for the same pedal'
                poses[signal]={'key':key,'value':value}
        reference={'schema':1,'vehicle':args.vehicle,'poses':poses}
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(reference,indent=2)+'\n',encoding='utf-8')
    reference=json.loads(path.read_text(encoding='utf-8'))
    contacts=json.loads((ROOT/'mod/hotw/pedalContacts.json').read_text())['pedals']
    output=export(reference,contacts)
    destination=ROOT/'mod/hotw/feetDefaults.json'
    if destination.exists():
        current=json.loads(destination.read_text(encoding='utf-8'))
        if 'calibrations' in current:output['calibrations']=current['calibrations']
    destination.write_text(json.dumps(output,indent=2)+'\n',encoding='utf-8')
    print('Exported approved SBR throttle/brake/clutch poses in canonical contact axes.')

if __name__=='__main__':main()
