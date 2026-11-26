# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Verify source syntax and code usage notices without touching third-party dependencies."""
import ast
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
compile_lua=lua.eval('function(s,n)local f,e=loadstring(s,n);return f~=nil,e end')
extensions={'.lua','.py','.ps1','.js','.ts','.hlsl','.cs','.vue','.html','.css'}
counts={}
for folder in ('mod','addons','tools','tests'):
    for path in (root/folder).rglob('*'):
        if not path.is_file()or'vendor'in path.parts or path.suffix not in extensions:
            continue
        source=path.read_text(encoding='utf-8-sig')
        if path.is_relative_to(root/'tools/hub') or path.is_relative_to(root/'addons/hotw-hub/mod/hotw/hub') or path==root/'tools/hotw_character_catalog.py':
            assert 'Copyright (c) 2026 1Matzh' in source[:600],path
            assert 'SPDX-License-Identifier: MIT' in source[:600],path
        else:
            assert 'Copyright (c) 2026 1Matzh. All rights reserved.' in source[:600],path
            assert 'Written permission from 1Matzh is required.' in source[:600],path
        if path.suffix=='.py':ast.parse(source,filename=str(path))
        if path.suffix=='.lua':
            ok,error=compile_lua(source,str(path))
            assert ok,(path,error)
        counts[path.suffix]=counts.get(path.suffix,0)+1
assert(root/'mod/hotw/code-license.txt').read_bytes()==(root.parent/'LICENSE').read_bytes()
print('PASS: first-party code notices, Python/Lua syntax and packaged terms:',counts)
