# UDC Validation Framework - Prüfplatz v01

**Validierungssystem für Serial2 Logs und Backend API Integration**

## 📋 Überblick

Das UDC Validation Framework ist ein Python-basiertes System zur automatisierten Validierung von Fahrzeug-Test-Logs (Serial2) für das Universal Diagnostic Center (UDC).

**Hauptfunktionen:**
- ✓ Flexible Log-Filterung basierend auf Konfigurationsdateien
- ✓ Serial2 `.s2db` SQLite Datenbank Parser
- ✓ Modulare Architektur für zukünftige API-Integration
- ✓ Automatisierte Test Case Validierung
- ✓ JSON Export für Reporting

## 📁 Projektstruktur

```
udc-validation-framework/
├── README.md                          # Dieses File
├── docs/                              # Dokumentation
│   ├── ARCHITECTURE.md                # System-Architektur
│   ├── FILTERS.md                     # Filter-Konfiguration
│   └── SERIAL2.md                     # Serial2 Parser Referenz
│
├── src/                               # Python-Quellcode
│   ├── __init__.py
│   ├── serial2/                       # Serial2 Log Parser
│   │   ├── __init__.py
│   │   ├── parser.py                  # Hauptparser für .s2db
│   │   └── filter.py                  # Filter-Konfiguration Manager
│   └── test_cases/   
│   │   └── adapters/ 
│   │       └── serial2.py             # Unterstützt Regex-Matching gegen Logeinträge und Logstreams   
│   │   ├── action_executor.py         # Unterstützt TAL-Aktionen und Wait. Logchecks sind noch nicht integriert
│   │   ├── action_registry.py         # Vokabular: fachliche Aktionen/Checks und Provider-Operationen
│   │   ├── schema_validation.py       # Prüft Testfall und Plattform-Config (Schema, Mappings, manueller Modus)
│   │   ├── manager.py                 # Lädt Testfälle und enthält eine schrittbasierte Ausführungslogik
│   │   ├── platform_resolution.py     # Verarbeitet Testschritte, Checks, Verzweigungen und Ergebnisstatus
│   │   ├── reporter.py                # Erstellt JSON-Reports, verwendet aber ein älteres Ergebnismodell
│   │   ├── schema_validation.py       # Prüft Testfall (Schema, Verzweigungen) und Plattformkonfiguration
│   │   └── validator.py               # Enthält noch simulierte Prüfungen statt echter Logvalidierung    
│   ├── backends/                      
│   │   ├── __init__.py
│   |   ├── api.py                     # REST API Client
│   │   ├── tal_client.py              # HTTP-Kommunikation mit TAL, GET/POST, Timeouts und Fehlerbehandlung
│   │   └── tal_adapter.py             # Übersetzung der konfigurierten Actions in TAL-Aufrufe
│   ├── streaming/                     
│   │   ├── pre_filter.py 
│   │   └── reader.py
│   ├── validators/                    # Validierungslogik
│   │   ├── __init__.py
│   │   ├── serial2_validator.py       # Prüft Logeinträge und einfache Keywords
│   │   ├── event_sequence_validator.py# Offline event-order validation for  log entries
│   │   └── api_validator.py           # Backend API Validator (TODO)
│   │
│   └── utils/                         # Hilfsmodule
│       └── __init__.py
│
├── config/                            # Konfigurationsdateien
│   └── test_cases/                    
│   |   └── TC_80153350.json
│   └── platforms/                    
│   |   └── mqb.json
│   |   └── meb.json
│   |   └── mqb_old.json
│   ├── filters.json                   # Log-Filter Definitionen
│   ├── validation_rules.json          # Validierungs-Regeln (TODO)
│   └── test_case.schema.json          
│
├── scripts/                           # CLI-Tools & Scripts
│   ├── validate.py                    # Hauptvalidierungs-Script
│   ├── export_logs.py                 # Log-Export Tool
│   ├── check_tal_actions.py           # Überprüfung der konfigurierten Actions
│   ├── run_platform_test_case.py      # Neuer Dry-Run mit Plattformauswahl
│   ├── run_tests.py   
│   ├── show_logs.py  
│   ├── stream_logs.py  
│   ├── test_streaming.py  
│   ├── test_tal_connection.py         # TAL-Verbindungstest gegen echten Server (GET only)
│   ├── validate_platform_test_case.py     
│   ├── validate_test_case_config.py   # CLI zur Konfigurationsprüfung
│   └── compare_logs.py                # Serial2 vs API Vergleich (TODO)
│
├── tests/                             # Unit Tests (pytest, siehe pytest.ini)
│   ├── conftest.py                    # Synthetische .s2db-Sessions
│   ├── test_action_executor.py
│   ├── test_action_registry.py        # Registry, Schema und Plattform-Mappings stimmen überein
│   ├── test_dlt_adapter.py
│   ├── test_event_timeout.py
│   ├── test_failure_reason.py
│   ├── test_manual_analysis_window.py
│   ├── test_result_policy.py
│   ├── test_schema_validation.py
│   ├── test_semantic_integration.py
│   ├── test_serial2_timestamp.py
│   ├── test_tal_adapter.py            # Unit Tests für den Adapter
│   ├── test_test_case_manager.py
│   └── test_validate_before_test.py   # Konfigurationsfehler vor dem Fahrzeugtest
│
├── reports/                           # Generierte Validierungs-Reports
│   └── .gitkeep
│
├── examples/                          # Verwendungsbeispiele
│   └── quickstart.py                  # Quick-Start Script
│
└── requirements.txt                   # Python Dependencies
```

