# 0610 – Action Registry

## Purpose

The Action Registry defines the **supported action vocabulary** for JSON-based UDC test cases. It makes the permitted action names, providers, and required parameters discoverable and validates test configurations **before execution**.

This document complements `0600_TEST_CASE_DEVELOPMENT.md`. The existing Action Simulation Framework remains responsible for executing actions; the registry is not a new execution framework.

## Why an Action Registry?

Without a central definition, values such as `"type": "wait"`, `"provider": "tal"`, and `"method": "POST"` can be scattered across test-case JSON, adapters, and scripts. This makes it difficult to know which values are valid and whether an action is actually implemented.

The registry provides:

- A discoverable list of action types and required parameters.
- Early detection of unknown actions, invalid branches, and unresolved parameter references.
- A stable test-case vocabulary independent of TAL endpoint paths.
- A clear distinction between **defined**, **validated**, and **executable** actions.
- A common extension point for TAL, backend API, and future providers.

## Where Are These Values Defined?

| Location | Responsibility |
| --- | --- |
| `src/test_cases/action_registry.py` | Action names, provider association, required parameters, supported legacy TAL endpoint mappings, and static validation. |
| `config/test_case.schema.json` | Structural JSON rules for test-case files. |
| `config/test_cases/TC_80153350.json` | Actual test steps, branches, and platform-specific values. |
| `src/backends/tal_adapter.py` | TAL-specific action translation and dispatch for implemented operations. |
| `src/backends/tal_client.py` | Generic TAL HTTP communication and response handling. |
| `scripts/validate_test_case_config.py` | CLI for listing action definitions and checking JSON configuration. |
| `scripts/check_tal_actions.py` | Existing dry-run inspection of configured TAL actions; **does not execute the test case**. |

The JSON schema checks structure; `action_registry.py` performs additional semantic checks. Neither one proves that a TAL endpoint is deployed or that a test action can be executed.

## Supported Action Vocabulary

The initial registry defines the following actions:

| Action | Provider | Required parameters | Implementation status |
| --- | --- | --- | --- |
| `wait` | Framework | `seconds` | Defined and statically validated; runtime step execution pending. |
| `set_can_signal` | TAL | `bus`, `message`, `signal`, `value` | Defined; TAL adapter partially implemented; actual POST body mapping pending. |
| `get_can_signal` | TAL | `bus`, `message`, `signal` | Defined; execution integration pending. |
| `get_can_bus_load` | TAL | `bus` | Defined; generic GET client available, test-case execution integration pending. |
| `backend_api_call` | Backend | `method`, `endpoint` | Defined for future extension; not yet implemented as a test action. |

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

### Existing test-case format (retained for compatibility)

The current `TC_80153350.json` uses an endpoint-oriented representation:

```json
{
  "provider": "tal",
  "method": "POST",
  "endpoint": "/can/bus/{bus_name}/signal",
  "target": {
    "message": "$parameters.message",
    "signal": "$parameters.signal",
    "value": "$parameters.terminal_s_on"
  }
}
```

The registry also recognizes the existing framework wait action:

```json
{
  "type": "wait",
  "seconds": "$parameters.bus_sleep_wait_seconds"
}
```

`$parameters.<name>` refers to a key in the test case's top-level `parameters` object. The static validator checks that references exist. Runtime resolution and execution remain separate responsibilities.

**Migration principle:** Keep the current JSON format working while introducing generic action names. Do not silently rewrite existing test cases or mix both formats without a defined dispatch rule.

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

**Run the registry unit tests:**

```powershell
python -m unittest discover -s tests -p test_action_registry.py
```

The validator checks supported action forms, required fields, known TAL method/endpoint pairs, parameter references, and branch destinations. It does **not** send HTTP requests, sleep, execute branches, or evaluate Serial2 logs.

## Adding a New Action

1. Define the action name, provider, and required parameters in `action_registry.py`.
2. Extend `test_case.schema.json` if the JSON structure changes.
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
