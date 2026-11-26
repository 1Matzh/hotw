# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Validate isolated texture outputs and assemble unmodified render proof sheets."""
import hashlib
import html
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ASSET=Path(__file__).resolve().parents[1]/'assets/original_driver'
OUT=ASSET/'texture-refinement'
VIEWS=['front','back','left-front','side','top','bottom','shoulder-front','underarm','hand-back','hand-palm','hand-side','cloth-detail']


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(4*1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def proof(names,destination,cols=3,width=480):
    height=int(width*1200/1100)
    canvas=Image.new('RGB',(width*cols,(height+36)*((len(names)+cols-1)//cols)),(28,33,38))
    draw=ImageDraw.Draw(canvas)
    try:font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    except OSError:font=ImageFont.load_default()
    for i,name in enumerate(names):
        with Image.open(OUT/'review'/(name+'.png')) as src:
            # Review thumbnails only. Source renders and all texture maps remain untouched.
            tile=src.convert('RGB');tile.thumbnail((width,height),Image.Resampling.LANCZOS)
            x=(i%cols)*width;y=(i//cols)*(height+36)
            canvas.paste(tile,(x,y));draw.text((x+12,y+height+5),name,fill='white',font=font)
    canvas.save(OUT/destination)


def run():
    report=json.loads((OUT/'validation.json').read_text())
    approved=json.loads((ASSET/'approved-assets.json').read_text())
    report['canonical_files']=[dict(path=r['path'],sha256=sha(ASSET/r['path']),unchanged=sha(ASSET/r['path'])==r['sha256']) for r in approved['files']]
    assert all(r['unchanged'] for r in report['canonical_files']),'An approved canonical source has changed'
    author_time=(OUT/'driver-cloth-authoring.blend').stat().st_mtime
    checks=[]
    for name in VIEWS:
        path=OUT/'review'/(name+'.png')
        assert path.exists() and path.stat().st_mtime>=author_time,('Missing or stale final render',name)
        with Image.open(path) as im:assert im.size==(1100,1200)
        checks.append(name)
    report['reviewed_angles']=checks
    report['textures']={}
    for name in ('basecolor','roughness','normal','ao'):
        path=OUT/('driver_'+name+'.png')
        with Image.open(path) as im:
            assert im.size==(8192,8192)
            report['textures'][name]=dict(path=path.name,size=list(im.size),mode=im.mode,sha256=sha(path))
    assert report['textures']['ao']['sha256']==sha(ASSET/'textures/driver_ao.png')
    bind_path=ASSET.parents[2]/'temp/original-driver-export/bind.json'
    if bind_path.exists():
        bind=json.loads(bind_path.read_text())
        uv=np.asarray(bind['uv'],dtype=np.float32)
        assert hashlib.sha256(uv.tobytes()).hexdigest()==report['source_signature']['uv_sha256']
        samples=[]
        for triangle in bind['triangles'][::7]:
            if triangle['material'] in (0,2):continue
            center=uv[triangle['loops']].mean(axis=0)
            samples.append((min(8191,max(0,int(center[0]*8192))),min(8191,max(0,int((1-center[1])*8192)))))
        report['noncloth_atlas_samples']={}
        for channel in ('basecolor','roughness','normal'):
            with Image.open(ASSET/'textures'/('driver_'+channel+'.png')) as source, Image.open(OUT/('driver_'+channel+'.png')) as candidate:
                a=source.convert('RGB');b=candidate.convert('RGB');ap=a.load();bp=b.load()
                differences=np.array([np.abs(np.asarray(ap[x,y],dtype=int)-np.asarray(bp[x,y],dtype=int)).max() for x,y in samples])
                report['noncloth_atlas_samples'][channel]=dict(samples=len(samples),exactly_equal=int((differences==0).sum()),max_byte_difference=int(differences.max()))
                assert differences.max()<=1,('Noncloth atlas changed',channel,report['noncloth_atlas_samples'][channel])
    report['material_coordinate_transfer']={
        'baked_atlas':'Use the existing HOTW_UV. The fitted geometry can use these maps directly; do not re-unwrap.',
        'authoring':'For live procedural layers, transfer POINT attributes by unchanged vertex index from driver-cloth-authoring.blend: HOTW_CLOTH_REST, HOTW_CLOTH_NORMAL; retain original ARM_*, GLOVE_*, DIGIT_*, HAND_BACK attributes.',
        'rest_space':'Position and directional decal masks are frozen to the authored neutral shape. Broad folds come from mesh, not a projected wrinkle image.',
        'density_limit':'Base frequency is uniform in the approved authored coordinate space. Proportion edits will locally stretch/compress the baked weave along with the same UV, typically 15–20% on refitted arms/hands.',
        'integration':'No runtime/exporter materials or canonical files written. Final posed inspection on matched rig remains with main.'}
    (OUT/'validation.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    proof(VIEWS[:6],'proof-angles.png')
    proof(VIEWS[6:],'proof-details.png')
    cards=''.join('<figure><a href="review/'+n+'.png"><img src="review/'+n+'.png" loading="lazy" alt="'+html.escape(n)+'"></a><figcaption>'+html.escape(n)+'</figcaption></figure>' for n in VIEWS)
    doc='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>HOTW cloth candidate</title><style>body{margin:24px;background:#20262c;color:#e8edf2;font:16px system-ui}p{max-width:85ch;line-height:1.5}a{color:#ff9b55}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:20px}figure{margin:0}img{width:100%;display:block}figcaption{padding:10px;background:#303940}code{background:#303940;padding:2px 5px}</style><h1>HOTW cloth candidate</h1><p>One continuous procedural woven foundation for suit and gloves; thin armhole piping, double stitches and cuff ribs are separate construction layers. Original branding positions are retained. Broad folds are supplied by the unchanged approved mesh. Canonical assets are untouched.</p><p><a href="driver-cloth-authoring.blend">Procedural source</a> · <a href="driver-cloth-atlas.blend">Packed 8K atlas candidate</a> · <a href="validation.json">Validation and transfer notes</a></p><p>Reproduce with Blender and <code>Source/tools/refine_original_driver_textures.py</code>: run <code>-- build</code>, <code>-- bake</code>, <code>-- render</code>. Then run <code>python Source/tools/report_driver_texture_candidate.py</code>. These views show the approved original rest shape. Apply the atlas to the fitted rig through its identical original UV; final posed inspection is separate.</p><section>'''+cards+'''</section><p>Hands on the Wheel (HOTW). Copyright © 2026 1Matzh. All rights reserved.</p></html>'''
    (OUT/'index.html').write_text(doc,encoding='utf-8')
    print(json.dumps(dict(canonical_unchanged=True,views=len(checks),textures=report['textures'],gallery=str(OUT/'index.html')),indent=2))


if __name__=='__main__':run()
