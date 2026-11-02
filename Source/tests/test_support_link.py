# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Support button uses the game's clipboard and reports success/failure."""
from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools/vendor'))
from lupa.luajit21 import LuaRuntime
lua=LuaRuntime(unpack_returned_tuples=True)
lua.globals().support=lua.execute((root/'mod/lua/common/hotw/supportLink.lua').read_text())
lua.execute('''
local expected='https://buymeacoffee.com/1matzh'
local copied
function setClipboard(value) copied=value end
function getClipboard() return copied end
local result=support.copy()
assert(result.success and copied==expected and result.url==expected)
assert(result.message:find('Paste it into your browser',1,true))
setClipboard=nil
result=support.copy(); assert(not result.success and result.message:find(expected,1,true))
setClipboard=function() error('Test failure') end
assert(not support.copy().success)
setClipboard=function() end; copied='unchanged'
assert(not support.copy().success,'A silent clipboard failure must not report success')
''')
print('PASS: exact support URL, native clipboard, feedback and clipboard failure.')
