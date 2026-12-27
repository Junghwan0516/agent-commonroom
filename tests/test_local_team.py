import json
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.request import build_opener
from io import BytesIO

from evidence import verify
from local_team import run


class TeamTests(unittest.TestCase):
    def test_recorded_runs(self):
        for name in ('baseline', 'review'):
            data = json.loads(Path(f'validation/team-{name}.json').read_text())
            self.assertTrue(verify(data)['ok'])
            self.assertEqual(data['tasks'][0]['status'], 'review')
            self.assertEqual(data['tasks'][0]['owner'], data['artifacts'][1]['author'])
            self.assertNotEqual(data['artifacts'][0]['author'], data['artifacts'][1]['author'])

    def test_real_mcp_with_simulated_inference(self):
        opener = build_opener()
        original = opener.open
        prompts = []

        def respond(request, timeout):
            if not request.full_url.startswith('http://127.0.0.1:11434/api/'):
                return original(request, timeout=timeout)
            self.assertFalse(request.has_header('Authorization'))
            if request.data is None:
                data = dict(models=[dict(name=m, size=1) for m in ('qwen3:8b','gemma3:12b')])
            else:
                prompts.append(json.loads(request.data)['messages'][0]['content'])
                data = dict(done=True, message=dict(content='output '+str(len(prompts))))
            response = BytesIO(json.dumps(data).encode())
            response.status = 200
            return response

        with patch('local_team.build_opener', return_value=opener), patch.object(opener, 'open', respond):
            result = run('Review the numbers')
        self.assertEqual(len(prompts), 2)
        self.assertIn('output 1', prompts[1])
        self.assertTrue(verify(result)['ok'])
        self.assertNotIn('token', result['agents'][0])
