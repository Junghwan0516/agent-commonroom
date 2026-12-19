"""Run optional official-SDK smoke checks against a disposable in-memory room."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
from http.server import ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server import Room, make_handler


def main():
    sdk = os.environ.get('COMMONROOM_SDK_DIR')
    if not sdk:
        raise SystemExit('Set COMMONROOM_SDK_DIR to the separately installed SDK package directory')
    token = secrets.token_urlsafe(32)
    room = Room(':memory:')
    http = ThreadingHTTPServer(('127.0.0.1', 0), make_handler(room, token, 0))
    port = http.server_port
    http.RequestHandlerClass = make_handler(room, token, port)
    threading.Thread(target=http.serve_forever, daemon=True).start()
    try:
        env = dict(os.environ, COMMONROOM_PORT=str(port), COMMONROOM_TOKEN=token, COMMONROOM_PYTHON=sys.executable)
        result = subprocess.run(['node', 'tests/sdk_smoke.mjs'], cwd=ROOT, env=env, text=True, capture_output=True, timeout=60)
        if result.returncode:
            print(result.stderr, file=sys.stderr)
            raise SystemExit(result.returncode)
        data = json.loads(result.stdout)
        print(json.dumps(data, indent=2))
    finally:
        http.shutdown()
        http.server_close()
        room.db.close()


if __name__ == '__main__':
    main()
