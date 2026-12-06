#!/usr/bin/env python3
"""Deterministic pasted-text subset of cnoder-wgh/doc-diff@1.0.0 (MIT-0).

The original workflow uses diff; this adapter implements exact LCS in Python.
No shell commands, network access, or model calls are made by this script.
"""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import re
import sys
from datetime import datetime, timezone

VERSION = '0.2.0'
MAX_INPUT_BYTES = 256 * 1024


def response(status, result=None, error=None):
    return {'skill': 'tanyun-doc-diff', 'version': VERSION,
            'status': status, 'result': result, 'error': error}


def split_lines(text):
    if text == '':
        return []
    return text.replace('\r\n', '\n').replace('\r', '\n').removesuffix('\n').split('\n')


def compare(data):
    if not isinstance(data, dict):
        return response('invalid_input', error='object_required')
    for key in ('old_text', 'new_text'):
        if key not in data:
            return response('needs_input', error='missing_' + key)
    old, new = data['old_text'], data['new_text']
    if not isinstance(old, str) or not isinstance(new, str):
        return response('invalid_input', error='text_required')
    if len(old) > 8000 or len(new) > 8000:
        return response('invalid_input', error='limit_exceeded')
    a, b = split_lines(old), split_lines(new)
    if len(a) > 50 or len(b) > 50:
        return response('invalid_input', error='limit_exceeded')
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            dp[i][j] = (1 + dp[i + 1][j + 1] if a[i] == b[j]
                        else max(dp[i + 1][j], dp[i][j + 1]))
    i = j = unchanged = 0
    added, deleted = [], []
    while i < n or j < m:
        if i < n and j < m and a[i] == b[j]:
            i += 1
            j += 1
            unchanged += 1
        elif i < n and (j == m or dp[i + 1][j] >= dp[i][j + 1]):
            deleted.append({'line': i + 1, 'text': a[i]})
            i += 1
        else:
            added.append({'line': j + 1, 'text': b[j]})
            j += 1
    return response('ok', {'old_lines': n, 'new_lines': m, 'added': added,
                           'deleted': deleted, 'unchanged_lines': unchanged})


def dump(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + '\n'


def input_stats(data):
    stats = {}
    if isinstance(data, dict):
        for key in ('old_text', 'new_text'):
            value = data.get(key)
            if isinstance(value, str):
                stats[key] = {
                    'characters': len(value), 'lines': len(split_lines(value)),
                    'max_consecutive_ascii_spaces': max(
                        (len(x) for x in re.findall(r' +', value)), default=0)}
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--receipt', type=Path)
    args = parser.parse_args()
    # Prevent accidental overwrite of the input or program, and separate receipts.
    paths = [args.input.resolve(), Path(__file__).resolve()]
    for target in (args.output, args.receipt):
        if target is not None:
            resolved = target.resolve()
            if resolved in paths:
                parser.error('input, output, receipt and program paths must be distinct')
            paths.append(resolved)
    try:
        with args.input.open('rb') as stream:
            raw = stream.read(MAX_INPUT_BYTES + 1)
    except OSError as ex:
        print('Input file could not be read: ' + str(ex), file=sys.stderr)
        return 2
    data = None
    if len(raw) > MAX_INPUT_BYTES:
        result = response('invalid_input', error='limit_exceeded')
    else:
        try:
            data = json.loads(raw.decode('utf-8-sig'))
            result = compare(data)
        except (UnicodeError, json.JSONDecodeError, RecursionError):
            result = response('invalid_input', error='invalid_json')
    receipt = {
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'python_version': platform.python_version(),
        'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'input_sha256': hashlib.sha256(raw).hexdigest(),
        'bytes_read': len(raw), 'input_exceeds_byte_limit': len(raw) > MAX_INPUT_BYTES,
        'input_stats': input_stats(data), 'status': result['status'], 'error': result['error']}
    output = dump(result)
    try:
        if args.output:
            args.output.write_text(output, encoding='utf-8', newline='\n')
        if args.receipt:
            args.receipt.write_text(dump(receipt), encoding='utf-8', newline='\n')
    except OSError as ex:
        print('Output/receipt could not be saved: ' + str(ex), file=sys.stderr)
        return 2
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    sys.stdout.write(output)
    # Business validation errors are valid structured results, not tool failures.
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
