# Test Case Development Guide

## Überblick

Dieses Dokument beschreibt, wie Test Cases für das UDC Validation Framework erstellt, organisiert und ausgeführt werden.

**System:** ID-basierte Kategorisierung mit flexiblen Test Suites

---

## 1. Test Case Struktur

### 1.1 Test Case JSON Schema

Jeder Test Case ist eine eigenständige JSON-Datei mit eindeutiger ID.

**Datei:** `config/test_cases/udc_001.json`

```json
{
  "id": "udc_001",
  "name": "UDC Initialization Test",
  "description": "Validiert die Initialisierung des UDC Control Managers",
  "category": "startup",
  "version": "1.0",
  "created_date": "2026-09-30",
  "last_modified": "2026-09-30",
  "author": "FarolDaPraia",
  
  "preconditions": {
    "serial2_running": true,
    "vehicle_state": "standby",
    "required_modules": ["SYSTEM-API", "VALCOMMON"]
  },
  
  "steps": [
    {
      "step_id": "step_1",
      "name": "Check UDC Logger Initialization",
      "timeout_seconds": 5,
      "expected": [
        {
          "type": "log_contains",
          "pattern": "udc-control-manager: Default: Creating logger instance",
          "log_level": "Info"
        }
      ],
      "fail_condition": "No logger initialization message found"
    },
    {
      "step_id": "step_2",
      "name": "Verify Module Registration",
      "timeout_seconds": 10,
      "expected": [
        {
          "type": "log_count",
          "pattern": "SYSTEM-API",
          "min": 1,
          "max": 100
        }
      ],
      "fail_condition": "SYSTEM-API module not registered"
    },
    {
      "step_id": "step_3",
      "name": "Check No Errors During Init",
      "timeout_seconds": 5,
      "expected": [
        {
          "type": "no_errors",
          "module": "SYSTEM-API",
          "log_level": ["Error", "Fatal"]
        }
      ],
      "fail_condition": "Errors detected during initialization"
    }
  ],
  
  "postconditions": {
    "cleanup": "None",
    "state_after": "UDC initialized and ready"
  },
  
  "fail_conditions": [
    {
      "id": "fc_001",
      "name": "Logger Init Failed",
      "trigger": "step_1 timeout",
      "action": "Log error and skip remaining steps"
    },
    {
      "id": "fc_002",
      "name": "Module Registration Failed",
      "trigger": "step_2 condition not met",
      "action": "Mark test as failed"
    }
  ],
  
  "expected_duration_seconds": 15,
  "priority": "high",
  "tags": ["initialization", "startup", "critical"]
}
```

---

## 2. Test Case Eigenschaften

| Feld | Typ | Beschreibung | Beispiel |
|------|-----|-------------|---------|
| `id` | string | Eindeutige Test Case ID | `udc_001` |
| `name` | string | Aussagekräftiger Name | `UDC Initialization Test` |
| `description` | string | Was wird getestet | `Validiert die Initialisierung...` |
| `category` | string | Kategorie des Tests | `startup`, `regression`, `performance` |
| `version` | string | Test Case Version | `1.0` |
| `priority` | string | Priorität | `high`, `medium`, `low` |
| `tags` | array | Such-Tags | `["initialization", "critical"]` |

### 2.1 Steps (Schritte)

Jeder Test durchläuft **sequenzielle Steps**, die validiert werden:

```json
{
  "step_id": "step_1",
  "name": "Check UDC Logger Initialization",
  "timeout_seconds": 5,
  "expected": [
    {
      "type": "log_contains",
      "pattern": "udc-control*",
      "log_level": "Info"
    }
  ],
  "fail_condition": "No logger initialization found"
}
```

### 2.2 Expected Conditions (Validierungstypen)

| Type | Beschreibung | Beispiel |
|------|-------------|---------|
| `log_contains` | Log muss Pattern enthalten | `"udc-control*"` |
| `log_count` | Log-Einträge zählen | `min: 1, max: 100` |
| `no_errors` | Keine Errors im Modul | `Error`, `Fatal` |
| `log_level_distribution` | Level-Verteilung prüfen | `Info: 80%, Warn: 20%` |
| `timestamp_sequence` | Timestamps in Ordnung | ASC/DESC |
| `module_health` | Modul-Status prüfen | `healthy`, `degraded`, `failed` |

---

## 3. Test Suite System

Test Cases werden über `config/suites.json` **kategorisiert**, nicht über Ordnerstruktur.

### 3.1 Suite Definition

