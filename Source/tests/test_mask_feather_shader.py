# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Execute the production coverage HLSL on D3D11 WARP, without starting BeamNG.

Only texture sampling is replaced by a deterministic binary mask. This catches
quantized fades that Lua lifecycle tests and shader compilation cannot detect.
"""
from pathlib import Path
import ctypes as C
import struct

root = Path(__file__).resolve().parents[1]
source = (root / 'mod/shaders/common/postFx/hotw/pmCachedCoverage.hlsl').read_text()
source = source.replace('tex2Dlod(maskTex,float4(uv,0,0))', 'TestMask(uv)')
shader = r'''
static const float4 hotwMaskInvViewport = float4(1.0/512.0,1.0/512.0,0,0);
static const float hotwMaskFeatherPx = 24.0;
static const float hotwMaskExpansionPx = 66.0;
float4 TestMask(float2 uv) {
  // A swept red mask extends 16 px beyond current geometry in green.
  return float4(uv.x<=0.5+16.0/512.0,uv.x<=0.5,0,1);
}
''' + source + r'''
RWStructuredBuffer<float> output : register(u0);
[numthreads(64,1,1)]
void main(uint3 id : SV_DispatchThreadID) {
  if (id.x>=512) return;
  float distance = -20.0 + (float)id.x*0.25;
  float2 uv = float2(0.5+distance/512.0,0.5);
  output[id.x] = PMCachedCoverage(uv,true);
  output[512+id.x] = PMCachedCoverage(uv,false);
}
'''

P = C.c_void_p
U = C.c_uint
H = C.c_long


def check(hr):
    if hr < 0:
        raise RuntimeError(f'D3D HRESULT 0x{hr & 0xffffffff:08x}')


def method(obj, index, result, *arguments):
    address = C.cast(obj, C.POINTER(C.POINTER(P))).contents[index]
    return C.WINFUNCTYPE(result, P, *arguments)(address)


def release(obj):
    if obj:
        method(obj, 2, U)(obj)


class BufferDesc(C.Structure):
    _fields_ = [(n, U) for n in ('size', 'usage', 'bind', 'cpu', 'misc', 'stride')]


class UAVDesc(C.Structure):
    _fields_ = [(n, U) for n in ('format', 'dimension', 'first', 'count', 'flags', 'padding')]


class Mapped(C.Structure):
    _fields_ = [('data', P), ('rowPitch', U), ('depthPitch', U)]


compiler = C.WinDLL('d3dcompiler_47')
compiler.D3DCompile.argtypes = [P, C.c_size_t, C.c_char_p, P, P, C.c_char_p,
                              C.c_char_p, U, U, C.POINTER(P), C.POINTER(P)]
compiler.D3DCompile.restype = H
bytecode, errors = P(), P()
encoded = shader.encode()
hr = compiler.D3DCompile(encoded, len(encoded), b'hotw-feather-test', None, None,
                         b'main', b'cs_5_0', 0x800, 0, C.byref(bytecode), C.byref(errors))
if hr < 0:
    message = C.string_at(method(errors, 3, P)(errors)).decode() if errors else 'no shader log'
    raise AssertionError(message)
release(errors)

device, context, compute, output, staging, view = (P() for _ in range(6))
try:
    d3d = C.WinDLL('d3d11')
    d3d.D3D11CreateDevice.argtypes = [P, U, P, U, P, U, U, C.POINTER(P), P, C.POINTER(P)]
    d3d.D3D11CreateDevice.restype = H
    check(d3d.D3D11CreateDevice(None, 5, None, 0, None, 0, 7,
                              C.byref(device), None, C.byref(context)))
    check(method(device, 18, H, P, C.c_size_t, P, C.POINTER(P))(
        device, method(bytecode, 3, P)(bytecode),
        method(bytecode, 4, C.c_size_t)(bytecode), None, C.byref(compute)))
    create_buffer = method(device, 3, H, C.POINTER(BufferDesc), P, C.POINTER(P))
    check(create_buffer(device, C.byref(BufferDesc(4096, 0, 0x80, 0, 0x40, 4)), None, C.byref(output)))
    check(create_buffer(device, C.byref(BufferDesc(4096, 3, 0, 0x20000, 0, 0)), None, C.byref(staging)))
    check(method(device, 8, H, P, C.POINTER(UAVDesc), C.POINTER(P))(
        device, output, C.byref(UAVDesc(0, 1, 0, 1024, 0, 0)), C.byref(view)))
    method(context, 69, None, P, P, U)(context, compute, None, 0)
    method(context, 68, None, U, U, C.POINTER(P), P)(context, 0, 1, C.byref(view), None)
    method(context, 41, None, U, U, U)(context, 8, 1, 1)
    empty = P()
    method(context, 68, None, U, U, C.POINTER(P), P)(context, 0, 1, C.byref(empty), None)
    method(context, 47, None, P, P)(context, staging, output)
    mapped = Mapped()
    check(method(context, 14, H, P, U, U, U, C.POINTER(Mapped))(
        context, staging, 0, 1, 0, C.byref(mapped)))
    values = struct.unpack('1024f', C.string_at(mapped.data, 4096))
    method(context, 15, None, P, U)(context, staging, 0)
finally:
    for obj in (view, staging, output, compute, context, device, bytecode):
        release(obj)

road, swept = values[:512], values[512:]
for profile, offset in ((road, 0), (swept, 16)):
    for index, value in enumerate(profile):
        distance = -20 + index * .25 - offset
        assert 0 <= value <= 1, (distance, value)
        if distance <= 42:
            assert value >= .999, f'Feather weakened protected core/guard at {distance}: {value}'
        if distance >= 66:
            assert value == 0, f'Feather leaked beyond outer bound at {distance}: {value}'
    assert all(a >= b for a, b in zip(profile, profile[1:])), 'Fade reverses direction'
    assert len({round(v, 4) for v in profile if .01 < v < .99}) >= 30, 'Fade still quantized into rings'
    assert max(a - b for a, b in zip(profile, profile[4:])) < .12, 'Visible discontinuity over one pixel'
assert all(abs(swept[i+64] - road[i]) < 1e-5 for i in range(448)), 'Road must use green geometry, not red motion sweep'
print('PASS: production HLSL on D3D11 WARP; solid 42px guard, smooth 24px outer feather, no ring steps, separate road/swept coverage.')