## 🚀 Quick Start

### 1. Installation

```bash
# Python 3.7+ erforderlich
pip install -r requirements.txt
```

### 2. Konfiguration (`.env`)

```bash
# Copy .env.example zu .env und anpasse:
cp .env.example .env

# Setze dein Serial2 Log-Verzeichnis:
UDC_SERIAL2_LOG_DIR=C:\Serial2
```

### 3. Commands (Auto-Detection!)

**Schnellvalidierung** - Script findet neuestes Log automatisch:
```bash
python scripts/validate.py --stats --filter udc_logs
```

**Fehleranalyse:**
```bash
python scripts/validate.py --filter udc_errors --output errors.json
```

**Mit spezifischem Pfad (optional):**
```bash
python scripts/validate.py "C:\Serial2\2026-09-30-12_34_56\2026-09-30-12_34_56\2026-09-30-12_34_56.s2db" --stats
```

**Verfügbare Filter anzeigen:**
```bash
python scripts/validate.py --list-filters
```
### 4.TAL action integration

```bash
pytest tests/test_tal_adapter.py
python scripts/check_tal_actions.py config/test_cases/TC_80153350.json
```

** Important integration boundary **

The original `Logical_openapi.json` was not available to this patch build for inspection of the precise POST request body and status schema. **No invented TAL payload is sent.** `TalAdapter` requires an explicitly provided `signal_body_builder`; otherwise it returns `not_configured` and makes no request. The CLI is dry-run only. Before real vehicle actuation, map and verify the deployed TAL request body, authentication, application-status semantics, and safe bench operation. Then wire the adapter into the existing test-case manager.

### 5. Action Registry: minimal integration patch

```bash
python scripts/validate_test_case_config.py --list-actions
python scripts/validate_test_case_config.py config/test_cases/TC_80153350.json
```

`src/test_cases/action_registry.py` is the vocabulary of the framework (see `docs/0610_Action Registry.md`). `schema_validation` checks test cases and platform configurations against it; it does **not** execute steps or send TAL commands.

**Semantic actions** (test case): `vehicle_sleep`, `vehicle_wakeup` (platform mapping), `wait(seconds)` (framework)

**Provider operations** (platform configuration):

