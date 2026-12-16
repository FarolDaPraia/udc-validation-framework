"""Manual mode evaluates only the analysis window (tester session or --start/--end)."""
import importlib.util
import json
from datetime import datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('run_platform_test_case', ROOT / 'scripts' / 'run_platform_test_case.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

TEST = json.loads((ROOT / 'config/test_cases/TC_80153350.json').read_text(encoding='utf-8'))
PLATFORM = json.loads((ROOT / 'config/platforms/mqb.json').read_text(encoding='utf-8'))
REQUEST = PLATFORM['log_events']['order_request']
RESPONSE = PLATFORM['log_events']['order_response']

# An earlier test in the same session has a complete exchange; the
# current test (10:10-10:20) only has the request.
SESSION = [
    ('2026-11-17T10:00:01.000', REQUEST),
    ('2026-11-17T10:00:05.000', RESPONSE),
    ('2026-11-17T10:10:01.000', 'boot'),
    ('2026-11-17T10:12:00.000', REQUEST),
    ('2026-11-17T10:30:00.000', RESPONSE),
]
WINDOW = runner.analysis_window(datetime(2026, 11, 17, 10, 10), datetime(2026, 11, 17, 10, 20), 'command_line')


def test_without_window_an_earlier_test_would_pass(make_s2db):
    r = runner.validate_manual_evidence(TEST, PLATFORM, make_s2db(SESSION))
    assert r['test_result'] == 'PASS'


def test_window_excludes_events_outside_the_test(make_s2db):
    r = runner.validate_manual_evidence(TEST, PLATFORM, make_s2db(SESSION), WINDOW)
    assert r['test_result'] == 'FAIL'
    assert r['failure']['code'] == 'ORDER_RESPONSE_MISSING'
    assert r['failure']['detail'] == "'order_response' not found after 'order_request' (entry 4, 2026-11-17T10:12:00.000)"
    assert r['analysis_window'] == {'start': '2026-11-17T10:10:00.000', 'end': '2026-11-17T10:20:00.000',
                                    'source': 'command_line', 'time_base': 'pc_datetime'}


def test_window_pass(make_s2db):
    rows = SESSION[:4] + [('2026-11-17T10:13:00.000', RESPONSE)]
    r = runner.validate_manual_evidence(TEST, PLATFORM, make_s2db(rows), WINDOW)
    assert r['test_result'] == 'PASS'
    assert [m['entry_id'] for m in r['history'][0]['validation']['matches']] == [4, 5]


def test_empty_window_is_inconclusive(make_s2db):
    late = runner.analysis_window(datetime(2026, 11, 18), datetime(2026, 11, 18, 1), 'command_line')
    r = runner.validate_manual_evidence(TEST, PLATFORM, make_s2db(SESSION), late)
    assert r['test_result'] == 'INCONCLUSIVE'
    assert r['failure']['code'] == 'LOG_EVENTS_IN_ORDER_UNAVAILABLE'
    assert r['failure']['detail'] == 'No Serial2 entries in analysis window'


def test_tester_session_defines_the_window(make_s2db, monkeypatch):
    db = make_s2db(SESSION)
    # precondition, ENTER, log file, no observation, final result, no comment
    answers = iter(['y', '', str(db), '', 'FAIL', ''])
    monkeypatch.setattr('builtins.input', lambda prompt='': next(answers))
    clock = iter([datetime(2026, 11, 17, 10, 10), datetime(2026, 11, 17, 10, 20)])
    r = runner.manual_run(TEST, PLATFORM, now=lambda: next(clock))
    assert r['analysis_window']['source'] == 'tester_session'
    assert r['analysis_window']['start'] == '2026-11-17T10:10:00.000'
    assert r['failure']['code'] == 'ORDER_RESPONSE_MISSING'


@pytest.mark.parametrize('argv', [['--start', '2026-11-17T10:00:00'],
                                  ['--start', '2026-11-17T11:00:00', '--end', '2026-11-17T10:00:00']])
def test_invalid_window_arguments(argv, monkeypatch):
    monkeypatch.setattr('sys.argv', ['run', 'tc.json', '--platform', 'MQB', '--mode', 'manual', *argv])
    with pytest.raises(SystemExit) as exc:
        runner.main()
    assert exc.value.code == 2
