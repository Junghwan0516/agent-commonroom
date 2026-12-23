"""Shared MCP tools and JSON-RPC dispatch for HTTP and stdio transports."""
import json


def tool(name, description, properties=None, required=None, admin=False,
         read_only=False, destructive=False, idempotent=False, open_world=False):
    return {'name': 'room_' + name, 'description': description,
            'inputSchema': {'type': 'object', 'properties': properties or {},
                            'required': required or [], 'additionalProperties': False},
            'annotations': {
                'readOnlyHint': read_only,
                'destructiveHint': destructive,
                'idempotentHint': idempotent,
                'openWorldHint': open_world
            },
            '_admin': admin}


S = {'type': 'string'}
I = {'type': 'integer'}
TOOLS = [
    tool('read', 'Read the shared conversation, tasks, participants, artifacts and run status.', read_only=True, idempotent=True),
    tool('status', 'Read your identity, permissions, assigned tasks and the current run.', read_only=True, idempotent=True),
    tool('message', 'Post to the room as your authenticated identity.', {'body': S}, ['body']),
    tool('task', 'Create a task owned by you.', {'title': S}, ['title']),
    tool('transition', 'Update your task. Read its current version first.',
         {'id': I, 'version': I, 'status': {'type': 'string', 'enum': ['todo', 'doing', 'review', 'done']}}, ['id', 'version', 'status'], destructive=True, idempotent=True),
    tool('assign', 'Hand your task to another participant; managers can assign any task.',
         {'id': I, 'version': I, 'agent_id': S}, ['id', 'version', 'agent_id'], destructive=True, idempotent=True),
    tool('artifact', 'Save a new immutable text deliverable. Does not execute it.',
         {'title': S, 'body': S}, ['title', 'body']),
    tool('export', 'Export all room records as portable JSON. Does not include tokens.', read_only=True, idempotent=True),
    tool('connections', 'Get the REST/MCP connection contract and bounded collaboration instructions.', read_only=True, idempotent=True),
    tool('agent', 'MANAGER: invite an agent. New token is returned ONCE. manager=true delegates all management powers.',
         {'name': S, 'manager': {'type': 'boolean'}}, ['name'], True),
    tool('revoke', 'MANAGER: revoke a participant token immediately.', {'id': S}, ['id'], True, destructive=True, idempotent=True),
    tool('run', 'MANAGER: start the bounded three-step local Ollama workflow. Needs an installed configured model.', {'goal': S}, ['goal'], True, destructive=True, open_world=True),
    tool('stop', 'MANAGER: request cancellation; discard pending model output and prevent later steps.', admin=True, destructive=True, idempotent=True)
]


def visible_tools(admin):
    return [{k: v for k, v in t.items() if k != '_admin'} for t in TOOLS if admin or not t['_admin']]


def dispatch(message, invoke, admin):
    """Return a JSON-RPC response or None for a valid notification."""
    if not isinstance(message, dict) or message.get('jsonrpc') != '2.0' or not isinstance(message.get('method'), str):
        return {'jsonrpc': '2.0', 'id': message.get('id') if isinstance(message, dict) else None,
                'error': {'code': -32600, 'message': 'Invalid Request'}}
    if 'id' not in message:
        return None
    response = {'jsonrpc': '2.0', 'id': message['id']}
    method = message['method']
    if method == 'initialize':
        response['result'] = {'protocolVersion': '2025-03-26', 'capabilities': {'tools': {}},
                              'serverInfo': {'name': 'commonroom', 'version': '0.2.1'}}
    elif method == 'ping':
        response['result'] = {}
    elif method == 'tools/list':
        response['result'] = {'tools': visible_tools(admin)}
    elif method == 'tools/call':
        try:
            params = message.get('params', {})
            selected = next((t for t in TOOLS if t['name'] == params.get('name')), None)
            if not selected:
                raise ValueError('Unknown tool')
            if selected['_admin'] and not admin:
                raise ValueError('Manager permission required')
            args = params.get('arguments', {})
            if not isinstance(args, dict):
                raise ValueError('Arguments must be an object')
            schema = selected['inputSchema']
            if set(args) - set(schema['properties']) or not set(schema['required']) <= set(args):
                raise ValueError('Missing or unknown arguments')
            for key, value in args.items():
                spec = schema['properties'][key]
                kind = spec['type']
                if (kind == 'integer' and type(value) is not int) or (kind == 'boolean' and type(value) is not bool) or (kind == 'string' and not isinstance(value, str)):
                    raise ValueError('Invalid type for ' + key)
                if 'enum' in spec and value not in spec['enum']:
                    raise ValueError('Invalid value for ' + key)
            result = invoke(selected['name'][5:], args)
            response['result'] = {'content': [{'type': 'text', 'text': json.dumps(result, ensure_ascii=False)}]}
        except (ValueError, TypeError, KeyError, StopIteration) as error:
            response['result'] = {'isError': True, 'content': [{'type': 'text', 'text': str(error)[:200]}]}
    else:
        response['error'] = {'code': -32601, 'message': 'Method not found'}
    return response
