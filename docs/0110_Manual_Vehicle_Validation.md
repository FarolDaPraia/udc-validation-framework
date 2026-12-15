# 0110 – Manual Vehicle Validation

## 1. Purpose

This document describes, at a high level, how the vehicle test concept in `0100_UDC_TestConcept_Fahrzeug_v01.md` is implemented for **manual execution**. It covers the building blocks, their responsibilities, and how far the current implementation meets the target concept.

The result contract, the `failure` object and the step workflow of automated execution are described in `0620_Test_Case_Execution.md`. They are not repeated here.

## 2. Principle

The tester operates the vehicle. The framework only evaluates the evidence afterwards.

```text
Test case (platform-neutral)  +  platform configuration (MQB)
                 |
                 v
     run_platform_test_case.py --mode manual
                 |
   shows test case  ->  analysis window starts (PC clock)
                 |
   tester executes steps in the vehicle
                 |
   tester confirms (ENTER / ABORT)  ->  analysis window ends
                 |
   tester supplies the .s2db file
                 |
                 v
     Serial2 evidence evaluation (read only, window only)
                 |
                 v
     framework recommendation (JSON)  ->  final rating by the tester
```

Manual and automated execution use the **same test case file**. In manual mode the `actions` of a step are instructions for the tester, and nothing is sent to TAL or CANoe. This keeps a test case reusable for vehicle and test bench (`0200`).

## 3. Separation of Concerns

| Layer | Content | Example |
| --- | --- | --- |
| Test case | *What* is expected, platform-neutral | `config/test_cases/TC_80153350.json`: event sequence `order_request` → `order_response` |
| Platform configuration | *How* it is observed on a platform | `config/platforms/mqb.json`: Serial2 log pattern for each event, provider `serial2` |
| Evidence | What actually happened | Serial2 session `.s2db` recorded during the test |

A test case never contains log texts, signals or platform names. A new platform needs only a new platform configuration, not a new test case.

## 4. Building Blocks

| Component | Role in the concept | Used in manual flow |
| --- | --- | --- |
| `scripts/run_platform_test_case.py` | Tester interface: shows the test case, waits for the tester, takes the log file, prints the recommendation. Maps tester and file problems (cancelled, no file, wrong format) to explicit results. | Yes, entry point |
| `src/test_cases/serial2_execution_bridge.py` | Evidence adapter: reads the `.s2db` through the Serial2 parser and evaluates `log_events_in_order` against the platform patterns. Refuses every action, so the framework cannot operate the vehicle. | Yes, the only evaluator |
| `src/validators/serial2_validator.py` | Entry-quality rules: required fields (timestamp, module, level), detection of `Error`/`Fatal` entries. Basis for future absence checks (`forbiddenEvents`). | No, only used by `scripts/validate.py` |
| `src/test_cases/schema_validation.py` | Configuration rules: test case matches the schema and is platform-neutral, branches exist, every referenced event has a valid pattern. In manual mode also: Serial2 is the log provider and no evaluated pattern is a placeholder. | Yes, before the test case is shown |

Evidence handling that every manual evaluation relies on:

