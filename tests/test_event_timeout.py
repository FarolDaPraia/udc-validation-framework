"""log_events_in_order: each event must follow the previous one within timeout_seconds."""
import copy
import importlib.util
import json
from pathlib import Path

import pytest

from src.test_cases.schema_validation import ConfigurationError, validate_case
from src.test_cases.serial2_execution_bridge import Serial2EvidenceExecutor

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / 'config/test_case.schema.json'
spec = importlib.util.spec_from_file_location('run_platform_test_case', ROOT / 'scripts' / 'run_platform_test_case.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

TEST = json.loads((ROOT / 'config/test_cases/TC_80153350.json').read_text(encoding='utf-8'))
PLATFORM = json.loads((ROOT / 'config/platforms/mqb.json').read_text(encoding='utf-8'))
REQUEST = PLATFORM['log_events']['order_request']
RESPONSE = PLATFORM['log_events']['order_response']
CHECK = TEST['steps'][2]['checks'][0]


def entry(id, message, pc, utc=None):
    return {'id': id, 'message': message, 'pc_datetime': pc, 'utc_datetime': utc, 'timestamp': utc or pc}


def evaluate(entries, check=CHECK):
    return Serial2EvidenceExecutor(entries).evaluate_check(check, PLATFORM)


def test_response_within_timeout_passes():
    r = evaluate([entry(1, REQUEST, '2026-11-17T10:00:00.000'), entry(2, RESPONSE, '2026-11-17T10:02:00.000')])
    assert r['status'] == 'pass'
    assert r['matches'][1]['elapsed_seconds'] == 120


def test_late_response_fails_with_timeout(make_s2db):
    db = make_s2db([('2026-11-17T10:00:00.000', REQUEST), ('2026-11-17T10:04:05.300', RESPONSE)])
    r = runner.validate_manual_evidence(TEST, PLATFORM, db)
    assert r['test_result'] == 'FAIL'
    assert r['failure']['code'] == 'ORDER_RESPONSE_TIMEOUT'
    assert r['failure']['reason'] == 'order_response timeout'
    assert r['failure']['detail'] == ("'order_response' 245.3 s after 'order_request' "
                                      "(timeout 120 s, entry 2, 2026-11-17T10:04:05.300)")


def test_retry_does_not_excuse_unanswered_first_request():
    r = evaluate([entry(1, REQUEST, '2026-11-17T10:00:00.000'),
                  entry(2, REQUEST, '2026-11-17T10:03:00.000'),
                  entry(3, RESPONSE, '2026-11-17T10:03:05.000')])
    assert r['status'] == 'fail'
    assert r['late_event'] == 'order_response'
    assert r['matches'][1]['elapsed_seconds'] == 185


def test_target_time_used_when_both_entries_have_it():
    # PC reception is delayed by 5 minutes, target time shows 10 s.
    r = evaluate([entry(1, REQUEST, '2026-11-17T10:00:00.000', '2026-11-17T09:00:00.000'),
                  entry(2, RESPONSE, '2026-11-17T10:05:00.000', '2026-11-17T09:00:10.000')])
    assert r['status'] == 'pass'
    assert r['matches'][1]['elapsed_seconds'] == 10


def test_time_bases_are_not_mixed():
    r = evaluate([entry(1, REQUEST, '2026-11-17T10:00:00.000', '2026-11-17T09:00:00.000'),
                  entry(2, RESPONSE, '2026-11-17T10:00:30.000')])
    assert r['status'] == 'pass'
    assert r['matches'][1]['elapsed_seconds'] == 30


def test_no_timestamps_is_unavailable():
    r = evaluate([entry(1, REQUEST, None), entry(2, RESPONSE, None)])
    assert r['status'] == 'unavailable'


def test_missing_timeout_is_a_configuration_error():
    check = copy.deepcopy(CHECK)
    del check['parameters']['timeout_seconds']
    assert evaluate([entry(1, REQUEST, '2026-11-17T10:00:00.000')], check)['status'] == 'error'


@pytest.mark.parametrize('timeout', [None, 0, -5, 'soon', 3601])
def test_test_case_requires_valid_timeout(timeout):
    test = copy.deepcopy(TEST)
    parameters = test['steps'][2]['checks'][0]['parameters']
    if timeout is None:
        del parameters['timeout_seconds']
    else:
        parameters['timeout_seconds'] = timeout
    with pytest.raises(ConfigurationError):
        validate_case(test, SCHEMA)
    with pytest.raises(ConfigurationError):
        validate_case(test)
