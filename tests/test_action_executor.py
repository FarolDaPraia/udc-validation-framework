import unittest
from src.test_cases.action_executor import ActionExecutor


class ActionExecutorTests(unittest.TestCase):
    def test_wait(self):
        slept = []
        r = ActionExecutor(dry_run=False, sleep_fn=slept.append).execute_action(
            {'action': 'wait', 'parameters': {'seconds': 1}}, {})
        self.assertTrue(r['ok'])
        self.assertEqual(slept, [1])

    def test_wait_rejects_invalid_seconds(self):
        slept = []
        r = ActionExecutor(dry_run=False, sleep_fn=slept.append).execute_action(
            {'action': 'wait', 'parameters': {'seconds': -1}}, {})
        self.assertEqual(r['status'], 'configuration_error')
        self.assertEqual(slept, [])

    def test_dry_run_never_passes_a_check(self):
        r = ActionExecutor().evaluate_check({'check': 'bus_sleep'}, {})
        self.assertEqual((r['ok'], r['status']), (False, 'unavailable'))


if __name__ == '__main__':
    unittest.main()