- Serial2 data is opened read-only (SQLite `mode=ro`). Serial2 writes in WAL mode; a read-write connection could checkpoint the WAL into the `.s2db` on close and so change the original evidence.
- Every match carries an evidence reference `serial2://<file>.s2db/entry/<id>`; together with its timestamp it locates the entry in the Serial2 viewer.
- Entries are evaluated in reception order (`id`).
- If the target clock is not set, the PC reception time is used as timestamp (see PR #7).

### Analysis Window

Only entries received inside the analysis window are evaluated. Events from an earlier test in the same Serial2 session can therefore not lead to a false PASS.

| Source | Start | End | Use |
| --- | --- | --- | --- |
| `tester_session` (default) | Test case is shown | Tester presses ENTER | Evaluation directly after the vehicle test |
| `command_line` (`--start`, `--end`) | Given time | Given time | Re-evaluation of an earlier recording |

- The window is compared with the Serial2 PC reception time (`pcDateTime`), not with the target time. The default window is measured on the clock of the PC running the framework, so it assumes that this PC also records Serial2.
- The window used is part of the result (`analysis_window` with `start`, `end`, `source`, `time_base`).
- No entry in the window gives `INCONCLUSIVE` with "No Serial2 entries in analysis window". Typical causes: wrong log file, an earlier recording without `--start`/`--end`, or Serial2 recorded on another PC.

## 5. Evaluation Scope

The manual flow evaluates only what Serial2 can prove offline:

| Check | Manual mode | Reason |
| --- | --- | --- |
| `log_events_in_order` | Evaluated | Sequence and intervals (`timeout_seconds`) are visible in the Serial2 log |
| `bus_sleep` | Not evaluated | Requires bus-load measurement (TAL/CANoe), not in Serial2 |
| `log_no_activity` | Not evaluated | Requires a defined observation window |

Step branching (`on_all_pass` / `otherwise`) is not followed in manual mode. The tester decides the path in the vehicle. Results are therefore marked with `"scope": "Serial2 event sequence only"`.

## 6. Mapping to the Target Concept

Status against `0100_UDC_TestConcept_Fahrzeug_v01.md`: **done**, **partial** or **open**.

| 0100 requirement | Status | Implementation / gap |
| --- | --- | --- |
| Framework executes no vehicle actions (§2, §19) | done | Bridge refuses actions; manual mode sends nothing |
| Read Serial2 evidence (§10.1) | done | `.s2db` via Serial2 parser |
| Platform-neutral test case (§8) | done | Test case and platform configuration are separate |
| Sequence check (§11.3) | done | `log_events_in_order` |
| PASS / FAIL / INCONCLUSIVE / ERROR recommendation (§12.1) | done | Including a cause for every non-PASS result |
| Technical vs. functional error (§19) | done | `ERROR`/`NOT_EVALUATED` vs. `FAIL` |
| Missing data clearly marked (§19) | done | `INCONCLUSIVE`, `NO_LOG_FILE`, `LOG_READ_ERROR` |
| Existence check (§11.1) | partial | Possible as a sequence with one event; no separate rule type |
| Analysis window (§9.3, §9.6, §17.3, §17.4) | done | Tester session or `--start`/`--end`; marker events are not supported |
| Evidence reference (§13) | done | `serial2://<file>.s2db/entry/<id>` and timestamp per match and in the `failure` object |
| Original evidence unchanged (§19) | done | Database opened read-only (`mode=ro`) |
| Time check (§11.4) | done | Required `timeout_seconds` in the test case between consecutive events; `<EVENT>_TIMEOUT`. A deadline for the first event after the wake-up is not measurable in manual mode |
| Absence check / `forbiddenEvents` (§11.2, Phase 1) | open | `serial2_validator` detects `Fatal`, but this is not part of the manual flow |
| Tester context: test run ID, vehicle, SW version (§9.1, §13, §14) | open | Not requested |
| Preconditions confirmed by tester, `BLOCKED` (§7, §12.2) | open | No `BLOCKED` result |
| Manual observations (§10.3) | open | Not captured |
| Final tester result and comment (§12.2, §13) | open | Only the framework recommendation exists |
| Report file JSON / Markdown / HTML (§14, Phase 1) | open | Result is printed to the console only |
| State check (§11.5) | open | Phase 2 |
| Backend and cross-source checks (§10.2, §11.6) | open | Phase 4 |
| Codebeamer feedback (§15) | open | Phase 3 |

## 7. Proposed Next Points

Ordered by risk to the correctness of a recommendation, then by Phase 1 scope.

1. ~~**Analysis window.**~~ Done, see §4 "Analysis Window".
2. **Evaluate all log checks of a test case.** List checks that cannot be evaluated (`bus_sleep`, `log_no_activity`) explicitly as "not evaluated" instead of skipping them silently. Today the evaluation stops after the first `log_events_in_order` check. Deferred to the report (point 8).
3. ~~**Enforce the time condition.**~~ Done: `timeout_seconds` is required in the test case, see `0630` §5.
4. **Absence check (`forbiddenEvents`).** Deferred until logs with the relevant use cases are available. Log levels are not a usable criterion: a successful session (17.11.2026, 12 minutes) contains 233 `Fatal` and about 135 000 `Error` entries. Forbidden events are therefore named semantic events with platform patterns, like the expected events.
5. ~~**Verify configuration before the tester starts.**~~ Done: `CONFIGURATION_ERROR` is reported before the test case is shown, see §4.
6. ~~**Evidence reference and read-only access.**~~ Done, see §4.
7. **Tester context and final rating.** Capture test run ID, vehicle, SW version, precondition confirmation (`BLOCKED`), manual observations, final result and comment. Keep `frameworkResult` and `finalResult` separate.
8. **Persist the report.** Write `result.json` (and later Markdown/HTML) per test run.

Points 1 to 6 change the evaluation logic. Points 7 and 8 extend the tester interface and the report format, and need agreement on the data model first. The example in §13 of 0100 uses camelCase (`testCaseId`, `frameworkResult`), while the implemented result uses snake_case (`test_id`, `test_result`). One convention has to be chosen and applied to both documents.

### Technical debt found during review

Resolved: `platform_execution.py` duplicated both the step workflow (`platform_resolution.run_platform_case`) and the configuration rules (`schema_validation`). It has been removed. `action_registry.py` contained a second, older test-case validator for the former endpoint-oriented format; it has been removed. `action_registry.py` is now the single action vocabulary, and `schema_validation` the only place for configuration rules.

## 8. Related Documents

- `0100_UDC_TestConcept_Fahrzeug_v01.md` – target concept for vehicle tests
- `0200_UDC_TestConcept_Prüfplatz_v01.md` – automated test bench
- `0511_SERIAL2.md` – Serial2 data source
- `0620_Test_Case_Execution.md` – result contract and failure object
- `0630_Test_Case_Schema.md` – test case schema
