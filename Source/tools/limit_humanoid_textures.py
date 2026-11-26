# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Keep the adapted driver's packed authoring and final textures within 2K."""
import bpy,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];ASSET=ROOT/'Source/assets/hotw_driver';MAX_SIZE=2048

def limit_images():
 changed=[]
 for image in bpy.data.images:
  w,h=image.size
  if not w or not h or image.type in ('RENDER_RESULT','COMPOSITING'):continue
  path=Path(bpy.path.abspath(image.filepath))if image.filepath else None
  # Final maps may have been replaced on disk since an earlier packed blend.
  if path and path.parent.resolve()==(ASSET/'textures').resolve()and path.exists():image.reload();w,h=image.size
  if max(w,h)>MAX_SIZE:
   factor=MAX_SIZE/max(w,h);image.scale(max(1,round(w*factor)),max(1,round(h*factor)));changed.append(image.name)
  if image.source in ('FILE','GENERATED'):image.pack()
 return changed

def run():
 report={}
 for name in ('driver-native.blend','driver-hotw.blend','driver-materials.blend','driver-retarget.blend','driver-textured.blend','driver-final.blend'):
  path=ASSET/name
  if not path.exists():continue
  bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False);bpy.data.orphans_purge(do_recursive=True);changed=limit_images()
  dimensions={i.name:list(i.size)for i in bpy.data.images if i.size[0]and i.size[1]and i.type not in ('RENDER_RESULT','COMPOSITING')}
  assert all(max(size)<=MAX_SIZE for size in dimensions.values()),(name,dimensions)
  bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(path));report[name]={'images':dimensions,'resized':changed}
 (ASSET/'texture-resolution.json').write_text(json.dumps({'maximum':MAX_SIZE,'blends':report},indent=2)+'\n');print('ALL PACKED TEXTURES AT MOST 2K',flush=True)
if __name__=='__main__':run()
