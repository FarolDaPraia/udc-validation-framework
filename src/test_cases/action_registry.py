"""Catalog of provider operations behind the semantic actions of 0630.

Validation of test cases and platform configurations lives in
schema_validation. This module never executes TAL, wait, or Serial2 operations.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ActionDefinition:
    name: str
    required: tuple[str, ...]
    provider: str | None = None
    description: str = ''


ACTIONS = {
    'wait': ActionDefinition('wait', ('seconds',), description='Framework delay'),
    'set_can_signal': ActionDefinition('set_can_signal', ('bus', 'message', 'signal', 'value'), 'tal'),
    'get_can_signal': ActionDefinition('get_can_signal', ('bus', 'message', 'signal'), 'tal'),
    'get_can_bus_load': ActionDefinition('get_can_bus_load', ('bus',), 'tal'),
    'backend_api_call': ActionDefinition('backend_api_call', ('method', 'endpoint'), 'backend'),
}
