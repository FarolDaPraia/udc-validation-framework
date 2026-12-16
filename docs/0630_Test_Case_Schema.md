# 0630 – Technical Test Case Schema

## Purpose

This document defines the **target JSON contract** for reusable technical UDC test cases. A test case defines the same actions, checks, and conditional steps across supported vehicle platforms. **Only the selected platform configuration changes**: it supplies action mappings, evidence technology, signal parameters, and log-event patterns.

The first proof of concept is **TC-80153350 – Order Request After Initialization**. This document is a specification for review, **not a claim that the new schema is executable today**. Migration of the existing JSON and Python modules is a subsequent step.

Related responsibilities:

- `0600_TEST_CASE_DEVELOPMENT.md`: test-case development, metadata, lifecycle, and suites.
- `0610_Action Registry.md`: registered generic actions, parameter contracts, and provider resolution.
- `0620_Test_Case_Execution.md`: step orchestration, branching, and result handling.
- `0410_TAL Adapter Implementation.md`: TAL-specific API integration.

## 1. Design Principles

1. **One logical technical test case** for MQB, MEB, and MQB_old when their intended test steps are identical.
2. **Platform selected at execution time**, not embedded in the test case JSON.
3. **Platform-specific configuration files** determine the action provider, log provider, CAN mapping, and log patterns.
4. **Generic actions and checks** describe intent, not raw HTTP endpoints, bus signal names, or parser-specific keywords.
5. **Stable semantic event identifiers** (for example, `order_request`) map to platform-specific patterns.
6. **Clear error semantics:** execution errors, missing evidence, failed assertions, and aborted prerequisites remain distinguishable.
7. **Fail closed:** unsupported mappings or missing platform configuration must not silently select another platform or report PASS.
8. **Reuse the existing repository:** extend the current configuration and modules; do not create a second testing framework.

## 2. Configuration Separation

| Layer | Example | Responsibility |
| --- | --- | --- |
| Test Case | `config/test_cases/TC_80153350.json` | Platform-neutral steps, actions, checks, branches, and logical event names. |
| Platform Configuration | `config/platforms/mqb.json` | Provider selection, action mapping, physical signals, event patterns, and platform-specific values. |
| Action Registry | `src/test_cases/action_registry.py` | Known action names and parameter contracts. |
| Evidence/Check Dispatch | Existing validation modules, extended as needed | Select log provider, normalize events, and evaluate generic checks. |
| Test Case Manager | `src/test_cases/manager.py` | Load, resolve, validate, execute, branch, and aggregate results. |

**Proposed files within the existing `config/` directory:**

```text
config/
  test_cases/
    TC_80153350.json
  platforms/
    mqb.json
    meb.json
    mqb_old.json
```

These are proposed configuration additions, not a new project layout.

### Platform selection

The execution interface accepts a platform explicitly:

```powershell
python scripts/run_platform_test_case.py config/test_cases/TC_80153350.json --platform MQB
```

Other valid selections are `MEB` and `MQB_old`.

## 3. Test Case Structure

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `test_id` | string | Yes | Unique technical test-case ID. |
| `name` | string | Yes | Human-readable title. |
| `description` | string | Yes | Functional intent. |
| `version` | string | Recommended | Test-case revision. |
| `category`, `priority`, `tags` | string / array | Optional | Classification and suite metadata. |
| `spec` | object | Optional | Functional test case from CodeBeamer, copied verbatim: `preconditions` (array), `action` (string), `expected_result` (array). Shown to the tester in manual mode instead of the steps; the tester confirms each entry of `spec.preconditions`. Improving the wording is the test manager's task in CodeBeamer, not part of this project. Technical preconditions are checked or established in the steps (e.g. step 1). |
| `steps` | array | Yes | Generic technical test procedure. |
| `postconditions` | array | Optional | Expected final state or cleanup requirements. |

**No required `platform`, `providers`, CAN signal, or logging technology fields in the test case.** Existing legacy identifiers such as `id` at test-case level must be mapped explicitly to `test_id` during migration.

## 4. Step Structure and Branching

Each step uses:

