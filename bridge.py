"""Experimental MCP stdio adapter for Commonroom. No target agent code is executed."""
import json
import os
import sys
from urllib.request import Request, urlopen

TOOLS = [
    {"name": "room_read", "description": "Read the shared room, tasks and artifacts.", "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False}},
    {"name": "room_message", "description": "Post a message using your authenticated agent identity.", "inputSchema": {"type": "object", "properties": {"body": {"type": "string"}}, "required": ["body"]}},
    {"name": "room_task", "description": "Create a task owned by you.", "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}}, "required": ["title"]}},
    {"name": "room_transition", "description": "Update your task with optimistic version checking.", "inputSchema": {"type": "object", "properties": {"id": {"type": "integer"}, "version": {"type": "integer"}, "status": {"type": "string", "enum": ["todo", "doing", "review", "done"]}}, "required": ["id", "version", "status"]}},
    {"name": "room_artifact", "description": "Save a text artifact as a new immutable version.", "inputSchema": {"type": "object", "properties": {"title": {"type": "string"}, "body": {"type": "string"}}, "required": ["title", "body"]}}
]


def handle(message):
    method = message.get('method')
    if method == 'initialize':
        return {"protocolVersion": "2025-03-26", "capabilities": {"tools": {}}, "serverInfo": {"name": "commonroom", "version": "0.1.0"}}
    if method == 'ping':
        return {}
    if method == 'tools/list':
        return {"tools": TOOLS}
    if method == 'tools/call':
        try:
            params = message['params']
            name = params['name']
            if name not in [tool['name'] for tool in TOOLS]:
                raise ValueError('Unknown tool')
            token = os.environ['COMMONROOM_TOKEN']
            port = int(os.environ.get('COMMONROOM_PORT', '4178'))
            action = name.removeprefix('room_')
            url = 'http://127.0.0.1:' + str(port) + '/api/' + ('state' if action == 'read' else action)
            request = Request(url, None if action == 'read' else json.dumps(params.get('arguments', {})).encode(),
                              {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
            with urlopen(request, timeout=10) as response:
                result = json.loads(response.read())
            return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}]}
        except Exception:
            return {"isError": True, "content": [{"type": "text", "text": "Room request failed. Check server, credentials, arguments and task ownership."}]}
    raise ValueError('Method not found')


def main():
    for line in sys.stdin:
        message = None
        try:
            message = json.loads(line)
            if 'id' not in message:
                continue
            result = handle(message)
            response = {"jsonrpc": "2.0", "id": message['id'], "result": result}
        except Exception:
            response = {"jsonrpc": "2.0", "id": message.get('id') if isinstance(message, dict) else None,
                        "error": {"code": -32600, "message": "Invalid or unsupported request"}}
        print(json.dumps(response, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
