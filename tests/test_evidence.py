import hashlib
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, build_opener
from pathlib import Path
import sqlite3
import tempfile
import unittest

from evidence import NoRedirect, export_records, validate_origin, verify
from server import Room, make_handler


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.room = Room(':memory:')

    def tearDown(self):
        self.room.db.close()

    def test_linked_artifact_permissions_and_exact_utf8_fingerprint(self):
        self.room.apply('task', {'title': 'Check data'}, 'Alice')
        for actor, data in [('Bob', {'task_id': 1}), ('Alice', {'task_id': 99}), ('Alice', {'task_id': True})]:
            with self.assertRaises(ValueError):
                self.room.apply('artifact', {'title': 'Report', 'body': 'value', **data}, actor)
        self.assertEqual(self.room.state()['artifacts'], [])
        body = '한글\nline 2 🚀'
        self.room.apply('artifact', {'title': 'Report', 'body': body, 'task_id': 1}, 'Alice')
        row = self.room.state()['artifacts'][0]
        self.assertEqual(row['task_id'], 1)
        self.assertEqual(row['sha256'], hashlib.sha256(body.encode()).hexdigest())
        self.assertTrue(verify({'format': 'commonroom-artifact/1', 'artifact': row})['ok'])
        row['body'] += '!'
        self.assertEqual(verify({'format': 'commonroom-artifact/1', 'artifact': row})['checks'][0]['status'], 'content_mismatch')
        self.room.apply('artifact', {'title': 'Manager report', 'body': 'text', 'task_id': 1}, 'Manager', True)

    def test_migration_keeps_legacy_artifacts_without_inventing_fingerprint(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'legacy.db'
            db = sqlite3.connect(path)
            db.executescript("CREATE TABLE artifacts(id INTEGER PRIMARY KEY,title TEXT,body TEXT,author TEXT,created REAL); INSERT INTO artifacts VALUES(1,'Old','original','A',1);")
            db.close()
            migrated = Room(path)
            try:
                row = migrated.state()['artifacts'][0]
                self.assertEqual(row['body'], 'original')
                report = verify({'format': 'commonroom-artifact/1', 'artifact': row})
                self.assertFalse(report['ok'])
                self.assertEqual(report['checks'][0]['status'], 'legacy_unverified')
            finally:
                migrated.db.close()

    def test_pagination_high_water_mark_excludes_later_inserts(self):
        for i in range(5):
            self.room.apply('message', {'body': str(i)}, 'A')
        first = self.room.history({'collection': 'messages', 'limit': 2})
        self.room.apply('message', {'body': 'later'}, 'A')
        second = self.room.history({'collection': 'messages', 'limit': 2, 'after_id': first['next_after_id'], 'until_id': first['until_id']})
        last = self.room.history({'collection': 'messages', 'limit': 2, 'after_id': second['next_after_id'], 'until_id': first['until_id']})
        self.assertEqual([r['id'] for p in (first, second, last) for r in p['items']], [1, 2, 3, 4, 5])
        self.assertIsNone(last['next_after_id'])
        for args in ({'collection': 'agents'}, {'collection': 'messages', 'limit': 101}, {'collection': 'tasks', 'after_id': True}, {'collection': 'tasks', 'after_id': 2, 'until_id': 1}):
            with self.assertRaises(ValueError):
                self.room.history(args)

    def test_complete_export_pages_older_records_and_stops_bad_cursor(self):
        for i in range(205):
            self.room.apply('message', {'body': 'message ' + str(i)}, 'A')
        self.room.apply('artifact', {'title': 'Report', 'body': 'text'}, 'A')
        def invoke(action, data):
            return self.room.history(data) if data else self.room.state()
        result = export_records(invoke)
        self.assertEqual(len(result['messages']), 205)
        self.assertFalse(result['bounded_window'])
        self.assertEqual(result['high_water_marks']['messages'], 205)
        self.assertTrue(verify(result)['ok'])
        with self.assertRaises(ValueError):
            export_records(invoke, max_pages=1)
        def bad(action, data):
            if not data:
                return {'agents': []}
            return {'collection': data['collection'], 'items': [], 'until_id': 10, 'next_after_id': 1}
        with self.assertRaises(ValueError):
            export_records(bad)

    def test_verifier_does_not_call_empty_or_legacy_export_verified(self):
        for records in ([], [{'id': 1, 'body': 'legacy'}], [{'id': 2, 'body': 'text', 'sha256': 'invalid'}]):
            self.assertFalse(verify({'format': 'commonroom/1', 'artifacts': records})['ok'])
        for url in ('http://example.com', 'https://user:secret@example.com', 'https://example.com/?token=secret', 'https://example.com/mcp'):
            with self.assertRaises(ValueError):
                validate_origin(url)
        self.assertEqual(validate_origin('https://room.example/'), 'https://room.example')


class EvidenceIntegrationTests(unittest.TestCase):
    def test_cli_export_verify_changed_file_and_no_overwrite(self):
        room = Room(':memory:')
        room.apply('artifact', {'title': 'Report', 'body': '실제 저장 text'}, 'You')
        http = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(room, 'fixture-owner', 0))
        http.RequestHandlerClass = make_handler(room, 'fixture-owner', http.server_port)
        threading.Thread(target=http.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as d:
                path = Path(d) / 'records.json'
                command = [sys.executable, 'evidence.py', 'export', '--url', 'http://127.0.0.1:' + str(http.server_port), '--output', str(path)]
                env = dict(os.environ, COMMONROOM_TOKEN='fixture-owner')
                exported = subprocess.run(command, env=env, capture_output=True, text=True)
                self.assertEqual(exported.returncode, 0, exported.stderr)
                original = path.read_bytes()
                self.assertNotIn(b'fixture-owner', original)
                verified = subprocess.run([sys.executable, 'evidence.py', 'verify', str(path)], capture_output=True, text=True)
                self.assertEqual(verified.returncode, 0, verified.stderr)
                self.assertEqual(subprocess.run(command, env=env, capture_output=True).returncode, 1)
                self.assertEqual(path.read_bytes(), original)
                changed = json.loads(original)
                changed['artifacts'][0]['body'] += 'changed'
                path.write_text(json.dumps(changed))
                self.assertEqual(subprocess.run([sys.executable, 'evidence.py', 'verify', str(path)], capture_output=True).returncode, 1)
        finally:
            http.shutdown(); http.server_close(); room.db.close()

    def test_redirect_does_not_forward_bearer_token(self):
        seen = []
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_): pass
            def do_GET(self):
                seen.append(self.path)
                self.send_response(302)
                self.send_header('Location', '/destination')
                self.end_headers()
        http = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=http.serve_forever, daemon=True).start()
        try:
            request = Request('http://127.0.0.1:' + str(http.server_port) + '/start', headers={'Authorization': 'Bearer fixture'})
            with self.assertRaises(HTTPError):
                build_opener(NoRedirect()).open(request)
            self.assertEqual(seen, ['/start'])
        finally:
            http.shutdown(); http.server_close()
