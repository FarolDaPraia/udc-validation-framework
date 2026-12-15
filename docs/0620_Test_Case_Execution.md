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

| Situation | `execution_status` | `test_result` | `reason` |
| --- | --- | --- | --- |
| Dry run | `NOT_EXECUTED` | `NOT_EVALUATED` | `Dry run` |
| All assertions pass | `COMPLETED` | `PASS` | Not required |
| Bus sleep not reached after Step 2 | `ABORTED` | `NOT_EVALUATED` | `BUS_SLEEP_NOT_REACHED` |
| TAL connection/API error | `ERROR` | `NOT_EVALUATED` | Error object with source and type |
| Order response confirmed missing | `COMPLETED` | `FAIL` | `ORDER_RESPONSE_MISSING` |
| Log sequence failed, cause not established | `COMPLETED` | `FAIL` | `LOG_SEQUENCE_FAILED` |
| Evidence unavailable | `COMPLETED` | `INCONCLUSIVE` | `EVIDENCE_UNAVAILABLE` |
| Action or configuration error | `ERROR` | `NOT_EVALUATED` | Error object with source and type |

A missing Order Response may only be reported as `ORDER_RESPONSE_MISSING` if the validator explicitly supplies `reason_code: ORDER_RESPONSE_MISSING`. A generic failed log-sequence assertion does not prove which event was missing.

## Diagnostic Context

For each executed step, the `history` contains:

- `step_id` and step status.
- Named actions and their execution results.
- Named checks, observed values where available, and assertion outcomes.
- `failed_check` for a failed assertion.

A technical failure adds a top-level `error` object with `step_id`, `action` or `check`, `source`, `type`, `message`, and optional `http_status`. Avoid exposing secrets or full request payloads in error messages.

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
python -m unittest discover -s tests -p test_result_policy.py
```

Unit tests cover PASS, FAIL, ABORTED, TAL API ERROR, wait-action error, missing evidence, and dry run. They use fake providers; a real MQB bench is still required to verify actual TAL and log behavior.

## Related Documents

- `0600_TEST_CASE_DEVELOPMENT.md`
- `0610_Action Registry.md`
- `0630_Test_Case_Schema.md`
- `0410_TAL Adapter Implementation.md`
