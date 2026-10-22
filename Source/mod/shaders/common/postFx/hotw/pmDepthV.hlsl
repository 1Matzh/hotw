// Adapted with permission from PMDepthMask V025 (HOTW ground cutoff).
#include "shaders/common/postFx/hotw/pmDepthCommon.hlsl"
PMMaskPSInput main(PMMaskVSInput IN) {
  PMMaskPSInput OUT;
  OUT.hpos=float4(IN.position.xyz,1.0);
  OUT.uv0=IN.uv;
  return OUT;
}
