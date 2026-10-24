// Adapted with permission from PMDepthMask V025 (HOTW ground cutoff).
// V022 cached-mask compositor only. No depth reconstruction or PM box walks.
// Both restoration and cached visualization use this exact coverage routine.
#ifndef PM_CACHED_COVERAGE_V022
#define PM_CACHED_COVERAGE_V022
float PMCachedAt(float2 uv,bool silhouetteOnly) {
  if (any(uv<0.0) || any(uv>1.0)) return 0.0;
  float4 mask=tex2Dlod(maskTex,float4(uv,0,0));
  // Green is current geometry. Red also contains the longer world sweep.
  // Only the tight geometry guard may restore pixels belonging to the road.
  return silhouetteOnly ? mask.g : mask.r;
}
// Sparse disk-like dilation. Each ring checks 8 directions against the already
// computed binary texture; no added depth/PM queries and no extra render pass.
// Closely spaced rings keep narrow fingers inside the guard at every radius.
float PMCachedRing(float2 uv,float2 radius,bool silhouetteOnly) {
  float2 diag=radius*0.70710678;
  float hit=PMCachedAt(uv+float2(radius.x,0),silhouetteOnly);
  hit=max(hit,PMCachedAt(uv-float2(radius.x,0),silhouetteOnly));
  hit=max(hit,PMCachedAt(uv+float2(0,radius.y),silhouetteOnly));
  hit=max(hit,PMCachedAt(uv-float2(0,radius.y),silhouetteOnly));
  hit=max(hit,PMCachedAt(uv+diag,silhouetteOnly));
  hit=max(hit,PMCachedAt(uv-diag,silhouetteOnly));
  hit=max(hit,PMCachedAt(uv+float2(diag.x,-diag.y),silhouetteOnly));
  hit=max(hit,PMCachedAt(uv+float2(-diag.x,diag.y),silhouetteOnly));
  return hit;
}
float PMCachedCoverage(float2 uv,bool silhouetteOnly) {
  float c=PMCachedAt(uv,silhouetteOnly);
  // Feather outside the protected geometry. Averaging the core itself lets
  // native blur leak through narrow fingers and moving shifter hands.
  if (c>=0.999) return c;
  if (hotwMaskExpansionPx<0.05) return c;
  float inner=max(0.0,hotwMaskExpansionPx-hotwMaskFeatherPx);
  [loop]
  for (int i=1;i<=8;i++) {
    float radius=hotwMaskExpansionPx*((float)i/8.0);
    if (PMCachedRing(uv,hotwMaskInvViewport.xy*radius,silhouetteOnly)>0.5) {
      if (radius<=inner || hotwMaskFeatherPx<0.05) return 1.0;
      // Ring indices alone quantize the fade: the former 6 px feather was
      // exactly one ring wide and jumped directly from opaque to transparent.
      // Refine only the outer transition, on the cached texture. Keep the
      // protected core solid and avoid extra depth queries/render passes.
      float low=hotwMaskExpansionPx*((float)(i-1)/8.0);
      float high=radius;
      [unroll]
      for (int j=0;j<4;j++) {
        float middle=(low+high)*0.5;
        if (PMCachedRing(uv,hotwMaskInvViewport.xy*middle,silhouetteOnly)>0.5) high=middle;
        else low=middle;
      }
      return max(c,1.0-smoothstep(inner,hotwMaskExpansionPx,high));
    }
  }
  return c;
}
#endif
