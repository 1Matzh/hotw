// Adapted with permission from PMDepthMask V025 (HOTW ground cutoff).
// V022 cached-mask compositor only. No depth reconstruction or PM box walks.
// Both restoration and cached visualization use this exact coverage routine.
#ifndef PM_CACHED_COVERAGE_V022
#define PM_CACHED_COVERAGE_V022
float PMCachedAt(float2 uv) {
  return tex2Dlod(maskTex,float4(uv,0,0)).r;
}
float PMCachedSoft(float2 uv, float center) {
  if (hotwMaskFeatherPx<0.05) return center;
  float2 r=hotwMaskInvViewport.xy*hotwMaskFeatherPx;
  float2 h=r*0.5;
  float sum=4.0*center;
  sum+=2.0*PMCachedAt(uv+float2(h.x,0.0));
  sum+=2.0*PMCachedAt(uv-float2(h.x,0.0));
  sum+=2.0*PMCachedAt(uv+float2(0.0,h.y));
  sum+=2.0*PMCachedAt(uv-float2(0.0,h.y));
  sum+=PMCachedAt(uv+float2(r.x,0.0));
  sum+=PMCachedAt(uv-float2(r.x,0.0));
  sum+=PMCachedAt(uv+float2(0.0,r.y));
  sum+=PMCachedAt(uv-float2(0.0,r.y));
  return saturate(sum*(1.0/16.0));
}
// Sparse disk-like dilation. Each ring checks 8 directions against the already
// computed binary texture; no added depth/PM queries and no extra render pass.
// Three radial scales avoid an empty center for thin rotors and wheel edges.
float PMCachedRing(float2 uv, float2 radius) {
  float2 diag=radius*0.70710678;
  float hit=PMCachedAt(uv+float2(radius.x,0));
  hit=max(hit,PMCachedAt(uv-float2(radius.x,0)));
  hit=max(hit,PMCachedAt(uv+float2(0,radius.y)));
  hit=max(hit,PMCachedAt(uv-float2(0,radius.y)));
  hit=max(hit,PMCachedAt(uv+diag));
  hit=max(hit,PMCachedAt(uv-diag));
  hit=max(hit,PMCachedAt(uv+float2(diag.x,-diag.y)));
  hit=max(hit,PMCachedAt(uv+float2(-diag.x,diag.y)));
  return hit;
}
float PMCachedCoverage(float2 uv) {
  float c=PMCachedAt(uv);
  // Feather outside the protected geometry. Averaging the core itself lets
  // native blur leak through narrow fingers and moving shifter hands.
  float coverage=max(c,PMCachedSoft(uv,c));
  // Baseline path is identical to V020 and uses only the 9 existing taps.
  if (hotwMaskExpansionPx<0.05 || coverage>=0.999) return coverage;
  float2 step=hotwMaskInvViewport.xy*(hotwMaskExpansionPx/3.0);
  // Closest hits become opaque; outermost hits blend into the background when
  // feathering is enabled. All sample positions are screen-pixel units.
  if (PMCachedRing(uv,step)>0.5) return 1.0;
  if (PMCachedRing(uv,step*2.0)>0.5) return 1.0;
  // >24 px needs intermediate rings to avoid 16px radial gaps at a 48px
  // radius. No extra taps or cost for the established 0..24px V021 range.
  if (hotwMaskExpansionPx>24.0) {
    if (PMCachedRing(uv,step*0.5)>0.5) return 1.0;
    if (PMCachedRing(uv,step*1.5)>0.5) return 1.0;
    if (PMCachedRing(uv,step*2.5)>0.5) return 1.0;
  }
  float outer=PMCachedRing(uv,step*3.0);
  // V021's weight reached zero above 24px feather, making the far ring
  // ineffective at the new 48px setting. Preserve its exact <=12px curve,
  // then retain half-opacity at higher feather settings.
  float edgeWeight=hotwMaskFeatherPx<0.05 ? 1.0 : 1.0-0.50*(min(hotwMaskFeatherPx,12.0)/12.0);
  return max(coverage,outer*edgeWeight);
}
#endif
