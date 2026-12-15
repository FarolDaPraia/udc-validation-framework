"""A configuration error is reported before the test case is shown to the tester."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('run_platform_test_case', ROOT / 'scripts' / 'run_platform_test_case.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

TEST_CASE = ROOT / 'config/test_cases/TC_80153350.json'


def platform_dir(tmp_path, change):
    mqb = json.loads((ROOT / 'config/platforms/mqb.json').read_text(encoding='utf-8'))
    change(mqb)
    (tmp_path / 'mqb.json').write_text(json.dumps(mqb), encoding='utf-8')
    return tmp_path


def run(monkeypatch, capsys, *argv):
    def no_input(prompt=''):
        raise AssertionError('tester was asked for input')
    monkeypatch.setattr('builtins.input', no_input)
    monkeypatch.setattr('sys.argv', ['run', *map(str, argv)])
    code = runner.main()
    out = capsys.readouterr().out
    return code, out


@pytest.mark.parametrize('change, detail', [
    (lambda p: p['log_events'].pop('order_response'), 'Missing event mapping: order_response'),
    (lambda p: p['log_events'].update(order_response='PLACEHOLDER'), 'Unverified event mapping: order_response'),
    (lambda p: p['log_events'].update(order_response='Command('), 'Invalid event pattern: order_response'),
])
def test_manual_mode_stops_before_the_test_case_is_shown(tmp_path, monkeypatch, capsys, change, detail):
    code, out = run(monkeypatch, capsys, TEST_CASE, '--platform', 'MQB', '--mode', 'manual',
                    '--platform-dir', platform_dir(tmp_path, change))
    assert code == 2
    assert 'MANUAL EXECUTION' not in out
    result = json.loads(out)
    assert result['failure']['code'] == 'CONFIGURATION_ERROR'
    assert detail in result['failure']['detail']


def test_manual_mode_rejects_platform_without_serial2(monkeypatch, capsys):
    code, out = run(monkeypatch, capsys, TEST_CASE, '--platform', 'MEB', '--mode', 'manual')
    assert code == 2
    assert 'requires Serial2 logs' in json.loads(out)['failure']['detail']


def test_test_case_is_checked_against_the_schema(tmp_path, monkeypatch, capsys):
    test = json.loads(TEST_CASE.read_text(encoding='utf-8'))
    del test['steps'][2]['checks'][0]['parameters']['timeout_seconds']
    path = tmp_path / 'tc.json'
    path.write_text(json.dumps(test), encoding='utf-8')
    code, out = run(monkeypatch, capsys, path, '--platform', 'MQB', '--mode', 'manual')
    assert code == 2
    assert "'timeout_seconds' is a required property" in json.loads(out)['failure']['detail']


def test_dry_run_still_accepts_unverified_mappings(monkeypatch, capsys):
    code, out = run(monkeypatch, capsys, TEST_CASE, '--platform', 'MEB')
    assert code == 0
    assert '"execution_status": "NOT_EXECUTED"' in out
