import ast
import json
from pathlib import Path
import unittest
from protocol import TOOLS

ROOT=Path(__file__).resolve().parents[1]

class InstallTests(unittest.TestCase):
    def test_manifest_portable_scope_and_icons(self):
        manifest=json.loads((ROOT/'web/manifest.webmanifest').read_text())
        self.assertEqual(manifest['start_url'],'./')
        self.assertEqual(manifest['scope'],'./')
        self.assertEqual(manifest['display'],'standalone')
        for icon in manifest['icons']:
            data=(ROOT/'web'/icon['src']).read_bytes()
            self.assertEqual(data[:8],b'\x89PNG\r\n\x1a\n')
            width=int.from_bytes(data[16:20],'big');height=int.from_bytes(data[20:24],'big')
            self.assertEqual(icon['sizes'],f'{width}x{height}')
    def test_literal_tool_catalog_matches_runtime(self):
        tree=ast.parse((ROOT/'protocol.py').read_text())
        assignment=next(n for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='TOOLS' for t in n.targets))
        literal=ast.literal_eval(assignment.value)
        self.assertEqual(literal,TOOLS)
        self.assertEqual(len(literal),13)
        for t in literal:self.assertEqual(len(t['annotations']),4)
