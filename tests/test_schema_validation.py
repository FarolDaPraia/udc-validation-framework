import json
import unittest
from pathlib import Path
from src.test_cases.schema_validation import validate_case, validate_manual, validate_platform, ConfigurationError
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
    def test_reject_missing_event_mapping(self):
        self.mqb['log_events'].pop('order_response')
        with self.assertRaises(ConfigurationError):validate_platform(self.test,self.mqb,'MQB')
    def test_reject_invalid_event_pattern(self):
        self.mqb['log_events']['order_response']='CTTargetOrderList('
        with self.assertRaisesRegex(ConfigurationError,'Invalid event pattern: order_response'):validate_platform(self.test,self.mqb,'MQB')
    def test_manual_mqb(self):
        self.assertTrue(validate_manual(self.test,self.mqb,'MQB'))
    def test_manual_rejects_placeholder(self):
        self.mqb['log_events']['order_response']='PLACEHOLDER'
        with self.assertRaisesRegex(ConfigurationError,'Unverified event mapping: order_response'):validate_manual(self.test,self.mqb,'MQB')
    def test_manual_requires_serial2(self):
        meb=json.loads((ROOT/'config/platforms/meb.json').read_text())
        with self.assertRaisesRegex(ConfigurationError,'requires Serial2 logs; MEB uses dlt'):validate_manual(self.test,meb,'MEB')
    def test_manual_does_not_require_tal_mappings(self):
        self.mqb['actions']['vehicle_wakeup']={'operation':'PLATFORM_ACTION_MAPPING_REQUIRED'}
        self.assertTrue(validate_manual(self.test,self.mqb,'MQB'))
    def test_reject_invalid_wait(self):
        self.test['steps'][1]['actions'][1]['parameters']['seconds']=-1
        with self.assertRaises(ConfigurationError):validate_case(self.test,ROOT/'config/test_case.schema.json')
if __name__=='__main__':unittest.main()
