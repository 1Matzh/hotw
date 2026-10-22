// Adapted with permission from PMDepthMask V025 (HOTW ground cutoff).
// Capture the unblurred backbuffer immediately before the native blur pass.
#include "shaders/common/postFx/hotw/pmDepthCommon.hlsl"
float4 main(PMMaskPSInput IN):SV_TARGET0 {
  return tex2Dlod(sceneTex,float4(IN.uv0,0,0));
}
