# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Read-only DXGI output diagnostics. Never changes HDR or display settings."""
import ctypes as c
from ctypes import wintypes as w
import json, uuid

P=c.c_void_p
HRESULT=c.c_long
class GUID(c.Structure):
    _fields_=[('data',c.c_ubyte*16)]
    def __init__(self,value):
        super().__init__();self.data[:]=uuid.UUID(value).bytes_le
class OutputDesc(c.Structure):
    _fields_=[('name',w.WCHAR*32),('bounds',w.RECT),('attached',w.BOOL),('rotation',c.c_uint),
              ('monitor',w.HMONITOR),('bits',c.c_uint),('colorSpace',c.c_uint),
              ('red',c.c_float*2),('green',c.c_float*2),('blue',c.c_float*2),('white',c.c_float*2),
              ('minimum',c.c_float),('maximum',c.c_float),('fullFrame',c.c_float)]
def method(obj,index,result,*args):
    address=c.cast(obj,c.POINTER(c.POINTER(P))).contents[index]
    return c.WINFUNCTYPE(result,P,*args)(address)
def check(hr):
    if hr<0:raise OSError(f'DXGI HRESULT 0x{hr&0xffffffff:08x}')
def release(obj):
    if obj:method(obj,2,c.c_uint)(obj)
def inspect():
    dxgi=c.WinDLL('dxgi');factory=P();outputs=[]
    create=dxgi.CreateDXGIFactory1
    create.argtypes=[c.POINTER(GUID),c.POINTER(P)];create.restype=HRESULT
    check(create(c.byref(GUID('770aae78-f26f-4dba-a829-253c83d1b387')),c.byref(factory)))
    try:
        adapterIndex=0
        while True:
            adapter=P();hr=method(factory,12,HRESULT,c.c_uint,c.POINTER(P))(factory,adapterIndex,c.byref(adapter))
            if hr&0xffffffff==0x887a0002:break
            check(hr)
            try:
                outputIndex=0
                while True:
                    output=P();hr=method(adapter,7,HRESULT,c.c_uint,c.POINTER(P))(adapter,outputIndex,c.byref(output))
                    if hr&0xffffffff==0x887a0002:break
                    check(hr);modern=P()
                    try:
                        check(method(output,0,HRESULT,c.POINTER(GUID),c.POINTER(P))(output,c.byref(GUID('068346e8-aaec-4b84-add7-137f513f77a1')),c.byref(modern)))
                        desc=OutputDesc();check(method(modern,27,HRESULT,c.POINTER(OutputDesc))(modern,c.byref(desc)))
                        outputs.append({'device':desc.name,'attached':bool(desc.attached),'bitsPerColor':desc.bits,
                            'colorSpace':desc.colorSpace,'hdrAdvancedColor':desc.colorSpace==12,
                            'bounds':[desc.bounds.left,desc.bounds.top,desc.bounds.right,desc.bounds.bottom],
                            'minNits':desc.minimum,'maxNits':desc.maximum,'fullFrameNits':desc.fullFrame})
                    finally:release(modern);release(output)
                    outputIndex+=1
            finally:release(adapter)
            adapterIndex+=1
    finally:release(factory)
    return outputs
if __name__=='__main__':print(json.dumps(inspect(),indent=2))
