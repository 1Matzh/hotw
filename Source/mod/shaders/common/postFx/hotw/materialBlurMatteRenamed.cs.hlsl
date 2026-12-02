
#define PFX_COMPUTE 1
#include "shaders/common/postFx/postFx.h.hlsl"

Texture2D<float4> sceneColor : register(t0);
Texture2D<float2> velocity : register(t1);
Texture2D<float4> surface : register(t2);
cbuffer perDraw : register(b0)
{
    POSTFX_UNIFORMS;
    float blurStrength;
    float2 sceneJitterUV;
    float2 sceneColorJitterUV;
};
#include "shaders/common/postFx/postFxCompute.h.hlsl"

int2 pixelAt(float2 uv, uint2 extent)
{
    return clamp(int2(uv * extent), int2(0, 0), int2(extent) - 1);
}

bool protectedSurface(float2 uv, uint2 extent)
{
    return abs(surface[pixelAt(uv, extent)].b - 0.99215686275) < 0.002;
}

PFX_NUMTHREADS
void main(uint3 threadId : SV_DispatchThreadID)
{
    uint2 pixel;
    if (!postFxComputeThread(threadId, pixel))
        return;

    float2 colorUV = postFxComputeUv(threadId);
    // The upscaler resolves scene color at display resolution. The material
    // and velocity buffers still use the jittered render-resolution projection.
    float2 bufferUV = colorUV + sceneJitterUV - sceneColorJitterUV;
    uint2 colorSize, motionSize, surfaceSize;
    sceneColor.GetDimensions(colorSize.x, colorSize.y);
    velocity.GetDimensions(motionSize.x, motionSize.y);
    surface.GetDimensions(surfaceSize.x, surfaceSize.y);
    float4 center = sceneColor[pixelAt(viewportCoordToRenderTarget(colorUV,rtParams0),colorSize)];
    bool marked = protectedSurface(viewportCoordToRenderTarget(bufferUV,rtParams2),surfaceSize);
    if (marked)
    {
        pfxOut[pixel] = center;
        return;
    }

    float2 motion = velocity[pixelAt(viewportCoordToRenderTarget(bufferUV,rtParams1),motionSize)] * blurStrength;
    float lengthInPixels = length(motion * colorSize);
    if (lengthInPixels < 0.7)
    {
        pfxOut[pixel] = center;
        return;
    }
    motion *= min(1.0, 24.0 / lengthInPixels);
    float4 total = center;
    float weight = 1;
    [unroll]
    for (int sampleIndex = -4; sampleIndex <= 4; ++sampleIndex)
    {
        if (sampleIndex == 0)
            continue;
        float2 offset = motion * (sampleIndex / 8.0);
        if (protectedSurface(viewportCoordToRenderTarget(bufferUV + offset,rtParams2),surfaceSize))
            continue;
        total += sceneColor[pixelAt(viewportCoordToRenderTarget(colorUV + offset,rtParams0),colorSize)];
        weight += 1;
    }
    pfxOut[pixel] = total / weight;
}
