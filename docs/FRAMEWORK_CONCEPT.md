# Test Case Development Framework - Konzept & Architektur

## Überblick: 3-Ebenen-Modell

Dein Framework besteht aus **3 Transformations-Ebenen**, die von Business-Requirements zu ausführbaren Tests führen:

```
┌─────────────────────────────────────────────────────────────────┐
│ EBENE 1: FACHLICHE TEST CASES (Business Requirements)           │
│ Quelle: SWC-PROD-Unified_Data_Collection_UDC - FuLAH_GDC.xlsx   │
│ • 731 Test Cases aus dem Tracker                                │
│ • Jede Case hat: ID, Summary, Type, Description, Pre/Post-Cond │
│ • Format: Unstrukturiert (Text + Tabellen in Description)       │
│ • Beispiel: "Test centralized handling of conditions"           │
│   - Description erklärt WAS getestet wird                       │
│   - Aber nicht WIE (keine technischen Schritte)                 │
└─────────────────────────────────────────────────────────────────┘
                            ⬇️  MAPPING
┌─────────────────────────────────────────────────────────────────┐
│ EBENE 2: TEST EVALUATION MAPPING (Technische Schritte)          │
│ Quelle: TestCase_Evaluation_v01.xlsx                            │
│ • Konkrete Test-Durchführung für ausgewählte Cases             │
│ • Gruppiert nach Use Cases (z.B. "Registration", "Get Order")   │
│ • Struktur: Test ID → Precondition → Action → Expected Result  │
│ • Beispiel:                                                     │
│   - Test ID: 73573774 (Link zu Tracker)                        │
│   - Precondition: "clamp s off & Bus sleep"                    │
│   - Action: "GCM Log - clamp S on"                             │
│   - Expected: "UDC initialized, BPN & KSS handshake successful"│
│ • Format: Semi-strukturiert (noch nicht JSON)                   │
└─────────────────────────────────────────────────────────────────┘
                            ⬇️  VALIDIERUNG
┌─────────────────────────────────────────────────────────────────┐
│ EBENE 3: LOG-VALIDIERUNG (Echte System-Ausgaben)               │
│ Quelle: serial2_extractlog_SomeIP.txt                           │
│ • Echte Log-Sequenzen aus dem System                            │
│ • Zeigt erfolgreiche Ausführung (Ground Truth)                  │
│ • Enthält: Timestamps, Log-Level, Module, Patterns             │
│ • Beispiel-Sequenzen:                                           │
│   1. Connection: "Successfully connected to sommrd (attempt 1)" │
│   2. Service Discovery: "Found service handle Service ID=28762" │
│   3. Subscription: "Subscription successful for AuditEventLog" │
│   4. Ready: "collectorReady: AgentId=ABCD1234..."              │
│ • Format: Strukturierte Logs (Timestamp + Pattern)              │
└─────────────────────────────────────────────────────────────────┘
```

---

## Detaillierte Erklärung jeder Ebene

### **Ebene 1: Fachliche Test Cases (731 Cases)**

**Was ist das?**
- Deine Business-Requirements aus dem Tracker
- Beschreiben WAS getestet werden soll, nicht WIE
- Geschrieben für fachliche Stakeholder (BA, Product Owner)

**Struktur der 731 Cases:**
```
ID           | Summary                              | Description
─────────────┼────────────────────────────────────────────────────────
73573196     | Test centralized handling of...      | [Ausführliche fachliche Beschreibung]
73573197     | Test availability independent of...  | [Precondition, Test Steps, ...]
73573198     | Test report generation monitoring    | [...]
```

**Probleme:**
- ❌ Unstrukturiert (Text in Description ist gemischt)
- ❌ Keine direkten Mapping zu technischen Steps
- ❌ Keine Log-Pattern definiert
- ❌ Zu viele für manuelles Testing (731!)

**Lösung:**
→ Priorisierung! Z.B. nur 100-150 Test kritisch

---

### **Ebene 2: Test Evaluation Mapping (~13 Cases)**

**Was ist das?**
- Konkrete Anleitung, wie man einen Test durchführt
- Mapped fachliche Requirements (Ebene 1) zu technischen Schritten
- Geschrieben für Test-Ingenieure/QA

**Struktur des Beispiels:**

