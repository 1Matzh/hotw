// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
// Composite clean driver RGB over native blur using cached, feathered coverage.
#include "shaders/common/postFx/postFx.h.hlsl"
#include "shaders/common/hlsl.h"
struct PMMaskPSInput { float4 hpos:SV_POSITION; float2 uv0:TEXCOORD0; };
cbuffer perDraw {
  float2 nearFar;
  float hotwMaskRawScale;
  float hotwMaskGroundCutoff;
  float hotwMaskUseHotwGround;
  float hotwMaskHasTarget;
  float hotwMaskHotwCount;
  float hotwMaskFeatherPx;
  float hotwMaskExpansionPx;
  float hotwMaskDebug;
  float4 hotwMaskHotwRect;
  float4 hotwMaskInvViewport;
  float4 hotwMaskCamRight;
  float4 hotwMaskCamForward;
  float4 hotwMaskCamUp;
  float4 hotwMaskProjection;
  float4 hotwMaskHotwGroundOrigin;
  float4 hotwMaskHotwGroundSlope;
};
uniform_sampler2D(sceneTex,0);
uniform_sampler2D(cleanTex,1);
uniform_sampler2D(maskTex,2);
uniform_sampler2D(sceneDepth,4);
#include "shaders/common/postFx/hotw/pmHotwGroundClip.hlsl"
#include "shaders/common/postFx/hotw/pmCachedCoverage.hlsl"
float4 main(PMMaskPSInput IN):SV_TARGET0 {
  float2 uv=IN.uv0;
  // Only touch the mask target inside the pre-expanded CPU-provided ROIs.
  bool inHotw=hotwMaskHotwCount>0.5 && all(uv>=hotwMaskHotwRect.xy) && all(uv<=hotwMaskHotwRect.zw);
  if (hotwMaskHasTarget<0.5 || !inHotw) return tex2Dlod(sceneTex,float4(uv,0,0));
  // Road stays blurred beyond the local silhouette guard. A blanket road
  // veto leaves native hand/body streaks immediately outside the character.
  float coverage=PMCachedCoverage(uv,PMHotwPixelIsRoad(uv));
  float4 blurred=tex2Dlod(sceneTex,float4(uv,0,0));
  if (coverage<=0.0) return blurred;
  float4 clean=tex2Dlod(cleanTex,float4(uv,0,0));
  // Restore color only; retain the native pass's alpha/auxiliary channel.
  float4 restored=float4(lerp(blurred.rgb,clean.rgb,coverage),blurred.a);
  if (hotwMaskDebug>0.5) restored.rgb=lerp(restored.rgb,float3(0.08,0.95,0.65),coverage*0.65);
  return restored;
}
