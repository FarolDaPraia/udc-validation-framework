"""Action registry and static validation for the current test-case JSON format.
Validation only: never executes TAL, wait, or Serial2 operations.
"""
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ActionDefinition:
    name: str
    required: tuple[str, ...]
    provider: str | None = None
    description: str = ''


ACTIONS = {
    'wait': ActionDefinition('wait', ('seconds',), description='Framework delay'),
    'set_can_signal': ActionDefinition('set_can_signal', ('bus', 'message', 'signal', 'value'), 'tal'),
    'get_can_signal': ActionDefinition('get_can_signal', ('bus', 'message', 'signal'), 'tal'),
    'get_can_bus_load': ActionDefinition('get_can_bus_load', ('bus',), 'tal'),
    'backend_api_call': ActionDefinition('backend_api_call', ('method', 'endpoint'), 'backend'),
}

# 0630 semantic names, resolved by platform configuration.
SEMANTIC_ACTIONS = {'vehicle_sleep', 'vehicle_wakeup', 'wait'}
SEMANTIC_CHECKS = {'bus_sleep', 'log_no_activity', 'log_events_in_order'}

# Compatibility for the existing TC_80153350.json format.
TAL_ENDPOINTS = {
    ('GET', '/can/bus/{bus_name}/load'): 'get_can_bus_load',
    ('GET', '/can/bus/{bus_name}/signal'): 'get_can_signal',
    ('POST', '/can/bus/{bus_name}/signal'): 'set_can_signal',
}


def _check_reference(value: Any, config: dict, errors: list[str], location: str):
    if isinstance(value, str) and value.startswith('$'):
        path = value[1:].split('.')
        current = config
        for segment in path:
            if not isinstance(current, dict) or segment not in current:
                errors.append(f'{location}: unresolved reference {value}')
                return
            current = current[segment]
    elif isinstance(value, dict):
        for key, item in value.items():
            _check_reference(item, config, errors, f'{location}.{key}')
    elif isinstance(value, list):
        for i, item in enumerate(value):
            _check_reference(item, config, errors, f'{location}[{i}]')


def validate_test_case(config: dict) -> list[str]:
    """Return validation errors; empty list means valid for static inspection."""
    errors = []
    if not isinstance(config, dict):
        return ['Root must be a JSON object']
    if not isinstance(config.get('test_id'), str):
        errors.append('test_id must be a string')
    steps = config.get('steps')
    if not isinstance(steps, list) or not steps:
        return errors + ['steps must be a non-empty array']
    ids = [s.get('id') for s in steps if isinstance(s, dict)]
    if len(ids) != len(steps) or len(set(map(str, ids))) != len(ids):
        errors.append('steps must have unique ids')
    known = {f'step_{i}' for i in ids}
    known.update({'pass', 'fail', 'abort_bus_sleep_not_reached', 'abort', 'inconclusive'})
    for idx, step in enumerate(steps):
        location = f'steps[{idx}]'
        if not isinstance(step, dict):
            errors.append(f'{location}: must be an object')
            continue
        for branch in ('on_all_pass', 'otherwise'):
            if branch in step and step[branch] not in known:
                errors.append(f'{location}.{branch}: unknown branch {step[branch]}')
        for aidx, action in enumerate(step.get('actions', [])):
            where = f'{location}.actions[{aidx}]'
            if not isinstance(action, dict):
                errors.append(f'{where}: must be an object')
                continue
            if action.get('type') == 'wait':
                value = action.get('seconds')
                if value is None:
                    errors.append(f'{where}: wait requires seconds')
                elif isinstance(value, (int, float)) and (isinstance(value, bool) or value < 0):
                    errors.append(f'{where}: seconds must be nonnegative')
            elif action.get('provider') == 'tal':
                pair = (action.get('method'), action.get('endpoint'))
                if pair not in TAL_ENDPOINTS:
                    errors.append(f'{where}: unsupported TAL operation {pair}')
                if pair == ('POST', '/can/bus/{bus_name}/signal'):
                    if not isinstance(action.get('target'), dict) or not {'message', 'signal', 'value'} <= set(action['target']):
                        errors.append(f'{where}: signal POST requires target.message, target.signal and target.value')
            elif 'action' in action:
                action_name = action['action']
                if action_name in SEMANTIC_ACTIONS and action_name != 'wait':
                    # Semantic actions are valid here; platform resolution is separate.
                    if 'parameters' in action and not isinstance(action['parameters'], dict):
                        errors.append(f'{where}: parameters must be an object')
                else:
                    definition = ACTIONS.get(action_name)
                    if definition is None:
                        errors.append(f'{where}: unknown action {action_name}')
                    else:
                        params = action.get('parameters', {})
                        if not isinstance(params, dict):
                            errors.append(f'{where}: parameters must be an object')
                        else:
                            for required in definition.required:
                                if required not in params:
                                    errors.append(f'{where}: missing parameter {required}')
                        if definition.provider and action.get('provider', definition.provider) != definition.provider:
                            errors.append(f'{where}: invalid provider for {definition.name}')
            else:
                errors.append(f'{where}: unknown action format')
            _check_reference(action, config, errors, where)
        for cidx, check in enumerate(step.get('checks', [])):
            where = f'{location}.checks[{cidx}]'
            if not isinstance(check, dict):
                errors.append(f'{where}: must be an object')
                continue
            if check.get('provider') == 'tal' and (check.get('method'), check.get('endpoint')) not in TAL_ENDPOINTS:
                errors.append(f'{where}: unsupported TAL read operation')
            _check_reference(check, config, errors, where)
    return errors


def validate_semantic_test_case(test, platform, *, require_ready=False):
    from .schema_validation import validate_case, validate_platform
    validate_case(test)
    return validate_platform(test, platform, platform.get('platform'), require_ready=require_ready)
