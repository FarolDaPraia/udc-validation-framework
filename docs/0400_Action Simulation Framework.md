## Phase 2 – Action Simulation Framework

### Purpose

The Action Simulation Framework provides a generic and extensible mechanism to execute test actions independently of the underlying technology used on the test bench.

The framework focuses on simulating stimuli that trigger vehicle, backend, or user-related behavior, while keeping the test case definition independent from specific tools such as CANoe, ADB, backend APIs, or diagnostic solutions.

The primary goal is not the simulation itself, but the generation of reproducible conditions that allow subsequent validation based on Serial2 logs, backend traces, or other evidence sources. Therefore, the framework separates the *test stimulus* from the *validation logic*.

### Design Principles

- Technology-independent test case definitions.
- Support for multiple stimulus providers.
- Reusable and extensible adapter architecture.
- Separation of action execution and result validation.
- Compatibility with test benches, HIL systems, SIL environments, and real vehicle setups.
- Consistent execution model regardless of the underlying interface.

### Supported Stimulus Providers

The framework shall support different types of actions, including but not limited to:

- CANoe simulation actions
- Diagnostic services (DCOM, UDS)
- Backend API operations
- Consent management services
- Fastlane and Bulk Upload APIs
- Android Debug Bridge (ADB)
- ICC / Android UI interactions
- Vehicle-specific automation interfaces
- Future custom service integrations

### Example Actions

Vehicle-related action:

```json
{
  "action": "ignition_on"
}
```

Backend-related action:

```json
{
  "action": "create_campaign",
  "campaignId": "12345"
}
```

User-related action:

```json
{
  "action": "login_user",
  "user": "test.user@company.com"
}
```

### Architecture

```text
Test Case
    |
    +-- Preconditions
    |
    +-- Action Simulations
    |
    +-- Evidence Collection
    |
    +-- Validation Engine
```

The framework executes the requested actions via dedicated adapters while remaining agnostic to the technology used to realize the action.

### Example Execution Flow

```text
Test Case
        ↓
Action Simulation
        ↓
Vehicle / Backend / UI Stimulus
        ↓
System Reaction
        ↓
Serial2 Log Generation
        ↓
Validation Engine
        ↓
PASS / FAIL
```

The validation of the expected behavior is performed separately by the validator and is typically based on Serial2 log analysis.

---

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