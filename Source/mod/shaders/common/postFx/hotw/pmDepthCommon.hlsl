// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
// Depth reconstruction and swept coverage of the HOTW driver.
#ifndef PMDEPTHMASK_V016_COMMON
#define PMDEPTHMASK_V016_COMMON
#include "shaders/common/postFx/postFx.h.hlsl"
#include "shaders/common/hlsl.h"
struct PMMaskVSInput { float3 position: POSITION; float2 uv: TEXCOORD0; };
struct PMMaskPSInput { float4 hpos: SV_POSITION; float2 uv0: TEXCOORD0; };
cbuffer perDraw {
  float2 nearFar;
  float hotwMaskMode;
  float hotwMaskOpacity;
  float hotwMaskRawScale;
  float hotwMaskTolerance;
  float hotwMaskHasTarget;
  float hotwMaskHotwCount;
  float hotwMaskInner;
  float hotwMaskUseHotwGround;
  float hotwMaskGroundCutoff;
  float hotwMaskUseWorldStretch;
  float hotwMaskFeatherPx;
  float4 hotwMaskWorldDirHotw;
  float4 hotwMaskWorldExtHotw;
  float4 hotwMaskInvViewport;
  float4 hotwMaskHotwRect;
  float4 hotwMaskHotwGroundOrigin;
  float4 hotwMaskHotwGroundSlope;
  float4 hotwMaskCamRight;
  float4 hotwMaskCamForward;
  float4 hotwMaskCamUp;
  float4 hotwMaskProjection;
  float4 hotwMaskMin9, hotwMaskMax9;
  float4 hotwMaskMin10, hotwMaskMax10;
};
uniform_sampler2D(sceneTex,0);
uniform_sampler2D(sceneDepth,4);
float PMMaskEyeZ(float raw) {
  const float canonicalNear=0.10;
  float normalizedRaw=raw*(canonicalNear/max(nearFar.x,1e-6));
  return hotwMaskRawScale/max(normalizedRaw,1e-5);
}
float3 PMMaskRelativeWorld(float2 uv,float eyeZ) {
  float2 ndc=float2(uv.x*2.0-1.0,1.0-uv.y*2.0);
  float2 xy=(ndc-hotwMaskProjection.xy)/max(hotwMaskProjection.zw,float2(1e-5,1e-5));
  return eyeZ*(hotwMaskCamForward.xyz + xy.x*hotwMaskCamRight.xyz + xy.y*hotwMaskCamUp.xyz);
}
float PMMaskContains(float3 p,float3 a,float3 b) {
  return (all(p>=a-hotwMaskTolerance) && all(p<=b+hotwMaskTolerance)) ? 1.0 : 0.0;
}
bool PMMaskInRect(float2 uv,float4 rect) {
  return all(uv>=rect.xy) && all(uv<=rect.zw);
}
// HOTW StaticShapes only; no native vehicle-wide bounds.
// HOTW shapes are evaluated independently. No native vehicle-wide bounds.
float PMMaskCoreAtUV(float2 uv) {
  if (hotwMaskHasTarget<0.5 || any(uv<0.0) || any(uv>1.0) ||
      !PMMaskInRect(uv,hotwMaskHotwRect)) return 0.0;
  float raw=tex2Dlod(sceneDepth,float4(uv,0,0)).r;
  if (raw<=1e-7) return 0.0;
  float eyeZ=PMMaskEyeZ(raw);
  if (eyeZ>=10000.0) return 0.0;
  float3 p=PMMaskRelativeWorld(uv,eyeZ);
  float inside=PMMaskContains(p,hotwMaskMin9.xyz,hotwMaskMax9.xyz);
  if (inside<0.5 && hotwMaskHotwCount>1.5) inside=PMMaskContains(p,hotwMaskMin10.xyz,hotwMaskMax10.xyz);
  if (inside>0.5 && hotwMaskUseHotwGround>0.5) {
    float3 r=p-hotwMaskHotwGroundOrigin.xyz;
    if (r.z-hotwMaskHotwGroundSlope.x*r.x-hotwMaskHotwGroundSlope.y*r.y<=hotwMaskGroundCutoff) return 0.0;
  }
  return inside;
}
float PMMaskWorldAdded(float2 uv) {
  if (hotwMaskUseWorldStretch<0.5) return 0.0;
  float2 direction=hotwMaskWorldDirHotw.xy;
  float2 ext=hotwMaskWorldExtHotw.xy;
  if (max(ext.x,ext.y)<0.5) return 0.0;
  float2 forwardStep=direction*(hotwMaskInvViewport.xy*(ext.x/12.0));
  float2 backwardStep=direction*(hotwMaskInvViewport.xy*(ext.y/12.0));
  [loop]
  for (int i=1;i<=12;i++) {
    if (ext.x>=0.5 && PMMaskCoreAtUV(uv-forwardStep*(float)i)>0.5) return 1.0;
    if (ext.y>=0.5 && PMMaskCoreAtUV(uv+backwardStep*(float)i)>0.5) return 1.0;
  }
  return 0.0;
}
void PMMaskEvaluate(float2 uv,out float core,out float worldAdded) {
  core=0.0;worldAdded=0.0;
  if (hotwMaskHasTarget<0.5 || hotwMaskHotwCount<0.5 || !PMMaskInRect(uv,hotwMaskHotwRect)) return;
  core=PMMaskCoreAtUV(uv);
  if (core<0.5) worldAdded=PMMaskWorldAdded(uv);
}
#endif
