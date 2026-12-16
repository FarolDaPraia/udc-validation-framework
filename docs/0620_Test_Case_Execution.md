# 0620 – Test Case Execution

## Purpose

The Test Case Manager coordinates the platform-neutral UDC test procedure: action execution, independent checks, conditional branches, and reporting. It distinguishes **technical execution** from **functional test evaluation**. Action Registry definitions and platform-specific TAL/log mappings remain separate.

## Execution Workflow

1. Load and validate the test case and selected platform configuration.
2. Execute each step's actions in sequence.
3. Evaluate checks independently from action execution.
4. Follow `on_all_pass` or `otherwise` only for valid check outcomes.
5. Stop immediately on a technical execution error or unavailable evidence.
6. Return separate execution and test-result statuses, with step history and diagnostic context.

The current CLI remains dry-run only; live TAL writes and actual Serial2/DLT/ESO validation are not enabled by this result-handling change.

## Result Contract

| Situation | `execution_status` | `test_result` | `reason` (= `failure.code`) |
| --- | --- | --- | --- |
| Dry run | `NOT_EXECUTED` | `NOT_EVALUATED` | `Dry run` |
| All assertions pass | `COMPLETED` | `PASS` | Not present |
| Expected log event missing | `COMPLETED` | `FAIL` | `<EVENT>_MISSING`, e.g. `ORDER_RESPONSE_MISSING` |
| Log event later than `timeout_seconds` | `COMPLETED` | `FAIL` | `<EVENT>_TIMEOUT`, e.g. `ORDER_RESPONSE_TIMEOUT` |
| Other check failed, branch `fail` | `COMPLETED` | `FAIL` | `<CHECK>_FAILED` |
| Check failed, branch `abort` (precondition) | `ABORTED` | `NOT_EVALUATED` | `<CHECK>_NOT_REACHED`, e.g. `BUS_SLEEP_NOT_REACHED` |
| Evidence unavailable | `COMPLETED` | `INCONCLUSIVE` | `<CHECK>_UNAVAILABLE` |
| Check provider error (e.g. TAL API) | `ERROR` | `NOT_EVALUATED` | `<CHECK>_ERROR` |
| Action error | `ERROR` | `NOT_EVALUATED` | `<ACTION>_ERROR` |
| Framework problem outside a step | `ERROR` / `INCONCLUSIVE` / `ABORTED` | `NOT_EVALUATED` / `INCONCLUSIVE` | e.g. `LOG_FILE_NOT_FOUND`, `NO_LOG_FILE`, `TESTER_CANCELLED`, `CONFIGURATION_ERROR` |
| Manual mode: tester did not confirm a precondition | `NOT_EXECUTED` | `NOT_EVALUATED` | `PRECONDITION_NOT_MET`; `final_result` `BLOCKED` |

`test_result` is always the **framework result**. In manual mode the result also contains `final_result` (equal to `test_result`, or `BLOCKED` for an unmet precondition) and, for a non-PASS result, an optional `tester_comment` (required for `BLOCKED`). See `0110_Manual_Vehicle_Validation.md` §2.

`<EVENT>_MISSING` names the first event of a `log_events_in_order` sequence that was not found after the previous matched events. `<EVENT>_TIMEOUT` names the first event that was found, but more than `timeout_seconds` after the previous event; the detail gives the measured interval. If a check returns its own `reason_code`, that code is used instead of the derived one.

## Failure Object

Every result other than PASS and dry run contains a top-level `failure` object, built by `src/test_cases/failure.py` from the step, check, action and event names. No configuration in the test case is needed. All texts are English.

| Field | Content |
| --- | --- |
| `step_id`, `step_name` | Step that caused the result (absent for framework problems) |
| `check` or `action` | Name of the failing check or action |
| `code` | Machine-readable cause, also copied to `reason` |
| `reason` | Short English text, e.g. `order_response missing` |
| `detail` | Context: last matched event, provider message, file path |
| `expected_pattern` | Platform log pattern of the missing or late event (`log_events_in_order` only) |
| `evidence` | Reference to the log entry the failure points to, e.g. `serial2://<file>.s2db/entry/81032`: the late event for `<EVENT>_TIMEOUT`, the last matched event for `<EVENT>_MISSING` |
| `source`, `http_status` | Provider and HTTP status for errors |