```
┌─ Use Case: "Registration Data Collectors & Data Isolation"
│
├─ Test 1:
│  • Tracker ID: 73573774
│  • Precondition: clamp s off & Bus sleep
│  • Action: GCM Log - clamp S on
│  • Expected: UDC initialized, BPN & KSS handshake successful
│  • Environment: Test Bench
│
├─ Test 2:
│  • Tracker ID: 151772766
│  • Precondition: clamp s off & Bus sleep
│  • Action: GCM Log - clamp S on
│  • Expected: UDC initialized successfully
│  • Environment: Test Bench
│
└─ Use Case: "Get an Order from The Data Collector Service in Backend"
   ├─ Test 3:
   │  • Tracker ID: 73573673
   │  • Precondition: clamp s off & Bus sleep
   │  • Action: GCM Log - clamp S on
   │  • Expected: UDC gets all corresponding orders for vehicle
   │  • Environment: Test Bench & Vehicle
   ...
```

**Probleme:**
- ❌ Noch nicht JSON-strukturiert
- ❌ "GCM Log - clamp S on" ist zu vage (WELCHE Log-Pattern?)
- ❌ "Expected: UDC initialized" nicht konkret validierbar
- ❌ Keine Timeouts, Fail Conditions definiert

**Lösung:**
→ Transformation zu strukturiertem JSON (wie in TEST_CASE_DEVELOPMENT.md)

---

### **Ebene 3: Log-Validierung (Serial2 Logs)**

**Was ist das?**
- Echte System-Output, wenn ein Test erfolgreich läuft
- Dient als "Golden Truth" für Validierung
- Zeigt erwartete Log-Patterns und Sequenzen

**Struktur des Beispiels:**

```
Timeline der Erfolgreichen Ausführung:
──────────────────────────────────────

T0: Connection zu sommrd
   LOG_INFO: "Successfully connected to sommrd (attempt 1)"
   
T1: Service Discovery (nach ~5ms)
   LOG_DEBUG: "Found service handle Service ID=28762, Instance ID=1"
   LOG_INFO: "Service instance with Instance ID=1 has appeared"
   LOG_INFO: "agent with instance id=SomeIp-1 appeared"

T2: Subscriptions (nach ~90ms)
   LOG_DEBUG: "Subscription successful for AuditEventLog"
   LOG_DEBUG: "Subscription successful for CollectorReady"
   LOG_DEBUG: "Subscription successful for ErrorRecoveryStatus"
   LOG_DEBUG: "Subscription successful for OrderStateReport"
   LOG_DEBUG: "Subscription successful for RuntimeMonitoringStatus"
   LOG_DEBUG: "Subscription successful for TimeSyncStatus"

T3: Ready State (nach ~4.9s)
   LOG_VERBOSE: "collectorReady: AgentId=ABCD1234..., ecuId=12345678..., agentVersion=1.0.0"

T4: Configuration Delivery (nach ~5.1s)
   LOG_INFO: "Received configuration status for orderUuid '...' Result code: 0"

T5: Status (CP_READY=1)
   "CP Status: CP_READY=1, CAN=0, ClampS=1, Clamp15=1"
```

**Erkenntnisse:**
- ✅ Konkrete Log-Patterns sind definiert
- ✅ Zeitliche Sequenz ist erkennbar
- ✅ Service Initialization hat klare Stages

---

## Die Transformation: 731 → 100 → JSON

### **Schritt 1: Priorisierung (731 → ~100)**

**Kriterien für kritische Test Cases:**

```
KRITISCH (High Priority):
├─ Initialization & Startup (udc_001-020)
├─ Core Data Collection (udc_021-080)
├─ Error Handling & Recovery (udc_081-100)
└─ Critical Path (z.B. Connection to SomeIP)

MEDIUM (Regression):
├─ Edge Cases
└─ Known Issue Regression

LOW (Nice-to-have):
├─ Performance optimizations
├─ Stress tests
└─ Rare scenarios
```

**Deine nächste Action:**
→ Aus den 731 fachlichen Cases die Top 100 kritischen rausfiltern
→ Mit Business Owner priorisieren

---

### **Schritt 2: Mapping zu Test Evaluation (100 → konkrete Steps)**

**Von fachlichem Tracker zu technischen Schritten:**

**Beispiel - Transformation:**

