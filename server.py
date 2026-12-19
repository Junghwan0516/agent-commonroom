"""Commonroom: local, authenticated agent collaboration. Python standard library only."""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import sqlite3
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


class Room:
    def __init__(self, path):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS agents(id TEXT PRIMARY KEY,name TEXT,hash TEXT);
        CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY,author TEXT,body TEXT,created REAL);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY,title TEXT,owner TEXT,status TEXT,version INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS artifacts(id INTEGER PRIMARY KEY,title TEXT,body TEXT,author TEXT,created REAL);
        ''')
        self.run = None
        self.cancel = threading.Event()

    def rows(self, table):
        return [dict(r) for r in self.db.execute('SELECT * FROM ' + table)]

    def state(self):
        with self.lock:
            return {"messages": self.rows('messages'), "tasks": self.rows('tasks'),
                    "artifacts": self.rows('artifacts'), "agents": [
                        {"id": r['id'], "name": r['name']} for r in self.rows('agents')],
                    "run": dict(self.run) if self.run else None,
                    "model": os.environ.get('COMMONROOM_MODEL', '')}

    def identity(self, token):
        digest = hashlib.sha256(token.encode()).hexdigest()
        with self.lock:
            for row in self.rows('agents'):
                if hmac.compare_digest(row['hash'], digest):
                    return row['id'], row['name']
        return None

    def apply(self, action, data, actor, admin=False):
        with self.lock:
            def text(key, limit=16000):
                value = data.get(key)
                if not isinstance(value, str) or not value.strip() or len(value) > limit:
                    raise ValueError('Invalid ' + key)
                return value.strip()
            if action == 'message':
                self.db.execute('INSERT INTO messages(author,body,created) VALUES(?,?,?)',
                                (actor, text('body'), time.time()))
            elif action == 'task':
                self.db.execute('INSERT INTO tasks(title,owner,status) VALUES(?,?,?)',
                                (text('title', 200), actor, 'todo'))
            elif action == 'transition':
                status = text('status', 20)
                if status not in ('todo', 'doing', 'review', 'done'):
                    raise ValueError('Invalid task status')
                task = self.db.execute('SELECT * FROM tasks WHERE id=?', (data.get('id'),)).fetchone()
                if not task or task['version'] != data.get('version'):
                    raise ValueError('Task changed. Refresh before updating.')
                if not admin and task['owner'] != actor:
                    raise ValueError('Only the task owner can update this task')
                self.db.execute('UPDATE tasks SET status=?,version=version+1 WHERE id=?', (status, task['id']))
            elif action == 'assign' and admin:
                owner_id = data.get('agent_id')
                agent = self.db.execute('SELECT * FROM agents WHERE id=?', (owner_id,)).fetchone()
                if not agent:
                    raise ValueError('Choose a connected agent')
                task = self.db.execute('SELECT * FROM tasks WHERE id=?', (data.get('id'),)).fetchone()
                if not task or task['version'] != data.get('version'):
                    raise ValueError('Task changed. Refresh before assigning.')
                owner = agent['name'] + ' [' + agent['id'] + ']'
                self.db.execute('UPDATE tasks SET owner=?,version=version+1 WHERE id=?', (owner, task['id']))
            elif action == 'artifact':
                self.db.execute('INSERT INTO artifacts(title,body,author,created) VALUES(?,?,?,?)',
                                (text('title', 200), text('body', 60000), actor, time.time()))
            elif action == 'agent' and admin:
                token = secrets.token_urlsafe(32)
                agent_id = secrets.token_hex(8)
                self.db.execute('INSERT INTO agents VALUES(?,?,?)',
                                (agent_id, text('name', 60), hashlib.sha256(token.encode()).hexdigest()))
                self.db.commit()
                return {"token": token, "id": agent_id}
            elif action == 'revoke' and admin:
                self.db.execute('DELETE FROM agents WHERE id=?', (data.get('id'),))
            else:
                raise ValueError('Unknown or unauthorized action')
            self.db.commit()
            return {"ok": True}

    def start(self, goal):
        if not isinstance(goal, str) or not goal.strip() or len(goal) > 8000:
            raise ValueError('Enter a goal under 8,000 characters')
        model = os.environ.get('COMMONROOM_MODEL', '')
        if not model:
            raise ValueError('Set COMMONROOM_MODEL to an installed Ollama model and restart the server')
        with self.lock:
            if self.run and self.run['status'] == 'running':
                raise ValueError('A run is already active')
            self.cancel.clear()
            self.apply('message', {"body": goal}, 'You')
            self.run = {"status": "running", "step": 0, "limit": 3, "model": model,
                        "started": time.time(), "error": None}
        threading.Thread(target=self.work, args=(goal, model), daemon=True).start()
        return {"ok": True}

    def work(self, goal, model):
        context = goal
        try:
            for i, role in enumerate(('Planner', 'Writer', 'Reviewer')):
                if self.cancel.is_set():
                    break
                self.apply('task', {"title": role + ': ' + goal[:140]}, role)
                with self.lock:
                    task = self.rows('tasks')[-1]
                self.apply('transition', {"id": task['id'], "version": 0, "status": 'doing'}, role)
                instruction = {
                    'Planner': 'Produce a concise actionable plan and acceptance checks for the user goal.',
                    'Writer': 'Produce a useful concrete draft using the preceding plan. Do not claim to run tools or tests.',
                    'Reviewer': 'Review the preceding plan and draft. Identify gaps and unsupported claims. Provide a revised final deliverable. Your review is model opinion, not executed testing.'
                }[role]
                payload = {"model": model, "stream": False,
                           "messages": [{"role": "system", "content": instruction},
                                        {"role": "user", "content": context[-24000:]}],
                           "options": {"num_predict": 1800}}
                # Fixed loopback endpoint: browser input cannot select an arbitrary server.
                request = Request('http://127.0.0.1:11434/api/chat', json.dumps(payload).encode(),
                                  {'Content-Type': 'application/json'})
                with urlopen(request, timeout=180) as response:
                    result = json.loads(response.read(2000000))
                output = result['message']['content']
                if not isinstance(output, str) or not output.strip():
                    raise ValueError('Model returned no text')
                if self.cancel.is_set():
                    self.apply('transition', {"id": task['id'], "version": 1, "status": 'review'}, role)
                    self.apply('message', {"body": 'Stopped by user. Output discarded; unfinished task needs review.'}, role)
                    break
                self.apply('message', {"body": output[:16000]}, role)
                self.apply('artifact', {"title": role + ' output', "body": output[:60000]}, role)
                self.apply('transition', {"id": task['id'], "version": 1, "status": 'review' if role == 'Reviewer' else 'done'}, role)
                context += '\n\n' + role + ':\n' + output
                with self.lock:
                    self.run['step'] = i + 1
            with self.lock:
                self.run['status'] = 'stopped' if self.cancel.is_set() else 'complete'
        except Exception:
            if 'task' in locals():
                self.apply('transition', {"id": task['id'], "version": 1, "status": 'review'}, role)
            with self.lock:
                self.run['status'] = 'failed'
                self.run['error'] = 'Model request failed. Check Ollama, model availability and timeout. No automatic retry.'


def make_handler(room, human_token, port):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send(self, code, data, kind='application/json; charset=utf-8', cookie=False):
            body = data if isinstance(data, bytes) else json.dumps(data).encode()
            self.send_response(code)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            if cookie:
                self.send_header('Set-Cookie', 'commonroom=' + human_token + '; HttpOnly; SameSite=Strict; Path=/')
            self.end_headers()
            self.wfile.write(body)

        def valid_host(self):
            return self.headers.get('Host') in ('127.0.0.1:' + str(port), 'localhost:' + str(port))

        def auth(self):
            cookie = self.headers.get('Cookie', '')
            for part in cookie.split(';'):
                if part.strip() == 'commonroom=' + human_token:
                    return 'human', 'You', True
            identity = room.identity(self.headers.get('Authorization', '').removeprefix('Bearer '))
            return (*identity, False) if identity else None

        def do_GET(self):
            if not self.valid_host():
                return self.send(403, {"error": 'Invalid host'})
            if self.path == '/api/state':
                if not self.auth():
                    return self.send(401, {"error": 'Authentication required'})
                return self.send(200, room.state())
            files = {'/': ('index.html', 'text/html; charset=utf-8'),
                     '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
                     '/style.css': ('style.css', 'text/css; charset=utf-8')}
            if self.path not in files:
                return self.send(404, {"error": 'Not found'})
            name, kind = files[self.path]
            return self.send(200, (ROOT / 'web' / name).read_bytes(), kind, cookie=self.path == '/')

        def do_POST(self):
            if not self.valid_host():
                return self.send(403, {"error": 'Invalid host'})
            origin = self.headers.get('Origin')
            if origin and origin not in ('http://127.0.0.1:' + str(port), 'http://localhost:' + str(port)):
                return self.send(403, {"error": 'Cross-origin request blocked'})
            identity = self.auth()
            if not identity:
                return self.send(401, {"error": 'Authentication required'})
            if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                return self.send(415, {"error": 'JSON required'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 100000:
                    raise ValueError('Request must be under 100KB')
                data = json.loads(self.rfile.read(length))
                if not isinstance(data, dict):
                    raise ValueError('JSON object required')
                actor = identity[1] + (' [' + identity[0] + ']' if not identity[2] else '')
                if self.path == '/api/run' and identity[2]:
                    result = room.start(data.get('goal'))
                elif self.path == '/api/stop' and identity[2]:
                    room.cancel.set()
                    result = {"ok": True}
                elif self.path.startswith('/api/'):
                    result = room.apply(self.path[5:], data, actor, identity[2])
                else:
                    return self.send(404, {"error": 'Not found'})
                self.send(200, result)
            except (ValueError, TypeError, KeyError, sqlite3.Error) as error:
                self.send(400, {"error": str(error)[:200]})
    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=4178)
    args = parser.parse_args()
    runtime = ROOT / '.runtime'
    runtime.mkdir(mode=0o700, exist_ok=True)
    room = Room(runtime / 'room.sqlite3')
    server = ThreadingHTTPServer(('127.0.0.1', args.port), make_handler(room, secrets.token_urlsafe(32), args.port))
    print('Commonroom: http://127.0.0.1:' + str(args.port), flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        room.cancel.set()
        server.server_close()


if __name__ == '__main__':
    main()
