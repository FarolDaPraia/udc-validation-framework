"""Uniform failure description for every non-PASS test result.

Codes and reasons are derived from check, action and event names, so every
test case reports a cause without extra configuration. Texts are English.

Kinds:
    fail          vehicle behaved incorrectly (test_result FAIL)
    abort         precondition not reached (execution_status ABORTED)
    inconclusive  evidence missing, behaviour not proven wrong
    error         framework, provider or configuration problem
"""


def _code(name, suffix):
    return f'{name}_{suffix}'.upper()


def _detail(response):
    return response.get('reason') or response.get('error') or response.get('message')


def _with_evidence(failure, match):
    """Add the evidence reference of the entry the failure points to."""
    if match and match.get('evidence'):
        failure['evidence'] = match['evidence']
    return failure


def check_failure(step, check_name, response, platform, kind):
    """Describe why a check led to a non-PASS result."""
    failure = {'step_id': step['id'], 'step_name': step.get('name'), 'check': check_name}
    missing = response.get('missing_events') or []
    late = response.get('late_event')

    if kind == 'fail' and check_name == 'log_events_in_order' and late:
        matches = response['matches']
        reference, match = matches[-2], matches[-1]
        detail = (f"'{late}' {match['elapsed_seconds']:g} s after '{reference['event']}' "
                  f"(timeout {response['timeout_seconds']:g} s, entry {match.get('entry_id')}, {match.get('timestamp')})")
        return _with_evidence({**failure, 'code': response.get('reason_code') or _code(late, 'timeout'),
                               'reason': f'{late} timeout', 'detail': detail,
                               'expected_pattern': platform.get('log_events', {}).get(late)}, match)

    if kind == 'fail' and check_name == 'log_events_in_order' and missing:
        event = missing[0]
        matches = response.get('matches') or []
        last = matches[-1] if matches else None
        if last:
            detail = (f"'{event}' not found after '{last.get('event')}' "
                      f"(entry {last.get('entry_id')}, {last.get('timestamp')})")
        else:
            detail = f"'{event}' not found in log"
        return _with_evidence({**failure, 'code': response.get('reason_code') or _code(event, 'missing'),
                               'reason': f'{event} missing', 'detail': detail,
                               'expected_pattern': platform.get('log_events', {}).get(event)}, last)

    suffix, text = {
        'fail': ('failed', 'failed'),
        'abort': ('not_reached', 'not reached'),
        'inconclusive': ('unavailable', 'evidence unavailable'),
        'error': ('error', 'error'),
    }[kind]
    failure.update(code=response.get('reason_code') or _code(check_name, suffix),
                   reason=f'{check_name} {text}', detail=_detail(response))
    if kind == 'error' and response.get('http_status') is not None:
        failure['http_status'] = response['http_status']
    return failure


def action_failure(step, action_name, response, source):
    """Describe why an action could not be executed."""
    failure = {'step_id': step['id'], 'step_name': step.get('name'), 'action': action_name,
               'code': _code(action_name, 'error'), 'reason': f'{action_name} error',
               'detail': _detail(response), 'source': source}
    if response.get('http_status') is not None:
        failure['http_status'] = response['http_status']
    return failure


def framework_failure(code, reason, detail=None):
    """Describe a problem outside any step (log file, configuration, tester)."""
    return {'code': code, 'reason': reason, 'detail': detail}
