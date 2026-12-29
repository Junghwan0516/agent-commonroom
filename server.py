"""Commonroom: local, authenticated agent collaboration. Python standard library only."""
import argparse
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path
import secrets
import sqlite3
import threading
import time
from urllib.parse import urlparse
from protocol import dispatch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen

ROOT = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))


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
        if 'manager' not in [r['name'] for r in self.db.execute('PRAGMA table_info(agents)')]:
            self.db.execute('ALTER TABLE agents ADD COLUMN manager INTEGER NOT NULL DEFAULT 0')
            self.db.commit()
        columns = {r['name'] for r in self.db.execute('PRAGMA table_info(artifacts)')}
        for name, kind in (('task_id', 'INTEGER'), ('sha256', 'TEXT')):
            if name not in columns:
                self.db.execute('ALTER TABLE artifacts ADD COLUMN ' + name + ' ' + kind)
        self.db.commit()
        self.run = None
        self.cancel = threading.Event()

    def rows(self, table):
        return [dict(r) for r in self.db.execute('SELECT * FROM ' + table)]

    def state(self):
        with self.lock:
            return {"messages": self.rows('messages'), "tasks": self.rows('tasks'),
                    "artifacts": self.rows('artifacts'), "agents": [
                        {"id": r['id'], "name": r['name'], "manager": bool(r['manager'])} for r in self.rows('agents')],
                    "run": dict(self.run) if self.run else None,
                    "model": os.environ.get('COMMONROOM_MODEL', '')}

    def history(self, data):
        collection = data.get('collection')
        if collection not in ('messages', 'tasks', 'artifacts'):
            raise ValueError('Choose messages, tasks or artifacts')
        after, limit = data.get('after_id', 0), data.get('limit', 50)
        until = data.get('until_id')
        if type(after) is not int or not 0 <= after <= 2**53 - 1 or type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError('after_id must be nonnegative; limit must be 1..100')
        if until is not None and (type(until) is not int or not after <= until <= 2**53 - 1):
            raise ValueError('until_id must be an integer at least after_id')
        with self.lock:
            if until is None:
                until = self.db.execute('SELECT COALESCE(MAX(id),0) FROM ' + collection).fetchone()[0]
                until = max(after, until)
            rows = [dict(r) for r in self.db.execute(
                'SELECT * FROM ' + collection + ' WHERE id>? AND id<=? ORDER BY id LIMIT ?',
                (after, until, limit + 1))]
            more = len(rows) > limit
            items = rows[:limit]
            return {'collection': collection, 'items': items, 'until_id': until,
                    'next_after_id': items[-1]['id'] if more else None,
                    'consistency': 'bounded_scan_not_transaction_snapshot'}

    def identity(self, token):
        digest = hashlib.sha256(token.encode()).hexdigest()
        with self.lock:
            for row in self.rows('agents'):
                if hmac.compare_digest(row['hash'], digest):
                    return row['id'], row['name']
        return None

    def manager(self, agent_id):
        with self.lock:
            row = self.db.execute('SELECT manager FROM agents WHERE id=?', (agent_id,)).fetchone()
            return bool(row and row['manager'])

    def apply(self, action, data, actor, admin=False):
        with self.lock:
            def text(key, limit=16000):
                value = data.get(key)
                if not isinstance(value, str) or not value.strip() or len(value) > limit:
                    raise ValueError('Invalid ' + key)
                return value.strip()
            if action in ('assign', 'transition'):
                if any(type(data.get(k)) is not int or not 0 <= data[k] < 2**53 for k in ('id', 'version')):
                    raise ValueError('Expected safe integer task ID and version')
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
            elif action == 'assign':
                owner_id = data.get('agent_id')
                agent = self.db.execute('SELECT * FROM agents WHERE id=?', (owner_id,)).fetchone()
                if not agent:
                    raise ValueError('Choose a connected agent')
                task = self.db.execute('SELECT * FROM tasks WHERE id=?', (data.get('id'),)).fetchone()
                if not task or task['version'] != data.get('version'):
                    raise ValueError('Task changed. Refresh before assigning.')
                if not admin and task['owner'] != actor:
                    raise ValueError('Only the task owner or a manager can hand off this task')
                owner = agent['name'] + ' [' + agent['id'] + ']'
                self.db.execute('UPDATE tasks SET owner=?,version=version+1 WHERE id=?', (owner, task['id']))
            elif action == 'artifact':
                task_id = data.get('task_id')
                if task_id is not None:
                    if type(task_id) is not int or not 1 <= task_id <= 2**53 - 1:
                        raise ValueError('task_id must be a positive integer')
                    task = self.db.execute('SELECT owner FROM tasks WHERE id=?', (task_id,)).fetchone()
                    if not task or (not admin and task['owner'] != actor):
                        raise ValueError('Link only your task, or ask a manager')
                body = text('body', 60000)
                self.db.execute('INSERT INTO artifacts(title,body,author,created,task_id,sha256) VALUES(?,?,?,?,?,?)',
                                (text('title', 200), body, actor, time.time(), task_id,
                                 hashlib.sha256(body.encode('utf-8')).hexdigest()))
            elif action == 'agent' and admin:
                token = secrets.token_urlsafe(32)
                agent_id = secrets.token_hex(8)
                manager = data.get('manager', False)
                if type(manager) is not bool:
                    raise ValueError('manager must be a boolean')
                self.db.execute('INSERT INTO agents(id,name,hash,manager) VALUES(?,?,?,?)',
                                (agent_id, text('name', 60), hashlib.sha256(token.encode()).hexdigest(), int(manager)))
                self.db.commit()
                return {"token": token, "id": agent_id}
            elif action == 'revoke' and admin:
                self.db.execute('DELETE FROM agents WHERE id=?', (data.get('id'),))
            else:
                raise ValueError('Unknown or unauthorized action')
            self.db.commit()
            return {"ok": True}

    def start(self, goal, actor="You"):
        if not isinstance(goal, str) or not goal.strip() or len(goal) > 8000:
            raise ValueError('Enter a goal under 8,000 characters')
        model = os.environ.get('COMMONROOM_MODEL', '')
        if not model:
            raise ValueError('Set COMMONROOM_MODEL to an installed Ollama model and restart the server')
        with self.lock:
            if self.run and self.run['status'] == 'running':
                raise ValueError('A run is already active')
            self.cancel.clear()
            self.apply('message', {"body": goal}, actor)
            self.run = {"status": "running", "step": 0, "limit": 3, "model": model,
                        "started": time.time(), "error": None}
        threading.Thread(target=self.work, args=(goal, model), daemon=True).start()
        return {"ok": True}

    def finish_task(self, task_id, role, status):
        with self.lock:
            task = self.db.execute('SELECT * FROM tasks WHERE id=?', (task_id,)).fetchone()
            if task and task['owner'] == role and task['version'] == 1 and task['status'] == 'doing':
                self.apply('transition', {'id': task_id, 'version': 1, 'status': status}, role)

    def work(self, goal, model):
        context = goal
        try:
            for i, role in enumerate(('Planner', 'Writer', 'Reviewer')):
                if self.cancel.is_set():
                    break
                with self.lock:
                    self.apply('task', {"title": role + ': ' + goal[:140]}, role)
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
                    self.finish_task(task['id'], role, 'review')
                    self.apply('message', {"body": 'Stopped by user. Output discarded; unfinished task needs review.'}, role)
                    break
                self.apply('message', {"body": output[:16000]}, role)
                self.apply('artifact', {"title": role + ' output', "body": output[:60000]}, role)
                self.finish_task(task['id'], role, 'review' if role == 'Reviewer' else 'done')
                context += '\n\n' + role + ':\n' + output
                with self.lock:
                    self.run['step'] = i + 1
            with self.lock:
                self.run['status'] = 'stopped' if self.cancel.is_set() else 'complete'
        except Exception:
            if 'task' in locals():
                self.finish_task(task['id'], role, 'review')
            with self.lock:
                self.run['status'] = 'failed'
                self.run['error'] = 'Model request failed. Check Ollama, model availability and timeout. No automatic retry.'


