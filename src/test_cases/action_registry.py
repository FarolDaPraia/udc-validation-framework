"""Action vocabulary of the framework (0400, 0610, 0630).

Two levels:
    ACTIONS     semantic actions a test case may use; platform-neutral
    OPERATIONS  provider operations a platform configuration maps them to

A new action (e.g. ignition_on) or provider operation is added here only;
schema_validation reads both lists. This module never executes TAL, wait,
or Serial2 operations.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ActionDefinition:
    """Semantic action in a test case."""
    name: str
    required: tuple[str, ...] = ()
    description: str = ''
    # Executed by the framework itself; needs no platform mapping.
    framework: bool = False


@dataclass(frozen=True)
class OperationDefinition:
    """Provider operation behind a semantic action or check."""
    name: str
    required: tuple[str, ...]
    provider: str
    kind: str  # 'stimulus' changes the system, 'read' only observes it
    description: str = ''


ACTIONS = {
    'vehicle_sleep': ActionDefinition('vehicle_sleep', description='Bring the vehicle into the condition required for bus sleep'),
    'vehicle_wakeup': ActionDefinition('vehicle_wakeup', description='Apply the wake-up stimulus'),
    'wait': ActionDefinition('wait', ('seconds',), 'Delay the next step', framework=True),
}

OPERATIONS = {
    'set_can_signal': OperationDefinition('set_can_signal', ('bus', 'message', 'signal', 'value'), 'tal', 'stimulus'),
    'get_can_signal': OperationDefinition('get_can_signal', ('bus', 'message', 'signal'), 'tal', 'read'),
    'get_can_bus_load': OperationDefinition('get_can_bus_load', ('bus',), 'tal', 'read'),
    'backend_api_call': OperationDefinition('backend_api_call', ('method', 'endpoint'), 'backend', 'stimulus'),
}

CHECKS = {
    'bus_sleep': 'Confirm the configured bus-sleep criterion',
    'log_no_activity': 'Confirm no relevant log activity within the configured duration',
    'log_events_in_order': 'Confirm ordered semantic events, each within timeout_seconds',
}

# Marks a platform mapping that has not been verified yet.
UNVERIFIED_OPERATION = 'PLATFORM_ACTION_MAPPING_REQUIRED'
