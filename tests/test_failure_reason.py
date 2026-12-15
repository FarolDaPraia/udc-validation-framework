"""Every non-PASS result carries a uniform 'failure' object."""
import unittest

from src.test_cases.manager import TestCaseManager
from src.test_cases.failure import check_failure

TEST = {'test_id': '80153350', 'steps': [
    {'id': 1, 'name': 'Check Initial Bus Sleep', 'checks': [{'check': 'bus_sleep'}], 'on_all_pass': 'step_3', 'otherwise': 'step_2'},
    {'id': 2, 'name': 'Establish Bus Sleep', 'actions': [{'action': 'vehicle_sleep'}], 'checks': [{'check': 'bus_sleep'}], 'on_all_pass': 'step_3', 'otherwise': 'abort'},
    {'id': 3, 'name': 'Wake-Up and Verify Order Exchange', 'actions': [{'action': 'vehicle_wakeup'}],
     'checks': [{'check': 'log_events_in_order', 'parameters': {'events': ['order_request', 'order_response'], 'timeout_seconds': 120}}],
     'on_all_pass': 'pass', 'otherwise': 'fail'}]}
PLATFORM = {'platform': 'MQB', 'providers': {'actions': 'tal', 'logs': 'serial2'},
            'log_events': {'order_request': 'COTargetOrderListEvent', 'order_response': 'CTTargetOrderListCommand'}}
SEQUENCE_FAIL = {'ok': False, 'status': 'fail', 'missing_events': ['order_response'],
                 'matches': [{'event': 'order_request', 'entry_index': 81032, 'timestamp': '2026-11-17T16:44:46.519'}]}


class FakeExecutor:
    dry_run = False

    def __init__(self, checks, actions=None):
        self.checks = iter(checks)
        self.actions = actions or {}

    def execute_action(self, action, platform):
        return self.actions.get(action['action'], {'ok': True, 'status': 'success'})

    def evaluate_check(self, check, platform):
        return next(self.checks)


def run_case(checks, actions=None):
    return TestCaseManager.run_platform_test_case(TEST, PLATFORM, FakeExecutor(checks, actions))


class FailureReasonTests(unittest.TestCase):
    def test_missing_order_response(self):
        r = run_case([{'ok': True, 'status': 'pass'}, SEQUENCE_FAIL])
        self.assertEqual(r['test_result'], 'FAIL')
        self.assertEqual(r['reason'], 'ORDER_RESPONSE_MISSING')
        self.assertEqual(r['failure'], {
            'step_id': 3, 'step_name': 'Wake-Up and Verify Order Exchange', 'check': 'log_events_in_order',
            'code': 'ORDER_RESPONSE_MISSING', 'reason': 'order_response missing',
            'detail': "'order_response' not found after 'order_request' (entry 81032, 2026-11-17T16:44:46.519)",
            'expected_pattern': 'CTTargetOrderListCommand'})

    def test_missing_first_event(self):
        r = run_case([{'ok': True, 'status': 'pass'},
                      {'ok': False, 'status': 'fail', 'missing_events': ['order_request', 'order_response'], 'matches': []}])
        self.assertEqual(r['failure']['code'], 'ORDER_REQUEST_MISSING')
        self.assertEqual(r['failure']['detail'], "'order_request' not found in log")

    def test_abort_names_precondition(self):
        r = run_case([{'ok': False, 'status': 'fail'}, {'ok': False, 'status': 'fail', 'reason': 'load 12.5'}])
        self.assertEqual(r['execution_status'], 'ABORTED')
        self.assertEqual(r['failure']['step_id'], 2)
        self.assertEqual(r['failure']['code'], 'BUS_SLEEP_NOT_REACHED')
        self.assertEqual(r['failure']['reason'], 'bus_sleep not reached')
        self.assertEqual(r['failure']['detail'], 'load 12.5')

    def test_inconclusive(self):
        r = run_case([{'ok': False, 'status': 'unavailable', 'reason': 'No log data'}])
        self.assertEqual(r['test_result'], 'INCONCLUSIVE')
        self.assertEqual(r['failure']['code'], 'BUS_SLEEP_UNAVAILABLE')
        self.assertEqual(r['failure']['detail'], 'No log data')

    def test_check_error(self):
        r = run_case([{'ok': False, 'status': 'api_error', 'reason': 'Connection refused', 'http_status': 503}])
        self.assertEqual(r['failure']['code'], 'BUS_SLEEP_ERROR')
        self.assertEqual(r['failure']['source'], 'TAL')
        self.assertEqual(r['failure']['http_status'], 503)

    def test_action_error(self):
        r = run_case([{'ok': False, 'status': 'fail'}],
                     {'vehicle_sleep': {'ok': False, 'status': 'transport_error', 'error': 'timeout'}})
        self.assertEqual(r['failure']['code'], 'VEHICLE_SLEEP_ERROR')
        self.assertEqual(r['failure']['action'], 'vehicle_sleep')
        self.assertEqual(r['failure']['source'], 'TAL')

    def test_pass_has_no_failure(self):
        r = run_case([{'ok': True, 'status': 'pass'}, {'ok': True, 'status': 'pass'}])
        self.assertEqual(r['test_result'], 'PASS')
        self.assertNotIn('failure', r)

    def test_generic_check_fail(self):
        failure = check_failure(TEST['steps'][0], 'bus_sleep', {'ok': False}, PLATFORM, 'fail')
        self.assertEqual((failure['code'], failure['reason']), ('BUS_SLEEP_FAILED', 'bus_sleep failed'))


if __name__ == '__main__':
    unittest.main()
