import unittest
from src.test_cases.manager import TestCaseManager
from src.test_cases.action_executor import ActionExecutor

class FakeExecutor:
    def __init__(self, check_results):
        self.results = iter(check_results)
        self.actions = []
    def execute_action(self, action, config):
        self.actions.append(action)
        return {'ok': True, 'status': 'success'}
    def evaluate_check(self, check, config):
        return next(self.results)

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.config = {'test_id': '1', 'parameters': {'delay': 1}, 'steps': [
            {'id': 1, 'checks': [{'provider': 'tal', 'method': 'GET', 'endpoint': '/can/bus/{bus_name}/load'}], 'on_all_pass': 'step_3', 'otherwise': 'step_2'},
            {'id': 2, 'actions': [{'type': 'wait', 'seconds': '$parameters.delay'}], 'on_all_pass': 'step_3'},
            {'id': 3, 'on_all_pass': 'pass'}]}
    def test_branch_to_step_three(self):
        result = TestCaseManager.run_step_test_case(self.config, FakeExecutor([{'ok': True, 'status': 'success'}]))
        self.assertEqual(result['status'], 'pass')
        self.assertEqual([x['step'] for x in result['history']], [1,3])
    def test_branch_to_step_two(self):
        result = TestCaseManager.run_step_test_case(self.config, FakeExecutor([{'ok': False, 'status': 'failed'}]))
        self.assertEqual(result['status'], 'pass')
        self.assertEqual([x['step'] for x in result['history']], [1,2,3])
    def test_unavailable_evidence(self):
        result = TestCaseManager.run_step_test_case(self.config, FakeExecutor([{'ok': False, 'status': 'unavailable'}]))
        self.assertEqual(result['status'], 'inconclusive')
    def test_dry_run_no_false_pass(self):
        result = TestCaseManager.run_step_test_case(self.config, ActionExecutor())
        self.assertEqual(result['status'], 'inconclusive')
    def test_wait_resolution(self):
        slept = []
        result = ActionExecutor(dry_run=False, sleep_fn=slept.append).execute_action({'type': 'wait', 'seconds': '$parameters.delay'}, self.config)
        self.assertTrue(result['ok'])
        self.assertEqual(slept, [1])

if __name__ == '__main__':
    unittest.main()
