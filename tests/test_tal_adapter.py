import unittest
from src.backends.tal_adapter import TalAdapter
from src.backends.tal_client import TalResult


class FakeClient:
    def request(self, method, endpoint, **kwargs):
        self.call = (method, endpoint, kwargs)
        return TalResult(True, 'success', 200, {'status': 'ok'})


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.client = FakeClient()
        self.parameters = {'bus_name': 'I-CAN', 'terminal_s_on': 1}
        self.action = {'provider': 'tal', 'method': 'POST',
                       'endpoint': '/can/bus/{bus_name}/signal',
                       'target': {'value': '$parameters.terminal_s_on'}}

    def test_no_body_mapping_fails_closed(self):
        result = TalAdapter(self.client).execute(self.action, self.parameters)
        self.assertEqual(result.status, 'not_configured')

    def test_explicit_mapping(self):
        adapter = TalAdapter(self.client, signal_body_builder=lambda t: {'value': t['value']})
        self.assertTrue(adapter.execute(self.action, self.parameters).ok)
        self.assertEqual(self.client.call[2]['body'], {'value': 1})

    def test_unsupported_action(self):
        action = dict(self.action, endpoint='/not-supported')
        self.assertEqual(TalAdapter(self.client).execute(action, self.parameters).status, 'unsupported')


if __name__ == '__main__':
    unittest.main()
