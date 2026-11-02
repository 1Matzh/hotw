// Hands on the Wheel (HOTW)
// Copyright (c) 2026 1Matzh. All rights reserved.
// Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
// Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
// Cache depth and motion-sweep coverage before restoring the clean driver image.
#include "shaders/common/postFx/hotw/pmDepthCommon.hlsl"
float4 main(PMMaskPSInput IN):SV_TARGET0 {
  float core, added;
  PMMaskEvaluate(IN.uv0,core,added);
  float coverage=max(core,added);
  return float4(coverage,core,added,1.0);
}
