# 0610 – Action Registry

## Purpose

The Action Registry defines the **supported action vocabulary** for JSON-based UDC test cases. It makes the permitted action names, providers, and required parameters discoverable. `schema_validation.py` uses it to validate test cases and platform configurations **before execution**.

It realizes the separation of `0400_Action Simulation Framework.md`: a test case names a semantic action (`vehicle_wakeup`, later e.g. `ignition_on`, `create_campaign`), the platform configuration maps it to a provider operation, and an adapter executes that operation.

This document complements `0600_TEST_CASE_DEVELOPMENT.md`. The existing Action Simulation Framework remains responsible for executing actions; the registry is not a new execution framework.

## Why an Action Registry?

Without a central definition, values such as `"type": "wait"`, `"provider": "tal"`, and `"method": "POST"` can be scattered across test-case JSON, adapters, and scripts. This makes it difficult to know which values are valid and whether an action is actually implemented.

The registry provides:

- A discoverable list of action types and required parameters.
- Early detection of unknown actions, unknown or unsuitable operations in a platform mapping, and missing parameters.
- A stable test-case vocabulary independent of TAL endpoint paths.
- A clear distinction between **defined**, **validated**, and **executable** actions.
- A common extension point for TAL, backend API, and future providers.

## Where Are These Values Defined?

| Location | Responsibility |
| --- | --- |
| `src/test_cases/action_registry.py` | The vocabulary: semantic actions and checks (test case) and provider operations (platform configuration), each with required parameters. |
| `src/test_cases/schema_validation.py` | Static validation of test cases and platform configurations against the registry, including the rules for manual mode. |
| `config/test_case.schema.json` | Structural JSON rules for test-case files. Its action and check names must match the registry (checked by `tests/test_action_registry.py`). |
| `config/test_cases/TC_80153350.json` | Actual test steps and branches, platform-neutral. |
| `config/platforms/*.json` | Mapping of each semantic action to a provider operation and its parameters. |
| `src/backends/tal_adapter.py` | TAL-specific action translation and dispatch for implemented operations. |
| `src/backends/tal_client.py` | Generic TAL HTTP communication and response handling. |
| `scripts/validate_test_case_config.py` | CLI for listing action definitions and checking JSON configuration. |
| `scripts/check_tal_actions.py` | Existing dry-run inspection of configured TAL actions; **does not execute the test case**. |

The JSON schema checks structure; `schema_validation.py` performs additional semantic checks. Neither one proves that a TAL endpoint is deployed or that a test action can be executed.

## Supported Action Vocabulary

The registry has two levels. `python scripts/validate_test_case_config.py --list-actions` prints both.

**Semantic actions** (`ACTIONS`, used in test cases):

| Action | Executed by | Required parameters |
| --- | --- | --- |
| `vehicle_sleep` | Platform mapping | – |
| `vehicle_wakeup` | Platform mapping | – |
| `wait` | Framework (no mapping) | `seconds` |

**Provider operations** (`OPERATIONS`, used in platform configurations):

| Operation | Provider | Kind | Required parameters | Implementation status |
| --- | --- | --- | --- | --- |
| `set_can_signal` | TAL | stimulus | `bus`, `message`, `signal`, `value` | TAL adapter partially implemented; actual POST body mapping pending. |
| `get_can_signal` | TAL | read | `bus`, `message`, `signal` | Execution integration pending. |
| `get_can_bus_load` | TAL | read | `bus` | Generic GET client available, test-case execution integration pending. |
| `backend_api_call` | Backend | stimulus | `method`, `endpoint` | Defined for future extension; not yet implemented. |

A semantic action may only be mapped to a **stimulus** operation; a **read** operation observes the system and serves checks. A mapping `{"operation": "PLATFORM_ACTION_MAPPING_REQUIRED"}` marks a platform that is not yet verified: it is accepted for static validation and dry run, and rejected with `--require-ready`.

