# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Stage high-resolution catalog portraits without publishing any repository.

Render the real, textured character assets. Retain square portraits for the
in-game menu; the Hub crops them to the top of its widescreen cards.
"""
import argparse,json,hashlib,shutil,re
from pathlib import Path
from datetime import datetime,timezone
from render_character_portraits import render,from_dae
ROOT=Path(__file__).resolve().parents[1]

def run(catalog_root,output,only=None):
    catalog=json.loads((catalog_root/'catalog.json').read_text(encoding='utf-8'))
    source_ids={c['id']for c in json.loads((ROOT/'mod/hotw/characters.json').read_text())['characters']}
    now=datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00','Z')
    for entry in catalog['characters']:
        cid=entry['id']
        assert re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,39}',cid),'Invalid character ID'
        if only and cid not in only:continue
        target=output/'characters'/cid/'thumbnail.png'
        render(from_dae(catalog_root/'characters'/cid),target,resolution=1024)
        row=next(f for f in entry['files']if f['path']=='thumbnail.png')
        digest=hashlib.sha256(target.read_bytes()).hexdigest()
        assert target.stat().st_size<=1024*1024,'Portrait exceeds the Hub size limit'
        if row['sha256']!=digest:entry['updatedAt']=now
        row.update(size=target.stat().st_size,sha256=digest)
        if cid in source_ids:shutil.copy2(target,ROOT/'mod/ui/ui-vue/mods/hotw/assets/characters'/(cid+'.png'))
        print('Rendered',cid,'1024 x 1024',flush=True)
    if not only or 'default'in only:
        target=ROOT/'mod/ui/ui-vue/mods/hotw/assets/characters/default.png'
        render(from_dae(ROOT/'mod/hotw/rigged'),target,resolution=1024)
        print('Rendered default 1024 x 1024',flush=True)
    output.mkdir(parents=True,exist_ok=True)
    (output/'catalog.json').write_text(json.dumps(catalog,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--catalog',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--only',nargs='+')
    args=parser.parse_args();run(args.catalog,args.output,args.only)
