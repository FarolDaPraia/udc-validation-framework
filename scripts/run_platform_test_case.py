"""Platform-aware UDC runner: dry-run or manual execution with offline Serial2 validation."""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.test_cases.manager import TestCaseManager
from src.test_cases.action_executor import ActionExecutor
from src.test_cases.failure import check_failure, framework_failure
from src.test_cases.schema_validation import validate_manual, validate_platform
from src.test_cases.tester_session import (ask_comment, collect_assessment, collect_context,
                                           confirm_preconditions, console, load_context)


def not_passed(base, execution, result, failure):
    return {**base, 'execution_status': execution, 'test_result': result,
            'reason': failure['code'], 'failure': failure}


def show_test_case(test, platform_name):
    """Show the tester the functional test case (spec), not the technical steps."""
    spec = test.get('spec', {})
    print('\n' + '=' * 60)
    print('UDC TESTING FRAMEWORK | MANUAL EXECUTION')
    print('=' * 60)
    print(f'Platform:  {platform_name}')
    print(f"Test case: {test['test_id']} {test['name']}")
    if spec.get('preconditions'):
        print('\nPrecondition:')
        print('\n'.join(f'  - {text}' for text in spec['preconditions']))
    if spec.get('action'):
        print(f"\nAction:\n  {spec['action']}")
    if spec.get('expected_result'):
        print('\nExpected result:')
        print('\n'.join(f'  - {text}' for text in spec['expected_result']))
    print('=' * 60)
    print('Perform the test manually. No TAL/CANoe actions will be sent.')


def analysis_window(start, end, source):
    return {'start': start, 'end': end, 'source': source}


def validate_manual_evidence(test, platform, log_path, window=None):
    """Validate only configured Serial2 log-event checks, never actions.

    window: analysis_window(...) dict; only entries received in it are evaluated.
    """
    from src.test_cases.serial2_execution_bridge import Serial2EvidenceExecutor

    base = {'test_id': test['test_id'], 'platform': platform['platform'],
            'execution_mode': 'manual', 'log_file': str(log_path.resolve()), 'history': []}
    if window:
        base['analysis_window'] = {'start': window['start'].isoformat(timespec='milliseconds'),
                                   'end': window['end'].isoformat(timespec='milliseconds'),
                                   'source': window['source'], 'time_base': 'pc_datetime'}
    if platform.get('providers', {}).get('logs') != 'serial2':
        return not_passed(base, 'COMPLETED', 'INCONCLUSIVE', framework_failure(
            'SERIAL2_NOT_CONFIGURED', 'Serial2 validation is not configured for this platform'))
    if log_path.suffix.lower() != '.s2db':
        return not_passed(base, 'ERROR', 'NOT_EVALUATED', framework_failure(
            'INVALID_LOG_FORMAT', 'Expected a Serial2 .s2db file', log_path.suffix))
    try:
        executor = Serial2EvidenceExecutor.from_s2db(
            log_path, window=(window['start'], window['end']) if window else None)
    except Exception as exc:
        return not_passed(base, 'ERROR', 'NOT_EVALUATED', framework_failure(
            'LOG_READ_ERROR', 'Cannot read Serial2 log', str(exc)))

    # Only log_events_in_order is in scope. No step execution, branching,
    # bus sleep checks, TAL/CANoe actions, or manual confirmations.
    for step in test.get('steps', []):
        for check in step.get('checks', []):
            if check.get('check') == 'log_events_in_order':
                result = executor.evaluate_check(check, platform)
                base['history'].append({'step_id': step['id'], 'check': 'log_events_in_order',
                                        'validation': result})
                status = result.get('status', 'error').upper()
                if status == 'ERROR':
                    return not_passed(base, 'ERROR', 'NOT_EVALUATED', {
                        **check_failure(step, 'log_events_in_order', result, platform, 'error'),
                        'source': 'SERIAL2'})
                if status == 'UNAVAILABLE':
                    return not_passed(base, 'COMPLETED', 'INCONCLUSIVE',
                                      check_failure(step, 'log_events_in_order', result, platform, 'inconclusive'))
                if status != 'PASS':
                    return {**not_passed(base, 'COMPLETED', 'FAIL',
                                         check_failure(step, 'log_events_in_order', result, platform, 'fail')),
                            'scope': 'Serial2 event sequence only'}
                return {**base, 'execution_status': 'COMPLETED', 'test_result': 'PASS',
                        'scope': 'Serial2 event sequence only'}
    return not_passed(base, 'COMPLETED', 'INCONCLUSIVE', framework_failure(
        'NO_LOG_CHECK_CONFIGURED', 'No log_events_in_order check configured'))


