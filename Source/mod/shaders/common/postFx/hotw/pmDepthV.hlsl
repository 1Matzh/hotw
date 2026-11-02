// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
// Fullscreen vertex transform for HOTW depth protection.
#include "shaders/common/postFx/hotw/pmDepthCommon.hlsl"
PMMaskPSInput main(PMMaskVSInput IN) {
  PMMaskPSInput OUT;
  OUT.hpos=float4(IN.position.xyz,1.0);
  OUT.uv0=IN.uv;
  return OUT;
}