- `set_can_signal(bus, message, signal, value)` (TAL, stimulus)
- `get_can_signal(bus, message, signal)` (TAL, read)
- `get_can_bus_load(bus)` (TAL, read)
- `backend_api_call(method, endpoint)` (backend, stimulus, planned)

**Status:** Static definitions only. TAL read operations and backend calls are not thereby implemented. Action dispatch and HTTP payload mapping are subsequent implementation tasks.

### 6. Test Case Manager

```bash
pytest tests/test_result_policy.py
pytest tests/test_action_executor.py
python scripts/run_platform_test_case.py config/test_cases/TC_80153350.json --platform MQB
```

The CLI runs in **dry-run** mode by default: it validates the JSON and reports `execution_status=NOT_EXECUTED`, `test_result=NOT_EVALUATED` because TAL/Serial2 evidence is not evaluated. It never sets Klemme S. The step workflow (`platform_resolution.run_platform_case`) is unit-tested with fake responses, including the Step 1 -> Step 2/3 branching.

*** Result contract ***

- Execution: `NOT_EXECUTED`, `COMPLETED`, `ERROR`, `ABORTED`.
- Test: `NOT_EVALUATED`, `PASS`, `FAIL`, `INCONCLUSIVE`.
- Error details (when relevant): source, type, operation, endpoint, HTTP status, message.
- `history` contains step-level actions and checks for real executor calls.

No TAL connection or vehicle command is performed by the CLI; the existing runner remains dry-run only. TAL load response mapping, live execution, and Serial2 checks remain separate follow-up work. Existing tests that asserted the former `status` field must be updated for the new result contract.

*** Integration boundaries ***

- No existing Serial2 files or validators are changed.
- The legacy `config/test_cases.json` format and original manager functions are retained.
- TAL POST payload mapping remains unconfigured and vehicle writes are not enabled from the CLI.
- TAL GET load response mapping must be confirmed before real busruhe checks.
- The action registry validates both the current endpoint-oriented JSON and planned named actions, but this executor currently dispatches only the existing endpoint-oriented TAL POST and `type: wait` form.
- The test runner is not yet a full automated UDC PASS/FAIL system. A real PASS requires independent validation evidence.

*** TC-80153350 schema migration and platform resolution ***

```bash
pytest tests/test_schema_validation.py
python scripts/run_platform_test_case.py config/test_cases/TC_80153350.json --platform MQB
python scripts/run_platform_test_case.py config/test_cases/TC_80153350.json --platform MEB
```

All platform configurations are accepted for **structural dry-run inspection**, but they contain placeholder event patterns (and for MEB/MQB_old placeholder TAL mappings). Strict readiness validation must reject those placeholders before any live run. The CLI never sends TAL requests, waits, or evaluates logs.

### 7. manuelle Testdurchführung

```bash
python scripts/run_platform_test_case.py config/test_cases/TC_80153350.json --platform MQB --mode manual --context config/run_context.example.json --start 2026-11-17T16:44:00 --end 2026-11-17T16:56:00
```

Ablauf:
1. Test-Kontext: `test_run_id`, `vehicle`, `sw_version` (Pflicht), `tester` (optional). Die Werte kommen aus `--context` (einmal pro Testlauf, auch für mehrere Testfälle), aus `--test-run-id`, `--vehicle`, `--sw-version` oder `--tester` (überschreiben die Datei). Was fehlt, wird abgefragt.
2. Das Framework zeigt den Testfall an, du bestätigst jede Vorbedingung mit `y`/`n`. Bei `n` ist das Ergebnis `BLOCKED`, ohne Auswertung.
3. Der Analysezeitraum startet. Nach der manuellen Durchführung drückst du ENTER (Ende des Analysezeitraums) und gibst den Pfad zur Serial2-Logdatei ein. Ausgewertet werden nur Log-Einträge aus diesem Zeitraum (PC-Empfangszeit).
4. Das Framework zeigt das Ergebnis (`test_result`: PASS/FAIL/INCONCLUSIVE). Es wird automatisch als `final_result` übernommen.
5. Du kannst manuelle Beobachtungen erfassen (ENTER überspringt). Ist das Ergebnis nicht PASS, kannst du zusätzlich einen Kommentar schreiben (optional).