| Field | Required | Meaning |
| --- | --- | --- |
| `id` | Yes | Unique positive step number. |
| `name` | Yes | Step label. |
| `actions` | Optional | Ordered generic actions. |
| `checks` | Optional | Independent generic assertions. |
| `on_all_pass` | Yes | Next step or terminal result if all checks pass. |
| `otherwise` | When checks exist | Destination when a valid check fails. |

Branch destinations: `step_<id>`, `pass`, `fail`, `abort`. An empty check list succeeds only if its actions execute successfully. **Action errors do not take the `otherwise` branch**; they produce an execution error. Unavailable evidence is inconclusive, not a failed check.

## 5. Generic Action and Check Contracts

### Actions

```json
{
  "action": "vehicle_wakeup"
}
```

```json
{
  "action": "wait",
  "parameters": {"seconds": 300}
}
```

Initial proposed semantic actions:

| Action | Intent | Platform mapping |
| --- | --- | --- |
| `vehicle_sleep` | Set the vehicle into the condition required to reach bus sleep. | Platform-specific TAL operation and parameters. |
| `vehicle_wakeup` | Apply the wake-up stimulus. | Platform-specific TAL operation and parameters. |
| `wait` | Delay the next step. | Framework timer; duration from test or platform configuration. |

The platform file may configure the same action name differently. The Action Registry must define and validate these names before execution. The current registry's lower-level `set_can_signal` can remain a provider capability used behind the semantic mapping.

### Checks

```json
{
  "check": "log_events_in_order",
  "parameters": {
    "events": ["udc_activity", "order_request", "order_response"],
    "timeout_seconds": 120
  }
}
```

`timeout_seconds` is required for `log_events_in_order` (0 < value ≤ 3600), so every step that waits for log events has a defined end. Each event must occur within `timeout_seconds` after the previous event. The first occurrence of each event counts: an unanswered request is not excused by a later retry (retries are tested in a separate test case). The interval is measured on the target UTC time when both entries have it, otherwise on the PC reception time; the two are never mixed. The timeout is a requirement of the test, so it belongs to the test case, not to the platform configuration.

Proposed generic checks:

| Check | Meaning |
| --- | --- |
| `bus_sleep` | Confirm the configured bus-sleep criterion. |
| `log_no_activity` | Confirm no relevant log activity within the configured observation window. |
| `log_events_in_order` | Confirm ordered occurrence of semantic events, each within `timeout_seconds` of the previous one. |

These are **target registry/check names**, not currently implemented runtime handlers. The test case must not use `serial2_events_in_order`, `dlt_events_in_order`, or `eso_events_in_order` as separate platform-specific test logic.

## 6. Platform Configuration Contract

A platform configuration supplies:

| Field | Meaning |
| --- | --- |
| `platform` | Unique platform key matching the execution selection. |
| `providers.actions` | Default action provider, currently `tal` for the three target platforms. |
| `providers.logs` | Log evidence provider: `serial2`, `dlt`, or `eso`. |
| `actions` | Semantic action names mapped to concrete provider operations and parameters. |
| `checks` | Criteria for generic checks, including bus-sleep and the inactivity duration. `log_events_in_order` needs no entry: its events are resolved through `log_events`, its timeout comes from the test case. |
| `log_events` | Semantic event names mapped to provider-specific patterns or parser rules. |

TAL service URL, authentication, and secrets should remain in the existing environment/connection configuration, not in the reusable test case or committed platform files.

### MQB example

```json
{
  "platform": "MQB",
  "providers": {"actions": "tal", "logs": "serial2"},
  "actions": {
    "vehicle_sleep": {
      "operation": "set_can_signal",
      "parameters": {"bus": "I-CAN", "message": "Klemmen_Status_01", "signal": "ZAS_Kl_S", "value": 0, "can_id": "0x3C0"}
    },
    "vehicle_wakeup": {
      "operation": "set_can_signal",
      "parameters": {"bus": "I-CAN", "message": "Klemmen_Status_01", "signal": "ZAS_Kl_S", "value": 1, "can_id": "0x3C0"}
    }
  },
  "checks": {
    "bus_sleep": {"operation": "get_can_bus_load", "bus": "I-CAN", "expected_numeric_load": 0},
    "log_no_activity": {"duration_seconds": 30}
  },
  "log_events": {
    "udc_activity": "ACTIVITY_PLACEHOLDER",
    "order_request": "REQUEST_ORDER_PLACEHOLDER",
    "order_response": "RESPONSE_ORDER_PLACEHOLDER"
  }
}
```

