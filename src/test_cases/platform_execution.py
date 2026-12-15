"""Platform-neutral test case loading and safe execution bridge.

Designed as an additive module: legacy TestCaseManager and Serial2 remain unchanged.
"""
import json
import re
from pathlib import Path

ACTIONS = {'vehicle_sleep', 'vehicle_wakeup', 'wait'}
CHECKS = {'bus_sleep', 'log_no_activity', 'log_events_in_order'}
PROVIDERS = {'MQB': 'serial2', 'MEB': 'dlt', 'MQB_old': 'eso'}

class ConfigurationError(ValueError):
    pass


def load_configuration(test_file, platform, platform_dir, *, require_ready=False):
    test = json.loads(Path(test_file).read_text(encoding='utf-8'))
    if platform not in PROVIDERS:
        raise ConfigurationError('Unsupported platform: ' + platform)
    settings = json.loads((Path(platform_dir) / (platform.lower() + '.json')).read_text(encoding='utf-8'))
    validate_configuration(test, settings, platform, require_ready=require_ready)
    return test, settings


def validate_configuration(test, settings, platform, *, require_ready=False):
    if not isinstance(test.get('test_id'), str) or not test.get('steps'):
        raise ConfigurationError('test_id and steps are required')
    if 'platform' in test or 'providers' in test:
        raise ConfigurationError('Test case must be platform neutral')
    if settings.get('platform') != platform or settings.get('providers', {}).get('logs') != PROVIDERS[platform]:
        raise ConfigurationError('Platform/provider mismatch')
    if settings.get('providers', {}).get('actions') != 'tal':
        raise ConfigurationError('TAL action provider required for this pilot')
    ids = [s['id'] for s in test['steps']]
    if len(set(ids)) != len(ids):
        raise ConfigurationError('Duplicate step id')
    branches = {f'step_{i}' for i in ids} | {'pass', 'fail', 'abort'}
    for step in test['steps']:
        for field in ('on_all_pass', 'otherwise'):
            if field in step and step[field] not in branches:
                raise ConfigurationError('Unknown branch: ' + str(step[field]))
        for action in step.get('actions', []):
            name = action.get('action')
            if name not in ACTIONS:
                raise ConfigurationError('Unsupported action: ' + str(name))
            if name == 'wait':
                seconds = action.get('parameters', {}).get('seconds')
                if type(seconds) not in (int, float) or not 0 <= seconds <= 3600:
                    raise ConfigurationError('Invalid wait seconds')
            else:
                mapping = settings.get('actions', {}).get(name, {})
                if require_ready and mapping.get('operation') != 'set_can_signal':
                    raise ConfigurationError('Unresolved TAL action: ' + name)
                required = {'bus', 'message', 'signal', 'value'}
                if require_ready and not required <= mapping.get('parameters', {}).keys():
                    raise ConfigurationError('Incomplete TAL action mapping: ' + name)
        for check in step.get('checks', []):
            name = check.get('check')
            if name not in CHECKS:
                raise ConfigurationError('Unsupported check: ' + str(name))
            mapping = settings.get('checks', {}).get(name, {})
            if require_ready and name == 'bus_sleep' and (mapping.get('operation') != 'get_can_bus_load' or 'expected_numeric_load' not in mapping):
                raise ConfigurationError('Missing bus sleep mapping')
            if name == 'log_events_in_order':
                events = check.get('parameters', {}).get('events', [])
                if not events:
                    raise ConfigurationError('Missing log events')
                for event in events:
                    pattern = settings.get('log_events', {}).get(event)
                    if not pattern or (require_ready and 'PLACEHOLDER' in pattern):
                        raise ConfigurationError('Unresolved log event: ' + event)
            if name == 'log_no_activity' and 'duration_seconds' not in mapping:
                raise ConfigurationError('Missing inactivity duration')
    return True


def run(test, settings, executor=None):
    """Dry-run unless a real executor is explicitly injected.

    Executor protocol: execute(action, mapping)->dict; check(check, mapping, settings)->dict.
    Checks return status PASS/FAIL/UNAVAILABLE/ERROR. No fake evidence.
    """
    base = {'test_id': test['test_id'], 'platform': settings['platform'], 'history': []}
    if executor is None:
        return {**base, 'execution_status': 'NOT_EXECUTED', 'test_result': 'NOT_EVALUATED', 'reason': 'Dry run'}
    steps = {f"step_{s['id']}": s for s in test['steps']}
    current = f"step_{test['steps'][0]['id']}"
    for _ in range(100):
        if current not in steps:
            mapping = {'pass': ('COMPLETED', 'PASS'), 'fail': ('COMPLETED', 'FAIL'), 'abort': ('ABORTED', 'NOT_EVALUATED')}
            state, result = mapping[current]
            return {**base, 'execution_status': state, 'test_result': result}
        step = steps[current]
        record = {'step': step['id'], 'actions': [], 'checks': []}
        base['history'].append(record)
        for action in step.get('actions', []):
            mapping = settings['actions'].get(action['action']) if action['action'] != 'wait' else {'operation': 'wait', 'parameters': action['parameters']}
            outcome = executor.execute(action, mapping)
            record['actions'].append(outcome)
            if outcome.get('status') != 'PASS':
                return {**base, 'execution_status': 'ERROR', 'test_result': 'NOT_EVALUATED', 'error': outcome}
        outcomes = []
        for check in step.get('checks', []):
            outcome = executor.check(check, settings['checks'][check['check']], settings)
            record['checks'].append(outcome)
            outcomes.append(outcome.get('status'))
        if 'ERROR' in outcomes:
            return {**base, 'execution_status': 'ERROR', 'test_result': 'NOT_EVALUATED'}
        if 'UNAVAILABLE' in outcomes:
            return {**base, 'execution_status': 'COMPLETED', 'test_result': 'INCONCLUSIVE'}
        current = step['on_all_pass'] if all(s == 'PASS' for s in outcomes) else step.get('otherwise', 'fail')
    return {**base, 'execution_status': 'ERROR', 'test_result': 'NOT_EVALUATED', 'reason': 'Step limit exceeded'}