def manual_run(test, platform, window=None, now=datetime.now, context=None):
    """Guide the tester, evaluate the recorded log and record the tester input.

    Without an explicit window, the analysis window runs from the confirmed
    preconditions to the tester's ENTER, measured on this PC's clock. If a
    precondition is not met, the test is BLOCKED and no log is evaluated;
    otherwise the final result is the framework recommendation.
    """
    name = platform['platform']
    context = dict(context or {})
    base = {'test_id': test['test_id']}
    if context.get('test_run_id'):
        base['test_run_id'] = context.pop('test_run_id')
    base.update(platform=name, execution_mode='manual', context=context)
    show_test_case(test, name)
    base['preconditions'] = confirm_preconditions(test.get('spec', {}).get('preconditions', []))
    unmet = [p['text'] for p in base['preconditions'] if not p['confirmed']]
    if unmet:
        result = not_passed(base, 'NOT_EXECUTED', 'NOT_EVALUATED', framework_failure(
            'PRECONDITION_NOT_MET', 'Precondition not met', '; '.join(unmet)))
        return {**result, 'final_result': 'BLOCKED',
                'tester_comment': ask_comment(console, required=True)}
    result = evaluate_manual(test, platform, base, window, now)
    if result.get('failure', {}).get('code') == 'TESTER_CANCELLED':
        return result
    print(f"\nResult: {result['test_result']}"
          + (f" ({result['reason']})" if result.get('reason') else ''))
    return {**result, **collect_assessment(result['test_result'])}


def evaluate_manual(test, platform, base, window, now):
    """Run the analysis window, take the log file and evaluate it."""
    start = now()
    if window is None:
        print(f'Analysis window started: {start.isoformat(sep=" ", timespec="seconds")}')
    answer = input('Press ENTER when finished, or type ABORT to cancel: ').strip()
    if window is None:
        window = analysis_window(start, now(), 'tester_session')
        print(f'Analysis window ended:   {window["end"].isoformat(sep=" ", timespec="seconds")}')
    if answer.upper() == 'ABORT':
        return not_passed(base, 'ABORTED', 'NOT_EVALUATED', framework_failure(
            'TESTER_CANCELLED', 'Tester cancelled manual execution'))
    text = input('Path to recorded log file: ').strip().strip('"')
    if not text:
        return not_passed(base, 'COMPLETED', 'INCONCLUSIVE', framework_failure(
            'NO_LOG_FILE', 'No log file supplied; validation not performed'))
    path = Path(text).expanduser()
    if not path.is_file():
        return not_passed(base, 'ERROR', 'NOT_EVALUATED', framework_failure(
            'LOG_FILE_NOT_FOUND', 'Log file not found', str(path)))
    return {**base, **validate_manual_evidence(test, platform, path, window)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument('test_case', type=Path)
    p.add_argument('--platform', required=True, choices=['MQB', 'MEB', 'MQB_old'])
    p.add_argument('--platform-dir', type=Path, default=ROOT / 'config' / 'platforms')
    p.add_argument('--mode', choices=['dry-run', 'manual'], default='dry-run')
    p.add_argument('--start', type=datetime.fromisoformat,
                   help='Manual mode: analysis window start (PC time, e.g. 2026-11-17T16:44:00). '
                        'Default: when the tester has confirmed the preconditions')
    p.add_argument('--end', type=datetime.fromisoformat,
                   help='Manual mode: analysis window end. Default: when the tester presses ENTER')
    p.add_argument('--context', type=Path,
                   help='Manual mode: JSON file with test_run_id, vehicle, sw_version, tester '
                        '(entered once for several test cases)')
    p.add_argument('--test-run-id', help='Manual mode: test run reference, e.g. TR-VEH-2026-001')
    p.add_argument('--vehicle', help='Manual mode: vehicle (VIN or vehicle ID)')
    p.add_argument('--sw-version', help='Manual mode: software version')
    p.add_argument('--tester', help='Manual mode: tester name (optional)')
    args = p.parse_args()
    if (args.start is None) != (args.end is None):
        p.error('--start and --end must be given together')
    if args.start and args.start > args.end:
        p.error('--start must not be after --end')
    window = analysis_window(args.start, args.end, 'command_line') if args.start else None
    try:
        test, platform = TestCaseManager.load_platform_test_case(
            args.test_case, args.platform, args.platform_dir)
        # Validate before the test case is shown, so a configuration error
        # is reported before the vehicle test, not after it.
        if args.mode == 'manual':
            validate_manual(test, platform, args.platform)
            # Command line overrides the context file; missing fields are asked.
            given = load_context(args.context) if args.context else {}
            given.update({k: v for k, v in {'test_run_id': args.test_run_id, 'vehicle': args.vehicle,
                                            'sw_version': args.sw_version, 'tester': args.tester}.items() if v})
            result = manual_run(test, platform, window, context=collect_context(given))
        else:
            validate_platform(test, platform, args.platform)
            result = TestCaseManager.run_platform_test_case(
                test, platform, ActionExecutor(dry_run=True))
    except (ValueError, OSError, KeyError, EOFError, KeyboardInterrupt) as exc:
        if isinstance(exc, (EOFError, KeyboardInterrupt)):
            failure = framework_failure('TESTER_CANCELLED', 'Input interrupted', type(exc).__name__)
        else:
            failure = framework_failure('CONFIGURATION_ERROR', 'Test case or platform configuration cannot be used', str(exc))
        result = not_passed({}, 'ERROR', 'NOT_EVALUATED', failure)
        result['error'] = str(exc)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 2
    print('\n' + '=' * 60 + '\nTEST RESULT\n' + '=' * 60)
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    return 2 if result.get('execution_status') == 'ERROR' else 0


if __name__ == '__main__':
    raise SystemExit(main())
