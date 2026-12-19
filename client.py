"""Commonroom REST client for agents with terminal access. Reads token from environment."""
import argparse
import json
import os
import sys
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ACTIONS = ('read', 'status', 'message', 'task', 'transition', 'assign', 'artifact', 'export', 'connections', 'agent', 'revoke', 'run', 'stop')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=ACTIONS)
    parser.add_argument('--url', default='http://127.0.0.1:4178')
    parser.add_argument('--data', default='{}', help='JSON object; do not put credentials here')
    args = parser.parse_args()
    url = urlparse(args.url)
    if url.query or url.fragment or url.username or url.path not in ('', '/'):
        parser.error('Use a base origin without credentials, path, query or fragment')
    if url.scheme != 'https' and not (url.scheme == 'http' and url.hostname in ('127.0.0.1', 'localhost')):
        parser.error('Remote servers require HTTPS')
    token = os.environ.get('COMMONROOM_TOKEN')
    if not token:
        parser.error('Set COMMONROOM_TOKEN privately in your environment')
    try:
        data = json.loads(args.data)
        if not isinstance(data, dict):
            raise ValueError('JSON object required')
        request = Request(args.url.rstrip('/') + '/api/' + args.action, json.dumps(data).encode(),
                          {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token})
        with urlopen(request, timeout=20) as response:
            result = json.load(response)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (ValueError, HTTPError, URLError):
        print('Request failed. Check URL, token, arguments and permissions.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
