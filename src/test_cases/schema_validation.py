"""Schema and semantic checks for 0630 target format; no test execution."""
import json
import re
from pathlib import Path

from .action_registry import ACTIONS, CHECKS, OPERATIONS, UNVERIFIED_OPERATION

SCHEMA_PATH = Path(__file__).resolve().parents[2] / 'config' / 'test_case.schema.json'
LOG_PROVIDERS = {'MQB': 'serial2', 'MEB': 'dlt', 'MQB_old': 'eso'}

class ConfigurationError(ValueError):
    pass


def validate_case(test, schema_path=None):
    if schema_path is not None:
        try:
            from jsonschema import Draft202012Validator
        except ImportError as exc:
            raise ConfigurationError('jsonschema dependency required for JSON Schema validation') from exc
        schema = json.loads(Path(schema_path).read_text(encoding='utf-8'))
        errors = sorted(Draft202012Validator(schema).iter_errors(test), key=lambda e: str(e.path))
        if errors:
            raise ConfigurationError('; '.join(f'{list(e.path)}: {e.message}' for e in errors))
    if 'platform' in test or 'providers' in test:
        raise ConfigurationError('Platform must be selected outside the test case')
    steps = test.get('steps', [])
    ids = [s.get('id') for s in steps]
    if not ids or len(ids) != len(set(ids)):
        raise ConfigurationError('Missing or duplicate step ids')
    branches = {f'step_{i}' for i in ids} | {'pass', 'fail', 'abort'}
    for step in steps:
        if step.get('on_all_pass') not in branches or ('checks' in step and step['checks'] and step.get('otherwise') not in branches):
            raise ConfigurationError(f'Invalid branch at step {step.get("id")}')
        for a in step.get('actions', []):
            definition = ACTIONS.get(a.get('action'))
            if definition is None:
                raise ConfigurationError(f'Unsupported action: {a.get("action")}')
            missing = [p for p in definition.required if p not in a.get('parameters', {})]
            if missing:
                raise ConfigurationError(f'Missing parameter for {definition.name}: {", ".join(missing)}')
            if a['action'] == 'wait':
                seconds = a.get('parameters', {}).get('seconds')
                if type(seconds) not in (int, float) or not 0 <= seconds <= 3600:
                    raise ConfigurationError('Invalid wait seconds')
        for check in step.get('checks', []):
            if check.get('check') not in CHECKS:
                raise ConfigurationError(f'Unsupported check: {check.get("check")}')
            if check['check'] == 'log_events_in_order':
                parameters = check.get('parameters', {})
                if not parameters.get('events'):
                    raise ConfigurationError('Missing semantic log events')
                timeout = parameters.get('timeout_seconds')
                if type(timeout) not in (int, float) or not 0 < timeout <= 3600:
                    raise ConfigurationError(f'Invalid timeout_seconds at step {step.get("id")}')
    return True


def validate_platform(test, config, selected, *, require_ready=False):
    if selected not in LOG_PROVIDERS or config.get('platform') != selected:
        raise ConfigurationError('Invalid platform selection')
    providers = config.get('providers', {})
    if providers.get('logs') != LOG_PROVIDERS[selected] or providers.get('actions') != 'tal':
        raise ConfigurationError('Invalid provider mapping')
    for step in test['steps']:
        for action in step.get('actions', []):
            name = action['action']
            definition = ACTIONS.get(name)
            if definition is None:
                raise ConfigurationError(f'Unsupported action: {name}')
            if definition.framework:
                continue
            validate_action_mapping(name, config.get('actions', {}).get(name, {}), require_ready=require_ready)
        for check in step.get('checks', []):
            name = check['check']
            mapping = config.get('checks', {}).get(name, {})
            # log_events_in_order is mapped through log_events; its timeout belongs to the test case
            if not mapping and name != 'log_events_in_order':
                raise ConfigurationError(f'Missing check mapping: {name}')
            if require_ready and name == 'bus_sleep' and (mapping.get('operation') != 'get_can_bus_load' or 'expected_numeric_load' not in mapping):
                raise ConfigurationError('Unverified bus sleep mapping')
            if name == 'log_no_activity' and 'duration_seconds' not in mapping:
                raise ConfigurationError('Missing inactivity duration')
            if name == 'log_events_in_order':
                for event in check['parameters']['events']:
                    pattern = config.get('log_events', {}).get(event)
                    if not pattern:
                        raise ConfigurationError(f'Missing event mapping: {event}')
                    if require_ready and 'PLACEHOLDER' in pattern:
                        raise ConfigurationError(f'Unverified event mapping: {event}')
                    try:
                        re.compile(pattern)
                    except re.error as exc:
                        raise ConfigurationError(f'Invalid event pattern: {event}: {exc}') from exc
    return True


def validate_action_mapping(name, mapping, *, require_ready=False):
    """A semantic action must map to a registered stimulus operation with
    its required parameters. An unverified placeholder is accepted unless
    require_ready is set."""
    operation = mapping.get('operation')
    if not operation:
        raise ConfigurationError(f'Missing action mapping: {name}')
    if operation == UNVERIFIED_OPERATION:
        if require_ready:
            raise ConfigurationError(f'Unverified action mapping: {name}')
        return
    definition = OPERATIONS.get(operation)
    if definition is None:
        raise ConfigurationError(f'Unknown operation for {name}: {operation}')
    if definition.kind != 'stimulus':
        raise ConfigurationError(f'Operation {operation} only reads and cannot perform {name}')
    missing = [p for p in definition.required if p not in mapping.get('parameters', {})]
    if missing:
        raise ConfigurationError(f'Missing parameter for {name} ({operation}): {", ".join(missing)}')


def validate_manual(test, config, selected):
    """Rules for manual mode, checked before the tester starts.

    Only Serial2 evidence is evaluated, so the platform must log to Serial2
    and every evaluated event needs a verified pattern. Action mappings are
    not required: nothing is sent to TAL in manual mode.
    """
    validate_platform(test, config, selected)
    provider = config['providers']['logs']
    if provider != 'serial2':
        raise ConfigurationError(f'Manual mode requires Serial2 logs; {selected} uses {provider}')
    for step in test['steps']:
        for check in step.get('checks', []):
            if check['check'] == 'log_events_in_order':
                for event in check['parameters']['events']:
                    if 'PLACEHOLDER' in config['log_events'][event]:
                        raise ConfigurationError(f'Unverified event mapping: {event}')
    return True
