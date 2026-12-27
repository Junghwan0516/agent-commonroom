import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from http.server import ThreadingHTTPServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from server import Room, make_handler


class RoomTests(unittest.TestCase):
    def setUp(self):
        self.room = Room(':memory:')

    def tearDown(self):
        self.room.db.close()

    def test_agent_identity_and_revocation(self):
        result = self.room.apply('agent', {'name': 'Reader'}, 'You', True)
        self.assertEqual(self.room.identity(result['token']), (result['id'], 'Reader'))
        self.assertNotIn(result['token'], json.dumps(self.room.state()))
        self.room.apply('revoke', {'id': result['id']}, 'You', True)
        self.assertIsNone(self.room.identity(result['token']))

    def test_agent_cannot_issue_tokens(self):
        with self.assertRaises(ValueError):
            self.room.apply('agent', {'name': 'Admin'}, 'Other')

    def test_task_ownership_and_stale_version(self):
        self.room.apply('task', {'title': 'Check counts'}, 'Alice')
        for actor, version in [('Bob', 0), ('Alice', 1)]:
            with self.assertRaises(ValueError):
                self.room.apply('transition', {'id': 1, 'version': version, 'status': 'done'}, actor)
        self.room.apply('transition', {'id': 1, 'version': 0, 'status': 'doing'}, 'Alice')
        self.assertEqual(self.room.state()['tasks'][0]['version'], 1)

    def test_assign_task_and_owner_transition(self):
        agent = self.room.apply('agent', {'name': 'Reviewer'}, 'You', True)
        self.room.apply('task', {'title': 'Review'}, 'You')
        self.room.apply('assign', {'id': 1, 'version': 0, 'agent_id': agent['id']}, 'You', True)
        self.room.apply('transition', {'id': 1, 'version': 1, 'status': 'review'}, 'Reviewer [' + agent['id'] + ']')
        self.assertEqual(self.room.state()['tasks'][0]['status'], 'review')

    def test_validation_and_immutable_artifacts(self):
        for body in ['', 'x' * 16001, 4]:
            with self.assertRaises(ValueError):
                self.room.apply('message', {'body': body}, 'A')
        for text in ['first', 'second']:
            self.room.apply('artifact', {'title': 'Report', 'body': text}, 'A')
        self.assertEqual([a['body'] for a in self.room.state()['artifacts']], ['first', 'second'])

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'room.db'
            a = Room(path)
            a.apply('message', {'body': 'Saved'}, 'A')
            a.db.close()
            b = Room(path)
            self.assertEqual(b.state()['messages'][0]['body'], 'Saved')
            b.db.close()

    def test_ollama_three_calls_and_review_not_test(self):
        calls = []
        def fake(request, timeout):
            calls.append(json.loads(request.data))
            return io.BytesIO(json.dumps({'message': {'content': 'mocked output'}}).encode())
        self.room.run = {'status': 'running', 'step': 0}
        with patch('server.urlopen', fake):
            self.room.work('Write a plan', 'fixture-model')
        self.assertEqual(len(calls), 3)
        self.assertTrue(all(c['stream'] is False for c in calls))
        self.assertIn('not executed testing', calls[2]['messages'][0]['content'])
        self.assertEqual(self.room.state()['run']['status'], 'complete')
        self.assertEqual(self.room.state()['tasks'][-1]['status'], 'review')
        self.assertEqual(len(self.room.state()['artifacts']), 3)

    def test_failed_model_is_not_complete(self):
        self.room.run = {'status': 'running', 'step': 0}
        with patch('server.urlopen', side_effect=OSError('fixture error')):
            self.room.work('Goal', 'fixture')
        self.assertEqual(self.room.state()['run']['status'], 'failed')
        self.assertEqual(self.room.state()['tasks'][0]['status'], 'review')
        self.assertEqual(len(self.room.state()['artifacts']), 0)

    def test_stop_discards_model_output(self):
        def fake(*args, **kwargs):
            self.room.cancel.set()
            return io.BytesIO(b'{"message":{"content":"discard this"}}')
        self.room.run = {'status': 'running', 'step': 0}
        with patch('server.urlopen', fake):
            self.room.work('Goal', 'fixture')
        self.assertEqual(self.room.state()['run']['status'], 'stopped')
        self.assertEqual(self.room.state()['artifacts'], [])


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.room = Room(':memory:')
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(self.room, 'fixture-human', 0))
        self.port = self.server.server_port
        self.server.RequestHandlerClass = make_handler(self.room, 'fixture-human', self.port)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = 'http://127.0.0.1:' + str(self.port)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.room.db.close()

    def test_auth_origin_host_and_json(self):
        with self.assertRaises(HTTPError) as err:
            urlopen(self.base + '/api/state')
        self.assertEqual(err.exception.code, 401)
        headers = {'Cookie': 'commonroom=fixture-human', 'Content-Type': 'application/json', 'Origin': 'https://evil.invalid'}
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(self.base + '/api/message', b'{"body":"bad"}', headers))
        self.assertEqual(err.exception.code, 403)
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(self.base, headers={'Host': 'evil.invalid'}))
        self.assertEqual(err.exception.code, 403)
        response = urlopen(self.base)
        self.assertIn('HttpOnly', response.headers['Set-Cookie'])
        self.assertIn('frame-ancestors', response.headers['Content-Security-Policy'])

    def test_install_assets_served_but_no_live_service_worker(self):
        with urlopen(self.base+'/manifest.webmanifest') as response:
            self.assertIn('application/manifest+json', response.headers['Content-Type'])
            self.assertEqual(json.load(response)['start_url'],'./')
        for name in ('icon-192.png','icon-512.png','apple-touch-icon.png'):
            with urlopen(self.base+'/'+name) as response:
                self.assertEqual(response.read()[:8], b'\x89PNG\r\n\x1a\n')
        with self.assertRaises(HTTPError) as err:
            urlopen(self.base+'/sw.js')
        self.assertEqual(err.exception.code,404)

    def test_rest_to_stdio_mcp_roundtrip(self):
        agent = self.room.apply('agent', {'name': 'MCP Agent'}, 'You', True)
        env = dict(os.environ, COMMONROOM_TOKEN=agent['token'], COMMONROOM_PORT=str(self.port))
        requests = [
            {'jsonrpc': '2.0', 'id': 1, 'method': 'initialize'},
            {'jsonrpc': '2.0', 'method': 'notifications/initialized'},
            {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'},
            {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': {'name': 'room_message', 'arguments': {'body': 'Hello via bridge'}}},
            {'jsonrpc': '2.0', 'id': 4, 'method': 'tools/call', 'params': {'name': 'room_read', 'arguments': {}}}
        ]
        result = subprocess.run([sys.executable, 'bridge.py'], input='\n'.join(map(json.dumps, requests))+'\n', text=True, capture_output=True, env=env, check=True)
        responses = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(len(responses), 4)
        self.assertEqual(len(responses[1]['result']['tools']), 9)
        state = json.loads(responses[-1]['result']['content'][0]['text'])
        self.assertEqual(state['messages'][0]['body'], 'Hello via bridge')
        self.assertIn(agent['id'], state['messages'][0]['author'])
        self.assertNotIn(agent['token'], result.stdout)


if __name__ == '__main__':
    unittest.main()