Eine frühere Aufzeichnung wertest du mit einem eigenen Zeitraum aus:

```bash
python scripts/run_platform_test_case.py config/test_cases/TC_80153350.json --platform MQB --mode manual --start 2026-11-17T16:44:00 --end 2026-11-17T16:56:00
```

Details: [0110_Manual_Vehicle_Validation.md](docs/0110_Manual_Vehicle_Validation.md).

## Next integration work

1. Confirm the deployed TAL POST signal request schema and GET load response fields.
2. Integrate semantic action/check dispatch with the existing `manager.py`, the provider operations in `action_registry.py`, and TAL adapter.
3. Implement the real `bus_sleep` evidence check and log evidence interface, reusing Serial2 and adding DLT/ESO providers as needed.
4. Replace event placeholders, define trace time correlation, and verify against the MQB bench before live actions.

**Status:** Test-case migration, platform configuration loading, static validation, and simulated step branching are implemented and unit-tested. Live TAL execution and actual log validation are not yet integrated.

## 🔧 Verwendung

### Beispiel 1: Tägliche Validierung

```bash
cd C:\Users\alexa\github\udc

# Test-Datenbank prüfen
python scripts/validate.py \
  "2026-09-30-09_55_37/2026-09-30-09_55_37/2026-09-30-09_55_37.s2db" \
  --stats --filter udc_logs
```

**Output:**
```
[OK] Connected to ...s2db
[OK] Total entries: 155,687
=== LOG STATISTICS ===
  Info: 108,712
  Trace: 27,858
  Warn: 12,303
  Error: 6,775
  Fatal: 39
[FILTER] udc_logs
[OK] Found 416 matching entries
=== VALIDATION RESULTS ===
Valid: 416
Invalid: 0
With errors: 0
```

### Beispiel 2: Fehleranalyse

```bash
# Nur UDC-Fehler exportieren
python scripts/validate.py <db.s2db> --filter udc_errors --output errors.json

# JSON enthält dann:
{
  "total_entries": 56,
  "valid_entries": 56,
  "invalid_entries": 0,
  "entries": [
    {
      "id": 119166,
      "level": "Error",
      "module": "SYSTEM-API",
      "message": "udc-control-manager: IpcCommunicator: Failed to initialize..."
    },
    ...
  ]
}
```

### Beispiel 3: Neuen Filter hinzufügen

**In `config/filters.json`:**

```json
{
  "filters": {
    "my_custom_filter": {
      "description": "My test filter",
      "enabled": false,
      "modules": ["SYSTEM-API"],
      "keywords": ["my_keyword*"],
      "log_levels": ["Info", "Error"]
    }
  }
}
```

**Dann nutzen:**

```bash
python scripts/validate.py <db.s2db> --filter my_custom_filter
```

### Beispiel 4: Test Case Validierung

**Alle Tests durchlaufen:**
```bash
python scripts/run_tests.py --mode full --verbose
```

**Spezifischen Test ausführen:**
```bash
python scripts/run_tests.py --test udc_startup --verbose
```

**Test-Suite ausführen und exportieren:**
```bash
python scripts/run_tests.py --suite regression --output test_results.json
```

**Verfügbare Test-Modi:**
```bash
python scripts/run_tests.py --mode quick    # Schnelle Tests (~30s)
python scripts/run_tests.py --mode full     # Alle Tests (~2-3min)
```

### Beispiel 5: Offline Serial2 Logs im Terminal anzeigen
 ** UDC-Logs aus einer vorhandenen Serial2-Datenbank anzeigen:**
```bash
python scripts/show_logs.py <db.s2db> --filter udc_logs
```

