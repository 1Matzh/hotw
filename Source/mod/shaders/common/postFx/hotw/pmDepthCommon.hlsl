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
  float4 hotwMaskMin11, hotwMaskMax11;
  float4 hotwMaskMin12, hotwMaskMax12;
  float4 hotwMaskMin13, hotwMaskMax13;
  float4 hotwMaskMin14, hotwMaskMax14;
  float4 hotwMaskMin15, hotwMaskMax15;
  float4 hotwMaskMin16, hotwMaskMax16;
  float4 hotwMaskMin17, hotwMaskMax17;
  float4 hotwMaskMin18, hotwMaskMax18;
  float4 hotwMaskMin19, hotwMaskMax19;
  float4 hotwMaskMin20, hotwMaskMax20;
  float4 hotwMaskMin21, hotwMaskMax21;
  float4 hotwMaskMin22, hotwMaskMax22;
  float4 hotwMaskMin23, hotwMaskMax23;
  float4 hotwMaskMin24, hotwMaskMax24;
  float4 hotwMaskMin25, hotwMaskMax25;
  float4 hotwMaskMin26, hotwMaskMax26;
  float4 hotwMaskMin27, hotwMaskMax27;
  float4 hotwMaskMin28, hotwMaskMax28;
  float4 hotwMaskMin29, hotwMaskMax29;
  float4 hotwMaskMin30, hotwMaskMax30;
  float4 hotwMaskMin31, hotwMaskMax31;
  float4 hotwMaskMin32, hotwMaskMax32;
  float4 hotwMaskMin33, hotwMaskMax33;
  float4 hotwMaskMin34, hotwMaskMax34;
  float4 hotwMaskMin35, hotwMaskMax35;
  float4 hotwMaskMin36, hotwMaskMax36;
  float4 hotwMaskMin37, hotwMaskMax37;
  float4 hotwMaskMin38, hotwMaskMax38;
  float4 hotwMaskMin39, hotwMaskMax39;
  float4 hotwMaskMin40, hotwMaskMax40;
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
  if (inside<0.5 && hotwMaskHotwCount>2.5) inside=PMMaskContains(p,hotwMaskMin11.xyz,hotwMaskMax11.xyz);
  if (inside<0.5 && hotwMaskHotwCount>3.5) inside=PMMaskContains(p,hotwMaskMin12.xyz,hotwMaskMax12.xyz);
  if (inside<0.5 && hotwMaskHotwCount>4.5) inside=PMMaskContains(p,hotwMaskMin13.xyz,hotwMaskMax13.xyz);
  if (inside<0.5 && hotwMaskHotwCount>5.5) inside=PMMaskContains(p,hotwMaskMin14.xyz,hotwMaskMax14.xyz);
  if (inside<0.5 && hotwMaskHotwCount>6.5) inside=PMMaskContains(p,hotwMaskMin15.xyz,hotwMaskMax15.xyz);
  if (inside<0.5 && hotwMaskHotwCount>7.5) inside=PMMaskContains(p,hotwMaskMin16.xyz,hotwMaskMax16.xyz);
  if (inside<0.5 && hotwMaskHotwCount>8.5) inside=PMMaskContains(p,hotwMaskMin17.xyz,hotwMaskMax17.xyz);
  if (inside<0.5 && hotwMaskHotwCount>9.5) inside=PMMaskContains(p,hotwMaskMin18.xyz,hotwMaskMax18.xyz);
  if (inside<0.5 && hotwMaskHotwCount>10.5) inside=PMMaskContains(p,hotwMaskMin19.xyz,hotwMaskMax19.xyz);
  if (inside<0.5 && hotwMaskHotwCount>11.5) inside=PMMaskContains(p,hotwMaskMin20.xyz,hotwMaskMax20.xyz);
  if (inside<0.5 && hotwMaskHotwCount>12.5) inside=PMMaskContains(p,hotwMaskMin21.xyz,hotwMaskMax21.xyz);
  if (inside<0.5 && hotwMaskHotwCount>13.5) inside=PMMaskContains(p,hotwMaskMin22.xyz,hotwMaskMax22.xyz);
  if (inside<0.5 && hotwMaskHotwCount>14.5) inside=PMMaskContains(p,hotwMaskMin23.xyz,hotwMaskMax23.xyz);
  if (inside<0.5 && hotwMaskHotwCount>15.5) inside=PMMaskContains(p,hotwMaskMin24.xyz,hotwMaskMax24.xyz);
  if (inside<0.5 && hotwMaskHotwCount>16.5) inside=PMMaskContains(p,hotwMaskMin25.xyz,hotwMaskMax25.xyz);
  if (inside<0.5 && hotwMaskHotwCount>17.5) inside=PMMaskContains(p,hotwMaskMin26.xyz,hotwMaskMax26.xyz);
  if (inside<0.5 && hotwMaskHotwCount>18.5) inside=PMMaskContains(p,hotwMaskMin27.xyz,hotwMaskMax27.xyz);
  if (inside<0.5 && hotwMaskHotwCount>19.5) inside=PMMaskContains(p,hotwMaskMin28.xyz,hotwMaskMax28.xyz);
  if (inside<0.5 && hotwMaskHotwCount>20.5) inside=PMMaskContains(p,hotwMaskMin29.xyz,hotwMaskMax29.xyz);
  if (inside<0.5 && hotwMaskHotwCount>21.5) inside=PMMaskContains(p,hotwMaskMin30.xyz,hotwMaskMax30.xyz);
  if (inside<0.5 && hotwMaskHotwCount>22.5) inside=PMMaskContains(p,hotwMaskMin31.xyz,hotwMaskMax31.xyz);
  if (inside<0.5 && hotwMaskHotwCount>23.5) inside=PMMaskContains(p,hotwMaskMin32.xyz,hotwMaskMax32.xyz);
  if (inside<0.5 && hotwMaskHotwCount>24.5) inside=PMMaskContains(p,hotwMaskMin33.xyz,hotwMaskMax33.xyz);
  if (inside<0.5 && hotwMaskHotwCount>25.5) inside=PMMaskContains(p,hotwMaskMin34.xyz,hotwMaskMax34.xyz);
  if (inside<0.5 && hotwMaskHotwCount>26.5) inside=PMMaskContains(p,hotwMaskMin35.xyz,hotwMaskMax35.xyz);
  if (inside<0.5 && hotwMaskHotwCount>27.5) inside=PMMaskContains(p,hotwMaskMin36.xyz,hotwMaskMax36.xyz);
  if (inside<0.5 && hotwMaskHotwCount>28.5) inside=PMMaskContains(p,hotwMaskMin37.xyz,hotwMaskMax37.xyz);
  if (inside<0.5 && hotwMaskHotwCount>29.5) inside=PMMaskContains(p,hotwMaskMin38.xyz,hotwMaskMax38.xyz);
  if (inside<0.5 && hotwMaskHotwCount>30.5) inside=PMMaskContains(p,hotwMaskMin39.xyz,hotwMaskMax39.xyz);
  if (inside<0.5 && hotwMaskHotwCount>31.5) inside=PMMaskContains(p,hotwMaskMin40.xyz,hotwMaskMax40.xyz);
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
