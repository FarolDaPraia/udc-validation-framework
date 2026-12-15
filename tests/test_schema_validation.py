import json
import unittest
from pathlib import Path
from src.test_cases.schema_validation import validate_case, validate_platform, ConfigurationError
ROOT = Path(__file__).resolve().parents[1]
class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.test = json.loads((ROOT/'config/test_cases/TC_80153350.json').read_text())
        self.mqb = json.loads((ROOT/'config/platforms/mqb.json').read_text())
    def test_schema_and_semantics(self):
        self.assertTrue(validate_case(self.test, ROOT/'config/test_case.schema.json'))
    def test_platform_mqb(self):
        self.assertTrue(validate_platform(self.test,self.mqb,'MQB'))
    def test_platform_meb(self):
        meb=json.loads((ROOT/'config/platforms/meb.json').read_text())
        self.assertTrue(validate_platform(self.test,meb,'MEB'))
    def test_reject_platform_in_test(self):
        self.test['platform']='MQB'
        with self.assertRaises(ConfigurationError):validate_case(self.test,ROOT/'config/test_case.schema.json')
    def test_reject_bad_branch(self):
        self.test['steps'][0]['on_all_pass']='step_999'
        with self.assertRaises(ConfigurationError):validate_case(self.test,ROOT/'config/test_case.schema.json')
    def test_reject_placeholder_before_live(self):
        self.mqb['log_events']['order_response']='PLACEHOLDER'
        self.assertTrue(validate_platform(self.test,self.mqb,'MQB'))
        with self.assertRaises(ConfigurationError):validate_platform(self.test,self.mqb,'MQB',require_ready=True)
    def test_platform_mismatch(self):
        with self.assertRaises(ConfigurationError):validate_platform(self.test,self.mqb,'MEB')
    def test_reject_missing_inactivity_duration(self):
        self.mqb['checks']['log_no_activity']={}
        with self.assertRaises(ConfigurationError):validate_platform(self.test,self.mqb,'MQB')
    def test_semantic_test_case(self):
        from src.test_cases.action_registry import validate_semantic_test_case
        self.assertTrue(validate_semantic_test_case(self.test,self.mqb))
        self.mqb['log_events'].pop('order_response')
        with self.assertRaises(ConfigurationError):validate_semantic_test_case(self.test,self.mqb)
    def test_reject_invalid_wait(self):
        self.test['steps'][1]['actions'][1]['parameters']['seconds']=-1
        with self.assertRaises(ConfigurationError):validate_case(self.test,ROOT/'config/test_case.schema.json')
if __name__=='__main__':unittest.main()