**Datei:** `config/suites.json`

```json
{
  "suites": {
    "testbench": {
      "name": "Testbench Suite",
      "description": "Tests für die Testbench-Umgebung",
      "environment": "laboratory",
      "test_ids": [
        "udc_001",
        "udc_003",
        "udc_005",
        "udc_010"
      ]
    },
    
    "vehicle_fulltest": {
      "name": "Vehicle Full Test",
      "description": "Vollständiger Test für Fahrzeugumgebung",
      "environment": "vehicle",
      "duration_minutes": 180,
      "test_ids": [
        "udc_001",
        "udc_002",
        "udc_003",
        "udc_004",
        "udc_006",
        "udc_008"
      ]
    },
    
    "vehicle_smoketest": {
      "name": "Vehicle Smoke Test",
      "description": "Schneller Smoke-Test für Fahrzeug",
      "environment": "vehicle",
      "duration_minutes": 15,
      "test_ids": [
        "udc_001",
        "udc_002"
      ]
    },
    
    "vehicle_regression": {
      "name": "Vehicle Regression Tests",
      "description": "Regression-Tests für bekannte Bugs",
      "environment": "vehicle",
      "test_ids": [
        "udc_005",
        "udc_006",
        "udc_007",
        "udc_009"
      ]
    },
    
    "critical_path": {
      "name": "Critical Path",
      "description": "Kritische Funktionen (5min)",
      "environment": "any",
      "duration_minutes": 5,
      "test_ids": [
        "udc_001",
        "udc_002",
        "udc_003"
      ]
    }
  },
  
  "suite_presets": {
    "daily": ["vehicle_smoketest", "vehicle_regression"],
    "release": ["vehicle_fulltest"],
    "ci_quick": ["critical_path"]
  }
}
```

---

## 4. Test Case Verzeichnisstruktur

```
config/
├── test_cases/
│   ├── udc_001.json         # Initialization Test
│   ├── udc_002.json         # Module Registration
│   ├── udc_003.json         # Error Handling
│   ├── udc_004.json         # Performance Test
│   ├── udc_005.json         # Regression: Issue #123
│   ├── udc_006.json         # Regression: Issue #124
│   ├── ...
│   └── udc_500.json         # Final Test Case
│
└── suites.json              # Suite-Definitionen (Mapping)
```

**Wichtig:** Alle 500 Test Cases sind in `config/test_cases/` - keine Unterordner!

---

## 5. Naming Conventions

### 5.1 Test Case ID Format

```
udc_###
 │  └─ Sequenzielle Nummer (001-500)
 └─ Präfix: udc = UDC Control Manager
```

**Optionale Suffix:**
```
udc_001_regression      # Regression-Test für udc_001
udc_100_perf            # Performance-Variante von udc_100
udc_150_edge_case       # Edge Case Variante
```

### 5.2 File Naming

**Dateiname = Test ID:**
```
udc_001.json            # Datei für udc_001
udc_001_regression.json # Regressionsversion
```

---

## 6. Test Case Erstellen - Step-by-Step

### 6.1 Vorlage kopieren

```bash
cp docs/test_case_template.json config/test_cases/udc_###.json
```

### 6.2 Ausfüllen

1. **ID** eindeutig machen (z.B. `udc_123`)
2. **Name & Description** klar formulieren
3. **Steps** definieren (was zu prüfen ist)
4. **Expected Conditions** setzen (Log-Patterns, Fehlerzustände)
5. **Fail Conditions** dokumentieren
6. **Tags** hinzufügen für Suche

### 6.3 Test validieren

```bash
# JSON Syntax prüfen
python -m json.tool config/test_cases/udc_###.json

# Test ausführen (wenn Script fertig)
python scripts/run_tests.py --test udc_###
```

---

## 7. Beispiel: Fehlerbehandlung Test

```json
{
  "id": "udc_150",
  "name": "Error Recovery Test",
  "description": "Prüft Fehlerbehandlung und Recovery",
  "category": "error_handling",
  
  "steps": [
    {
      "step_id": "step_1",
      "name": "Trigger Error Condition",
      "expected": [
        {
          "type": "log_contains",
          "pattern": "udc-control*: Error*",
          "log_level": "Error"
        }
      ]
    },
    {
      "step_id": "step_2",
      "name": "Verify Recovery Message",
      "expected": [
        {
          "type": "log_contains",
          "pattern": "udc-control*: Recovery attempt*",
          "log_level": "Info"
        }
      ]
    },
    {
      "step_id": "step_3",
      "name": "Check System Stability",
      "expected": [
        {
          "type": "log_level_distribution",
          "within_window": 10,
          "max_errors_per_minute": 2
        }
      ]
    }
  ],
  
  "fail_conditions": [
    {
      "id": "fc_001",
      "name": "Error not triggered",
      "trigger": "step_1 failed"
    },
    {
      "id": "fc_002",
      "name": "Recovery failed",
      "trigger": "step_2 timeout"
    }
  ]
}
```

