# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Apply the verified bounds-only fix to unchanged managed character downloads."""
from pathlib import Path
from datetime import datetime
import argparse,hashlib,json,shutil
ROOT=Path(__file__).resolve().parents[2]
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def install(userfolder):
    user=Path(userfolder).resolve();characters=user/'hotw/characters'
    catalog=json.loads((ROOT/'Dist/hotw-character-catalog/catalog.json').read_text())
    authored={r['character']:r for r in json.loads((ROOT/'Source/experiments/character-culling/authored-bounds.json').read_text())}
    backup=ROOT/'Source/backups'/('character-bounds-'+datetime.now().strftime('%Y%m%d-%H%M%S'));changed=[]
    for entry in catalog['characters']:
        cid=entry['id'];target=(characters/cid).resolve();assert target.is_relative_to(characters.resolve())
        marker=target/'hotw-installed.json'
        if not marker.exists():continue
        installed=json.loads(marker.read_text(encoding='utf-8-sig'));assert installed['id']==cid and installed['schema']==1
        source=ROOT/'Dist/hotw-character-catalog/characters'/cid
        if all(digest(target/name)==digest(source/name)for name in ('fullbody.xml','fullbody.json')):continue
        original_text=(target/'fullbody.xml').read_text(encoding='utf-8-sig')
        if hashlib.sha256(original_text.encode()).hexdigest()!=authored[cid]['beforeSha256']:
            print('PRESERVED modified character:',cid);continue
        old=backup/cid;old.mkdir(parents=True,exist_ok=True)
        for name in ('fullbody.xml','fullbody.json','hotw-installed.json'):shutil.copy2(target/name,old/name)
        try:
            for name in ('fullbody.xml','fullbody.json'):
                temporary=target/(name+'.hotw-bounds.tmp');shutil.copy2(source/name,temporary);temporary.replace(target/name)
            # Only mark a catalog revision current if every catalog byte matches.
            if all((target/f['path']).stat().st_size==f['size']and digest(target/f['path'])==f['sha256']for f in entry['files']):
                records=[[f['path'],f['size'],f['sha256']]for f in sorted(entry['files'],key=lambda f:f['path'])]
                installed['revision']=hashlib.sha256(json.dumps(records,separators=(',',':')).encode()).hexdigest()
                temporary=target/'hotw-installed.json.hotw-bounds.tmp';temporary.write_text(json.dumps(installed,indent=2)+'\n',encoding='utf-8');temporary.replace(marker)
            changed.append(cid)
        except Exception:
            for name in ('fullbody.xml','fullbody.json','hotw-installed.json'):shutil.copy2(old/name,target/name)
            raise
    report={'characters':changed,'backup':str(backup)if changed else None}
    (ROOT/'Source/experiments/character-culling/installed.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('userfolder');install(p.parse_args().userfolder)
