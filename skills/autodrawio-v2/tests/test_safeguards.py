#!/usr/bin/env python3
"""Synthetic CLI regressions in an automatically cleaned temporary directory."""
import base64
import json
import resource
import tempfile
import subprocess
import sys
import unittest
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = None
SCRIPTS = ROOT / "scripts"


def limits():
    resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024, 256 * 1024 * 1024))
    resource.setrlimit(resource.RLIMIT_CPU, (8, 8))


def run(script, *args, cwd=None):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)],
                          cwd=cwd or WORK, capture_output=True, text=True, timeout=12,
                          preexec_fn=limits)


def packed(xml):
    compressor = zlib.compressobj(9, zlib.DEFLATED, -15)
    data = urllib.parse.quote(xml, safe="!~*'()").encode()
    return base64.b64encode(compressor.compress(data) + compressor.flush()).decode()


def document(pages):
    return '<mxfile>' + ''.join('<diagram name="p">' + page + '</diagram>' for page in pages) + '</mxfile>'


class Safeguards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global WORK
        cls.tempdir = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tempdir.cleanup)
        WORK = Path(cls.tempdir.name)
        cls.spec = WORK / 'spec.json'
        cls.spec.write_text(json.dumps({'nodes': [{'id': 'a', 'type': 'system', 'name': 'A'},
                                                   {'id': 'b', 'type': 'system', 'name': 'B'}],
                                        'edges': [{'source': 'a', 'target': 'b'}]}))
        cls.diagram = WORK / 'normal.drawio'
        p = run('build_c4.py', 'build', '--spec', cls.spec, '--output', cls.diagram)
        if p.returncode:
            raise AssertionError(p.stderr)
        cls.normal = cls.diagram.read_bytes()
        model = ET.fromstring(cls.normal).find('diagram/mxGraphModel')
        if model is None:
            raise AssertionError('built diagram has no model')
        cls.model = ET.tostring(model, encoding='unicode')

    def reject(self, name, xml, error):
        path = WORK / (name + '.drawio')
        out = WORK / (name + '.json')
        path.write_text(xml)
        before = path.read_bytes()
        out.write_text('sentinel')
        p = run('parse_c4.py', '--input', path, '--output', out)
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertIn(error, p.stderr)
        self.assertEqual(before, path.read_bytes())
        self.assertEqual(out.read_text(), 'sentinel')

    def test_normal_compressed_uncompressed_and_trust(self):
        compressed = WORK / 'compressed.drawio'
        compressed.write_text(document([packed(self.model)]))
        results = []
        for path in (self.diagram, compressed):
            dest = WORK / (path.stem + '.json')
            p = run('parse_c4.py', '--input', path, '--output', dest)
            self.assertEqual(p.returncode, 0, p.stderr)
            result = json.loads(dest.read_text())
            results.append((result['nodes'], result['edges'], result['summary']))
        self.assertEqual(*results)
        self.assertEqual(results[0][1][0]['trust'], 'bound')
        self.assertEqual(self.diagram.read_bytes(), self.normal)

    def test_inferred_trust_markers(self):
        model = ('<mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                 '<mxCell id="icon" vertex="1" parent="1" style="shape=image;">'
                 '<mxGeometry x="0" y="0" width="30" height="30"/></mxCell>'
                 '<mxCell id="label" vertex="1" parent="1" value="Icon" style="text;">'
                 '<mxGeometry x="0" y="35" width="30" height="20"/></mxCell>'
                 '<mxCell id="target" vertex="1" parent="1" value="Target">'
                 '<mxGeometry x="100" y="0" width="30" height="30"/></mxCell>'
                 '<mxCell id="edge" edge="1" parent="1" target="target">'
                 '<mxGeometry><mxPoint as="sourcePoint" x="10" y="10"/>'
                 '</mxGeometry></mxCell></root></mxGraphModel>')
        path = WORK / 'inferred.drawio'
        path.write_text(document([packed(model)]))
        out = WORK / 'inferred.json'
        p = run('parse_c4.py', '--input', path, '--output', out)
        self.assertEqual(p.returncode, 0, p.stderr)
        result = json.loads(out.read_text())
        self.assertEqual(next(n for n in result['nodes'] if n['id'] == 'icon')['trust'], 'inferred-name')
        self.assertEqual(result['edges'][0]['trust'], 'inferred')
        self.assertTrue(result['edges'][0]['inferredEnds'])

    def test_inflated_and_cumulative_limits(self):
        large = '<mxGraphModel><root>' + ('x' * (8 * 1024 * 1024)) + '</root></mxGraphModel>'
        self.reject('bomb', document([packed(large)]), 'decompressed output limit')
        half = '<mxGraphModel><root>' + ('x' * (4 * 1024 * 1024 + 128)) + '</root></mxGraphModel>'
        payload = packed(half)
        self.reject('cumulative', document([payload, payload]), 'decompressed output limit')

    def test_compressed_input_limit(self):
        self.reject('compressed-limit', document(['A' * (4 * ((2 * 1024 * 1024 + 2) // 3) + 4)]), 'compressed input limit')

    def test_element_growth_and_depth(self):
        model = '<mxGraphModel><root>' + '<x/>' * 3000 + '</root></mxGraphModel>'
        self.reject('elements', document([packed(model)]), 'XML element limit')
        self.reject('total-elements', document([packed('<mxGraphModel><root>' + '<x/>' * 1500 + '</root></mxGraphModel>')] * 2), 'XML element limit')
        self.reject('depth', document(['<x>' * 130 + '</x>' * 130]), 'XML depth limit')

    def test_malformed_and_doctype(self):
        self.reject('bad-base64', document(['!not-base64!']), 'error')
        self.reject('truncated', document([packed(self.model)[:-4]]), 'error')
        self.reject('doctype', '<!DOCTYPE mxfile [<!ENTITY x "x">]><mxfile/>', 'DOCTYPE')
        self.reject('too-large', '<mxfile>' + 'x' * (8 * 1024 * 1024) + '</mxfile>', 'input file limit')

    def test_style_injection_rejected(self):
        spec = json.loads(self.spec.read_text())
        for field, value in [('style_extra', 'endArrow=none;html=1;'), ('unsupported', 'x')]:
            spec['edges'][0][field] = value
            path = WORK / (field + '.json')
            path.write_text(json.dumps(spec))
            out = WORK / (field + '.drawio')
            out.write_text('sentinel')
            p = run('build_c4.py', 'build', '--spec', path, '--output', out)
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn(field, p.stderr)
            self.assertEqual(out.read_text(), 'sentinel')
            del spec['edges'][0][field]
        spec['nodes'][0]['fill'] = '#FFFFFF;html=1'
        path = WORK / 'color.json'
        path.write_text(json.dumps(spec))
        p = run('build_c4.py', 'build', '--spec', path, '--output', WORK / 'color.drawio')
        self.assertEqual(p.returncode, 2)
        self.assertIn('#RRGGBB', p.stderr)

    def test_no_path_and_preview(self):
        before = {p.name: p.read_bytes() for p in WORK.iterdir() if p.is_file()}
        p = run('fix_layout.py', cwd=WORK)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(before, {p.name: p.read_bytes() for p in WORK.iterdir() if p.is_file()})
        p = run('fix_layout.py', '--check', self.diagram)
        self.assertEqual(p.returncode, 0, p.stderr)
        p = run('route_links.py', '--pair', 'A>B', self.diagram, '--dry-run')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(self.diagram.read_bytes(), self.normal)

    def test_url_only(self):
        p = run('open_c4.py', self.diagram, '--urls')
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn('#create=', p.stdout)
        self.assertEqual(self.diagram.read_bytes(), self.normal)


if __name__ == '__main__':
    unittest.main(verbosity=2)
