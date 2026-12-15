"""Result-aware platform workflow. Integrates with the existing TestCaseManager."""

REASONS = {
    ('abort', 'bus_sleep'): 'BUS_SLEEP_NOT_REACHED',
    ('fail', 'log_events_in_order'): 'LOG_SEQUENCE_FAILED',
}
ERROR_STATUSES = {'error', 'api_error', 'http_error', 'transport_error', 'configuration_error', 'not_configured', 'unsupported'}
UNAVAILABLE_STATUSES = {'unavailable', 'inconclusive'}


def load_platform_case(test_path, platform_name, platform_dir="config/platforms"):
    """Load a validated test case and its platform configuration."""
    import json
    from pathlib import Path
    from .manager import TestCaseManager

    test = TestCaseManager.load_step_test_case(test_path)

    platform_file = Path(platform_dir) / f"{platform_name.lower()}.json"

    if not platform_file.is_file():
        raise FileNotFoundError(
            f"Platform configuration not found: {platform_file}"
        )

    with platform_file.open(encoding="utf-8") as stream:
        platform = json.load(stream)

    if not isinstance(platform, dict):
        raise ValueError("Platform configuration must be a JSON object")

    if platform.get("platform") != platform_name:
        raise ValueError(
            f"Platform mismatch: expected {platform_name}, "
            f"got {platform.get('platform')}"
        )

    return test, platform


def run_platform_case(test, platform, executor=None, max_steps=100):
    base = {'test_id': test['test_id'], 'platform': platform['platform'], 'history': []}

    def finish(execution, result, **kwargs):
        return {**base, 'execution_status': execution, 'test_result': result, **kwargs}

    if executor is None or getattr(executor, 'dry_run', False):
        return finish('NOT_EXECUTED', 'NOT_EVALUATED', reason='Dry run')

    steps = {f"step_{step['id']}": step for step in test['steps']}
    current = f"step_{test['steps'][0]['id']}"
    failed_check = None
    failed_reason = None
    for _ in range(max_steps):
        if current not in steps:
            if current == 'pass':
                return finish('COMPLETED', 'PASS')
            if current == 'fail':
                return finish('COMPLETED', 'FAIL', reason=failed_reason or REASONS.get(('fail', failed_check), 'ASSERTION_FAILED'))
            if current == 'abort':
                return finish('ABORTED', 'NOT_EVALUATED', reason=REASONS.get(('abort', failed_check), 'PRECONDITION_NOT_MET'))
            return finish('ERROR', 'NOT_EVALUATED', reason='INVALID_BRANCH')

        step = steps[current]
        record = {'step_id': step['id'], 'actions': [], 'checks': []}
        base['history'].append(record)
        for action in step.get('actions', []):
            name = action.get('action', action.get('type', 'unknown'))
            try:
                response = executor.execute_action(action, platform)
            except Exception as exc:
                response = {'ok': False, 'status': 'execution_error', 'error': str(exc)}
            detail = {'action': name, **response}
            record['actions'].append(detail)
            if not response.get('ok'):
                record['status'] = 'ERROR'
                return finish('ERROR', 'NOT_EVALUATED', error={
                    'step_id': step['id'], 'action': name,
                    'source': 'FRAMEWORK' if name == 'wait' else platform.get('providers', {}).get('actions', 'UNKNOWN').upper(),
                    'type': response.get('status', 'execution_error').upper(),
                    'message': response.get('error') or response.get('reason') or 'Action failed',
                    'http_status': response.get('http_status')})

        all_pass = True
        for check in step.get('checks', []):
            name = check['check']
            try:
                response = executor.evaluate_check(check, platform)
            except Exception as exc:
                response = {'ok': False, 'status': 'error', 'reason': str(exc)}
            record['checks'].append({'check': name, **response})
            status = str(response.get('status', '')).lower()
            if status in ERROR_STATUSES:
                record['status'] = 'ERROR'
                return finish('ERROR', 'NOT_EVALUATED', error={
                    'step_id': step['id'], 'check': name,
                    'source': 'TAL' if name == 'bus_sleep' else platform.get('providers', {}).get('logs', 'UNKNOWN').upper(),
                    'type': status.upper(), 'message': response.get('reason') or response.get('error') or 'Check error',
                    'http_status': response.get('http_status')})
            if status in UNAVAILABLE_STATUSES:
                record['status'] = 'INCONCLUSIVE'
                return finish('COMPLETED', 'INCONCLUSIVE', reason='EVIDENCE_UNAVAILABLE',
                              details={'step_id': step['id'], 'check': name, 'message': response.get('reason')})
            if not response.get('ok', False):
                all_pass = False
                failed_check = name
                failed_reason = response.get('reason_code') or response.get('reason') if response.get('reason_code') == 'ORDER_RESPONSE_MISSING' else None
        record['status'] = 'PASS' if all_pass else 'FAIL'
        if not all_pass:
            record['failed_check'] = failed_check
        current = step.get('on_all_pass' if all_pass else 'otherwise')
        if current is None:
            return finish('ERROR', 'NOT_EVALUATED', reason='MISSING_BRANCH')
    return finish('ERROR', 'NOT_EVALUATED', reason='STEP_LIMIT_EXCEEDED')
