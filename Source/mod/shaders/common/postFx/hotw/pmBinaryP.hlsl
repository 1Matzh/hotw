// Adapted with permission from PMDepthMask V025 (HOTW ground cutoff).
// V020 cached binary mask: ONE scene-depth/motion-sweep evaluation per pixel.
// Native blur remains sandwiched between the clean capture and final restore.
#include "shaders/common/postFx/hotw/pmDepthCommon.hlsl"
float4 main(PMMaskPSInput IN):SV_TARGET0 {
  float core, added;
  PMMaskEvaluate(IN.uv0,core,added);
  float coverage=max(core,added);
  return float4(coverage,core,added,1.0);
}
