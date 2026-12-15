import unittest
from src.test_cases.manager import TestCaseManager
from src.test_cases.action_executor import ActionExecutor
from src.backends.tal_adapter import TalAdapter
from src.backends.tal_client import TalResult

TEST={'test_id':'80153350','steps':[{'id':1,'checks':[{'check':'bus_sleep'}],'on_all_pass':'step_3','otherwise':'step_2'}, {'id':2,'actions':[{'action':'vehicle_sleep'},{'action':'wait','parameters':{'seconds':300}}],'checks':[{'check':'bus_sleep'}],'on_all_pass':'step_3','otherwise':'abort'}, {'id':3,'actions':[{'action':'vehicle_wakeup'}],'checks':[{'check':'log_events_in_order','parameters':{'events':['order_request']}}],'on_all_pass':'pass','otherwise':'fail'}]}
PLATFORM={'platform':'MQB','providers':{'actions':'tal','logs':'serial2'},'actions':{'vehicle_sleep':{'operation':'set_can_signal','parameters':{'bus':'I-CAN','message':'M','signal':'S','value':0}},'vehicle_wakeup':{'operation':'set_can_signal','parameters':{'bus':'I-CAN','message':'M','signal':'S','value':1}}},'checks':{'bus_sleep':{'operation':'get_can_bus_load','bus':'I-CAN','expected_numeric_load':0},'log_events_in_order':{'timeout_seconds':120}},'log_events':{'order_request':'PLACEHOLDER'}}
class FakeExecutor:
    dry_run=False
    def __init__(self,checks):self.checks=iter(checks);self.actions=[]
    def execute_action(self,action,platform):self.actions.append(action['action']);return {'ok':True,'status':'success'}
    def evaluate_check(self,check,platform):return next(self.checks)
class FakeClient:
    def request(self,*args,**kwargs):return TalResult(True,'success',200,{'status':'ok'})
class Tests(unittest.TestCase):
    def test_dry_run(self):
        r=TestCaseManager.run_platform_test_case(TEST,PLATFORM,ActionExecutor())
        self.assertEqual(r['execution_status'],'NOT_EXECUTED')
    def test_pass_path(self):
        e=FakeExecutor([{'ok':True,'status':'success'},{'ok':True,'status':'success'}])
        r=TestCaseManager.run_platform_test_case(TEST,PLATFORM,e)
        self.assertEqual(r['test_result'],'PASS')
        self.assertEqual(e.actions,['vehicle_wakeup'])
    def test_abort_path(self):
        e=FakeExecutor([{'ok':False,'status':'failed'},{'ok':False,'status':'failed'}])
        r=TestCaseManager.run_platform_test_case(TEST,PLATFORM,e)
        self.assertEqual(r['execution_status'],'ABORTED')
        self.assertEqual(e.actions,['vehicle_sleep','wait'])
    def test_no_unverified_post(self):
        r=TalAdapter(FakeClient()).execute_mapping(PLATFORM['actions']['vehicle_wakeup'])
        self.assertEqual(r.status,'not_configured')
    def test_no_false_bus_sleep(self):
        r=ActionExecutor(tal_client=FakeClient(),dry_run=False).evaluate_check({'check':'bus_sleep'},PLATFORM)
        self.assertEqual(r['status'],'unavailable')
    def test_missing_evidence(self):
        e=FakeExecutor([{'ok':False,'status':'unavailable','reason':'No logs'}])
        r=TestCaseManager.run_platform_test_case(TEST,PLATFORM,e)
        self.assertEqual(r['test_result'],'INCONCLUSIVE')
if __name__=='__main__':unittest.main()