### Example: Order response missing

```json
{
  "test_result": "FAIL",
  "reason": "ORDER_RESPONSE_MISSING",
  "failure": {
    "step_id": 3,
    "step_name": "Wake-Up and Verify Order Exchange",
    "check": "log_events_in_order",
    "code": "ORDER_RESPONSE_MISSING",
    "reason": "order_response missing",
    "detail": "'order_response' not found after 'order_request' (entry 81032, 2026-11-17T16:44:46.519)",
    "expected_pattern": "OrderListDownloader: downloadOrderList: CTTargetOrderListCommand published successfully.",
    "evidence": "serial2://2026-11-17-16_44_39.s2db/entry/81032"
  }
}
```

## Diagnostic Context

For each executed step, the `history` contains:

- `step_id` and step status.
- Named actions and their execution results.
- Named checks, observed values where available, and assertion outcomes.
- `failed_check` for a failed assertion.

In addition to `failure`, a technical failure keeps the top-level `error` object with `step_id`, `action` or `check`, `source`, `type`, `message`, and optional `http_status`. Avoid exposing secrets or full request payloads in error messages.

### Example: Bus sleep not reached

```json
{
  "test_id": "80153350",
  "platform": "MQB",
  "execution_status": "ABORTED",
  "test_result": "NOT_EVALUATED",
  "reason": "BUS_SLEEP_NOT_REACHED",
  "history": [
    {"step_id": 1, "status": "FAIL", "failed_check": "bus_sleep"},
    {"step_id": 2, "status": "FAIL", "failed_check": "bus_sleep",
     "checks": [{"check": "bus_sleep", "ok": false, "status": "failed", "expected_load": 0, "actual_load": 12.5}]}
  ]
}
```

The example bus load is illustrative. In actual reports, history may include additional actions and checks.

### Example: TAL API error

```json
{
  "test_id": "80153350",
  "execution_status": "ERROR",
  "test_result": "NOT_EVALUATED",
  "error": {
    "step_id": 1,
    "check": "bus_sleep",
    "source": "TAL",
    "type": "API_ERROR",
    "message": "Connection refused",
    "http_status": 503
  }
}
```

## Result Rules

- A TAL operation failing is **not** a UDC functional FAIL.
- A valid bus-load reading above zero after the configured wait is a failed prerequisite and produces **ABORTED**, not ERROR.
- An absent UDC Order Response in valid, correlated evidence produces **FAIL** when the response timeout expires.
- Missing or uncorrelatable logs produce **INCONCLUSIVE**, not FAIL.
- Dry-run output must not imply TAL connectivity or vehicle execution.
- Terminal output may be compact; the JSON report retains diagnostic details.

## Implementation and Tests

`src/test_cases/manager.py` exposes `run_platform_test_case` and delegates step evaluation to the existing platform execution module. The updated `src/test_cases/platform_resolution.py` preserves the same call contract and adds result context. No changes to the existing Serial2 parser or TAL HTTP client are required.

Run:

```powershell
pytest tests/test_result_policy.py
pytest tests/test_failure_reason.py
```

`test_failure_reason.py` covers the `failure` object for FAIL, ABORTED, INCONCLUSIVE and ERROR. Unit tests cover PASS, FAIL, ABORTED, TAL API ERROR, wait-action error, missing evidence, and dry run. They use fake providers; a real MQB bench is still required to verify actual TAL and log behavior.

## Related Documents

- `0600_TEST_CASE_DEVELOPMENT.md`
- `0610_Action Registry.md`
- `0630_Test_Case_Schema.md`
- `0410_TAL Adapter Implementation.md`
