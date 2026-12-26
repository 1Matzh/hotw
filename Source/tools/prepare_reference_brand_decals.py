# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Extract original game logo colors; add only an outside black keyline."""
from pathlib import Path
from PIL import Image,ImageOps,ImageFilter
import numpy as np,json,hashlib
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'Source/assets/hotw_driver/reference-suit';SRC=ROOT/'Source/assets/driver_brand_sources';GAME=OUT/'brand_sources';DECALS=OUT/'decals'
DECALS.mkdir(exist_ok=True);manifest=[]

def save(name,im,outline=False,source='',region=None):
 im=im.convert('RGBA');bounds=im.getchannel('A').getbbox();assert bounds,name
 im=im.crop(bounds);im.thumbnail((1024,1024));padding=max(5,round(im.width*.030));im=ImageOps.expand(im,border=padding,fill=(0,0,0,0))
 if outline:
  radius=max(2,round(im.width*.022));alpha=im.getchannel('A').filter(ImageFilter.MaxFilter(radius*2+1))
  edge=Image.new('RGBA',im.size,(0,0,0,255));edge.putalpha(alpha);edge.alpha_composite(im);im=edge
 im.save(DECALS/(name+'.png'));manifest.append({'name':name,'source':source,'region':region,'originalColorSchemePreserved':True,'blackOutsideOutline':outline,'outlineWidthFraction':.022 if outline else 0,'size':list(im.size)})

def white(name,path,region,outline=True):
 im=Image.open(path).convert('RGB').crop(region);a=np.array(im);mask=np.clip((a.min(2).astype(float)-140)/100,0,1);alpha=Image.fromarray(np.uint8(mask*255));rgb=Image.new('RGBA',im.size,(255,255,255,255));rgb.putalpha(alpha)
 # These source marks are white ink on an opaque sign background. The mask
 # isolates their original white design, rather than assigning another hue.
 save(name,rgb,outline,str(path.relative_to(ROOT)),region)

author=Image.open(SRC/'1m-logo.png');save('author-color',author,True,str((SRC/'1m-logo.png').relative_to(ROOT)))
nomi=Image.open(DECALS/'nomi.png').convert('L');im=Image.new('RGBA',nomi.size,(255,255,255,255));im.putalpha(nomi);save('nomi-color',im,True,'Original white NOMI game wordmark')
apex=Image.open(SRC/'adcarrier_ad_large_apex_b.color.png').convert('RGBA').crop((153,164,305,317));apex.putalpha(255);save('apex-color',apex,False,'Game APEX advertising artwork',[153,164,305,317])
white('gripall-color',GAME/'t_billboards_sponsors_01_b.color.png',(175,25,780,240))
save('etk-color',Image.open(GAME/'etk-logo-ui.png'),True,'Original ETK manufacturer logo from vehicles/etkc/logo.png')
folk=Image.open(GAME/'t_sponsors_b.color.png').convert('RGBA').crop((1536,256,2048,512));folk.putalpha(255);save('folk-color',folk,False,'Game sponsor atlas: blue FOLK panel',[1536,256,2048,512])
# Preserve the dark blue, charcoal and orange original AJ lettering.
aj=Image.open(GAME/'ut_building_decoration_2_d.png').convert('RGB').crop((256,261,382,278));a=np.array(aj);alpha=np.clip((205-a.min(2).astype(float))/60,0,1);rgba=aj.convert('RGBA');rgba.putalpha(Image.fromarray(np.uint8(alpha*255)));save('aj-auto-color',rgba,False,'Original Utah AJ Auto Repairs sign',[256,261,382,278])
clock=Image.open(GAME/'t_billboards_sponsors_01_b.color.png').convert('RGB').crop((565,1568,1222,1710));a=np.array(clock);alpha=np.clip((210-a.min(2).astype(float))/100,0,1);rgba=clock.convert('RGBA');rgba.putalpha(Image.fromarray(np.uint8(alpha*255)));save('clockwise-color',rgba,False,'Original black Clockwise game wordmark',[565,1568,1222,1710])
(DECALS/'provenance.json').write_text(json.dumps(manifest,indent=2)+'\n');print('Prepared',len(manifest),'original-color decals.')
