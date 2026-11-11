# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Check edge anchors, DPI conversion, minimum sizing and maximized window protection."""
from enum import Flag, auto
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools/hub'))
import app

class FixPoint(Flag):
    NORTH = auto()
    WEST = auto()
    EAST = auto()
    SOUTH = auto()

with patch.dict(sys.modules, {'webview.window': SimpleNamespace(FixPoint=FixPoint)}):
    hub = app.Hub()
    calls = []
    hub._window = SimpleNamespace(width=1440, height=990, resize=lambda *args: calls.append(args))
    start = hub.begin_resize(960, 660)
    assert start == {'width': 1440, 'height': 990, 'scaleX': 1.5, 'scaleY': 1.5, 'minWidth': 855, 'minHeight': 720}
    for edge in ('n', 's', 'e', 'w', 'ne', 'nw', 'se', 'sw'):
        hub.resize_window(1000, 800, edge)
        anchor = (FixPoint.EAST if 'w' in edge else FixPoint.WEST) | (FixPoint.SOUTH if 'n' in edge else FixPoint.NORTH)
        assert calls[-1] == (1000, 800, anchor)
    hub.resize_window(100, 100, 'se')
    assert calls[-1][:2] == (855, 720)
    count = len(calls)
    hub._maximized = True
    hub.resize_window(1800, 1200, 'se')
    assert len(calls) == count
    for width, height, edge in ((0, 800, 'e'), (900, float('nan'), 's'), (1000, 800, 'invalid')):
        try:
            hub.resize_window(width, height, edge)
        except app.CatalogError:
            pass
        else:
            raise AssertionError('Invalid resize was accepted')

print('PASS: eight window resize anchors, display scaling, minimum dimensions and maximized state')