The MQB signal and bus mapping reflect the PoC assumptions. The 30-second inactivity window is provisional. TAL request/response details still require bench verification. **Numeric `0` must not be confused with JSON `null`, missing load data, or a transport error.**

### MEB example

```json
{
  "platform": "MEB",
  "providers": {"actions": "tal", "logs": "dlt"},
  "actions": {
    "vehicle_sleep": {"operation": "PLATFORM_ACTION_MAPPING_REQUIRED"},
    "vehicle_wakeup": {"operation": "PLATFORM_ACTION_MAPPING_REQUIRED"}
  },
  "checks": {
    "bus_sleep": {"operation": "PLATFORM_CHECK_MAPPING_REQUIRED"},
    "log_no_activity": {"duration_seconds": 30}
  },
  "log_events": {
    "udc_activity": "DLT_ACTIVITY_PLACEHOLDER",
    "order_request": "DLT_REQUEST_PLACEHOLDER",
    "order_response": "DLT_RESPONSE_PLACEHOLDER"
  }
}
```

### MQB_old example

```json
{
  "platform": "MQB_old",
  "providers": {"actions": "tal", "logs": "eso"},
  "actions": {
    "vehicle_sleep": {"operation": "PLATFORM_ACTION_MAPPING_REQUIRED"},
    "vehicle_wakeup": {"operation": "PLATFORM_ACTION_MAPPING_REQUIRED"}
  },
  "checks": {
    "bus_sleep": {"operation": "PLATFORM_CHECK_MAPPING_REQUIRED"},
    "log_no_activity": {"duration_seconds": 30}
  },
  "log_events": {
    "udc_activity": "ESO_ACTIVITY_PLACEHOLDER",
    "order_request": "ESO_REQUEST_PLACEHOLDER",
    "order_response": "ESO_RESPONSE_PLACEHOLDER"
  }
}
```

**Placeholders are not valid executable mappings.** They deliberately indicate that the platform-specific TAL actions and log patterns have not yet been verified. The framework must reject an incomplete configuration rather than attempt to run it. Timing values for MEB and MQB_old are provisional as well.

## 7. Log Evidence Abstraction

The logging technologies differ, but the logical checks remain the same:

| Platform | Log provider | Native evidence |
| --- | --- | --- |
| MQB | `serial2` | Serial2 logs / `.s2db` |
| MEB | `dlt` | DLT traces |
| MQB_old | `eso` | ESO traces |

Each provider parses its native format and exposes a **normalized event representation** suitable for shared validation, including at minimum:

- Timestamp and its clock/source context.
- Source/component or module when available.
- Message/event content.
- Raw evidence reference for traceability.

The generic validator resolves `order_request` to the platform's pattern and evaluates the resulting event sequence. Parser-specific fields, message formats, and keywords remain within the provider and platform configuration.

**Important:** A common purpose does not imply identical event contents. Missing semantic events, incompatible timestamps, or unsupported parsers must produce a clear unavailable/unsupported result, not a silent PASS. Offline trace evaluation must be correlated to the relevant test interval; actual real-time logging is not assumed.

## 8. Proof of Concept: TC-80153350

**Order Request After Initialization** is the reference test case for the common schema. Its three technical steps are unchanged across platforms:

| Step | Action | Check | Success | Failed check |
| --- | --- | --- | --- | --- |
| 1 – Initial state | None | Bus sleep and no log activity | Step 3 | Step 2 |
| 2 – Establish bus sleep | Vehicle sleep; wait 300 seconds | Bus sleep | Step 3 | Abort |
| 3 – Wake-up and order exchange | Vehicle wake-up | Log activity → order request → order response | PASS | FAIL |

### Target platform-neutral test case JSON

