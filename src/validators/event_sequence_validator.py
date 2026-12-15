"""Offline event-order validation for UDC log entries.

This module does not parse Serial2 files. Pass entries from the existing
Serial2 adapter as dictionaries with 'message' and optionally 'utc_datetime'.
Event patterns must be verified and configured per platform.
"""
import re
from datetime import datetime


def validate_events_in_order(entries, event_names, event_patterns, *, start=None, end=None):
    """Return a structured result without confusing missing evidence with FAIL.

    entries: iterable of dicts containing message and utc_datetime (ISO or datetime).
    start/end: optional datetime bounds; both required to establish a test window.
    """
    names = list(event_names)
    if not names:
        return _result('error', 'No expected events configured')
    compiled = []
    for name in names:
        pattern = event_patterns.get(name)
        if not isinstance(pattern, str) or not pattern.strip() or 'PLACEHOLDER' in pattern.upper():
            return _result('not_configured', f'Unverified event pattern: {name}')
        try:
            compiled.append(re.compile(pattern))
        except re.error as exc:
            return _result('configuration_error', f'Invalid regex for {name}: {exc}')
    if (start is None) != (end is None):
        return _result('error', 'Both start and end must be supplied')
    if start is not None and start > end:
        return _result('error', 'Invalid time window')

    found = []
    examined = 0
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            return _result('error', f'Invalid entry at index {index}')
        timestamp = entry.get('timestamp') or entry.get('utc_datetime')
        if start is not None:
            if timestamp is None:
                return _result('unavailable', 'Timestamp missing; cannot enforce test window')
            try:
                ts = datetime.fromisoformat(timestamp.replace('Z', '+00:00')) if isinstance(timestamp, str) else timestamp
                if not isinstance(ts, datetime):
                    raise ValueError('not a datetime')
                if ts < start or ts > end:
                    continue
            except (TypeError, ValueError) as exc:
                return _result('unavailable', f'Unusable timestamp: {exc}')
        message = entry.get('message')
        if not isinstance(message, str):
            continue
        examined += 1
        target = len(found)
        if compiled[target].search(message):
            found.append({'event': names[target], 'entry_index': index,
                          'timestamp': str(timestamp) if timestamp is not None else None,
                          'message': message[:500]})
            if len(found) == len(names):
                return {'ok': True, 'status': 'pass', 'evidence': found,
                        'examined_entries': examined}
    return {'ok': False, 'status': 'unavailable', 'reason': 'Expected sequence not fully evidenced',
            'matched_events': [x['event'] for x in found], 'missing_events': names[len(found):],
            'evidence': found, 'examined_entries': examined}


def _result(status, reason):
    return {'ok': False, 'status': status, 'reason': reason, 'evidence': []}
