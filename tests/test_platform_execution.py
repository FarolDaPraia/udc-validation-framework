import json
import unittest
from pathlib import Path
from src.test_cases.platform_execution import load_configuration, validate_configuration, run, ConfigurationError

ROOT = Path(__file__).resolve().parents[1]
class Fake:
    def __init__(self, outcomes): self.outcomes=iter(outcomes);self.actions=[]
    def execute(self, action, mapping): self.actions.append(action['action']);return {'status':'PASS'}
    def check(self, check, mapping, settings): return {'status':next(self.outcomes)}

class Tests(unittest.TestCase):
    def setUp(self):
        self.test=json.loads((ROOT/'config/test_cases/TC_80153350.json').read_text())
        self.mqb=json.loads((ROOT/'config/platforms/mqb.json').read_text())
        self.mqb['log_events']={k:'real_event_'+k for k in self.mqb['log_events']}
    def test_common_schema(self):
        self.assertNotIn('platform',self.test)
        self.assertEqual(len(self.test['steps']),3)
    def test_mapping_validation(self): self.assertTrue(validate_configuration(self.test,self.mqb,'MQB'))
    def test_placeholder_rejected(self):
        with self.assertRaises(ConfigurationError):load_configuration(ROOT/'config/test_cases/TC_80153350.json','MQB',ROOT/'config/platforms',require_ready=True)
    def test_dry_run(self):
        r=run(self.test,self.mqb)
        self.assertEqual((r['execution_status'],r['test_result']),('NOT_EXECUTED','NOT_EVALUATED'))
    def test_step_one_pass(self):
        r=run(self.test,self.mqb,Fake(['PASS','PASS','PASS']))
        self.assertEqual(r['test_result'],'PASS')
        self.assertEqual([x['step'] for x in r['history']],[1,3])
    def test_step_two_abort(self):
        r=run(self.test,self.mqb,Fake(['FAIL','PASS','FAIL']))
        self.assertEqual(r['execution_status'],'ABORTED')
    def test_unavailable(self):
        r=run(self.test,self.mqb,Fake(['UNAVAILABLE','PASS']))
        self.assertEqual(r['test_result'],'INCONCLUSIVE')
    def test_platform_mismatch(self):
        with self.assertRaises(ConfigurationError):validate_configuration(self.test,self.mqb,'MEB')
if __name__=='__main__':unittest.main()
