# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Unauthorized copying, modification, redistribution, reuse or sale is prohibited.
# Written permission from 1Matzh is required. See LICENSE or hotw/code-license.txt.
"""Measure native actor image/control differences and compare a bounds-only A/B."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def analyze(folder):
    native = json.loads((folder / 'native-result.json').read_text(encoding='utf-8-sig'))
    assert native['success'], native.get('error')
    samples = []
    for sample in native['samples']:
        with Image.open(folder / (sample['visibleImage']+'.png')) as image:
            visible = np.asarray(image.convert('RGB'), dtype=np.int16)
        with Image.open(folder / (sample['hiddenImage']+'.png')) as image:
            hidden = np.asarray(image.convert('RGB'), dtype=np.int16)
        assert visible.shape == hidden.shape
        # A nearly black loading overlay is invalid evidence, regardless of
        # differences in its animated progress indicator between captures.
        assert (visible.max(axis=2)>16).mean() > .25, ('Loading/black capture', sample['visibleImage'])
        assert (hidden.max(axis=2)>16).mean() > .25, ('Loading/black capture', sample['hiddenImage'])
        h, w = visible.shape[:2]
        # Fixed normalized central ROI excludes HUD edges on any resolution.
        roi = (slice(round(h*150/1440), round(h*(1440-160)/1440)),
               slice(round(w*680/3440), round(w*(3440-520)/3440)))
        delta = np.abs(visible-hidden).max(axis=2)[roi]
        percent = float((delta > 32).mean()*100)
        samples.append({'character': sample['character'], 'index': sample['index'],
                        'focus': sample['focus'], 'distance': sample['distance'],
                        'frustumOutside': sample['frustumOutside'],
                        'changedPixelsPercent': percent, 'visible': percent > 1})
    return native, {'nativeEvidence': str(folder.resolve()), 'pixelThreshold': 32,
                    'visibilityThresholdPercent': 1, 'samples': samples,
                    'missing': [s for s in samples if not s['visible']]}


def compare(baseline_folder, candidate_folder, before, after):
    old, new = before['build']['overlaySha256'], after['build']['overlaySha256']
    changed = sorted(n for n in new if new[n] != old.get(n))
    assert changed==['hotw/characters/senna/fullbody.xml','hotw/characters/takumi/fullbody.xml'],changed
    lookup={(s['character'],s['index']):s for s in after['samples']}
    for a in before['samples']:
        b=lookup[(a['character'],a['index'])]
        # The parked car may settle at a slightly different world position.
        assert (a['focus'],a['distance'],a['direction'])==(b['focus'],b['distance'],b['direction'])
    for name in before['characters']:
        assert before['characters'][name]['native']['details']==after['characters'][name]['native']['details']
    selected=[s for s in before['samples']if s['focus']in ('head','body')]
    sheet=Image.new('RGB',(1200,len(selected)*280+28),(24,24,24));draw=ImageDraw.Draw(sheet)
    draw.text((12,7),'BEFORE: imported standing bounds',fill='white')
    draw.text((612,7),'AFTER: seated bounds; same skin and runtime',fill='white')
    for row,item in enumerate(selected):
        for col,(folder,sample)in enumerate(((baseline_folder,item),(candidate_folder,lookup[(item['character'],item['index'])]))):
            with Image.open(folder/(sample['visibleImage']+'.png'))as image:
                image.thumbnail((600,250));sheet.paste(image,(col*600,row*280+56))
            draw.text((col*600+12,row*280+35),f"{sample['character']} / {sample['focus']} / {sample['distance']:.2f} m",fill='white')
    sheet.save(candidate_folder/'bounds-before-after.png')
    return changed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args()
    native, report = analyze(args.evidence)
    if args.baseline:
        old_native, old_report = analyze(args.baseline)
        report['baselineMissing'] = old_report['missing']
        report['boundsOnlyChanges'] = compare(args.baseline, args.evidence, old_native, native)
        assert not report['missing'], report['missing']
        report['visibilityVerified'] = True
    (args.evidence / 'image-analysis.json').write_text(json.dumps(report, indent=2)+'\n')
    print(f"{len(report['samples'])} native samples; missing: {len(report['missing'])}.")