```json
{
  "test_id": "80153350",
  "name": "Order Request After Initialization",
  "description": "Verify order requests after DCS initialization and backend connection",
  "version": "1.0",
  "category": "initialization",
  "tags": ["udc", "orders"],
  "spec": {
    "preconditions": ["Data Collection Order are set up in backend and vehicle is in bus sleep"],
    "action": "Vehicle is initialized.",
    "expected_result": [
      "Data Collection Service is initialized and connected to the backend.",
      "The Data Collection Service requests all available orders for registered Data Collectors."
    ]
  },
  "steps": [
    {
      "id": 1,
      "name": "Check Initial Bus Sleep",
      "checks": [
        {"check": "bus_sleep"},
        {"check": "log_no_activity"}
      ],
      "on_all_pass": "step_3",
      "otherwise": "step_2"
    },
    {
      "id": 2,
      "name": "Establish Bus Sleep",
      "actions": [
        {"action": "vehicle_sleep"},
        {"action": "wait", "parameters": {"seconds": 300}}
      ],
      "checks": [{"check": "bus_sleep"}],
      "on_all_pass": "step_3",
      "otherwise": "abort"
    },
    {
      "id": 3,
      "name": "Wake-Up and Verify Order Exchange",
      "actions": [{"action": "vehicle_wakeup"}],
      "checks": [
        {
          "check": "log_events_in_order",
          "parameters": {"events": ["udc_activity", "order_request", "order_response"], "timeout_seconds": 120}
        }
      ],
      "on_all_pass": "pass",
      "otherwise": "fail"
    }
  ],
  "postconditions": ["Preserve execution history and collected evidence"]
}
```

This file is intended to be **identical** for MQB, MEB, and MQB_old. The selected platform configuration supplies the technical behavior. The wait duration is part of the common technical procedure; if platform-specific timing becomes necessary later, it can be resolved from a named configuration parameter without changing the action/check structure.

**PoC validation boundary:** The current technical check demonstrates a request/response sequence. It does not yet verify the number/completeness of orders or independently prove successful initialization and backend connectivity. Those assertions can be added later without changing the provider separation.

## 9. Resolution and Execution Rules

At test start, the framework should:

1. Load the platform-neutral test case JSON.
2. Resolve `--platform` to exactly one platform configuration.
3. Validate both files, registered action/check names, mappings, and required parameters.
4. Resolve semantic actions to the configured provider operations.
5. Resolve semantic log events to patterns interpreted by the selected log provider.
6. Execute steps and checks, preserving the branch logic and independent evidence handling.
7. Report execution status and test result separately, with platform and provider details in the execution report.

**Error handling:**

- Missing platform or unsupported mapping → configuration/execution error, `NOT_EVALUATED`.
- TAL transport or API error → `ERROR / NOT_EVALUATED`.
- Bus sleep not reached after Step 2 → `ABORTED / NOT_EVALUATED`.
- Expected UDC event absent from valid evidence → `COMPLETED / FAIL`.
- Evidence unavailable or uncorrelatable → `COMPLETED / INCONCLUSIVE`.
- Dry run → `NOT_EXECUTED / NOT_EVALUATED`.

The exact terminal status contract remains governed by `0620_Test_Case_Execution.md`.

## 10. Migration and Implementation Alignment

**This document defines the agreed target architecture. No existing Python implementation or `TC_80153350.json` is modified by this documentation update.**

After review, the implementation work should proceed in this order:

1. Update `config/test_case.schema.json` for the platform-neutral target structure.
2. Extend the Action Registry and check registry/dispatch with semantic actions and checks.
3. Implement platform configuration loading and validation within the existing Test Case Manager.
4. Map generic actions through the existing TAL Adapter, without adding a CANoe Adapter.
5. Introduce a common evidence interface; reuse the existing Serial2 parser and add DLT/ESO providers incrementally.
6. Migrate `TC_80153350.json` to the platform-neutral example above.
7. Add platform configurations for MQB, MEB, and MQB_old; retain placeholders until each mapping is verified.
8. Test configuration failures, step branching, API errors, missing evidence, and dry-run behavior before live actuation.

Legacy endpoint-oriented JSON may remain readable during migration, but **new technical test cases should use only the common semantic schema** after the migration is accepted.
