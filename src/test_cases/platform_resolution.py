"""Result-aware platform workflow. Integrates with the existing TestCaseManager."""
from .failure import action_failure, check_failure, framework_failure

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

    def finish(execution, result, failure=None, **kwargs):
        if failure:
            kwargs = {'reason': failure['code'], 'failure': failure, **kwargs}
        return {**base, 'execution_status': execution, 'test_result': result, **kwargs}

    if executor is None or getattr(executor, 'dry_run', False):
        return finish('NOT_EXECUTED', 'NOT_EVALUATED', reason='Dry run')

    steps = {f"step_{step['id']}": step for step in test['steps']}
    current = f"step_{test['steps'][0]['id']}"
    failed = None  # (step, check name, response) of the first failed check in the last step
    for _ in range(max_steps):
        if current not in steps:
            if current == 'pass':
                return finish('COMPLETED', 'PASS')
            if current in ('fail', 'abort'):
                failure = check_failure(*failed, platform, current) if failed else framework_failure(
                    'ASSERTION_FAILED' if current == 'fail' else 'PRECONDITION_NOT_MET',
                    'Step branched to ' + current)
                if current == 'fail':
                    return finish('COMPLETED', 'FAIL', failure)
                return finish('ABORTED', 'NOT_EVALUATED', failure)
            return finish('ERROR', 'NOT_EVALUATED', framework_failure('INVALID_BRANCH', 'Unknown branch target', current))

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
                source = 'FRAMEWORK' if name == 'wait' else platform.get('providers', {}).get('actions', 'UNKNOWN').upper()
                return finish('ERROR', 'NOT_EVALUATED', action_failure(step, name, response, source), error={
                    'step_id': step['id'], 'action': name, 'source': source,
                    'type': response.get('status', 'execution_error').upper(),
                    'message': response.get('error') or response.get('reason') or 'Action failed',
                    'http_status': response.get('http_status')})

        failed = None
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
                source = 'TAL' if name == 'bus_sleep' else platform.get('providers', {}).get('logs', 'UNKNOWN').upper()
                failure = {**check_failure(step, name, response, platform, 'error'), 'source': source}
                return finish('ERROR', 'NOT_EVALUATED', failure, error={
                    'step_id': step['id'], 'check': name, 'source': source,
                    'type': status.upper(), 'message': response.get('reason') or response.get('error') or 'Check error',
                    'http_status': response.get('http_status')})
            if status in UNAVAILABLE_STATUSES:
                record['status'] = 'INCONCLUSIVE'
                return finish('COMPLETED', 'INCONCLUSIVE', check_failure(step, name, response, platform, 'inconclusive'))
            if not response.get('ok', False) and failed is None:
                failed = (step, name, response)
        record['status'] = 'FAIL' if failed else 'PASS'
        if failed:
            record['failed_check'] = failed[1]
        current = step.get('otherwise' if failed else 'on_all_pass')
        if current is None:
            return finish('ERROR', 'NOT_EVALUATED', framework_failure('MISSING_BRANCH', 'Step has no branch target', f"step_{step['id']}"))
    return finish('ERROR', 'NOT_EVALUATED', framework_failure('STEP_LIMIT_EXCEEDED', 'Step limit exceeded', str(max_steps)))
