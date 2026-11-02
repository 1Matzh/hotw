// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
// Exclude road pixels outside the driver's protected silhouette after dilation.
#ifndef PM_HOTW_GROUND_CLIP
#define PM_HOTW_GROUND_CLIP
bool PMHotwPixelIsRoad(float2 uv) {
  if (hotwMaskUseHotwGround<0.5) return false;
  float raw=tex2Dlod(sceneDepth,float4(uv,0,0)).r;
  if (raw<=1e-7) return false;
  float eyeZ=hotwMaskRawScale/max(raw*(0.10/max(nearFar.x,1e-6)),1e-5);
  if (eyeZ>=10000.0) return false;
  float2 ndc=float2(uv.x*2.0-1.0,1.0-uv.y*2.0);
  float2 xy=(ndc-hotwMaskProjection.xy)/max(hotwMaskProjection.zw,float2(1e-5,1e-5));
  float3 p=eyeZ*(hotwMaskCamForward.xyz+xy.x*hotwMaskCamRight.xyz+xy.y*hotwMaskCamUp.xyz);
  float3 r=p-hotwMaskHotwGroundOrigin.xyz;
  float above=r.z-hotwMaskHotwGroundSlope.x*r.x-hotwMaskHotwGroundSlope.y*r.y;
  return above<=hotwMaskGroundCutoff;
}
#endif
