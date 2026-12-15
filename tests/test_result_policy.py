import unittest
from src.test_cases.manager import TestCaseManager

TEST = {'test_id': '80153350', 'steps': [
    {'id': 1, 'checks': [{'check': 'bus_sleep'}], 'on_all_pass': 'step_3', 'otherwise': 'step_2'},
    {'id': 2, 'actions': [{'action': 'vehicle_sleep'}, {'action': 'wait', 'parameters': {'seconds': 300}}], 'checks': [{'check': 'bus_sleep'}], 'on_all_pass': 'step_3', 'otherwise': 'abort'},
    {'id': 3, 'actions': [{'action': 'vehicle_wakeup'}], 'checks': [{'check': 'log_events_in_order'}], 'on_all_pass': 'pass', 'otherwise': 'fail'}]}
PLATFORM = {'platform': 'MQB', 'providers': {'actions': 'tal', 'logs': 'serial2'}}

class FakeExecutor:
    dry_run = False
    def __init__(self, checks, actions=None):
        self.checks = iter(checks)
        self.actions = actions or {}
    def execute_action(self, action, platform):
        return self.actions.get(action['action'], {'ok': True, 'status': 'success'})
    def evaluate_check(self, check, platform):
        return next(self.checks)

class ResultPolicyTests(unittest.TestCase):
    def run_case(self, checks, actions=None):
        return TestCaseManager.run_platform_test_case(TEST, PLATFORM, FakeExecutor(checks, actions))
    def test_bus_sleep_abort(self):
        r = self.run_case([{'ok': False, 'status': 'failed', 'actual_load': 12.5}, {'ok': False, 'status': 'failed', 'actual_load': 12.5}])
        self.assertEqual((r['execution_status'], r['test_result'], r['reason']), ('ABORTED', 'NOT_EVALUATED', 'BUS_SLEEP_NOT_REACHED'))
        self.assertEqual(r['history'][1]['failed_check'], 'bus_sleep')
    def test_tal_api_error(self):
        r = self.run_case([{'ok': False, 'status': 'api_error', 'reason': 'Connection refused', 'http_status': 503}])
        self.assertEqual((r['execution_status'], r['test_result']), ('ERROR', 'NOT_EVALUATED'))
        self.assertEqual(r['error']['step_id'], 1)
        self.assertEqual(r['error']['source'], 'TAL')
    def test_order_response_missing(self):
        r = self.run_case([{'ok': True, 'status': 'success'}, {'ok': False, 'status': 'failed', 'reason_code': 'ORDER_RESPONSE_MISSING'}])
        self.assertEqual((r['execution_status'], r['test_result'], r['reason']), ('COMPLETED', 'FAIL', 'ORDER_RESPONSE_MISSING'))
    def test_pass(self):
        r = self.run_case([{'ok': True, 'status': 'success'}, {'ok': True, 'status': 'success'}])
        self.assertEqual((r['execution_status'], r['test_result']), ('COMPLETED', 'PASS'))
        self.assertEqual([x['step_id'] for x in r['history']], [1, 3])
    def test_wait_error_context(self):
        r = self.run_case([{'ok': False, 'status': 'failed'}], {'wait': {'ok': False, 'status': 'configuration_error', 'error': 'Invalid seconds'}})
        self.assertEqual(r['error']['action'], 'wait')
        self.assertEqual(r['error']['step_id'], 2)
        self.assertEqual(r['error']['source'], 'FRAMEWORK')
    def test_missing_evidence(self):
        r = self.run_case([{'ok': False, 'status': 'unavailable', 'reason': 'No log data'}])
        self.assertEqual((r['execution_status'], r['test_result']), ('COMPLETED', 'INCONCLUSIVE'))
    def test_dry_run(self):
        r = TestCaseManager.run_platform_test_case(TEST, PLATFORM, None)
        self.assertEqual((r['execution_status'], r['test_result']), ('NOT_EXECUTED', 'NOT_EVALUATED'))

if __name__ == '__main__': unittest.main()
