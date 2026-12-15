# Testkonzept – Automatisierte Validierung von UDC-Testfällen mittels Serial2 Logs

## 1. Zweck

Ziel ist die Entwicklung eines automatisierten Test- und Validierungsframeworks, das die erfolgreiche Ausführung von UDC- und verwandten Fahrzeugfunktionen anhand von Serial2-Logdateien nachweist.

Die Lösung soll bestehende Testfälle aus Codebeamer nutzen, automatisiert ausführen und die Ergebnisse wieder nach Codebeamer zurückmelden. Die detaillierten Nachweise (Evidence) werden außerhalb von Codebeamer in einem Git Repository abgelegt.

---

# 2. Motivation

Aktuell erfolgt die Auswertung vieler Testfälle manuell durch:

- Öffnen von Serial2
- Filtern von Logs
- Suchen nach erwarteten Ereignissen
- Manuelle Dokumentation des Ergebnisses

Dieser Prozess ist:

- zeitaufwendig
- fehleranfällig
- schwer reproduzierbar
- schlecht skalierbar

Eine automatisierte Auswertung ermöglicht:

- höhere Testabdeckung
- schnellere Regressionstests
- objektive Bewertung
- vollständige Traceability

---

# 3. Zielarchitektur

```text
+----------------+
|  Codebeamer    |
+----------------+
        |
        | REST API
        v

+----------------+
| Test Exporter  |
+----------------+
        |
        v

+----------------+
| JSON Testcases |
+----------------+
        |
        v

+----------------+
| Git Repository |
+----------------+
        |
        v

+----------------------+
| Test Automation      |
| (Vehicle/Test Bench) |
+----------------------+
        |
        v

+----------------+
| Serial2 Logs   |
| (*.s2db)       |
+----------*-----+
        |
       *v

+----------------+
| Validator *    |
+*---------------+
        |
       *+---- HTML Report
        |
      * +---- JSON Result
        |
     *  +---- Evidence

        |
      * v

+----------------+
| Codebeame* API |
+----------------+
        *
        v

 PASS / FAIL
```

---
*# 4. Systemübersicht

## CodeBeamer

Single-Source of Truth für:

- Anforderun*en
- Testfälle
- Test Runs
- TesteEgebnisse

## Git Repository

Speicherung von:

- exportierten Testfällen
- ValidatorCode
- Reports
- Evidences
- Konfigurationen

## Validator

Verantwortlich für:

- Analyse der Serial2 Logs
- Vergleich Ist/Soll
- Ergebnisbewertung
- Erstellung von Reports
*##*Test Bench

Verantwortlich für:

* Testausführung
- Fahrzeugbedienung
- Triggern der Testschritte
- Erzeugen der Logdateien

*--

# 5. Testfallformat

Als Austauschformat wird JSON verwendet.

Be*spiel:

```json
{
  "*estCaseId": "TC-UDC-001",
* "*itle": "UDC starts after ignition *N",

  "requirements": [
    "REQ-*2345"
  ],

  "preconditions": [
 *  "Vehicle powered off"
  ],

  "actions": [
    {
      "*tep": 1,
      "description": "Ignition ON"
    }
* ],

  "validation": {
    "expectedLogs": [
      "UDC initializatio* started",
      "UDC initializati*n completed",
      "Campaign acti*ated"
    ],

    "forbiddenLogs":*[
      "ERROR",
      "FATAL"
   *],

    "ordered": true,

    "*imeoutSeconds": 30*  }
}
```

---

# 6. Testdurchführung

## Schritt 1 – Testfall Export
Die Testfälle werden über die Codebeamer API exportiert.

```text
Codebeamer
 *  ↓
JSON
```

## Schritt 2 – Testausführung

Die Testautomatisierung startet den Test.

Beispiele:

- Vehicle Test
- HIL Test
- MOD Test Bench
- Simulation

## Schritt 3 – Log-Erfassung

Während der Ausführung werden Serial2 Sessions erzeugt.

*``text
session.s2db
```

## Schritt 4 – Validierung

Nach Testende analysiert der Validator die Logdateien

---

# 7. Validierungsregeln

##*7.1 Existenzprüfung

Prüfung, ob ein erwarteter Logeintrag vorhanden ist.

Beispiel:

```text
Campaign activated
```

Ergebnis:

```text
Vorhanden -> PASS

Nicht vorhanden -> FAIL
```

---

## 7.2 Sequenzprüfung

Prüfung einer definierten Reihenfolge.

Beispiel:

```text
UDC initialization started

↓

UDC initialization completed

↓

Campaign activated
```

Abweichungen führen zu:

```text
FAIL
```

---

## 7.3 Fehlerprüfung

Prüfung auf unerwartete Fehlermeldungen.

Beispiel:

```text
ERROR

FATAL

EXCEPTION
```

Wird einer dieser Einträge gefunden:

```text
FAIL
```

---

## 7.4 Zeitprüfung

Prüfung zeitlicher Anforderungen.

Beispiel:

```json
"timeoutSeconds": 30
```

Prüfung:

```text
Ignition ON

↓

Campaign activated

