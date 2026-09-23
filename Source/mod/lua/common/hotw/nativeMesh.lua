-- Native depth-tested material mesh, experimental CPU pose upload backend.
local M = {}
local object
function M.clear()
  if object then object:delete(); object=nil end
end
function M.hide()
  if object then object:setHidden(true) end
end
function M.draw(cache, vertices, aIndex, bIndex, t, right, up, normal)
  if not object then
    loadJsonMaterialsFile('/hotw/main.materials.json')
    object=createObject('ProceduralMesh')
    object.canSave=false
    object:setPosition(vec3(0,0,0))
    object:registerObject('hotwArmsMesh')
    scenetree.MissionGroup:add(object.obj)
  end
  local normals={}
  local na,nb=cache.normals[aIndex],cache.normals[bIndex]
  for i=1,cache.vertex_count do
    local k=(i-1)*3
    local x,y,z=na[k+1]+(nb[k+1]-na[k+1])*t,na[k+2]+(nb[k+2]-na[k+2])*t,na[k+3]+(nb[k+3]-na[k+3])*t
    normals[i]={x=right.x*x+up.x*y+normal.x*z,y=right.y*x+up.y*y+normal.y*z,z=right.z*x+up.z*y+normal.z*z}
  end
  local verts={}
  for i,p in ipairs(vertices) do verts[i]={x=p.x,y=p.y,z=p.z} end
  local uv={}
  for i,p in ipairs(cache.uvs) do uv[i]={u=p[1],v=1-p[2]} end
  local meshes={}
  for material=0,1 do
    local faces={}
    for i=1,#cache.triangles,3 do
      if cache.materials[(i+2)/3]==material then
        for j=i,i+2 do faces[#faces+1]={v=cache.triangles[j]-1,n=cache.triangles[j]-1,u=j-1} end
      end
    end
    meshes[#meshes+1]={verts=verts,normals=normals,uvs=uv,faces=faces,material=material==0 and 'hotw_gloves' or 'hotw_sleeves'}
  end
  object:createMesh({meshes})
  object:setHidden(false)
end
return M
