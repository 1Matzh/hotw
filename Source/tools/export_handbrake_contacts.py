# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# See LICENSE or the packaged hotw/code-license.txt for permissions and restrictions.
"""Measure prop-local grip centres from the installed vehicle meshes."""
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import re

import numpy as np

from export_shifter_contacts import extract, extract_cached

GAME = Path('G:/SteamLibrary/steamapps/common/BeamNG.drive/content/vehicles')
OUTPUT = Path(__file__).resolve().parents[1] / 'mod/hotw/handbrakeContacts.json'
SIGNAL = re.compile(r'^\s*\[\s*"parkingbrake(?:_input)?"\s*,\s*"([^"\n]+)"', re.I | re.M)
HANDLE = re.compile(r'hand_?brake|parking_?brake|pbrake|(?:^|_)hb_(?:lever|knob)', re.I)
EXCLUDED = re.compile(r'pedal|switch|button|rod|boot|mount|housing|cable|cover|light', re.I)
PEDALS = {'bluebuck_parkingbrake', 'fullsize_parkingbrake', 'lansdale_parking_brake',
          'legran_parkingbrake', 'moonhawk_parkingbrake', 'pickup_facelift_parkingbrake',
          'roamer_parkingbrake', 'van_parkingbrake', 'wendover_parkingbrake'}


def grip(points, _, name):
    if name.lower().startswith('miramar_parkingbrake'):
        # The Miramar is a pull handle. The cap is the wide end near the
        # mesh origin; the far end of the thin shaft stays inside the dash.
        selected = points[abs(points[:, 0]) > .025]
    elif 'knob' in name.lower() or max(np.ptp(points, axis=0)) < .075:
        selected = points
    else:
        # The local pivot is at the root. Sample the cap and the grip behind it.
        distance = np.linalg.norm(points, axis=1)
        farthest = points[np.argmax(distance)]
        axial = points @ (farthest / np.linalg.norm(farthest))
        selected = points[axial >= axial.max() - .055]
    return (selected.min(axis=0) + selected.max(axis=0)) * .5


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extra-archive', action='append', type=Path, default=[])
    args = parser.parse_args()
    stock = sorted(GAME.glob('*.zip'))
    archives = [*stock, *args.extra_archive]
    wanted = set()
    for archive in archives:
        with ZipFile(archive) as vehicle:
            for path in vehicle.namelist():
                if path.endswith('.jbeam'):
                    signals = SIGNAL.findall(vehicle.read(path).decode('utf-8-sig', errors='replace'))
                    wanted.update(n for n in signals if HANDLE.search(n) and not EXCLUDED.search(n))
    wanted.difference_update(PEDALS)
    contacts = {}
    for paths, readers in (
        (stock, (('.dae', extract), ('.cdae', extract_cached))),
        (args.extra_archive, (('.cdae', extract_cached), ('.dae', extract))),
    ):
        for extension, reader in readers:
            for archive in paths:
                with ZipFile(archive) as vehicle:
                    for path in vehicle.namelist():
                        remaining = wanted - contacts.keys()
                        if not remaining or not path.endswith(extension):
                            continue
                        raw = vehicle.read(path)
                        if any(name.encode() in raw for name in remaining):
                            contacts.update(reader(raw, remaining, grip))
    data = {'schema': 1, 'props': dict(sorted(contacts.items())), 'pedals': dict.fromkeys(sorted(PEDALS), True)}
    OUTPUT.write_text(json.dumps(data, indent=2) + '\n')
    print(f'Measured {len(contacts)} handbrake grips. Unmeasured props: {sorted(wanted - contacts.keys())}')


if __name__ == '__main__':
    main()
