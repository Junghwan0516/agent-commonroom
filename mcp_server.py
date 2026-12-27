"""One temporary Commonroom per stdio client. No listener, credentials or model."""
import json
import sqlite3
import sys

from protocol import TOOLS, dispatch
from server import Room

MAX_FRAME = 100_000
CATALOG = [t for t in TOOLS if not t['_admin'] and t['name'] != 'room_assign']


def invalid_number(value):
    raise ValueError('Non-finite number')


def session(room):
    actor = 'Workspace [local]'

    def invoke(action, args):
        if action == 'connections':
            return {'transport': 'stdio', 'scope': 'this process only',
                    'shared_rooms': 'Use bridge.py with an authenticated room for team handoffs.'}
        if action == 'read' and args:
            return room.history(args)
        if action in ('read', 'export', 'status'):
            state = room.state()
            state['model'] = ''
            if action == 'status':
                return dict(id='local', name='Workspace', manager=False,
                            assigned_tasks=state['tasks'], run=None)
            if action == 'export':
                return dict(state, format='commonroom/1', mode='temporary')
            return dict(state, self_id='local', self_name='Workspace', manager=False,
                        mode='temporary', supports_model_run=False)
        return room.apply(action, args, actor, admin=False)

    return invoke


def main():
    room = Room(':memory:')
    invoke = session(room)
    stream = sys.stdin.buffer
    try:
        while line := stream.readline(MAX_FRAME + 1):
            try:
                if len(line) > MAX_FRAME:
                    while line and not line.endswith(b'\n'):
                        line = stream.readline(MAX_FRAME + 1)
                    raise ValueError('Frame too large')
                message = json.loads(line.decode('utf-8'), parse_constant=invalid_number)
                json.dumps(message, allow_nan=False)
                result = dispatch(message, invoke, False, CATALOG)
            except (ValueError, RecursionError):
                result = dict(jsonrpc='2.0', id=None, error=dict(code=-32700, message='Invalid JSON frame'))
            except (sqlite3.Error, OverflowError):
                result = dict(jsonrpc='2.0', id=None, error=dict(code=-32603, message='Storage error'))
            if result is not None:
                print(json.dumps(result, allow_nan=False), flush=True)
    finally:
        room.db.close()


if __name__ == '__main__':
    main()