```
EBENE 1 (Fachlich - Tracker):
───────────────────────────────
ID: 73573774
Summary: "Test centralized handling of conditions"
Description: 
  "Verify that the Data Collection Service centralizes the handling of conditions.
   Precondition: Data Collection Service is initialized and connected to backend.
   Test Steps: Send a condition of type ${condition_type} to the Data Collection 
   Service. The DCS centralizes the handling."

⬇️ MAPPING

EBENE 2 (Technisch - Test Evaluation):
───────────────────────────────────────
Test ID: 73573774
Use Case: "Registration Data Collectors & Data Isolation"
Precondition: 
  - Clamp S off (Vehicle power off)
  - Bus sleep (Network inactive)
  - DCS not initialized
Action:
  - Send GCM Log: clamp S on
  - Trigger UDC initialization
Expected Result:
  - UDC initialized successfully
  - BPN (GCM) and KSS (kECU) handshake completed
Test Environment: Test Bench
Timeout: 10 seconds

⬇️ VALIDIERUNG

EBENE 3 (Log-Validierung - Serial2):
────────────────────────────────────
Expected Log Patterns (aus Erfolgs-Logs):
  1. LOG_INFO: "udc-control-manager:SomeIpCommunicatorControlPlane::Successfully connected to sommrd"
  2. LOG_INFO: "setServiceHandles: Service instance with Instance ID=1 has appeared"
  3. LOG_INFO: "agentAppeared: agent with instance id=SomeIp-1 appeared"
  4. LOG_DEBUG: "Subscription successful for AuditEventLog"
  5. LOG_DEBUG: "Subscription successful for CollectorReady"
  6. LOG_VERBOSE: "collectorReady: AgentId=..."
  
Timestamps (müssen in dieser Reihenfolge kommen):
  - T0: Connection (baseline)
  - T0+5ms-10ms: Service Discovery
  - T0+90ms-150ms: All Subscriptions
  - T0+4.9s: CollectorReady
  - T0+5.1s: Configuration Delivery

Fail Conditions:
  - Wenn LOG_INFO "Successfully connected" nicht kommt → FC_001
  - Wenn Subscriptions nicht alle abgeschlossen → FC_002
  - Wenn CollectorReady nach >10s → FC_003 (Timeout)
```

---

### **Schritt 3: JSON-Struktur (Test Execution)**

```json
{
  "id": "udc_001",
  "source_tracker_id": "73573774",
  "name": "UDC Initialization with SomeIP Connection",
  "description": "Test centralized handling of conditions via SomeIP",
  "category": "initialization",
  "priority": "high",
  
  "preconditions": {
    "clamp_s": "OFF",
    "bus_state": "sleep",
    "udc_state": "not_initialized",
    "required_modules": ["SomeIpCommunicatorControlPlane", "AgentRegistry"]
  },
  
  "steps": [
    {
      "step_id": "step_1",
      "name": "Trigger UDC Initialization",
      "action": "Set clamp S to ON",
      "timeout_seconds": 5,
      "expected": [
        {
          "type": "log_contains",
          "pattern": "Successfully connected to sommrd",
          "log_level": "LOG_INFO",
          "module": "udc-control-manager:SomeIpCommunicatorControlPlane",
          "max_wait_ms": 1000
        }
      ],
      "fail_condition": "No connection message found"
    },
    {
      "step_id": "step_2",
      "name": "Verify Service Discovery",
      "timeout_seconds": 2,
      "expected": [
        {
          "type": "log_contains",
          "pattern": "Service instance with Instance ID=1 has appeared",
          "log_level": "LOG_INFO",
          "min_wait_ms": 5,
          "max_wait_ms": 50
        },
        {
          "type": "log_contains",
          "pattern": "agent with instance id=SomeIp-1 appeared",
          "log_level": "LOG_INFO"
        }
      ],
      "fail_condition": "Service not discovered"
    },
    {
      "step_id": "step_3",
      "name": "Verify Event Subscriptions",
      "timeout_seconds": 3,
      "expected": [
        {
          "type": "log_count",
          "pattern": "Subscription successful",
          "min": 6,
          "max": 10,
          "log_level": "LOG_DEBUG"
        },
        {
          "type": "log_contains",
          "pattern": "AuditEventLog",
          "log_level": "LOG_DEBUG"
        },
        {
          "type": "log_contains",
          "pattern": "CollectorReady",
          "log_level": "LOG_DEBUG"
        }
      ],
      "fail_condition": "Not all subscriptions completed"
    },
    {
      "step_id": "step_4",
      "name": "Verify Collector Ready",
      "timeout_seconds": 6,
      "expected": [
        {
          "type": "log_contains",
          "pattern": "collectorReady: AgentId=",
          "log_level": "LOG_VERBOSE",
          "min_wait_ms": 4900,
          "max_wait_ms": 5500
        },
        {
          "type": "log_contains",
          "pattern": "agentVersion=1.0.0",
          "log_level": "LOG_VERBOSE"
        }
      ],
      "fail_condition": "Collector not ready within timeout"
    },
    {
      "step_id": "step_5",
      "name": "Verify Configuration Delivery",
      "timeout_seconds": 2,
      "expected": [
        {
          "type": "log_contains",
          "pattern": "Configuration delivery successful",
          "log_level": "LOG_INFO",
          "min_wait_ms": 5000,
          "max_wait_ms": 5500
        },
        {
          "type": "log_contains",
          "pattern": "Result code: 0",
          "log_level": "LOG_INFO"
        }
      ],
      "fail_condition": "Configuration delivery failed"
    }
  ],
  
  "postconditions": {
    "udc_state": "initialized",
    "someip_connected": true,
    "all_subscriptions_active": true,
    "cleanup": "Bring system back to sleep state"
  },
  
  "fail_conditions": [
    {
      "id": "fc_001",
      "name": "Connection Failed",
      "trigger": "step_1 timeout",
      "action": "Abort test, log connection error"
    },
    {
      "id": "fc_002",
      "name": "Service Discovery Failed",
      "trigger": "step_2 condition not met",
      "action": "Abort test, investigate service availability"
    },
    {
      "id": "fc_003",
      "name": "Subscriptions Failed",
      "trigger": "step_3 count < 6",
      "action": "Abort test, check event subscription mechanism"
    },
    {
      "id": "fc_004",
      "name": "Collector Ready Timeout",
      "trigger": "step_4 timeout > 5.5s",
      "action": "Mark as degraded performance, continue if connected"
    }
  ],
  
  "expected_duration_seconds": 15,
  "tags": ["initialization", "someip", "critical", "connection"]
}
```

