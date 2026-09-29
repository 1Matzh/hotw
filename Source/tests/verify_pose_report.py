"""Verify measured native prop/actor transforms, not just test completion."""
from pathlib import Path
import json
import sys
import numpy as np

path=Path(sys.argv[1]) if len(sys.argv)>1 else Path('G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current/settings/hotw_pose_validation.json')
report=json.loads(path.read_text())
assert report.get('finished') and report.get('success'),report.get('error','Incomplete test')
assert len(report['cases'])==3
for case in report['cases']:
    neutral=np.array(case['neutral']['wheel']['axes']).T
    for label in ('neutral','positive','negative'):
        sample=case[label]
        assert sample['actor']['actorAlive'] and sample['actor']['meshUploads']==0
        frame=np.array(sample['frame']).T
        up=np.array(sample['up']); normal=frame[:,1]
        projected=up-normal*(normal@up); projected/=np.linalg.norm(projected)
        assert frame[:,2]@projected>.999999,case['name']+' driver roll'
        angle=sample['actor']['steeringAngle']
        if label!='neutral': assert abs(abs(angle)-90)<.25,(case['name'],angle)
        a=np.radians(angle); c,s=np.cos(a),np.sin(a)
        spin=np.array([[c,0,s],[0,1,0],[-s,0,c]])
        native=np.array(sample['wheel']['axes']).T@neutral.T
        expected=frame@spin@frame.T
        error=float(np.linalg.norm(native-expected))
        assert error<.025,(case['name'],label,'actor does not follow native wheel',error)
        assert Path('G:/SteamLibrary/steamapps/userfolder/BeamNG.drive/current'+sample['screenshot']).is_file()
    print('PASS:',case['name'],'upright driver, native wheel rotation and exact +/-90-degree captures.')
shared=[case['neutral']['settings'] for case in report['cases'][1:]]
assert shared[0]['key']==shared[1]['key']=='steer_01a'
assert shared[0]['values']==shared[1]['values']
print('PASS: same shared wheel preserves the same saved hand profile across pickup and Bolide.')