These are **registry definitions**, not a list of completed runtime capabilities. Additional parameters may be required by a provider's concrete API operation.

## Separation Between Action and API

A **test action** expresses the intended stimulus or operation. An **adapter** translates that action into a provider-specific request. An **API client** handles the transport.

```text
Test Case JSON
    -> Action Registry (validate)
    -> Test Case Manager (dispatch)
    -> TAL Action Adapter (translate)
    -> Shared TAL API Client (HTTP)
    -> TAL service / MQB test bench
```

### Preferred, provider-independent action format

```json
{
  "action": "set_can_signal",
  "provider": "tal",
  "parameters": {
    "bus": "I-CAN",
    "message": "Klemmen_Status_01",
    "signal": "ZAS_Kl_S",
    "value": 1
  }
}
```

The TAL adapter would resolve this to the appropriate operation, for example `POST /can/bus/{bus_name}/signal`, using the verified TAL request schema. **The example is a target representation, not yet a fully executable action.**

### Former endpoint-oriented format (removed)

Earlier test cases named TAL endpoints directly (`"provider": "tal"`, `"method"`, `"endpoint"`, `"target"`, `"type": "wait"`, `$parameters` references). This format is no longer supported. Test cases use the semantic actions of `0630_Test_Case_Schema.md` (`vehicle_sleep`, `vehicle_wakeup`, `wait`); the platform configuration maps them to the provider operations listed above.

## Test Case Validation

Run from the existing `udc_testing_framework` project root:

**List available action definitions:**

```powershell
python scripts/validate_test_case_config.py --list-actions
```

**Validate a test case:**

```powershell
python scripts/validate_test_case_config.py config/test_cases/TC_80153350.json
```

**Run the validation unit tests:**

```powershell
pytest tests/test_action_registry.py tests/test_schema_validation.py tests/test_validate_before_test.py
```

The validator checks the test case against `config/test_case.schema.json` and the semantic rules of `schema_validation.py`: actions and checks known to the registry, their required parameters, branch destinations, wait durations and `timeout_seconds`. `validate_platform_test_case.py` additionally checks that each action is mapped to a registered stimulus operation with its required parameters. It does **not** send HTTP requests, sleep, execute branches, or evaluate Serial2 logs.

## Adding a New Action

1. Add the semantic action to `ACTIONS` in `action_registry.py` and to the action `enum` in `test_case.schema.json` (the registry test fails if they differ). If it needs a new provider operation, add it to `OPERATIONS` with provider, kind and required parameters.
2. Map the action in each platform configuration, or mark it `PLATFORM_ACTION_MAPPING_REQUIRED` until verified.
3. Implement the action in the appropriate existing provider/adapter, reusing shared API clients.
4. Connect the action to the existing Test Case Manager's dispatch mechanism.
5. Add positive and negative unit tests, including unsupported or missing parameters.
6. Update this document's action list and implementation status.

For TAL actions, confirm the exact request and response contract against the deployed TAL service. A successful static validation does not authorize or guarantee vehicle-changing commands.

## Boundaries and Next Steps

- **Registry:** Defines and validates action configuration.
- **Test Case Manager:** Will orchestrate steps, waiting, branches, and result aggregation.
- **Action Adapter:** Executes supported provider-specific stimuli and reports execution status.
- **Validation Framework:** Independently assesses expected UDC behavior from Serial2, TAL reads, or other evidence.

The next implementation step is to connect the registry to the existing Test Case Manager and implement dispatch for `wait` and confirmed TAL actions. Serial2 validation remains unchanged during this phase.

## Related Documents

- `0600_TEST_CASE_DEVELOPMENT.md` – parent guide for defining test cases.
- `0400_Action Simulation Framework.md` – high-level action architecture.
- `0410_TAL Adapter Implementation.md` – TAL integration approach.
- `0500_Validation Framework.md` – independent evidence validation.