≤ 30 Sekunden
```

---

# 8. Ergebnisbewertung

## PASS

Alle Anforderungen erfüllt.

## FAIL

Mindestens eine Anforderung verletzt.

Mögliche Ursachen:

- fehlender Logeintrag
- falsche Sequenz
- Zeitüberschreitung
- Fehlerlog gefunden

---

# 9. Ergebnisformat

```json
{
  "testCaseId": "TC-UDC-001",

  "result": "PASS",

  "executionDate": "2026-09-28T13:20:00Z",

  "details": [
    {
      "validation": "UDC initialization started",
      "status": "PASSED"
    }
  ]
}
```

---

# 10. Reporting

## HTML Report

Für menschliche Auswertung.

Inhalt:

- Testfall
- Ergebnis
- Zeitstempel
- gefundene Evidenz
- Fehlermeldungen
- Referenz auf Logdatei

## JSON Report

Für weitere Automatisierung.

Verwendung:

- Dashboards
- Codebeamer Import

---

# 11. Rückmeldung an Codebeamer

Nach Abschluss eines Testlaufs werden die Ergebnisse über die Codebeamer API zurückgeschrieben.

Importiert werden:

- Test Run ID
- Test Case ID
- PASS / FAIL
- Link auf die Evidence

Beispiel:

```text
TC-UDC-001

PASS

Evidence:
reports/TR-2026-001/TC-UDC-001.html
```

Die eigentlichen Logdateien verbleiben im Repository.

---

# 12. Repository-Struktur

```text
udc-test-automation
│
├── testcases/
│   ├── TC-UDC-001.json
│   ├── TC-UDC-002.json
│
├── validator/
│   ├── serial2_parser.py
│   ├── validation_engine.py
│
├── execution/
│   ├── runner.py
│
├── logs/
│   ├── *.s2db
│
├── reports/
│   ├── report.html
│   ├── report.json
│
└── evidence/
```

---

# 13. Roadmap
 
## Phase 1 – Serial2 Analyse
 
Ziel dieser Phase ist die Entwicklung eines Python-basierten Frameworks zur Analyse von Serial2-Logdateien.
 
Umfang:
 
- Einlesen von *.s2db Dateien
- Analyse der Daten*ankstruktur
- Extraktion von Logeinträgen
- Filterung relevanter Logs
- Bereitstellung einer Python API für spätere Validatoren
 
Ergebnis:
 
```text
Serial2 Parser Library
```
 
---
 
## Phase 2 – Test Action Framework
 
Ziel dieser Phase ist die Entwicklung einer generischen Aktionsschicht zur Ausführung automatisierter Testschritte.
 
Unterstützte Schnittstellen:
 
- CANoe
- DCOM API
- Consent API
- Fastlane API
- Bulk API
- OneInfotainment ADB
- Mobile Device ADB
 
Beispiel:
 
```json
{
"actions": [
{
"type": "consent",
"operation": "set",
"value": true
}
]
}
```
 
Ergebnis:
 
```text
Test Action Engine
```
 
welche Testschritte unabhängig von der Zieltechnologie ausführen kann.
 
---
 
## Phase 3 – Codebeamer Integration
 
Ziel dieser Phase ist die Integration des Testmanagements.
 
Umfang:
 
- Export von Testfällen über die Codebeamer API
- Transformation nach JSON
- Versionsverwaltung im Git Repository
- Synchronisation zwischen Codebeamer und Test Repository
 
Ergebnis:
 
```text
Codebeamer
↓
JSON
↓
Git Repository
```
 
---
 
## Phase 4 – MVP Test Validator
 
Ziel dieser Phase ist die Entwicklung eines ersten produktiv nutzbaren Validators.
 
Umfang:
 
- Regex-basierte Logsuche
- Sequenzvalidierung
- Zeitvalidierung
- Zustandsmaschinenprüfung
- PASS/FAIL Bewertung
- HTML Report
- JSON Report
- Ergebnisimport nach Codebeamer
 
Beispiel:
 
```json
{
"validation": {
"expectedLogs": [
"Campaign activated"
],
"ordered": true,
"timeoutSeconds": 30
}
}
```
 
Ergebnis:
 
```text
PASS / FAIL
```
 
inklusive automatisierter Rückmeldung nach Codebeamer.
 
---
 
## Phase 5 – End-to-End UDC/UDE Validation
 
Ziel dieser Phase ist die domänenübergreifende Validierung kompletter Datenflüsse.
 
Unterstützte Datenquellen:
 
- Serial2
- Backend Logs
- REST APIs
- Databricks
- Cloud Monitoring
 
Beispiel:
 
```text
Vehicle
↓
UDC
↓
Fastlane
↓
Backend
↓
Data Analytics
```
 
Der Validator überprüft den vollständigen Verarbeitungsweg und liefert eine End-to-End Bewertung der Funktion.
 
Ergebnis:
 
- Vehicle-to-Cloud Validierung
- UDC/UDE End-to-End Nachweis
- Automatisierte Regressionstests
- Erweiterte Traceability

---

# 14. Traceability

Die Lösung unterstützt eine durchgängige Nachvollziehbarkeit:

```text
Requirement
      ↓
Test Case
      ↓
JSON Export
      ↓
Test Execution
      ↓
Serial2 Validation
      ↓
Evidence
      ↓
Codebeamer Result
```

Diese Struktur unterstützt automatisierte Regressionstests sowie ASPICE-konforme Nachweisführung.

---

# 15. Erwarteter Nutzen

Die Lösung ermöglicht:

- Vollautomatische Testvalidierung
- Reduzierung manueller Aufwände
- Wiederholbare Regressionstests
- Nachvollziehbare Evidenz
- Direkte Integration in Codebeamer
- Skalierbare UDC- und UDE-Testautomatisierung
- Vollständige Traceability zwischen Requirement, Testfall, Testausführung und Testergebnis