## CANoe Adapter Implementation

### Purpose

The CANoe Adapter provides a concrete implementation of the Action Simulation Framework for vehicle network simulations executed through CANoe.

The adapter translates generic test actions into CANoe-specific operations and enables interaction with simulated vehicle networks and connected ECUs.

The test case itself remains independent of CANoe and only describes the intended vehicle behavior.

### Technology Stack

```text
Action Simulation Framework
        ↓
CANoe Adapter
        ↓
RF CANoe Library
        ↓
py-canoe
        ↓
CANoe COM Interface
        ↓
CANoe Configuration
```

The existing RF-Stack implementation uses the CANoe COM interface through the Python library *py-canoe* to automate configuration loading, measurement control, signal manipulation, and test execution. 【1-c1ef5a】【2-a6c2e9】

### Responsibilities

The CANoe Adapter is responsible for:

- Loading CANoe configurations.
- Starting and stopping measurements.
- Reading and writing CAN signals.
- Reading and writing system variables.
- Triggering CAPL functions.
- Executing CANoe-specific actions.
- Returning execution status to the Action Simulation Framework.

### Example Mapping

Generic action:

```json
{
  "action": "ignition_on"
}
```

CANoe implementation:

```text
Clamp15 = ON
```

The mapping is maintained inside the adapter and remains hidden from the test case.

### Example Execution

```text
Action:
ignition_on

↓

CANoe Adapter

↓

Set Clamp15 = ON

↓

Vehicle boot sequence

↓

Serial2 logs generated

↓

Validation Engine
```

### Supported CANoe Operations

Initial implementation scope:

- Start Measurement
- Stop Measurement
- Set Signal
- Read Signal
- Set System Variable
- Read System Variable
- Call CAPL Function
- Wait for Signal Condition

### Example Use Cases

#### Vehicle Wake-Up

```json
{
  "action": "ignition_on"
}
```

#### Vehicle Sleep

```json
{
  "action": "ignition_off"
}
```

#### Network Simulation

```json
{
  "action": "simulate_network_state",
  "state": "connected"
}
```

#### Vehicle Event Trigger

```json
{
  "action": "open_door",
  "door": "driver"
}
```

### Future Extensions

The adapter architecture allows additional implementations without affecting existing test cases:

```text
Action Simulation Framework
    |
    +-- CANoe Adapter
    +-- ADB Adapter
    +-- Backend Adapter
    +-- DCOM Adapter
    +-- Consent Adapter
    +-- Fastlane Adapter
```

This approach ensures that the same test case can be executed across different environments while keeping the action description technology-independent.