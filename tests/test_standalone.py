import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from protocol import TOOLS


class StandaloneTests(unittest.TestCase):
    def test_no_ambient_privilege_and_recover_from_bad_input(self):
        script = Path(__file__).resolve().parents[1] / 'mcp_server.py'
        def call(name, args):
            return json.dumps(dict(jsonrpc='2.0', id=1, method='tools/call',
                                   params=dict(name='room_' + name, arguments=args)))
        lines = ['x' * 110000, '{"jsonrpc":"2.0","method":"tools/call","params":[],"id":1}',
                 call('agent', {'name':'Admin'}), call('run', {'goal':'Start'}),
                 call('assign', {'id':1, 'version':0, 'agent_id':'x'}),
                 call('read', {'collection':'tasks', 'after_id':2**64}),
                 call('read', {})]
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, COMMONROOM_MODEL='private-model', COMMONROOM_TOKEN='private-token',
                       COMMONROOM_DATA_DIR=folder)
            output = subprocess.check_output([sys.executable, str(script)], cwd=folder, env=env,
                                             input='\n'.join(lines)+'\n', text=True, timeout=10)
            self.assertEqual(list(Path(folder).iterdir()), [])
        self.assertNotIn('private-', output)
        replies = list(map(json.loads, output.splitlines()))
        self.assertEqual(len(replies), len(lines))
        self.assertEqual(replies[0]['error']['code'], -32700)
        for reply in replies[1:-1]:
            self.assertTrue(reply['result']['isError'])
        state = json.loads(replies[-1]['result']['content'][0]['text'])
        self.assertFalse(state['manager'])
        self.assertEqual(state['agents'], [])

    def test_shared_tool_contract(self):
        cloud = json.loads(Path('cloud/catalog.json').read_text())
        common = [t for t in TOOLS if t['name'] not in ('room_run', 'room_stop')]
        def contract(items):
            return {t['name']: (t['inputSchema'], t['annotations'], t['_admin']) for t in items}
        self.assertEqual(contract(cloud), contract(common))
