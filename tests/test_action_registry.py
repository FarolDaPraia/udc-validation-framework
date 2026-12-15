import unittest
from src.test_cases.action_registry import validate_test_case


class RegistryTests(unittest.TestCase):
    def test_valid_legacy_steps(self):
        config = {'test_id':'80153350','parameters':{'bus_name':'I-CAN','terminal_s_on':1},'steps':[
            {'id':1,'actions':[{'type':'wait','seconds':300}], 'on_all_pass':'step_2'},
            {'id':2,'actions':[{'provider':'tal','method':'POST','endpoint':'/can/bus/{bus_name}/signal',
                 'target':{'message':'Klemmen_Status_01','signal':'ZAS_Kl_S','value':'$parameters.terminal_s_on'}}], 'on_all_pass':'pass'}]}
        self.assertEqual(validate_test_case(config), [])

    def test_unknown_provider_operation(self):
        config={'test_id':'x','steps':[{'id':1,'actions':[{'provider':'tal','method':'DELETE','endpoint':'/wrong'}]}]}
        self.assertTrue(validate_test_case(config))

    def test_bad_reference(self):
        config={'test_id':'x','steps':[{'id':1,'actions':[{'type':'wait','seconds':'$parameters.unknown'}]}]}
        self.assertTrue(any('unresolved reference' in e for e in validate_test_case(config)))

    def test_unknown_branch(self):
        config={'test_id':'x','steps':[{'id':1,'on_all_pass':'step_99'}]}
        self.assertTrue(validate_test_case(config))


if __name__ == '__main__':
    unittest.main()
