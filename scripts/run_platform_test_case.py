"""Platform-aware UDC runner: dry-run or manual execution with offline Serial2 validation."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.test_cases.manager import TestCaseManager
from src.test_cases.action_executor import ActionExecutor


def show_test_case(test, platform_name):
    print('\n' + '=' * 60)
    print('UDC TESTING FRAMEWORK | MANUAL EXECUTION')
    print('=' * 60)
    print(f'Platform: {platform_name}')
    print('Test case definition:')
    print(json.dumps(test, indent=2, ensure_ascii=False, default=str))
    print('=' * 60)
    print('Perform the test manually. No TAL/CANoe actions will be sent.')


def validate_manual_evidence(test, platform, log_path):
    """Validate only configured Serial2 log-event checks, never actions."""
    from src.test_cases.serial2_execution_bridge import Serial2EvidenceExecutor

    base = {'test_id': test['test_id'], 'platform': platform['platform'],
            'execution_mode': 'manual', 'log_file': str(log_path.resolve()), 'history': []}
    if platform.get('providers', {}).get('logs') != 'serial2':
        return {**base, 'execution_status': 'COMPLETED', 'test_result': 'INCONCLUSIVE',
                'reason': 'Serial2 validation is not configured for this platform'}
    if log_path.suffix.lower() != '.s2db':
        return {**base, 'execution_status': 'ERROR', 'test_result': 'NOT_EVALUATED',
                'reason': 'Expected a Serial2 .s2db file'}
    try:
        executor = Serial2EvidenceExecutor.from_s2db(log_path)
    except Exception as exc:
        return {**base, 'execution_status': 'ERROR', 'test_result': 'NOT_EVALUATED',
                'reason': f'Cannot read Serial2 log: {exc}'}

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
                    return {**base, 'execution_status': 'ERROR', 'test_result': 'NOT_EVALUATED',
                            'reason': 'Serial2 event configuration error'}
                if status == 'UNAVAILABLE':
                    return {**base, 'execution_status': 'COMPLETED', 'test_result': 'INCONCLUSIVE',
                            'reason': 'No usable Serial2 evidence'}
                return {**base, 'execution_status': 'COMPLETED',
                        'test_result': 'PASS' if status == 'PASS' else 'FAIL',
                        'scope': 'Serial2 event sequence only'}
    return {**base, 'execution_status': 'COMPLETED', 'test_result': 'INCONCLUSIVE',
            'reason': 'No log_events_in_order check configured'}


def manual_run(test, platform):
    name = platform['platform']
    show_test_case(test, name)
    answer = input('Press ENTER when finished, or type ABORT to cancel: ').strip()
    if answer.upper() == 'ABORT':
        return {'test_id': test['test_id'], 'platform': name, 'execution_mode': 'manual',
                'execution_status': 'ABORTED', 'test_result': 'NOT_EVALUATED',
                'reason': 'Tester cancelled manual execution'}
    text = input('Path to recorded log file: ').strip().strip('"')
    if not text:
        return {'test_id': test['test_id'], 'platform': name, 'execution_mode': 'manual',
                'execution_status': 'COMPLETED', 'test_result': 'INCONCLUSIVE',
                'reason': 'No log file supplied; validation not performed'}
    path = Path(text).expanduser()
    if not path.is_file():
        return {'test_id': test['test_id'], 'platform': name, 'execution_mode': 'manual',
                'execution_status': 'ERROR', 'test_result': 'NOT_EVALUATED',
                'reason': f'Log file not found: {path}'}
    return validate_manual_evidence(test, platform, path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('test_case', type=Path)
    p.add_argument('--platform', required=True, choices=['MQB', 'MEB', 'MQB_old'])
    p.add_argument('--platform-dir', type=Path, default=ROOT / 'config' / 'platforms')
    p.add_argument('--mode', choices=['dry-run', 'manual'], default='dry-run')
    args = p.parse_args()
    try:
        test, platform = TestCaseManager.load_platform_test_case(
            args.test_case, args.platform, args.platform_dir)
        if args.mode == 'manual':
            result = manual_run(test, platform)
        else:
            result = TestCaseManager.run_platform_test_case(
                test, platform, ActionExecutor(dry_run=True))
    except (ValueError, OSError, KeyError, EOFError, KeyboardInterrupt) as exc:
        result = {'execution_status': 'ERROR', 'test_result': 'NOT_EVALUATED', 'error': str(exc)}
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 2
    print('\n' + '=' * 60 + '\nTEST RESULT\n' + '=' * 60)
    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    return 2 if result.get('execution_status') == 'ERROR' else 0


if __name__ == '__main__':
    raise SystemExit(main())
