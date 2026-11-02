"""Apply the HOTW code notice to first-party source files only."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOTICE = [
    'Hands on the Wheel (HOTW)',
    'Copyright (c) 2026 1Matzh. All rights reserved.',
    'Unauthorized copying, modification, redistribution, reuse or sale is prohibited.',
    'Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.',
]
PREFIX = {'.lua':'--', '.py':'#', '.ps1':'#', '.js':'//', '.ts':'//', '.hlsl':'//', '.cs':'//'}

def source_files():
    for folder in ('mod', 'tools', 'tests'):
        for path in (ROOT/'Source'/folder).rglob('*'):
            if path.is_file() and 'vendor' not in path.parts and path.suffix in {*PREFIX, '.vue', '.html', '.css'}:
                yield path

def header(path):
    if path.suffix in {'.vue', '.html'}:
        return '<!--\n'+'\n'.join(NOTICE)+'\n-->\n'
    if path.suffix=='.css':
        return '/*\n'+'\n'.join(NOTICE)+'\n*/\n'
    return ''.join(PREFIX[path.suffix]+' '+line+'\n' for line in NOTICE)

def main():
    changed=0
    for path in source_files():
        raw=path.read_bytes();bom=raw.startswith(b'\xef\xbb\xbf')
        content=raw.decode('utf-8-sig');newline='\r\n' if '\r\n' in content else '\n'
        if NOTICE[1] in content[:600]:
            continue
        offset=0
        lines=content.splitlines(keepends=True)
        if lines and lines[0].startswith('#!'):
            offset=len(lines[0])
        if path.suffix=='.py':
            for line in lines[:2]:
                if 'coding:' in line or 'coding=' in line:
                    offset=content.index(line)+len(line)
        text=content[:offset]+header(path).replace('\n',newline)+content[offset:]
        path.write_bytes((b'\xef\xbb\xbf' if bom else b'')+text.encode('utf-8'))
        changed+=1
    (ROOT/'Source/mod/hotw/code-license.txt').write_bytes((ROOT/'LICENSE').read_bytes())
    print(f'Updated {changed} first-party source notices; third-party dependencies excluded.')

if __name__=='__main__':
    main()
