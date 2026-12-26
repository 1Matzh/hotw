# Hands on the Wheel (HOTW)
# Copyright (c) 2026 1Matzh. All rights reserved.
# Contributions to HOTW are allowed under the HOTW Code Use and Contribution License.
# See LICENSE or the packaged hotw/code-license.txt for the full terms.
"""The complete mesh must use the same converted rest axes as the proven rig."""
from pathlib import Path
import xml.etree.ElementTree as E
import numpy as np

base = Path(__file__).resolve().parents[1] / 'mod/hotw/rigged'
ns = {'c': 'http://www.collada.org/2005/11/COLLADASchema'}

def binds(doc):
    for skin in doc.findall('.//c:skin', ns):
        names = skin.find('c:source/c:Name_array', ns).text.split()
        matrices = np.fromstring(skin.findall('c:source/c:float_array', ns)[0].text,
                                 sep=' ').reshape(-1, 4, 4)
        yield from zip(names, matrices)

reference = dict(binds(E.parse(base / 'driver.dae')))
for name, matrix in binds(E.parse(base / 'fullbody.dae')):
    np.testing.assert_allclose(matrix, reference[name], atol=2e-6)
print('PASS: every full-body inverse bind matches the verified driver skeleton.')
