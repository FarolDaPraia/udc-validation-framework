"""Minimal TAL action provider for configured TC-80153350 steps."""
from .tal_client import TalResult


class TalAdapter:
    def __init__(self, client, *, signal_body_builder=None):
        self.client = client
        self.signal_body_builder = signal_body_builder

    def execute(self, action: dict, parameters: dict) -> TalResult:
        if action.get('provider') != 'tal':
            return TalResult(False, 'unsupported', error='Not a TAL action')
        method = action.get('method')
        endpoint = action.get('endpoint')
        if (method, endpoint) != ('POST', '/can/bus/{bus_name}/signal'):
            return TalResult(False, 'unsupported', error='TAL action not supported')
        target = action.get('target', {})
        def resolve(value):
            if isinstance(value, str) and value.startswith('$parameters.'):
                key = value.removeprefix('$parameters.')
                if key not in parameters:
                    raise ValueError('Missing parameter: ' + key)
                return parameters[key]
            return value
        try:
            resolved = {key: resolve(value) for key, value in target.items()}
            if not self.signal_body_builder:
                return TalResult(False, 'not_configured', error='TAL POST signal body mapping not configured')
            body = self.signal_body_builder(resolved)
            return self.client.request(method, endpoint, params={'bus_name': parameters['bus_name']}, body=body)
        except (ValueError, KeyError, TypeError) as exc:
            return TalResult(False, 'configuration_error', error=str(exc))

    def execute_mapping(self, mapping):
        """Resolve semantic mapping; no POST without a verified body builder."""
        if mapping.get('operation') != 'set_can_signal':
            return TalResult(False, 'unsupported', error='Unsupported TAL mapping')
        params=mapping.get('parameters', {})
        if not {'bus','message','signal','value'} <= params.keys():
            return TalResult(False, 'not_configured', error='Incomplete signal mapping')
        if not self.signal_body_builder:
            return TalResult(False, 'not_configured', error='Verified TAL signal body builder required')
        body=self.signal_body_builder(params)
        return self.client.request('POST', '/can/bus/{bus_name}/signal',
                                   params={'bus_name':params['bus']}, body=body)
