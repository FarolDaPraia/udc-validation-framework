"""Tester context, preconditions and tester input in manual mode (0100 §7, §10.3)."""
import importlib.util
import json
from datetime import datetime
from pathlib import Path

import pytest

from src.test_cases.tester_session import collect_assessment, collect_context, confirm_preconditions, load_context

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('run_platform_test_case', ROOT / 'scripts' / 'run_platform_test_case.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)

TEST = json.loads((ROOT / 'config/test_cases/TC_80153350.json').read_text(encoding='utf-8'))
PLATFORM = json.loads((ROOT / 'config/platforms/mqb.json').read_text(encoding='utf-8'))
REQUEST = PLATFORM['log_events']['order_request']
RESPONSE = PLATFORM['log_events']['order_response']
CONTEXT = {'test_run_id': 'TR-VEH-2026-001', 'vehicle': 'WVWZZZ1KZ0W000001', 'sw_version': 'OCU3 0815'}


def script(*answers):
    """An `ask` that returns the answers in order and records the prompts."""
    queue = list(answers)
    prompts = []

    def ask(prompt=''):
        prompts.append(prompt)
        return queue.pop(0)
    ask.prompts = prompts
    return ask


def answer_input(monkeypatch, *answers):
    queue = list(answers)
    monkeypatch.setattr('builtins.input', lambda prompt='': queue.pop(0))
    return queue


def test_context_asks_only_for_missing_fields():
    ask = script('', 'OCU3 0815', '')
    context = collect_context({'test_run_id': 'TR-1', 'vehicle': 'V1'}, ask)
    assert context == {'test_run_id': 'TR-1', 'vehicle': 'V1', 'sw_version': 'OCU3 0815'}
    # sw_version asked again after an empty answer; tester is optional
    assert ask.prompts == ['sw_version: ', 'sw_version: ', 'tester (optional): ']


def test_context_file_rejects_unknown_fields(tmp_path):
    path = tmp_path / 'run_context.json'
    path.write_text(json.dumps({'test_run_id': 'TR-1', 'vin': 'X'}), encoding='utf-8')
    with pytest.raises(ValueError, match='may only contain'):
        load_context(path)


def test_preconditions_need_a_clear_answer():
    assert confirm_preconditions(['Backend reachable'], script('maybe', 'N')) == [
        {'text': 'Backend reachable', 'confirmed': False}]


def test_fail_is_taken_over_and_may_be_commented():
    ask = script('Response logged under a new text')
    assert collect_assessment('FAIL', ask) == {
        'final_result': 'FAIL', 'tester_comment': 'Response logged under a new text'}
    assert ask.prompts == ['Tester comment (optional): ']


def test_comment_is_optional():
    assert collect_assessment('INCONCLUSIVE', script('')) == {'final_result': 'INCONCLUSIVE'}


def test_pass_asks_nothing():
    ask = script()
    assert collect_assessment('PASS', ask) == {'final_result': 'PASS'}
    assert ask.prompts == []


def test_tester_sees_the_spec_not_the_steps(capsys):
    runner.show_test_case(TEST, 'MQB')
    out = capsys.readouterr().out
    assert TEST['spec']['action'] in out
    assert all(text in out for text in TEST['spec']['preconditions'] + TEST['spec']['expected_result'])
    assert 'on_all_pass' not in out and 'vehicle_wakeup' not in out


def test_unmet_precondition_blocks_without_evaluation(monkeypatch):
    left = answer_input(monkeypatch, 'n', 'Backend down in workshop', 'unused')
    r = runner.manual_run(TEST, PLATFORM, context=CONTEXT)
    assert left == ['unused']  # no ENTER, no log file asked
    assert (r['execution_status'], r['test_result'], r['final_result']) == ('NOT_EXECUTED', 'NOT_EVALUATED', 'BLOCKED')
    assert r['failure']['code'] == 'PRECONDITION_NOT_MET'
    assert r['tester_comment'] == 'Backend down in workshop'
    assert 'analysis_window' not in r


def test_full_session_takes_over_the_recommendation(make_s2db, monkeypatch):
    db = make_s2db([('2026-11-17T10:00:01.000', REQUEST)])
    answer_input(monkeypatch, 'y', '', str(db), 'Response text changed')
    window = runner.analysis_window(datetime(2026, 11, 17, 9), datetime(2026, 11, 17, 11), 'command_line')
    r = runner.manual_run(TEST, PLATFORM, window, context={**CONTEXT, 'tester': 'A. Tester'})
    assert r['test_run_id'] == 'TR-VEH-2026-001'
    assert r['context'] == {'vehicle': 'WVWZZZ1KZ0W000001', 'sw_version': 'OCU3 0815', 'tester': 'A. Tester'}
    assert r['preconditions'] == [{'text': TEST['spec']['preconditions'][0], 'confirmed': True}]
    assert r['test_result'] == 'FAIL'
    assert r['final_result'] == 'FAIL'
    assert 'manual_observations' not in r
    assert r['tester_comment'] == 'Response text changed'


def test_command_line_overrides_context_file(tmp_path, make_s2db, monkeypatch, capsys):
    context = tmp_path / 'run_context.json'
    context.write_text(json.dumps({'test_run_id': 'TR-1', 'vehicle': 'V-file', 'sw_version': 'SW1', 'tester': 'T'}),
                       encoding='utf-8')
    db = make_s2db([('2026-11-17T10:00:01.000', REQUEST), ('2026-11-17T10:00:05.000', RESPONSE)])
    answer_input(monkeypatch, 'y', '', str(db))
    monkeypatch.setattr('sys.argv', ['run', str(ROOT / 'config/test_cases/TC_80153350.json'), '--platform', 'MQB',
                                     '--mode', 'manual', '--context', str(context), '--vehicle', 'V-cli',
                                     '--start', '2026-11-17T10:00:00', '--end', '2026-11-17T10:01:00'])
    assert runner.main() == 0
    result = json.loads(capsys.readouterr().out.split('TEST RESULT\n' + '=' * 60 + '\n')[1])
    assert result['test_run_id'] == 'TR-1'
    assert result['context']['vehicle'] == 'V-cli'
    assert (result['test_result'], result['final_result']) == ('PASS', 'PASS')