def make_handler(room, human_token, port, public_origin=None, *, api_only=False, desktop_dir=None):
    public = urlparse(public_origin) if public_origin else None
    if public and (public.scheme != 'https' or not public.netloc or public.path not in ('', '/') or public.query or public.fragment or public.username):
        raise ValueError('public origin must be an HTTPS origin without a path or credentials')
    origin = public_origin.rstrip('/') if public_origin else None

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send(self, code, data, kind='application/json; charset=utf-8', cookie=False, policy=None):
            body = data if isinstance(data, bytes) else json.dumps(data).encode()
            self.send_response(code)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            if code == 405:
                self.send_header('Allow', 'POST')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', policy or "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            if cookie:
                self.send_header('Set-Cookie', 'commonroom=' + human_token + '; HttpOnly; SameSite=Strict; Path=/')
            self.end_headers()
            self.wfile.write(body)

        def valid_host(self):
            allowed = (public.netloc,) if public else ('127.0.0.1:' + str(port), 'localhost:' + str(port))
            return self.headers.get('Host') in allowed

        def valid_origin(self):
            value = self.headers.get('Origin')
            return not value or value in ((origin,) if public else ('http://127.0.0.1:' + str(port), 'http://localhost:' + str(port)))

        def auth(self):
            token = self.headers.get('Authorization', '').removeprefix('Bearer ')
            if token and hmac.compare_digest(token.encode(), human_token.encode()):
                return 'human', 'You', True
            if not public and not self.headers.get('Authorization'):
                for part in self.headers.get('Cookie', '').split(';'):
                    if part.strip() == 'commonroom=' + human_token:
                        return 'human', 'You', True
            identity = room.identity(token)
            return (*identity, room.manager(identity[0])) if identity else None

        def actor(self, identity):
            return identity[1] + (' [' + identity[0] + ']' if identity[0] != 'human' else '')

        def execute(self, action, data, identity):
            actor, admin = self.actor(identity), identity[2]
            if action in ('team-info', 'team-start', 'review-pair', 'local-models'):
                if public or api_only or desktop_dir is None or identity[0] != 'human':
                    raise ValueError('Local desktop owner only')
                if action == 'review-pair':
                    task = data.get('task')
                    if type(task) is not int or not 0 < task < 2**53:
                        raise ValueError('Choose a task')
                    with room.lock:
                        rows = room.db.execute("SELECT task_id,title,body,author FROM artifacts WHERE task_id=? AND title IN ('Draft','Review') ORDER BY id LIMIT 3",(task,)).fetchall()
                        if len(rows)!=2 or len({row['title'] for row in rows})!=2:
                            raise ValueError('Choose one draft and one review')
                        return {'format':'commonroom/1','artifacts':[dict(row) for row in rows]}
                if action == 'local-models':
                    from provider_team import installed
                    return {'models':installed()}
                import quick_team
                extra = quick_team.local_team.specialists(data.get('specialists', []))
                if action == 'team-start' and data.get('mode') == 'api':
                    from provider_team import ProviderTeam
                    if 'members' not in data and extra and data.get('confirmed_calls') != 2+len(extra):
                        raise ValueError('Confirm the number of API calls')
                    return quick_team.launch(room, data.get('goal'), ProviderTeam(data), False, extra)
                engine = quick_team.Engine(desktop_dir / 'models')
                if action == 'team-info':
                    return {'ollama': quick_team.ollama_ready(), 'bundled': engine.exe.is_file(),
                            'missing': engine.missing()}
                if data.get('mode') == 'ollama':
                    return quick_team.launch(room, data.get('goal'), engine, True, extra)
                if (data.get('mode') != 'compact' or not engine.exe.is_file()
                        or engine.missing() > data.get('download_bytes', 0)):
                    raise ValueError('Refresh to check model download size')
                return quick_team.launch(room, data.get('goal'), engine, False, extra)
            if action == 'read':
                if data:
                    return room.history(data)
                return dict(room.state(), self_id=identity[0], self_name=identity[1], manager=admin)
            if action == 'status':
                state = room.state()
                return {'id': identity[0], 'name': identity[1], 'manager': admin,
                        'assigned_tasks': [t for t in state['tasks'] if t['owner'] == actor], 'run': state['run']}
            if action == 'export':
                return {'format': 'commonroom/1', 'mode': 'connected', **room.state()}
            if action == 'connections':
                return {'mcp_http': '/mcp', 'mcp_stdio': 'python3 bridge.py', 'rest': '/api/<action>',
                        'authentication': 'Authorization: Bearer PARTICIPANT_TOKEN',
                        'workflow': 'Read room_status and room_read, create/accept tasks, send evidence, save artifact, hand off to next participant with room_assign.',
                        'scheduling': 'No server-initiated wake-up. Configure a bounded schedule in the agent client if supported.',
                        'privileges': 'Managers may invite/revoke participants and start/stop local workflows. All writes use token identity.'}
            if action in ('run', 'stop'):
                if not admin:
                    raise ValueError('Manager permission required')
                if action == 'run':
                    return room.start(data.get('goal'), actor)
                room.cancel.set()
                return {'ok': True}
            return room.apply(action, data, actor, admin)

        def do_GET(self):
            if not self.valid_host() or not self.valid_origin():
                return self.send(403, {'error': 'Host or Origin not allowed'})
            if self.path == '/api/state':
                identity = self.auth()
                if not identity:
                    return self.send(401, {'error': 'Authentication required'})
                return self.send(200, self.execute('read', {}, identity))
            if self.path == '/mcp':
                if not self.auth():
                    return self.send(401, {'error': 'Bearer token required'})
                return self.send(405, {'error': 'This stateless MCP endpoint uses POST; no SSE stream'})
            if api_only:
                return self.send(404, {'error': 'API only'})
            if self.path in ('/review.html', '/review.html?case=build-events', '/review.html?case=ci-runs') and not public and desktop_dir is not None:
                identity = self.auth()
                if not identity or identity[0] != 'human':
                    return self.send(403, {'error':'Local owner required'})
                html=(ROOT/'web'/'review.html').read_text(encoding='utf-8')
                nonce=secrets.token_hex(20)
                html=html.replace('<script>', f'<script nonce="{nonce}">').replace('<style>', f'<style nonce="{nonce}">')
                html=html.replace("default-src 'none';", "default-src 'none'; connect-src 'self';")
                policy=f"default-src 'none'; connect-src 'self'; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
                return self.send(200,html.encode(),'text/html; charset=utf-8',policy=policy)
            files = {'/': ('index.html', 'text/html; charset=utf-8'),
                     '/app.js': ('app.js', 'text/javascript; charset=utf-8'),
                     '/style.css': ('style.css', 'text/css; charset=utf-8'),
                     '/install.js': ('install.js', 'text/javascript; charset=utf-8'),
                     '/manifest.webmanifest': ('manifest.webmanifest', 'application/manifest+json'),
                     **{'/'+name: (name, 'image/png') for name in (
                         'icon-192.png','icon-512.png','icon-maskable-512.png','apple-touch-icon.png')}}
            if self.path not in files:
                return self.send(404, {'error': 'Not found'})
            name, kind = files[self.path]
            body = (ROOT / 'web' / name).read_bytes()
            if self.path == '/':
                if not public and desktop_dir is not None:
                    body=body.replace(b'<script src="app.js">',(ROOT/'web'/'providers.inc').read_bytes()+b'<script src="app.js">')
                    body=body.replace(b'https://junghwan0516.github.io/agent-commonroom/review.html', b'/review.html')
                body = body.replace(b'<head>', b'<head><meta name="commonroom-server" content="true">')
            return self.send(200, body, kind, cookie=self.path == '/' and not public)

        def do_POST(self):
            if not self.valid_host() or not self.valid_origin():
                return self.send(403, {'error': 'Host or Origin not allowed'})
            identity = self.auth()
            if not identity:
                return self.send(401, {'error': 'Bearer token required'})
            if self.headers.get('Content-Type', '').split(';')[0] != 'application/json':
                return self.send(415, {'error': 'JSON required'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 100000:
                    raise ValueError('Request must be under 100KB')
                data = json.loads(self.rfile.read(length))
                if self.path == '/mcp':
                    accept = self.headers.get('Accept', '')
                    if 'application/json' not in accept or 'text/event-stream' not in accept:
                        return self.send(406, {'error': 'Accept must include application/json and text/event-stream'})
                    invoke = lambda action, args: self.execute(action, args, identity)
                    if isinstance(data, list):
                        if not data or len(data) > 20:
                            raise ValueError('Batch must have 1 to 20 messages')
                        responses = [dispatch(m, invoke, identity[2]) for m in data]
                        result = [r for r in responses if r is not None]
                        return self.send(200, result) if result else self.send(202, b'')
                    result = dispatch(data, invoke, identity[2])
                    return self.send(200, result) if result is not None else self.send(202, b'')
                if not isinstance(data, dict):
                    raise ValueError('JSON object required')
                if not self.path.startswith('/api/'):
                    return self.send(404, {'error': 'Not found'})
                self.send(200, self.execute(self.path[5:], data, identity))
            except (ValueError, TypeError, KeyError, sqlite3.Error) as error:
                self.send(400, {'error': str(error)[:200]})
    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=4178)
    parser.add_argument('--open-browser', action='store_true')
    parser.add_argument('--host', default='127.0.0.1', choices=['127.0.0.1', '0.0.0.0'])
    parser.add_argument('--public-origin', default=os.environ.get('COMMONROOM_PUBLIC_ORIGIN'))
    args = parser.parse_args()
    if args.host != '127.0.0.1' and not args.public_origin:
        parser.error('--host 0.0.0.0 requires --public-origin https://your-domain')
    default_data = Path.home() / '.commonroom' if getattr(sys, 'frozen', False) else ROOT / '.runtime'
    runtime = Path(os.environ.get('COMMONROOM_DATA_DIR', str(default_data)))
    runtime.mkdir(mode=0o700, exist_ok=True)
    room = Room(runtime / 'room.sqlite3')
    owner_file = runtime / 'owner.token'
    if not owner_file.exists():
        with owner_file.open('x') as f:
            os.chmod(owner_file, 0o600)
            f.write(secrets.token_urlsafe(32))
    owner_token = owner_file.read_text().strip()
    if len(owner_token) < 32:
        raise ValueError('Invalid owner token file')
    server = ThreadingHTTPServer((args.host, args.port), make_handler(room, owner_token, args.port, args.public_origin, desktop_dir=runtime))
    if args.public_origin:
        print('HTTPS proxy origin: ' + args.public_origin + '; owner credential: ' + str(owner_file), flush=True)
    print('Commonroom: http://127.0.0.1:' + str(args.port), flush=True)
    if args.open_browser:
        import webbrowser
        threading.Timer(.5, lambda: webbrowser.open(args.public_origin or 'http://127.0.0.1:' + str(args.port))).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        room.cancel.set()
        server.server_close()


if __name__ == '__main__':
    main()