---

## 8. Best Practices

### ✅ DO

- ✅ Jeder Test Case hat **eine klare Verantwortung**
- ✅ **Timeout-Werte** realistisch setzen (nicht zu kurz, nicht zu lang)
- ✅ **Fail Conditions** dokumentieren (nicht nur erwartete Erfolge)
- ✅ Test Cases **unabhängig** machen (keine Abhängigkeiten zwischen Tests)
- ✅ **Logs konkret** filtern (z.B. `udc-control*` statt `*`)
- ✅ **Tags** verwenden für Suche und Kategorie

### ❌ DON'T

- ❌ Test Cases mit zu vielen Steps (max. 10 Steps empfohlen)
- ❌ Zu kurze Timeouts (< 2 Sekunden)
- ❌ Vague Log-Patterns (z.B. nur `*error*`)
- ❌ Test Cases ohne Preconditions dokumentieren
- ❌ Hardcoded Pfade oder Timestamps

---

## 9. Workflow: 500 Test Cases erstellen

**Phase 1: Template & Struktur** (Woche 1)
- [ ] Test Case Schema finalisieren
- [ ] `config/test_cases/` Ordner erstellen
- [ ] Template in Docs bereitstellen

**Phase 2: Test Cases schreiben** (Woche 2-8)
- [ ] udc_001 - udc_100 (Startup & Initialization)
- [ ] udc_101 - udc_200 (Normale Operationen)
- [ ] udc_201 - udc_300 (Error Handling)
- [ ] udc_301 - udc_400 (Performance & Edge Cases)
- [ ] udc_401 - udc_500 (Regression & Integration)

**Phase 3: Suite Definition** (Woche 9)
- [ ] `config/suites.json` erstellen
- [ ] Test Cases kategorisieren
- [ ] Preset-Suites definieren

**Phase 4: Execution & Validation** (Woche 10+)
- [ ] Script für Test-Ausführung implementieren
- [ ] Tests gegen echte Fahzeugdaten validieren
- [ ] Reports generieren

---

## 10. Versionsverwaltung

Jeder Test Case hat **Versionsnummer**:

```json
{
  "id": "udc_001",
  "version": "1.0",
  "changelog": [
    {
      "version": "1.0",
      "date": "2026-09-30",
      "changes": "Initial version",
      "author": "FarolDaPraia"
    },
    {
      "version": "1.1",
      "date": "2026-10-05",
      "changes": "Updated timeout from 5s to 10s",
      "author": "developer"
    }
  ]
}
```

---

## 11. Nächste Schritte

1. ✅ Dieses Dokument lesen und verstehen
2. ⏳ **Jetzt:** Test Case Schema in JSON finalisieren
3. ⏳ Script `run_tests.py` für ID-basierte Suites anpassen
4. ⏳ Test Cases mit IDs erstellen (500 Dateien)
5. ⏳ Gegen echte Serial2-Logs testen

---

## Appendix: Test Case Template

```json
{
  "id": "udc_###",
  "name": "Test Case Name",
  "description": "Kurze Beschreibung",
  "category": "startup|regression|performance",
  "version": "1.0",
  "created_date": "2026-09-30",
  "author": "Name",
  
  "preconditions": {
    "serial2_running": true,
    "required_modules": []
  },
  
  "steps": [
    {
      "step_id": "step_1",
      "name": "Step Name",
      "timeout_seconds": 5,
      "expected": [
        {
          "type": "log_contains",
          "pattern": "*",
          "log_level": "Info"
        }
      ],
      "fail_condition": "Description"
    }
  ],
  
  "postconditions": {
    "cleanup": "None",
    "state_after": "Description"
  },
  
  "fail_conditions": [
    {
      "id": "fc_001",
      "name": "Condition Name",
      "trigger": "Trigger",
      "action": "Action to take"
    }
  ],
  
  "expected_duration_seconds": 15,
  "priority": "high",
  "tags": ["tag1", "tag2"]
}
```
