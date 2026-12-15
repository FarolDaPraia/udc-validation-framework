"""Offline Serial2 evidence bridge for platform_resolution.run_platform_case().

Place at src/test_cases/serial2_execution_bridge.py. Pass parsed Serial2
entries (dicts) from the existing reader. No hardware actions are simulated.
"""
import re
from datetime import datetime
from pathlib import Path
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


def elapsed_seconds(earlier: Mapping, later: Mapping) -> Optional[float]:
    """Seconds between two entries, measured on one time base.

    Target UTC is used only when both entries have it; otherwise the PC
    reception time. The two bases are never mixed.
    """
    for key in ('utc_datetime', 'pc_datetime'):
        try:
            return (datetime.fromisoformat(later.get(key)) - datetime.fromisoformat(earlier.get(key))).total_seconds()
        except (TypeError, ValueError):
            continue
    return None


class Serial2EvidenceExecutor:
    """Executor protocol compatible with platform_resolution.run_platform_case().

    Offline mode deliberately does not execute TAL actions. For a test case
    with actions, use the actual action executor, not this evidence-only bridge.
    """

    def __init__(self, entries: Iterable[Mapping], window: Optional[Tuple[datetime, datetime]] = None,
                 source: Optional[str] = None):
        """source: .s2db file name, used in the evidence reference of each match."""
        self.window = window
        self.source = source
        self.entries = [e for e in entries if window is None or in_window(e, window)]

    def evidence(self, entry: Mapping) -> Optional[str]:
        """Reference to one Serial2 entry (0100 §13), e.g. serial2://session.s2db/entry/4711."""
        if self.source is None or entry.get('id') is None:
            return None
        return f"serial2://{self.source}/entry/{entry['id']}"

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
        return cls(entries, window, Path(db_path).name)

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
        """Find the events in order; each must follow the previous one
        within timeout_seconds. The first occurrence of each event counts,
        so a late answer is not excused by a later retry."""
        events = check.get('parameters', {}).get('events', [])
        timeout = check.get('parameters', {}).get('timeout_seconds')
        if not events:
            return {'status': 'ERROR', 'reason': 'No expected events configured'}
        if type(timeout) not in (int, float) or timeout <= 0:
            return {'status': 'ERROR', 'reason': 'No valid timeout_seconds configured'}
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
        previous = None
        for entry in self.entries:
            message = entry.get('message', '')
            if not isinstance(message, str):
                continue
            if patterns[index].search(message):
                match = {'event': events[index], 'entry_id': entry.get('id'), 'timestamp': entry.get('timestamp')}
                reference = self.evidence(entry)
                if reference:
                    match['evidence'] = reference
                if previous is not None:
                    elapsed = elapsed_seconds(previous, entry)
                    if elapsed is None:
                        return {'status': 'UNAVAILABLE', 'matches': matches,
                                'reason': 'No timestamps to measure the interval to ' + events[index]}
                    match['elapsed_seconds'] = round(elapsed, 3)
                    matches.append(match)
                    if elapsed > timeout:
                        return {'status': 'FAIL', 'matches': matches, 'late_event': events[index],
                                'timeout_seconds': timeout}
                else:
                    matches.append(match)
                previous = entry
                index += 1
                if index == len(patterns):
                    return {'status': 'PASS', 'matches': matches}
        if not self.entries:
            if self.window is not None:
                return {'status': 'UNAVAILABLE', 'reason': 'No Serial2 entries in analysis window'}
            return {'status': 'UNAVAILABLE', 'reason': 'No Serial2 evidence supplied'}
        return {'status': 'FAIL', 'matches': matches, 'missing_events': events[index:]}
