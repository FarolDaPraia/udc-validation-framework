import unittest
from src.test_cases.manager import TestCaseManager
from src.test_cases.action_executor import ActionExecutor

class FakeExecutor:
    def __init__(self, action=None, check=None):
        self.action = action or {'ok': True, 'status': 'success'}
        self.check = check or {'ok': True, 'status': 'success'}
    def execute_action(self, action, config): return self.action
    def evaluate_check(self, check, config): return self.check

class StatusTests(unittest.TestCase):
    def setUp(self):
        self.config = {'test_id': '1', 'steps': [{'id': 1,
            'actions': [{'type': 'wait', 'seconds': 0}],
            'checks': [{'provider': 'tal', 'method': 'GET', 'endpoint': '/can/bus/{bus_name}/load'}],
            'on_all_pass': 'pass', 'otherwise': 'fail'}]}
    def test_dry_run(self):
        result = TestCaseManager.run_step_test_case(self.config, ActionExecutor())
        self.assertEqual((result['execution_status'], result['test_result']), ('NOT_EXECUTED','NOT_EVALUATED'))
        self.assertEqual(result['history'], [])
    def test_api_error(self):
        result = TestCaseManager.run_step_test_case(self.config, FakeExecutor(check={'ok':False,'status':'api_error','reason':'Connection refused','http_status':503}))
        self.assertEqual((result['execution_status'], result['test_result']), ('ERROR','NOT_EVALUATED'))
        self.assertEqual(result['error']['source'], 'TAL')
        self.assertEqual(result['error']['http_status'], 503)
    def test_action_error(self):
        result = TestCaseManager.run_step_test_case(self.config, FakeExecutor(action={'ok':False,'status':'transport_error','error':'timeout'}))
        self.assertEqual(result['execution_status'], 'ERROR')
    def test_pass(self):
        result = TestCaseManager.run_step_test_case(self.config, FakeExecutor())
        self.assertEqual((result['execution_status'], result['test_result']), ('COMPLETED','PASS'))
    def test_fail(self):
        result = TestCaseManager.run_step_test_case(self.config, FakeExecutor(check={'ok':False,'status':'failed'}))
        self.assertEqual((result['execution_status'], result['test_result']), ('COMPLETED','FAIL'))
    def test_missing_evidence(self):
        result = TestCaseManager.run_step_test_case(self.config, FakeExecutor(check={'ok':False,'status':'unavailable','reason':'No logs'}))
        self.assertEqual((result['execution_status'], result['test_result']), ('COMPLETED','INCONCLUSIVE'))

if __name__ == '__main__': unittest.main()
