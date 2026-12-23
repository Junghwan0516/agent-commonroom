import json
from http.server import ThreadingHTTPServer
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from server import Room, make_handler


class MCPTests(unittest.TestCase):
    def setUp(self):
        self.room = Room(':memory:')
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(self.room, 'owner-test', 0))
        self.port = self.server.server_port
        self.server.RequestHandlerClass = make_handler(self.room, 'owner-test', self.port)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = 'http://127.0.0.1:' + str(self.port)
        self.manager = self.room.apply('agent', {'name': 'Coordinator', 'manager': True}, 'You', True)
        self.member = self.room.apply('agent', {'name': 'Writer'}, 'You', True)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.room.db.close()

    def request(self, payload, token=None, path='/mcp', more=None):
        headers = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream',
                   'Authorization': 'Bearer ' + (token or self.member['token'])}
        headers.update(more or {})
        with urlopen(Request(self.base + path, json.dumps(payload).encode(), headers)) as response:
            body = response.read()
            return response.status, json.loads(body) if body else None

    def call(self, action, data=None, token=None):
        _, response = self.request({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                                    'params': {'name': 'room_' + action, 'arguments': data or {}}}, token)
        result = response['result']
        if result.get('isError'):
            raise ValueError(result['content'][0]['text'])
        return json.loads(result['content'][0]['text'])

    def test_manager_discovery_and_member_denial(self):
        for token, expected in [(self.member['token'], 9), (self.manager['token'], 13)]:
            _, response = self.request({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'}, token)
            self.assertEqual(len(response['result']['tools']), expected)
        with self.assertRaises(ValueError):
            self.call('agent', {'name': 'Escalate', 'manager': True})
        with self.assertRaises(HTTPError):
            self.request({'name': 'Escalate', 'manager': True}, path='/api/agent')

    def test_discovery_explicit_boolean_behavior_hints(self):
        _, response = self.request({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'}, self.manager['token'])
        tools = {t['name']: t for t in response['result']['tools']}
        expected = {'readOnlyHint','destructiveHint','idempotentHint','openWorldHint'}
        self.assertEqual(len(tools), 13)
        for tool in tools.values():
            self.assertEqual(set(tool['annotations']), expected)
            self.assertTrue(all(type(v) is bool for v in tool['annotations'].values()))
        self.assertTrue(tools['room_read']['annotations']['readOnlyHint'])
        self.assertTrue(tools['room_revoke']['annotations']['destructiveHint'])
        self.assertFalse(tools['room_agent']['annotations']['idempotentHint'])
        self.assertTrue(tools['room_run']['annotations']['openWorldHint'])
        self.assertTrue(tools['room_run']['annotations']['destructiveHint'])
        self.assertFalse(tools['room_stop']['annotations']['openWorldHint'])

    def test_hinted_reads_do_not_mutate_records(self):
        before = self.room.state()
        for action in ('read', 'status', 'export', 'connections'):
            self.call(action)
            self.call(action)
        self.assertEqual(before, self.room.state())

    def test_append_and_revoke_repeat_behavior(self):
        for _ in range(2):
            self.call('message', {'body': 'Same input'})
        self.assertEqual(len(self.room.state()['messages']), 2)
        for _ in range(2):
            self.call('revoke', {'id': self.member['id']}, self.manager['token'])
        self.assertIsNone(self.room.identity(self.member['token']))

    def test_two_agent_handoff_artifact_export_and_revoke(self):
        writer = self.member
        reviewer = self.call('agent', {'name': 'Reviewer'}, self.manager['token'])
        self.call('task', {'title': 'Draft a brief'}, writer['token'])
        state = self.call('read')
        task = state['tasks'][0]
        self.call('transition', {'id': task['id'], 'version': 0, 'status': 'review'}, writer['token'])
        self.call('assign', {'id': task['id'], 'version': 1, 'agent_id': reviewer['id']}, writer['token'])
        status = self.call('status', token=reviewer['token'])
        self.assertEqual(len(status['assigned_tasks']), 1)
        with self.assertRaises(ValueError):
            self.call('transition', {'id': task['id'], 'version': 2, 'status': 'done'}, writer['token'])
        self.call('artifact', {'title': 'Review', 'body': 'Checks still require execution.'}, reviewer['token'])
        self.call('transition', {'id': task['id'], 'version': 2, 'status': 'done'}, reviewer['token'])
        exported = self.call('export')
        self.assertEqual(exported['tasks'][0]['status'], 'done')
        self.assertEqual(exported['artifacts'][0]['body'], 'Checks still require execution.')
        self.assertNotIn(reviewer['token'], json.dumps(exported))
        self.call('revoke', {'id': reviewer['id']}, self.manager['token'])
        with self.assertRaises(HTTPError) as e:
            self.call('read', token=reviewer['token'])
        self.assertEqual(e.exception.code, 401)

    def test_agent_identity_cannot_be_spoofed(self):
        self.request({'body': 'Hello', 'author': 'Human admin'}, path='/api/message')
        message = self.call('read')['messages'][0]
        self.assertIn(self.member['id'], message['author'])
        self.assertNotIn('Human admin', message['author'])

    def test_http_initialize_notifications_batch_and_no_stream(self):
        _, result = self.request({'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': {'protocolVersion': '2025-03-26'}})
        self.assertEqual(result['result']['protocolVersion'], '2025-03-26')
        code, result = self.request({'jsonrpc': '2.0', 'method': 'notifications/initialized'})
        self.assertEqual((code, result), (202, None))
        _, result = self.request([{'jsonrpc': '2.0', 'method': 'notifications/initialized'}, {'jsonrpc': '2.0', 'id': 2, 'method': 'ping'}])
        self.assertEqual(result, [{'jsonrpc': '2.0', 'id': 2, 'result': {}}])
        with self.assertRaises(HTTPError) as e:
            urlopen(Request(self.base + '/mcp', headers={'Authorization': 'Bearer ' + self.member['token']}))
        self.assertEqual(e.exception.code, 405)

    def test_transport_validation_and_bad_arguments(self):
        with self.assertRaises(HTTPError) as e:
            self.request({}, more={'Origin': 'https://evil.invalid'})
        self.assertEqual(e.exception.code, 403)
        with self.assertRaises(HTTPError) as e:
            self.request({}, more={'Accept': 'application/json'})
        self.assertEqual(e.exception.code, 406)
        with self.assertRaises(ValueError):
            self.call('message', {'body': 'Hi', 'author': 'spoof'})
        with self.assertRaises(ValueError):
            self.call('transition', {'id': True, 'version': 0, 'status': 'done'})
        _, result = self.request({'jsonrpc': '2.0', 'id': 4, 'method': 'missing'})
        self.assertEqual(result['error']['code'], -32601)

    def test_bearer_does_not_inherit_human_cookie(self):
        _, state = self.request({}, path='/api/read', more={'Cookie': 'commonroom=owner-test'})
        self.assertFalse(state['manager'])

    def test_public_mode_requires_token_and_exact_origin(self):
        # Models the proxy-to-server boundary; not a deployed TLS test.
        self.server.RequestHandlerClass = make_handler(self.room, 'owner-test', self.port, 'https://room.example')
        with urlopen(Request(self.base, headers={'Host': 'room.example'})) as response:
            self.assertIsNone(response.headers.get('Set-Cookie'))
            self.assertIn(b'commonroom-server', response.read())
        with self.assertRaises(HTTPError) as e:
            urlopen(Request(self.base + '/api/state', headers={'Host': 'room.example'}))
        self.assertEqual(e.exception.code, 401)
        _, result = self.request({'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'}, 'owner-test', more={'Host': 'room.example', 'Origin': 'https://room.example'})
        self.assertEqual(len(result['result']['tools']), 13)
        with self.assertRaises(HTTPError):
            self.request({}, 'owner-test', more={'Host': 'room.example', 'Origin': 'https://evil.invalid'})

    def test_invite_manager_delegation_and_run_permission(self):
        delegated = self.call('agent', {'name': 'Operator', 'manager': True}, self.manager['token'])
        self.assertTrue(self.call('status', token=delegated['token'])['manager'])
        self.assertTrue(self.call('stop', token=delegated['token'])['ok'])
        with self.assertRaises(ValueError):
            self.call('stop', token=self.member['token'])

    def test_task_not_overwritten_after_human_change(self):
        self.room.apply('task', {'title': 'Model task'}, 'Planner')
        self.room.apply('transition', {'id': 1, 'version': 0, 'status': 'doing'}, 'Planner')
        self.room.apply('transition', {'id': 1, 'version': 1, 'status': 'review'}, 'You', True)
        self.room.finish_task(1, 'Planner', 'done')
        self.assertEqual(self.room.state()['tasks'][0]['status'], 'review')