** Ausgabe auf 100 Log-Einträge begrenzen: **
```bash
python scripts/show_logs.py <db.s2db> --filter udc_logs --limit 100
```

** Anderen Filter verwenden: **
```bash
python scripts/show_logs.py <db.s2db> --filter all_udc
python scripts/show_logs.py "db.s2db" --filter all_udc | Tee-Object -FilePath udc_logs.txt
```
### Beispiel 6: Offline DLT Logs im Terminal anzeigen
```bash
pytest tests/test_dlt_adapter.py
python scripts/show_dlt_logs.py "BF and AF_DLT logs_04Mar26/BF and AF_DLT logs_04Mar26.dlt" --limit 30
python scripts/show_dlt_logs.py "BF and AF_DLT logs_04Mar26/BF and AF_DLT logs_04Mar26.dlt" --application GDC --limit 50
```

## 📖 Dokumentation

- **[ARCHITECTURE.md](docs/ARCHITECTURE.md)** - Technische Architektur & Design
- **[FILTERS.md](docs/FILTERS.md)** - Filter-System Erweiterungsguide
- **[SERIAL2.md](docs/SERIAL2.md)** - Serial2 Parser API Reference

## 🧪 Testing

```bash
# Alle Unit Tests ausführen (Konfiguration in pytest.ini)
python -m pytest

# Mit Coverage
python -m pytest --cov=src/
```

Die Tests laufen automatisch bei jedem Push und Pull Request auf GitHub (`.github/workflows/tests.yml`). Die Unit Tests brauchen weder TAL noch Fahrzeug noch echte Logs.

### TAL connectivity test for the MQB I-CAN bus

```bash
python scripts/test_tal_connection.py --url http://TAL-HOST:PORT
```

### UDC platform-neutral schema validation

```bash
pytest tests/test_schema_validation.py
pytest tests/test_semantic_integration.py
pytest tests/test_result_policy.py
python scripts/validate_platform_test_case.py config/test_cases/TC_80153350.json --platform MQB
python scripts/validate_platform_test_case.py config/test_cases/TC_80153350.json --platform MEB
python scripts/validate_platform_test_case.py config/test_cases/TC_80153350.json --platform MQB --require-ready
```

The first two CLI checks validate the **configuration structure**, not execution readiness. `--require-ready` deliberately rejects unverified Serial2 keywords and incomplete platform mappings. The CLI never sends TAL commands.

## 📋 Module Overview

### `src.serial2.parser.Serial2LogParser`

Hauptparser für Serial2 `.s2db` Datenbanken.

```python
from src.serial2 import Serial2LogParser

parser = Serial2LogParser("test.s2db")
entries = parser.filter_logs("udc*")
stats = parser.get_module_stats()
```

### `src.serial2.filter.FilterConfig`

Filter-Konfiguration Manager.

```python
from src.serial2 import FilterConfig

config = FilterConfig("config/filters.json")
udc_filter = config.get_filter("udc_logs")
entries = parser.filter_by_config(udc_filter)
```

### `src.validators.Serial2Validator`

Validierungslogik für Log-Einträge.

```python
from src.validators import Serial2Validator

validator = Serial2Validator()
results = validator.validate_entries(entries)
```

## 🔜 Roadmap

### Phase 1: ✅ Serial2 Parsing
- [x] .s2db Parser
- [x] Flexible Filter-Config
- [x] Log Export (JSON)
- [x] Modulare Architektur

### Phase 2: 🔄 Backend API Integration
- [ ] REST API Client
- [ ] Log Fetching
- [ ] Serial2 vs API Vergleich
- [ ] Automatische Discrepancy Detection

### Phase 3: 🎯 Test Case Automation
- [ ] Test Case Framework
- [ ] Automatische Validierung
- [ ] Result Reporting
- [ ] CI/CD Integration

### Phase 4: 📊 Advanced Analytics
- [ ] Performance Metrics
- [ ] Trend Analysis
- [ ] Compliance Checking
- [ ] Automated Alerts

