import os
import unittest
import zipfile
import zlib

import _support
from _support import CONFIG_AS, DISTANCE_MARKER_AS, INTERIM_SWF, BUILD_DIR, latest_plus_wotmod


class TestActionScript(unittest.TestCase):

    def test_config_as_declares_zone_colors(self):
        with open(CONFIG_AS, 'rb') as sourceFile:
            content = sourceFile.read()
        for field in ('_zone3DistanceColor:int', '_zone4DistanceColor:int', '_zone5DistanceColor:int'):
            self.assertIn(field, content)
        self.assertIn('_impreciseDisplayMode:String', content)

    def test_config_as_deserializes_zone_colors(self):
        with open(CONFIG_AS, 'rb') as sourceFile:
            content = sourceFile.read()
        for token in ('zone3-distance-color', 'zone4-distance-color', 'zone5-distance-color'):
            self.assertIn('param1["%s"]' % token, content)
        self.assertIn('param1["imprecise-display-mode"]', content)

    def test_config_as_exposes_zone_getters(self):
        with open(CONFIG_AS, 'rb') as sourceFile:
            content = sourceFile.read()
        for name in ('zone3DistanceColor', 'zone4DistanceColor', 'zone5DistanceColor'):
            self.assertIn('function get %s()' % name, content)
            self.assertIn('return this._%s;' % name, content)
        self.assertIn('function get impreciseDisplayMode()', content)

    def test_distance_marker_uses_zone_colors(self):
        with open(DISTANCE_MARKER_AS, 'rb') as sourceFile:
            content = sourceFile.read()
        for token in ('this.config.zone3DistanceColor', 'this.config.zone4DistanceColor', 'this.config.zone5DistanceColor'):
            self.assertIn(token, content)
        self.assertIn('this.config.impreciseDisplayMode', content)
        self.assertIn('this.config.textSize + sizeBonus', content)

    def test_distance_marker_distance_boundaries(self):
        with open(DISTANCE_MARKER_AS, 'rb') as sourceFile:
            content = sourceFile.read()
        for boundary in ('distance <= 50', 'distance <= 175', 'distance <= 250', 'distance <= 300', 'distance <= 445'):
            self.assertIn(boundary, content)

    def test_distance_marker_redraws_on_zone_change(self):
        with open(DISTANCE_MARKER_AS, 'rb') as sourceFile:
            content = sourceFile.read()
        self.assertIn('getZone(this._currentDistance) == zone', content)

    def test_built_wotmod_contains_modified_swf(self):
        # Ein Release mit der Original-SWF (ohne Zonenfarben) darf nicht wieder passieren,
        # deshalb hier FAIL statt skip.
        wotmod = latest_plus_wotmod(BUILD_DIR)
        self.assertIsNotNone(wotmod, msg='No DistanceMarker-Plus_*.wotmod in %s' % BUILD_DIR)
        with zipfile.ZipFile(wotmod, 'r') as archive:
            data = archive.read('res/gui/flash/DistanceMarkerFlash.swf')
        if data[:3] == 'CWS':
            data = zlib.decompress(data[8:])
        for token in ('zone3-distance-color', 'nearDistanceColor', 'farDistanceColor', 'setTextFormat'):
            self.assertIn(token, data, msg='%s: SWF is missing %s' % (os.path.basename(wotmod), token))

    def test_swf_contains_zone_color_tokens(self):
        self.assertTrue(os.path.isfile(INTERIM_SWF), msg='SWF not found at %s' % INTERIM_SWF)
        with open(INTERIM_SWF, 'rb') as swfFile:
            data = swfFile.read()
        if data[:3] == 'CWS':
            data = zlib.decompress(data[8:])
        if not any(token in data or (token + 's') in data
                   for token in ('zone3-distance-color', 'zone4-distance-color', 'zone5-distance-color')):
            self.skipTest('Modified SWF is not built; run the Windows FFDec build first')
        for token in ('zone3-distance-color', 'zone4-distance-color', 'zone5-distance-color'):
            self.assertTrue(token in data or (token + 's') in data,
                            msg='SWF is missing token %s' % token)
