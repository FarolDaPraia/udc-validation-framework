# TAL Adapter Implementation

## Purpose

The TAL Adapter provides a concrete implementation of the **Action Simulation Framework** through the **Testrack Abstraction Layer (TAL) REST API**. It translates technology-independent test actions into supported test-bench operations without exposing TAL-specific HTTP details to test cases.

The current automation focus is **MQB**; TAL may also can be used for **MEB**. Future platforms are not required/decided to use TAL. The Action Simulation Framework remains extensible to other providers, including backend APIs.

This document describes the intended integration approach. It does **not** imply that the adapter or any listed operation is already implemented or available on a specific test bench.

## Technology Stack

```text
Test Case / Test Execution
        |
Action Simulation Framework
        |
TAL Action Adapter
        |
Shared TAL API Client (REST/HTTP)
        |
TAL Service / Test-Bench Abstraction
        |
Available test-bench equipment and simulation tools
```

The adapter **replaces the planned direct CANoe integration** (`RF CANoe Library`, `py-canoe`, and CANoe COM). Where CANoe is used, the framework interacts with it through TAL's exposed API, not through a separate CANoe Adapter.

The shared TAL API client is also reusable by the Validation Framework for read-only evidence acquisition. The adapter itself is responsible for actions, not validation.

## Responsibilities

### TAL Action Adapter

- Resolve a generic action to a **configured and supported** TAL operation.
- Translate action parameters to the corresponding TAL request.
- Invoke the shared TAL API client.
- Return a normalized execution result to the Action Simulation Framework.
- Reject unknown, unsupported, or incompletely configured actions explicitly.

### Shared TAL API Client

- Manage base URL and connection settings for the selected test bench.
- Send HTTP requests and handle response decoding.
- Apply timeouts, authentication if required, and transport error handling.
- Distinguish HTTP-level success from TAL application-level status, according to the documented response schema.
- Expose reusable request operations to both action and evidence components.

The TAL client must **not** determine whether UDC behaved correctly. That remains the responsibility of the Validation Framework.

## Example Mapping

Generic action (illustrative):

```json
{
  "action": "ignition_on"
}
```

Conceptual platform-specific mapping:

```text
ignition_on
    -> MQB action mapping
    -> confirmed TAL operation and parameters
    -> test-bench stimulus
```

The previous CANoe example `Clamp15 = ON` is **not** treated as an established TAL mapping. The actual mechanism (for example, a relay, power channel, or vehicle-network signal) must be identified and verified for the MQB setup before configuration or implementation.

Mappings should remain outside the generic test-case description. Their final configuration format is not yet defined.

## Example Execution

```text
Action: ignition_on
        |
Action Simulation Framework
        |
TAL Adapter resolves the configured MQB mapping
        |
Shared TAL API Client sends the request
        |
TAL / test bench performs the stimulus
        |
Action execution result returned
        |
Evidence collected (e.g., Serial2 or TAL read-back)
        |
Validation Framework evaluates expected UDC behavior
```

**Action execution success is not test success.** A successful API response only establishes the outcome of the requested stimulus, subject to the TAL response contract.

## Relevant TAL API Capabilities

The supplied `Functional_openapi.json` and `Logical_openapi.json` describe a broader set of operations than currently required by UDC. The table below identifies **candidate capabilities**, not an implementation backlog or a guarantee of bench support.

| Capability | Example documented endpoint | Intended use |
| --- | --- | --- |
| CANoe measurement control | `POST /analysis/canoe/simulation/start`, `POST /analysis/canoe/simulation/stop` | Action |
| CAN signal manipulation | `POST /can/bus/{bus_name}/signal` (Logical API) | Action |
| Raw CAN signal access | `GET`, `POST /can/bus/{bus_name}/raw/signal` (Functional API) | Evidence / action as appropriate |
| CAN message transmission | `POST /can/bus/{bus_name}/single/message` | Action |
| Cyclic CAN messages | `POST`, `DELETE /can/bus/{bus_name}/cyclic/message` | Action / cleanup |
| Power control | `POST /power/power_channel/{power_channel_name}/state/turn_on` | Action |
| Relay control | `POST /relay/relay_channel/{relay_channel_name}/state/turn_on` | Action |
| CAN message reading | `GET /can/bus/{bus_name}/message` | Validation evidence |
| Camera picture | `GET /video/device/{device_name}/picture` | Validation evidence |

