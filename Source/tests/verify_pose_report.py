# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Verify measured native prop/actor transforms, not just test completion."""
from pathlib import Path
import json
import sys
import numpy as np
import xml.etree.ElementTree as E

root=Path(__file__).resolve().parents[1]
meta=json.loads((root/'mod/hotw/rigged/skeleton.json').read_text())
grips=json.loads((root/'mod/hotw/rigged/grip.json').read_text())['contacts']
source=E.parse(root/'mod/hotw/rigged/driver.dae').getroot()
ns={'c':'http://www.collada.org/2005/11/COLLADASchema'}
poses=[]
names={b['name']:i for i,b in enumerate(meta['bones'])}
for bone in meta['bones']:
    arr=source.find(f'.//c:float_array[@id="{bone["id"]}_anim_pose_array"]',ns)
    local=np.fromstring(arr.text,sep=' ').reshape(100,4,4)
    poses.append(poses[bone['parent']-1]@local if bone['parent'] else local)

path=Path(sys.argv[1]) if len(sys.argv)>1 else Path('G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current/settings/hotw_pose_validation.json')
report=json.loads(path.read_text())
assert report.get('finished') and report.get('success'),report.get('error','Incomplete test')
assert len(report['cases'])==3
for case in report['cases']:
    neutral=np.array(case['neutral']['wheel']['axes']).T
    labels=['neutral']+[sign+str(degrees) for sign in ('positive','negative') for degrees in (90,240,255,270,285,300,330,355)]
    for label in labels:
        sample=case[label]
        assert sample['actor']['actorAlive'] and sample['actor']['meshUploads']==0
        frame=np.array(sample['frame']).T
        up=np.array(sample['up']); normal=frame[:,1]
        projected=up-normal*(normal@up); projected/=np.linalg.norm(projected)
        assert frame[:,2]@projected>.999999,case['name']+' driver roll'
        angle=sample['actor']['steeringAngle']
        assert abs(abs(angle)-abs(sample['requestedAngle']))<.25,(case['name'],label,angle)
        a=np.radians(angle); c,s=np.cos(a),np.sin(a)
        spin=np.array([[c,0,s],[0,1,0],[-s,0,c]])
        native=np.array(sample['wheel']['axes']).T@neutral.T
        expected=frame@spin@frame.T
        error=float(np.linalg.norm(native-expected))
        assert error<.025,(case['name'],label,'actor does not follow native wheel',error)
        pose=sample['handPose']
        for side in ('L','R'):
            hand=pose[side]; cfg=sample['settings']['values'][side]
            h=names['DRIVER:RIG_HAND_'+side]
            original=poses[h][pose['frame']-1,:3,:3]
            neutral_hand=poses[h][meta['neutral']-1,:3,:3]
            manual=np.eye(3)
            for axis,degrees in enumerate(cfg['rotation']):
                rad=np.radians(degrees); c,s=np.cos(rad),np.sin(rad)
                r=[np.array([[1,0,0],[0,c,-s],[0,s,c]]),np.array([[c,0,s],[0,1,0],[-s,0,c]]),np.array([[c,-s,0],[s,c,0],[0,0,1]])][axis]
                manual=r@manual
            expected_hand=original@np.linalg.inv(neutral_hand)@manual@neutral_hand
            np.testing.assert_allclose(np.array(hand['handRotation']).reshape(3,3),expected_hand,atol=2e-6)
            np.testing.assert_allclose(hand['grip'],hand['gripTarget'],atol=2e-6)
            source_wrist=poses[h][meta['neutral']-1,:3,3]
            neutral_grip=source_wrist+cfg['position']+manual@(np.array(grips[side]['position'])-source_wrist)
            weight=hand['contactWeight']
            assert 0<=weight<=1
            returning='L' if angle>=0 else 'R'
            if abs(angle)<=105 or side==returning and abs(angle)>=269.75 or abs(angle)>=329.75:
                assert weight>.9997,(case['name'],label,side,weight)
                np.testing.assert_allclose(hand['grip'],spin@neutral_grip,atol=3e-5)
            if abs(abs(angle)-270)<.25 and side!=returning:
                assert weight<.0003,(case['name'],label,'other hand should still be released')
            motion=original@np.linalg.inv(neutral_hand)
            source_hand=poses[h][pose['frame']-1,:3,3]
            authored=source_hand+motion@cfg['position']
            offset=np.linalg.inv(neutral_hand)@(np.array(grips[side]['position'])-source_wrist)
            held_wrist=spin@neutral_grip-expected_hand@offset
            np.testing.assert_allclose(hand['wrist'],(1-weight)*authored+weight*held_wrist,atol=3e-6)
        assert Path('G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'+sample['screenshot']).is_file()
    print('PASS:',case['name'],'native wheel tracking, authored wrist rotations and independent contact/transfer targets through +/-355, including +/-270 regrips.')
shared=[case['neutral']['settings'] for case in report['cases'][1:]]
assert shared[0]['key']==shared[1]['key']=='steer_01a'
assert shared[0]['values']==shared[1]['values']
print('PASS: same shared wheel preserves the same saved hand profile across pickup and Bolide.')