---

## Zusammenhang Visualisiert

```
EBENE 1: Fachliche Anforderungen
┌─────────────────────────────────────────────────┐
│ 731 Tracker Test Cases                          │
│ (Business Requirements)                         │
│ ❌ Zu viele für manuelle Tests                  │
│ ❌ Zu unstrukturiert für Automation             │
└─────────────────────────────────────────────────┘
              ⬇️ Priorisierung
        "Welche sind WIRKLICH kritisch?"
              ⬇️
┌─────────────────────────────────────────────────┐
│ ~100-150 kritische Cases                        │
│ (Top Priority nach Business Value)              │
└─────────────────────────────────────────────────┘
              ⬇️ Mapping
      "Wie testet man das konkret?"
              ⬇️
EBENE 2: Test Evaluation
┌─────────────────────────────────────────────────┐
│ TestCase_Evaluation_v01.xlsx (~13 Beispiele)   │
│ • Precondition (Ausgangszustand)                │
│ • Action (Was machen wir)                       │
│ • Expected (Was sollen wir sehen)               │
│ ⚠️ Noch semi-strukturiert                       │
└─────────────────────────────────────────────────┘
              ⬇️ Konkretisierung
  "Welche Log-Patterns zeigen erfolgreiche Ausführung?"
              ⬇️
EBENE 3: Log-Validierung
┌─────────────────────────────────────────────────┐
│ serial2_extractlog_SomeIP.txt                   │
│ • Echte erfolgreiche Log-Sequenzen              │
│ • Definiert erwartete Patterns & Zeitfenster    │
│ • Grund-Wahrheit für Validierung                │
└─────────────────────────────────────────────────┘
              ⬇️ Automation
   "Script prüft ob Logs dem Muster entsprechen"
              ⬇️
┌─────────────────────────────────────────────────┐
│ Test Execution (run_tests.py)                   │
│ Input: JSON Test Cases                          │
│ Output: Pass/Fail + Log Report                  │
└─────────────────────────────────────────────────┘
```

---

## Praktisches Beispiel: Komplette Flow

### **Scenario: Test ID 73573774 (Registration & Data Isolation)**

**PHASE 1: Test Vorbereitung**
```
Setup:
  - Fahrzeug: Clamp S OFF, Bus sleep
  - DCS: Nicht initialisiert
  - Logs: Clear & ready
```

**PHASE 2: Test Ausführung**
```
T=0s:    Clamp S → ON (trigger initialization)
T=0-1s:  Warte auf "Successfully connected to sommrd"
T=1-2s:  Prüfe "Service instance appeared"
T=2-5s:  Prüfe 6+ "Subscription successful" Messages
T=5-10s: Prüfe "collectorReady" mit agentId
T=10-11s: Prüfe "Configuration delivery successful" (Result code: 0)
```

