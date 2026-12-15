"""Offline Serial2 evidence bridge for platform_resolution.run_platform_case().

Place at src/test_cases/serial2_execution_bridge.py. Pass parsed Serial2
entries (dicts) from the existing reader. No hardware actions are simulated.
"""
import re
from datetime import datetime
from typing import Iterable, Mapping, Optional, Tuple


def in_window(entry: Mapping, window: Tuple[datetime, datetime]) -> bool:
    """True if the entry's PC reception time lies inside [start, end].

    The PC time is used because the window comes from the PC clock; the
    target UTC time may be unset or in another time zone.
    """
    try:
        received = datetime.fromisoformat(entry.get('pc_datetime'))
    except (TypeError, ValueError):
        return False
    return window[0] <= received <= window[1]


class Serial2EvidenceExecutor:
    """Executor protocol compatible with platform_resolution.run_platform_case().

    Offline mode deliberately does not execute TAL actions. For a test case
    with actions, use the actual action executor, not this evidence-only bridge.
    """

    def __init__(self, entries: Iterable[Mapping], window: Optional[Tuple[datetime, datetime]] = None):
        self.window = window
        self.entries = [e for e in entries if window is None or in_window(e, window)]

    @classmethod
    def from_s2db(cls, db_path, pattern="*", window=None):
        """Read ordered evidence using the existing Serial2LogParser.

        pattern='*' retains all entries; a narrower filter may omit
        required events and should only be used deliberately.
        window=(start, end) keeps only entries received in that interval.
        """
        from src.serial2.parser import Serial2LogParser

        parser = Serial2LogParser(str(db_path))
        try:
            entries = parser.filter_logs(pattern)
        finally:
            parser.conn.close()
        return cls(entries, window)

    def execute(self, action, mapping):
        return {
            'status': 'ERROR',
            'reason': 'Offline Serial2 evidence executor cannot perform actions',
            'action': action.get('action'),
        }

    def check(self, check, mapping, settings):
        name = check.get('check')
        if settings.get('providers', {}).get('logs') != 'serial2':
            return {'status': 'ERROR', 'reason': 'Serial2 provider required'}
        if name == 'log_events_in_order':
            return self._events_in_order(check, settings)
        if name == 'log_no_activity':
            return {'status': 'UNAVAILABLE', 'reason': 'A defined observation interval and timestamp handling are required'}
        if name == 'bus_sleep':
            return {'status': 'UNAVAILABLE', 'reason': 'Bus sleep requires independent bus-load evidence'}
        return {'status': 'ERROR', 'reason': 'Unsupported check: ' + str(name)}

    def execute_action(self, action, platform):
        """No TAL or manual actions are performed by this offline log adapter."""
        return {'ok': False, 'status': 'execution_error',
                'reason': 'Serial2 offline evidence cannot execute actions: ' + str(action.get('action'))}

    def evaluate_check(self, check, platform):
        """Adapt Serial2 check results to platform_resolution executor protocol."""
        result = self.check(check, platform.get('checks', {}).get(check.get('check'), {}), platform)
        status = result.get('status', 'ERROR').upper()
        return {**result, 'status': status.lower(), 'ok': status == 'PASS'}

    def _events_in_order(self, check, settings):
        events = check.get('parameters', {}).get('events', [])
        if not events:
            return {'status': 'ERROR', 'reason': 'No expected events configured'}
        patterns = []
        for event in events:
            expression = settings.get('log_events', {}).get(event)
            if not isinstance(expression, str) or not expression or 'PLACEHOLDER' in expression:
                return {'status': 'ERROR', 'reason': 'Unresolved event pattern', 'event': event}
            try:
                patterns.append(re.compile(expression, re.IGNORECASE))
            except re.error as exc:
                return {'status': 'ERROR', 'reason': 'Invalid event regex', 'event': event, 'detail': str(exc)}
        matches = []
        index = 0
        for entry_index, entry in enumerate(self.entries):
            message = entry.get('message', '')
            if not isinstance(message, str):
                continue
            if patterns[index].search(message):
                matches.append({'event': events[index], 'entry_index': entry_index,
                                'entry_id': entry.get('id'), 'timestamp': entry.get('timestamp')})
                index += 1
                if index == len(patterns):
                    return {'status': 'PASS', 'matches': matches}
        if not self.entries:
            if self.window is not None:
                return {'status': 'UNAVAILABLE', 'reason': 'No Serial2 entries in analysis window'}
            return {'status': 'UNAVAILABLE', 'reason': 'No Serial2 evidence supplied'}
        return {'status': 'FAIL', 'matches': matches, 'missing_events': events[index:]}
