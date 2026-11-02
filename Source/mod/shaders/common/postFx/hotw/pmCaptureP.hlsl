// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
// Capture clean scene color before native motion blur.
// Capture the unblurred backbuffer immediately before the native blur pass.
#include "shaders/common/postFx/hotw/pmDepthCommon.hlsl"
float4 main(PMMaskPSInput IN):SV_TARGET0 {
  return tex2Dlod(sceneTex,float4(IN.uv0,0,0));
}
