# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Measure UV intersections and draw six diagnostic layout guides."""
import json,itertools,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'Source/assets/hotw_driver/substance-painter'

def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def area(poly):
 if len(poly)<3:return 0.
 p=np.array(poly);return abs(float(np.sum(p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1))))*.5
def intersection(a,b):
 if cross(b[1]-b[0],b[2]-b[0])<0:b=b[::-1]
 result=list(a)
 for v,w in zip(b,np.roll(b,-1,axis=0)):
  old=result;result=[]
  if not old:break
  p=old[-1];dp=cross(w-v,p-v)
  for q in old:
   dq=cross(w-v,q-v)
   if (dq>=0)!=(dp>=0):result.append(p+(q-p)*(dp/(dp-dq)))
   if dq>=0:result.append(q)
   p=q;dp=dq
 return area(result)

def run():
 report={};tiles=[]
 for path in sorted((OUT/'uv-guides').glob('*.json')):
  data=json.loads(path.read_text());uv=np.array(data['uv']);triangles=uv[np.array(data['triangles'])]
  selected=np.isin(data['polygonIndices'],data['overlapSelectedPolygons']);indices=np.flatnonzero(selected)
  pairs=[];maximum=0.;total=0.
  low=triangles.min(1);high=triangles.max(1)
  for step,i in enumerate(indices):
   rest=indices[step+1:]
   candidates=rest[(np.minimum(high[i],high[rest])-np.maximum(low[i],low[rest])>0).all(1)]
   for j in candidates:
    overlap=intersection(triangles[i],triangles[j])*2048**2
    if overlap>.001:
     pairs.append([int(i),int(j),float(overlap)]);maximum=max(maximum,overlap);total+=overlap
  report[path.stem]={'testedSelectedTriangles':len(indices),'overlappingPairsAboveOneThousandthTexel':len(pairs),'maximumOverlapTexels':maximum,'totalOverlapTexels':total,'pairs':pairs}
  image=Image.new('RGB',(2048,2048),'#f4f6f8');draw=ImageDraw.Draw(image)
  edge_counts={}
  for triangle in triangles:
   q=[(int(round(p[0]*2047)),int(round((1-p[1])*2047)))for p in triangle]
   draw.polygon(q,fill='#d4e3ed')
   for a,b in zip(triangle,np.roll(triangle,-1,axis=0)):
    key=tuple(sorted((tuple(np.round(a,6)),tuple(np.round(b,6)))));edge_counts[key]=edge_counts.get(key,0)+1
  for (a,b),count in edge_counts.items():
   if count!=1:continue
   draw.line([(int(a[0]*2047),int((1-a[1])*2047)),(int(b[0]*2047),int((1-b[1])*2047))],fill='#284a61',width=2)
  image.save(OUT/'uv-guides'/(path.stem+'.png'))
  tile=Image.new('RGB',(640,680),'white');tile.paste(image.resize((620,620),Image.Resampling.LANCZOS),(10,50));td=ImageDraw.Draw(tile)
  font_path=Path('C:/Windows/Fonts/segoeui.ttf');font=ImageFont.truetype(str(font_path),25)if font_path.exists()else ImageFont.load_default()
  td.text((15,10),path.stem.replace('_',' '),font=font,fill='#243440');tiles.append(tile)
 canvas=Image.new('RGB',(1920,1360),'#e2e5e8')
 for i,tile in enumerate(tiles):canvas.paste(tile,((i%3)*640,(i//3)*680))
 canvas.save(OUT/'UV_overview.png')
 (OUT/'uv-audit.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({n:{k:v for k,v in row.items()if k!='pairs'}for n,row in report.items()},indent=2))
 assert all(not row['pairs']for row in report.values()),'UV overlap remains'

if __name__=='__main__':run()