**PHASE 3: Validierung**
```
Prüfe ob ALLE diese Log-Patterns in der richtigen Reihenfolge:
  ✓ Connection Message (T+0-1s)
  ✓ Service Discovery Messages (T+1-2s)
  ✓ 6+ Subscription Messages (T+2-5s)
  ✓ CollectorReady Message (T+5-10s)
  ✓ Configuration Delivery Message (T+10-11s)
  ✓ Keine ERROR/FATAL logs dazwischen

Result:
  → PASS: Alle Patterns gefunden in richtiger Reihenfolge
  → FAIL: Fehlendes Pattern oder falsche Reihenfolge
```

**PHASE 4: Report**
```
Test: udc_001
Status: ✓ PASSED
Duration: 11.2s
Logs Checked: 45 lines
Patterns Matched: 5/5
Failure Conditions: 0
Timestamp: 2026-10-01 14:32:15
```

---

## Die 3 Fragen, die dein Framework beantwortet

### **1. WAS testen? (Ebene 1)**
→ "Test centralized handling of conditions"
→ Aus den 731 Tracker Cases

### **2. WIE testen? (Ebene 2)**
→ "Precondition: Clamp S OFF, Action: Turn Clamp S ON, Expected: See XYZ in logs"
→ Aus TestCase_Evaluation_v01 (semi-strukturiert)

### **3. WORAN erkenne ich Erfolg? (Ebene 3)**
→ "Suche nach konkreten Log-Patterns in dieser Reihenfolge"
→ Aus serial2_extractlog_SomeIP (echte Logs)

---

## Nächste konkrete Aktionen

### **Action 1: Priorisierung (Ebene 1 → Ebene 2)**
```
Input: SWC-PROD (731 Cases)
Output: Top 100 priorisiert
  - Kriterium: Business-Kritikalität
  - Format: CSV mit ID + Priority + Mapping zu Eval-Case
  
Beispiel:
ID      | Priority | Test Evaluation Case | Reason
73573774| HIGH     | Registration-UC-01   | Critical for startup
73573197| HIGH     | Registration-UC-02   | Baseline requirement
73573331| LOW      | SKIP                 | "can be deleted"
```

### **Action 2: Test Evaluation Strukturieren (Ebene 2 → JSON)**
```
Input: TestCase_Evaluation_v01.xlsx
Output: JSON pro Test Case (wie odc_001.json Template)
  - Konkrete Log-Patterns aus serial2_logs extrahieren
  - Timeouts setzen (aus erfolgreich-log-timing ableiten)
  - Fail Conditions definieren
  
Ergebnis: ~100 JSON files in config/test_cases/
```

### **Action 3: Log-Katalog bauen (Ebene 3)**
```
Input: serial2_extractlog_SomeIP.txt (+ weitere Logs sammeln)
Output: Pattern-Katalog pro Use Case
  Format:
  {
    "use_case": "SomeIP Registration",
    "expected_patterns": [
      "Successfully connected to sommrd",
      "Service instance with Instance ID=1 has appeared",
      ...
    ],
    "timeline": {
      "connection": "0-1000ms",
      "discovery": "1000-2000ms",
      "subscriptions": "2000-5000ms"
    }
  }
```

---

## Zusammenfassung

| Aspekt | Ebene 1 | Ebene 2 | Ebene 3 |
|--------|---------|---------|---------|
| **Quelle** | Tracker (731) | Evaluation (~13) | Echte Logs |
| **Autor** | BA / Product Owner | Test Engineer | System Execution |
| **Format** | Text + Tabellen | Semi-strukturiert | Strukturierte Logs |
| **Zweck** | WAS testen | WIE testen | WORAN erkenne ich Erfolg |
| **Status** | ✅ Vorhanden | ⚠️ Teile vorhanden | ✅ Vorhanden |
| **Next Step** | Priorisieren | In JSON umwandeln | In Pattern-Katalog verfassen |

Dieses 3-Ebenen-Modell ermöglicht dir:
- ✅ Skalierbarkeit (731 → 100 → automation-ready)
- ✅ Nachvollziehbarkeit (Tracker-ID → Test → Log)
- ✅ Wartbarkeit (Jede Ebene hat klare Verantwortung)
- ✅ Automation (Ebene 3 → Machine-readable Validation)
