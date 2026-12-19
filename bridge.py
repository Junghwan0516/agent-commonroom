"""MCP stdio bridge. Uses the same authenticated HTTP MCP tools as remote clients."""
import json
import os
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def handle(message):
    token = os.environ['COMMONROOM_TOKEN']
    port = int(os.environ.get('COMMONROOM_PORT', '4178'))
    request = Request('http://127.0.0.1:' + str(port) + '/mcp', json.dumps(message).encode(),
                      {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json',
                       'Accept': 'application/json, text/event-stream'})
    with urlopen(request, timeout=15) as response:
        return json.loads(response.read()) if response.status != 202 else None


def main():
    for line in sys.stdin:
        message = None
        try:
            message = json.loads(line)
            result = handle(message)
            if result is None:
                continue
        except Exception:
            result = {'jsonrpc': '2.0', 'id': message.get('id') if isinstance(message, dict) else None,
                      'error': {'code': -32603, 'message': 'Room unavailable. Check server, token and request.'}}
        print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
