"""Export bounded collection scans and verify text fingerprints. Standard library only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener

MAX_BYTES = 32 * 1024 * 1024
COLLECTIONS = ('messages', 'tasks', 'artifacts')


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward a bearer credential to a redirect destination.
        return None


def validate_origin(value):
    parsed = urlparse(value)
    if (parsed.username or parsed.password or parsed.query or parsed.fragment
            or parsed.path not in ('', '/') or not parsed.hostname):
        raise ValueError('Use an origin without path, query or credentials')
    if parsed.scheme != 'https' and not (parsed.scheme == 'http' and parsed.hostname in ('localhost', '127.0.0.1')):
        raise ValueError('Remote rooms require HTTPS')
    return value.rstrip('/')


def export_records(invoke, max_pages=128):
    """Per-collection high-water marks exclude later inserts; task edits can still race."""
    state = invoke('read', {})
    result = {'format': 'commonroom/1', 'mode': 'collection-scan', 'bounded_window': False,
              'consistency': 'bounded_scan_not_transaction_snapshot', 'high_water_marks': {},
              'agents': state['agents']}
    for collection in COLLECTIONS:
        items, after, until = [], 0, None
        for _ in range(max_pages):
            args = {'collection': collection, 'after_id': after, 'limit': 100}
            if until is not None:
                args['until_id'] = until
            page = invoke('read', args)
            if until is None:
                until = page['until_id']
            if page['collection'] != collection or page['until_id'] != until:
                raise ValueError('Server changed collection or high-water mark')
            rows = page['items']
            ids = [r['id'] for r in rows]
            if (any(type(i) is not int or not after < i <= until for i in ids)
                    or ids != sorted(set(ids))):
                raise ValueError('Invalid or repeated record IDs')
            items.extend(rows)
            next_id = page['next_after_id']
            if next_id is None:
                break
            if not ids or next_id != ids[-1] or next_id <= after:
                raise ValueError('Cursor did not advance')
            after = next_id
        else:
            raise ValueError('Page limit reached; no complete export was written')
        result[collection] = items
        result['high_water_marks'][collection] = until
        if len(json.dumps(result, ensure_ascii=False).encode('utf-8')) > MAX_BYTES:
            raise ValueError('Export exceeds 32 MiB; use smaller collection scans')
    return result


def verify(data):
    if not isinstance(data, dict) or data.get('format') not in ('commonroom/1', 'commonroom-artifact/1'):
        raise ValueError('Unsupported evidence format')
    records = [data.get('artifact')] if data['format'] == 'commonroom-artifact/1' else data.get('artifacts')
    if not isinstance(records, list) or any(not isinstance(r, dict) for r in records):
        raise ValueError('Artifacts must be objects')
    checks = []
    for r in records:
        digest, body = r.get('sha256'), r.get('body')
        if not isinstance(body, str):
            status = 'invalid_body'
        elif digest is None:
            status = 'legacy_unverified'
        elif not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
            status = 'invalid_fingerprint'
        elif hashlib.sha256(body.encode('utf-8')).hexdigest() != digest:
            status = 'content_mismatch'
        else:
            status = 'content_matches'
        checks.append({'id': r.get('id'), 'status': status})
    ok = bool(checks) and all(c['status'] == 'content_matches' for c in checks)
    return {'ok': ok, 'artifacts_checked': len(checks), 'checks': checks,
            'scope': 'Content fingerprints only; not a signature, author proof, completeness proof or executed review.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    export = sub.add_parser('export')
    export.add_argument('--url', default='http://127.0.0.1:4178')
    export.add_argument('--output', required=True, help='New private JSON file; existing files are never overwritten')
    check = sub.add_parser('verify')
    check.add_argument('file')
    args = parser.parse_args()
    try:
        if args.command == 'verify':
            with Path(args.file).open('rb') as f:
                raw = f.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError('Evidence exceeds 32 MiB')
            report = verify(json.loads(raw))
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0 if report['ok'] else 1
        base = validate_origin(args.url)
        token = os.environ.get('COMMONROOM_TOKEN', '')
        if not token:
            raise ValueError('Set COMMONROOM_TOKEN privately in the environment')
        opener = build_opener(NoRedirect())
        def invoke(action, data):
            request = Request(base + '/api/' + action, json.dumps(data).encode(),
                              {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token})
            with opener.open(request, timeout=20) as response:
                raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError('Response exceeds 32 MiB')
            return json.loads(raw)
        result = export_records(invoke)
        # Use O_EXCL and private permissions from creation; no partial file on scan failure.
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print('Export saved. Treat room content as private; scans are not transaction snapshots.')
        return 0
    except (OSError, ValueError, TypeError, KeyError, HTTPError, URLError):
        print('Evidence operation failed. Check file, origin, access token, cursor support and limits.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
