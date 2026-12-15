"""The action registry is the single vocabulary; schema and validation follow it."""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.test_cases.action_registry import ACTIONS, CHECKS, OPERATIONS, UNVERIFIED_OPERATION
from src.test_cases.schema_validation import ConfigurationError, SCHEMA_PATH, validate_case, validate_platform

ROOT = Path(__file__).resolve().parents[1]
TEST = json.loads((ROOT / 'config/test_cases/TC_80153350.json').read_text(encoding='utf-8'))
MQB = json.loads((ROOT / 'config/platforms/mqb.json').read_text(encoding='utf-8'))
SCHEMA = json.loads(SCHEMA_PATH.read_text(encoding='utf-8'))


def test_schema_actions_match_registry():
    assert set(SCHEMA['$defs']['action']['properties']['action']['enum']) == set(ACTIONS)


def test_schema_checks_match_registry():
    assert set(SCHEMA['$defs']['check']['properties']['check']['enum']) == set(CHECKS)


def test_every_operation_has_a_known_kind():
    assert {op.kind for op in OPERATIONS.values()} <= {'stimulus', 'read'}


def test_framework_actions_need_no_mapping():
    assert [name for name, action in ACTIONS.items() if action.framework] == ['wait']


def test_required_action_parameter_comes_from_registry():
    test = copy.deepcopy(TEST)
    test['steps'][1]['actions'][1]['parameters'] = {}
    with pytest.raises(ConfigurationError, match='Missing parameter for wait: seconds'):
        validate_case(test)


def wakeup(mapping):
    platform = copy.deepcopy(MQB)
    platform['actions']['vehicle_wakeup'] = mapping
    return platform


def test_mqb_mapping_is_ready():
    assert validate_platform(TEST, MQB, 'MQB', require_ready=True)


@pytest.mark.parametrize('mapping, message', [
    ({'operation': 'set_can_signl', 'parameters': {}}, 'Unknown operation for vehicle_wakeup: set_can_signl'),
    ({'operation': 'get_can_bus_load', 'parameters': {'bus': 'I-CAN'}},
     'Operation get_can_bus_load only reads and cannot perform vehicle_wakeup'),
    ({'operation': 'set_can_signal', 'parameters': {'bus': 'I-CAN', 'message': 'M'}},
     r'Missing parameter for vehicle_wakeup \(set_can_signal\): signal, value'),
    ({}, 'Missing action mapping: vehicle_wakeup'),
])
def test_invalid_action_mapping(mapping, message):
    with pytest.raises(ConfigurationError, match=message):
        validate_platform(TEST, wakeup(mapping), 'MQB')


def test_unverified_mapping_only_rejected_when_ready():
    platform = wakeup({'operation': UNVERIFIED_OPERATION})
    assert validate_platform(TEST, platform, 'MQB')
    with pytest.raises(ConfigurationError, match='Unverified action mapping: vehicle_wakeup'):
        validate_platform(TEST, platform, 'MQB', require_ready=True)


def test_list_actions_shows_both_levels():
    out = subprocess.run([sys.executable, str(ROOT / 'scripts/validate_test_case_config.py'), '--list-actions'],
                         capture_output=True, text=True, check=True).stdout
    assert 'Semantic actions (test case):' in out
    assert 'vehicle_wakeup: platform mapping' in out
    assert 'Provider operations (platform configuration):' in out
    assert 'set_can_signal: provider=tal, kind=stimulus' in out
