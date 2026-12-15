"""Semantic action executor. Live writes disabled unless explicitly configured."""
import time

class ActionExecutor:
    def __init__(self, tal_adapter=None, tal_client=None, *, dry_run=True, sleep_fn=time.sleep):
        self.tal_adapter=tal_adapter
        self.tal_client=tal_client
        self.dry_run=dry_run
        self.sleep_fn=sleep_fn

    def execute_action(self, action, platform):
        name=action.get('action')
        if self.dry_run:
            return {'ok':True,'status':'simulated','action':name}
        if name == 'wait':
            seconds=action.get('parameters',{}).get('seconds')
            if type(seconds) not in (int,float) or not 0 <= seconds <= 3600:
                return {'ok':False,'status':'configuration_error','error':'Invalid seconds'}
            self.sleep_fn(seconds)
            return {'ok':True,'status':'success','seconds':seconds}
        mapping=platform.get('actions',{}).get(name)
        if not mapping:
            return {'ok':False,'status':'configuration_error','error':'Missing action mapping'}
        if not self.tal_adapter:
            return {'ok':False,'status':'not_configured','error':'TAL adapter unavailable'}
        result=self.tal_adapter.execute_mapping(mapping)
        return {'ok':result.ok,'status':result.status,'error':result.error,'http_status':result.http_status}

    def evaluate_check(self, check, platform):
        if self.dry_run:
            return {'ok':False,'status':'unavailable','reason':'Dry run'}
        name=check.get('check')
        if name == 'bus_sleep':
            if not self.tal_client:
                return {'ok':False,'status':'error','reason':'TAL client not configured'}
            mapping=platform['checks']['bus_sleep']
            if mapping.get('operation') != 'get_can_bus_load':
                return {'ok':False,'status':'not_configured','reason':'Bus load mapping missing'}
            response=self.tal_client.request('GET','/can/bus/{bus_name}/load',params={'bus_name':mapping['bus']})
            if not response.ok:
                return {'ok':False,'status':'api_error','reason':response.error or response.status,'http_status':response.http_status}
            # No guessed JSON field or null->0 conversion.
            return {'ok':False,'status':'unavailable','reason':'TAL bus-load response mapping not verified','response':response.data}
        return {'ok':False,'status':'unavailable','reason':'Log evidence provider not integrated: '+str(platform['providers']['logs'])}