## 🛠️ Entwicklung

### Neues Modul hinzufügen

1. Ordner in `src/` erstellen
2. `__init__.py` mit Exports erstellen
3. Module implementieren
4. In `src/__init__.py` exportieren
5. Tests in `tests/` hinzufügen

### Neuen Filter hinzufügen

1. In `config/filters.json` neuen Eintrag hinzufügen
2. `enabled: false` setzen (als Standard)
3. Filter aktivieren mit `--filter <name>`

### Code Style

```bash
# Linting
python -m pylint src/

# Formatting
python -m black src/
```

## ⚙️ Konfiguration

### `config/filters.json`

Definiert verfügbare Log-Filter:

```json
{
  "filters": {
    "filter_name": {
      "description": "Filter description",
      "enabled": true,
      "modules": ["MODULE1", "MODULE2"],
      "keywords": ["keyword1*", "*keyword2"],
      "log_levels": ["Info", "Error"]
    }
  }
}
```

### Environment Variables

Create a `.env` file (copy from `.env.example`):

```bash
# System-specific: Where Serial2 stores logs on YOUR laptop
# Common locations: C:\Serial2, C:\Logs\Serial2, etc.
UDC_SERIAL2_LOG_DIR=C:\Serial2

# Fallback path for offline testing
UDC_DB_PATH=C:\Users\alexa\github\udc\2026-09-30-09_55_37\2026-09-30-09_55_37\2026-09-30-09_55_37.s2db
```

**Auto-Detection Priority:**
1. ✅ Scans `UDC_SERIAL2_LOG_DIR` (system-specific path where Serial2 runs)
2. ✅ Falls back to project directory
3. ✅ Falls back to `UDC_DB_PATH` for offline testing

**Usage:**
```bash
# Just run it - no path needed! Script auto-detects latest log
python scripts/validate.py --stats --filter udc_logs
```

**Setup für verschiedene Laptops:**
```bash
# Laptop 1 (Windows)
UDC_SERIAL2_LOG_DIR=C:\Serial2

# Laptop 2 (macOS/Linux)
UDC_SERIAL2_LOG_DIR=/var/log/serial2

# Project directory (fallback auf allen Systemen)
# wird automatisch durchsucht
```

## 📊 Beispiel-Daten

Im Repository enthalten:

```
2026-09-30-09_55_37/
├── 2026-09-30-09_55_37.s2db        # Serial2 Datenbank (155.687 Einträge)
├── channel_GCM.bin                  # Binary Channel Data
└── sysmon.txt                       # System Monitor Data
```

**Statistiken:**
- Gesamt Logs: 155.687
- UDC Logs: 416
- UDC Fehler: 56
- Module: 92
- Log Levels: 5 (Info, Trace, Warn, Error, Fatal)

## 🐛 Troubleshooting

### "Filter config not found"

```bash
# Stelle sicher dass config/filters.json existiert
# Oder spezifiziere den Pfad:
python scripts/validate.py <db.s2db> --config /path/to/filters.json
```

### "No UDC entries found"

```bash
# Prüfe verfügbare Filter
python scripts/validate.py <db.s2db> --list-filters

# Oder nutze Direct Pattern Search
python scripts/validate.py <db.s2db> --pattern "*any_keyword*"
```

### Database Locked Error

- Stelle sicher dass Serial2 Tool die DB nicht öffnet
- Verwende Read-Only Mode (später)

## 📞 Support & Contribution

**Issues?**
- Siehe `/docs/ARCHITECTURE.md` für Technical Design
- Siehe `/docs/FILTERS.md` für Filter-Erweiterung
- Siehe `/docs/SERIAL2.md` für API Details

**Beitragen?**
1. Feature Branch erstellen
2. Code ändern + Tests
3. Pull Request öffnen

## 📄 Lizenz

UDC Validation Framework - Internal Use Only

---

**Version:** 0.1.0  
**Status:** Beta  
**Letztes Update:** 2026-09-30