Endpoint paths and methods above are taken from the supplied OpenAPI path definitions. Before implementation, inspect the applicable operation's request parameters, schema, response semantics, and availability in the MQB environment. The **Functional** and **Logical** specifications must not be assumed to be interchangeable or deployed on the same service without verification.

The initial implementation should include **only endpoints required by a selected UDC test case**. Other TAL capabilities can be integrated incrementally.

## Execution Result and Error Handling

The adapter should provide a consistent result to the Action Simulation Framework, covering:

- Action identifier and selected provider.
- Execution status: succeeded, failed, timed out, or unsupported.
- Error or diagnostic information when available.
- Timing and request correlation information where supported.

Specific response fields are to be defined during implementation. Do not interpret HTTP `200` alone as success if the TAL response includes an application-level failure status. Connection errors, timeouts, invalid parameters, and unsupported bench capabilities must be distinguishable. Automatic retries for state-changing operations require an explicit policy to avoid repeating unintended stimuli.

## Example Use Cases

### Vehicle Wake-Up

```json
{
  "action": "ignition_on"
}
```

The corresponding MQB stimulus and TAL mapping are **to be confirmed**.

### Vehicle Sleep

```json
{
  "action": "ignition_off"
}
```

The implementation must define the corresponding bench operation and any necessary cleanup.

### Network Simulation

```json
{
  "action": "simulate_network_state",
  "state": "connected"
}
```

A concrete signal, message, or simulation operation must be selected from the supported TAL API and the MQB bench configuration.

### Vehicle Event Trigger

```json
{
  "action": "open_door",
  "door": "driver"
}
```

The required stimulus is platform- and bench-specific and is not yet mapped.

These examples preserve the generic test-case intent from the previous CANoe document; they are **conceptual**, not ready-to-run test actions.

## Use of TAL in the Validation Framework

The **same technical TAL API client** can be used to obtain evidence independently of the Action Simulation Framework, for example:

- `GET /can/bus/{bus_name}/message` to read CAN information.
- `GET /video/device/{device_name}/picture` to retrieve a test-bench image.
- Supported signal-reading endpoints to inspect vehicle-network state.

The Validation Framework compares observations with expected behavior. Serial2 offline log analysis remains an independent evidence source. The TAL Action Adapter does not contain assertions or determine PASS/FAIL for the UDC test case.

## Integration with the Existing Project

Keep the existing project structure and adapt the current modules instead of creating a second framework:

- `src/backends/`: suitable location for a shared TAL REST client, alongside existing backend API integration.
- Existing action-simulation code: integrate the TAL provider into the established action dispatch mechanism; confirm current module names before editing.
- `src/validators/`: reuse the shared client for TAL evidence reading where needed.
- `src/serial2/`: keep the existing Serial2 parser and filters unchanged.
- `config/`: add only the bench connection settings and action mappings needed for the selected pilot.

No direct CANoe COM or `py-canoe` dependency is planned. Exact new filenames and configuration schemas are implementation decisions to be made after reviewing the latest repository state.

## Future Extensions

```text
Action Simulation Framework
    |
    +-- TAL Adapter (MQB focus; MEB where applicable)
    +-- Backend API Adapter
    +-- ADB / UI Adapter (if required)
    +-- Other platform-specific providers (as needed)
```

The TAL API client remains reusable across Action Simulation and Validation, while other providers can be added without making TAL a mandatory dependency.