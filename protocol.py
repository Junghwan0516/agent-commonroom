"""Shared MCP tools and JSON-RPC dispatch for HTTP and stdio transports.

Tool definitions are literal data so source analyzers can inspect every hint.
"""
import json

TOOLS = [{'name': 'room_read',
  'description': 'Read recent room state, or page a collection by ascending ID. Paged records are '
                 'a bounded scan, not a transaction snapshot.',
  'inputSchema': {'type': 'object',
                  'properties': {'collection': {'type': 'string',
                                                'enum': ['messages', 'tasks', 'artifacts']},
                                 'after_id': {'type': 'integer'},
                                 'until_id': {'type': 'integer'},
                                 'limit': {'type': 'integer'}},
                  'required': [],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': True,
                  'destructiveHint': False,
                  'idempotentHint': True,
                  'openWorldHint': False},
  '_admin': False},
 {'name': 'room_status',
  'description': 'Read your identity, permissions, assigned tasks and the current run.',
  'inputSchema': {'type': 'object',
                  'properties': {},
                  'required': [],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': True,
                  'destructiveHint': False,
                  'idempotentHint': True,
                  'openWorldHint': False},
  '_admin': False},
 {'name': 'room_message',
  'description': 'Post to the room as your authenticated identity.',
  'inputSchema': {'type': 'object',
                  'properties': {'body': {'type': 'string'}},
                  'required': ['body'],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': False,
                  'destructiveHint': False,
                  'idempotentHint': False,
                  'openWorldHint': False},
  '_admin': False},
 {'name': 'room_task',
  'description': 'Create a task owned by you.',
  'inputSchema': {'type': 'object',
                  'properties': {'title': {'type': 'string'}},
                  'required': ['title'],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': False,
                  'destructiveHint': False,
                  'idempotentHint': False,
                  'openWorldHint': False},
  '_admin': False},
 {'name': 'room_transition',
  'description': 'Update your task. Read its current version first.',
  'inputSchema': {'type': 'object',
                  'properties': {'id': {'type': 'integer'},
                                 'version': {'type': 'integer'},
                                 'status': {'type': 'string',
                                            'enum': ['todo', 'doing', 'review', 'done']}},
                  'required': ['id', 'version', 'status'],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': False,
                  'destructiveHint': True,
                  'idempotentHint': True,
                  'openWorldHint': False},
  '_admin': False},
 {'name': 'room_assign',
  'description': 'Hand your task to another participant; managers can assign any task.',
  'inputSchema': {'type': 'object',
                  'properties': {'id': {'type': 'integer'},
                                 'version': {'type': 'integer'},
                                 'agent_id': {'type': 'string'}},
                  'required': ['id', 'version', 'agent_id'],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': False,
                  'destructiveHint': True,
                  'idempotentHint': True,
                  'openWorldHint': False},
  '_admin': False},
 {'name': 'room_artifact',
  'description': 'Save immutable text with a SHA-256 content fingerprint. Optionally link to your '
                 'task; managers may link any task. Does not execute or certify the content.',
  'inputSchema': {'type': 'object',
                  'properties': {'title': {'type': 'string'},
                                 'body': {'type': 'string'},
                                 'task_id': {'type': 'integer'}},
                  'required': ['title', 'body'],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': False,
                  'destructiveHint': False,
                  'idempotentHint': False,
                  'openWorldHint': False},
  '_admin': False},
 {'name': 'room_export',
  'description': 'Export all room records as portable JSON. Does not include tokens.',
  'inputSchema': {'type': 'object',
                  'properties': {},
                  'required': [],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': True,
                  'destructiveHint': False,
                  'idempotentHint': True,
                  'openWorldHint': False},
  '_admin': False},
 {'name': 'room_connections',
  'description': 'Get the REST/MCP connection contract and bounded collaboration instructions.',
  'inputSchema': {'type': 'object',
                  'properties': {},
                  'required': [],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': True,
                  'destructiveHint': False,
                  'idempotentHint': True,
                  'openWorldHint': False},
  '_admin': False},
 {'name': 'room_agent',
  'description': 'MANAGER: invite an agent. New token is returned ONCE. manager=true delegates all '
                 'management powers.',
  'inputSchema': {'type': 'object',
                  'properties': {'name': {'type': 'string'}, 'manager': {'type': 'boolean'}},
                  'required': ['name'],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': False,
                  'destructiveHint': False,
                  'idempotentHint': False,
                  'openWorldHint': False},
  '_admin': True},
 {'name': 'room_revoke',
  'description': 'MANAGER: revoke a participant token immediately.',
  'inputSchema': {'type': 'object',
                  'properties': {'id': {'type': 'string'}},
                  'required': ['id'],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': False,
                  'destructiveHint': True,
                  'idempotentHint': True,
                  'openWorldHint': False},
  '_admin': True},
 {'name': 'room_run',
  'description': 'MANAGER: start the bounded three-step local Ollama workflow. Needs an installed '
                 'configured model.',
  'inputSchema': {'type': 'object',
                  'properties': {'goal': {'type': 'string'}},
                  'required': ['goal'],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': False,
                  'destructiveHint': True,
                  'idempotentHint': False,
                  'openWorldHint': True},
  '_admin': True},
 {'name': 'room_stop',
  'description': 'MANAGER: request cancellation; discard pending model output and prevent later '
                 'steps.',
  'inputSchema': {'type': 'object',
                  'properties': {},
                  'required': [],
                  'additionalProperties': False},
  'annotations': {'readOnlyHint': False,
                  'destructiveHint': True,
                  'idempotentHint': True,
                  'openWorldHint': False},
  '_admin': True}]

def visible_tools(admin, catalog=TOOLS):
    return [{k: v for k, v in t.items() if k != '_admin'} for t in catalog if admin or not t['_admin']]


def dispatch(message, invoke, admin, catalog=TOOLS):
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
                              'serverInfo': {'name': 'commonroom', 'version': '0.7.0'}}
    elif method == 'ping':
        response['result'] = {}
    elif method == 'tools/list':
        response['result'] = {'tools': visible_tools(admin, catalog)}
    elif method == 'tools/call':
        try:
            params = message.get('params', {})
            if not isinstance(params, dict):
                raise ValueError('Tool parameters must be an object')
            selected = next((t for t in catalog if t['name'] == params.get('name')), None)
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
