# UDC Testkonzept – Fahrzeug

## 1. Zweck

Dieses Dokument beschreibt das Testkonzept für die manuelle Durchführung von UDC-Testfällen im Fahrzeug. Die Bedienung des Fahrzeugs, die Herstellung der Vorbedingungen und die Ausführung der Testschritte erfolgen durch einen Tester.

Das UDC Test Validation Framework unterstützt den Tester bei der schnellen und einheitlichen Auswertung der während der Testdurchführung erzeugten Evidenz. Es führt keine Fahrzeugaktionen aus, sondern liest insbesondere Serial2-Logs und zukünftig weitere verfügbare Evidenzquellen, wendet definierte Validierungsregeln an und stellt eine nachvollziehbare Ergebnisempfehlung mit den zugehörigen Nachweisen bereit.

## 2. Abgrenzung zum Prüfplatztest

Im Gegensatz zum automatisierten Prüfplatztest bleibt die Testausführung im Fahrzeug grundsätzlich manuell. Der Tester ist für die korrekte Durchführung des Testfalls und die Bewertung der tatsächlich beobachtbaren Fahrzeugreaktion verantwortlich.

Automatisiert beziehungsweise toolgestützt erfolgen ausschließlich:

- das Einlesen der erzeugten Evidenzquellen,
- das Filtern relevanter Informationen,
- die Suche nach erwarteten oder unerwarteten Ereignissen,
- die Prüfung von Ereignisreihenfolgen und Zeitbedingungen,
- die Aufbereitung der Evidenz,
- die Erstellung einer PASS-/FAIL-Empfehlung,
- die Erstellung eines reproduzierbaren Ergebnisberichts.

Das Validation Framework ersetzt damit nicht den Tester, sondern reduziert den manuellen Analyseaufwand und unterstützt eine schnellere, konsistentere Testbewertung.

## 3. Motivation

Bei Fahrzeugtests müssen Testschritte unter realen Fahrzeugbedingungen durchgeführt werden. Dazu gehören beispielsweise die Bedienung der Zündung, Änderungen von Fahrzeugeinstellungen, die Herstellung definierter Fahrzeugzustände sowie die Beobachtung der Fahrzeugreaktion.

Die anschließende Auswertung kann jedoch zeitaufwendig sein, wenn der Tester:

- Serial2-Sessions manuell öffnen muss,
- nach unterschiedlichen Meldungen suchen muss,
- Ereignisse zeitlich zuordnen muss,
- Soll- und Ist-Verhalten manuell vergleichen muss,
- Evidenzen manuell zusammentragen muss,
- Ergebnisse separat dokumentieren muss.

Das Validation Framework unterstützt diesen Arbeitsschritt durch eine standardisierte und wiederholbare Analyse der verfügbaren Testevidenz.

## 4. Grundprinzip

```text
Testfall und Vorbedingungen
            ↓
Manuelle Vorbereitung durch den Tester
            ↓
Manuelle Testdurchführung im Fahrzeug
            ↓
Erzeugung der Testevidenz
            ↓
UDC Test Validation Framework
            ↓
Automatisierte Evidenzanalyse
            ↓
Ergebnisempfehlung und Report
            ↓
Finale Bewertung durch den Tester
```

Der Tester behält während des gesamten Ablaufs die Verantwortung für die Testdurchführung und das finale Testergebnis. Das Framework liefert eine technische Auswertung als Entscheidungshilfe.

## 5. Rollen und Verantwortlichkeiten

### 5.1 Tester

Der Tester ist verantwortlich für:

- Auswahl des auszuführenden Testfalls,
- Prüfung der Testvoraussetzungen,
- Herstellung des definierten Fahrzeugzustands,
- manuelle Ausführung der Testschritte,
- Kennzeichnung von Start und Ende der Testausführung,
- Erfassung relevanter manueller Beobachtungen,
- Zuordnung der erzeugten Evidenz zum Testfall,
- Prüfung der vom Framework bereitgestellten Auswertung,
- finale Bewertung des Testfalls,
- Dokumentation von Abweichungen und Besonderheiten.

### 5.2 Validation Framework

Das Validation Framework ist verantwortlich für:

- Einlesen der zugeordneten Evidenzquellen,
- Eingrenzung des relevanten Testzeitraums,
- Extraktion relevanter Ereignisse,
- Anwendung der im Testfall definierten Validierungsregeln,
- Erkennung fehlender oder unerwarteter Ereignisse,
- Prüfung von Sequenzen, Zeitbedingungen und Zuständen,
- Bereitstellung der gefundenen Evidenz,
- Erzeugung einer PASS-, FAIL- oder INCONCLUSIVE-Empfehlung,
- Erstellung eines maschinenlesbaren und eines menschenlesbaren Reports.

### 5.3 Testmanagement

Das Testmanagementsystem, beispielsweise Codebeamer, dient als führende Quelle für:

- Anforderungen,
- Testfälle,
- Test Runs,
- Teststatus,
- Referenzen auf Testevidenz und Reports.

Die finale Rückmeldung eines Ergebnisses kann zunächst manuell und in einer späteren Ausbaustufe über eine Schnittstelle erfolgen.

## 6. Systemübersicht

```text
+-----------------------+
| Testmanagement        |
| Testfall / Test Run   |
+-----------+-----------+
            |
            v
+-----------------------+
| Tester                |
| manuelle Vorbereitung |
| und Durchführung      |
+-----------+-----------+
            |
            v
+-----------------------+
| Fahrzeug              |
| UDC / Umfeld    |
+-----------+-----------+
            |
            v
+-----------------------+
| Evidenzquellen        |
| Serial2 / Backend API |
| weitere Quellen       |
+-----------+-----------+
            |
            v
+-----------------------+
| Validation Framework  |
+-----------+-----------+
            |
            +------> HTML-/Markdown-Report
            +------> JSON-Ergebnis
            +------> Evidenzreferenzen
            |
            v
+-----------------------+
| Tester                |
| finale Bewertung      |
+-----------+-----------+
            |
            v
+-----------------------+
| Testmanagement        |
| PASS / FAIL / BLOCKED |
+-----------------------+
```

## 7. Voraussetzungen für den Fahrzeugtest

Vor Beginn der Testdurchführung müssen die im jeweiligen Testfall beschriebenen Voraussetzungen geprüft werden. Dazu können gehören:

- eindeutig identifiziertes Testfahrzeug,
- definierter Fahrzeug- und Softwarestand,
- betriebsbereite Diagnose- und Logging-Umgebung,
- aktive Serial2-Aufzeichnung,
- erforderliche Backend- oder Mobilfunkverbindung,
- definierter Consent- und Privacy-Zustand,
- erforderliche Kampagne, Order oder Konfiguration,
- ausreichende Energieversorgung des Fahrzeugs,
- dokumentierter Ausgangszustand,
- eindeutige Testfall- und Test-Run-Referenz.

Nicht erfüllte Voraussetzungen müssen vor der Ausführung dokumentiert werden. Kann dadurch keine belastbare Bewertung erfolgen, ist das Ergebnis als `BLOCKED` oder `INCONCLUSIVE` zu behandeln.

## 8. Testfallstruktur

Für die toolgestützte Validierung soll jeder Fahrzeugtestfall mindestens folgende Informationen enthalten:

```json
{
  "test_id": "TC-UDC-VEH-001",
  "title": "UDC activation after ignition ON",
  "execution_mode": "manual_vehicle",
  "requirements": [
    "REQ-12345"
  ],
  "preconditions": [
    "Vehicle is in the defined initial state",
    "Serial2 recording is active",
    "Required campaign is available"
  ],
  "actions": [
    {
      "step": 1,
      "type": "manual",
      "description": "Switch ignition ON"
    },
    {
      "step": 2,
      "type": "manual",
      "description": "Wait until the vehicle system is initialized"
    }
  ],
  "manual_observations": [
    "No unexpected warning is displayed in the vehicle"
  ],
  "validation": {
    "sources": [
      "serial2"
    ],
    "expected_events": [
      "UDCInitializationStarted",
      "UDCInitializationCompleted",
      "CampaignActivated"
    ],
    "forbidden_events": [
      "FatalError"
    ],
    "ordered": true,
    "timeout_seconds": 30
  }
}
```

Die Aktionsbeschreibungen dienen als Arbeitsanweisung für den Tester. Sie werden beim Fahrzeugtest nicht automatisch durch das Action Framework ausgeführt.

## 9. Testdurchführung

### 9.1 Testfall auswählen

Der Tester wählt den vorgesehenen Testfall und den zugehörigen Test Run im Testmanagementsystem aus. Testfall-ID, Test-Run-ID und Fahrzeugreferenz müssen eindeutig dokumentiert sein.

### 9.2 Vorbedingungen prüfen

Der Tester prüft alle fachlichen und technischen Vorbedingungen. Abweichungen werden vor Testbeginn dokumentiert.

### 9.3 Evidenzerfassung starten

Vor dem ersten Testschritt startet beziehungsweise prüft der Tester die erforderliche Aufzeichnung. Der Startzeitpunkt soll nachvollziehbar sein, damit das Framework den relevanten Analysezeitraum bestimmen kann.

### 9.4 Testschritte manuell durchführen

Der Tester führt die beschriebenen Schritte in der vorgesehenen Reihenfolge im Fahrzeug aus. Dazu können beispielsweise gehören:

- Zündung ein- oder ausschalten,
- Fahrzeug verriegeln oder entriegeln,
- Consent- oder Privacy-Einstellungen bedienen,
- eine Fahrt oder einen Fahrzeugzustand herstellen,
- eine Funktion über HMI oder Infotainment auslösen,
- auf eine definierte Systemreaktion warten.

Während der Durchführung dokumentiert der Tester relevante Beobachtungen und Abweichungen.

### 9.5 Evidenzerfassung beenden

Nach Abschluss der Testschritte beendet der Tester die Aufzeichnung beziehungsweise kennzeichnet das Ende des relevanten Testzeitraums. Die erzeugten Dateien und Referenzen werden dem Test Run zugeordnet.

### 9.6 Validierung starten

Der Tester übergibt dem Validation Framework:

- die Testfalldefinition,
- die relevanten Evidenzquellen,
- den Analysezeitraum oder geeignete Start- und Endmarker,
- verfügbare Kontextinformationen zur Ausführung.

Das Framework analysiert die Evidenz und erzeugt eine Ergebnisempfehlung.

### 9.7 Ergebnis prüfen und freigeben

Der Tester prüft:

- ob die richtige Evidenz analysiert wurde,
- ob der ausgewertete Zeitraum korrekt ist,
- ob die gefundenen Ereignisse zum Testablauf gehören,
- ob manuelle Beobachtungen und technische Evidenz übereinstimmen,
- ob Einschränkungen oder Analysefehler vorliegen.

Erst danach vergibt der Tester das finale Testergebnis.

## 10. Unterstützte Evidenzquellen

### 10.1 Serial2 Logs

Serial2 ist die primäre UDC-nahe Evidenzquelle im Fahrzeugtest. Die Daten werden ausschließlich lesend verarbeitet.

Typische Inhalte sind:

- UDC-Statusmeldungen,
- Initialisierungsereignisse,
- Vehicle-Ereignisse,
- Consent-Änderungen,
- Trigger-Verarbeitung,
- Upload-Ereignisse,
- Warnungen und Fehlermeldungen.

### 10.2 Backend APIs

Sofern für den Test verfügbar, können Backendinformationen ergänzend gelesen werden. Beispiele sind:

- Campaign Status,
- Order Status,
- Fastlane Status,
- Bulk Upload Status,
- Consent Information,
- Backend Monitoring Information.

Backendinformationen ersetzen nicht die fahrzeugseitige Evidenz, sondern ergänzen die Bewertung eines Ende-zu-Ende-Verhaltens.

### 10.3 Manuelle Beobachtungen

Nicht jedes erwartete Verhalten ist vollständig über technische Logs nachweisbar. Sichtbare Anzeigen, Bedienreaktionen oder physische Fahrzeugzustände werden deshalb vom Tester dokumentiert.

Manuelle Beobachtungen müssen getrennt von automatisch ausgewerteter Evidenz ausgewiesen werden.

### 10.4 Zukünftige Evidenzquellen

Das Adapterkonzept kann zukünftig um weitere lesende Quellen erweitert werden, beispielsweise:

- Sysmon,
- REST Services,
- Cloud Monitoring,
- Databricks,
- weitere Diagnose- oder Trace-Quellen.

## 11. Validierungsregeln

### 11.1 Existenzprüfung

Prüft, ob ein erwartetes Ereignis im relevanten Testzeitraum vorhanden ist.

```json
{
  "type": "exists",
  "event": "CampaignActivated"
}
```

### 11.2 Abwesenheitsprüfung

Prüft, ob ein unerwartetes oder unzulässiges Ereignis nicht auftritt.

```json
{
  "type": "not_exists",
  "event": "FatalError"
}
```

### 11.3 Sequenzprüfung

Prüft, ob Ereignisse in der erwarteten Reihenfolge auftreten.

```text
UDCInitializationStarted
            ↓
UDCInitializationCompleted
            ↓
CampaignActivated
```

### 11.4 Zeitprüfung

Prüft, ob ein erwartetes Ereignis innerhalb einer definierten Zeit nach einem Referenzereignis auftritt.

```text
IgnitionOn
     ↓
CampaignActivated
innerhalb des definierten Zeitlimits
```

### 11.5 Zustandsprüfung

Prüft, ob das System die erwarteten Zustandsübergänge durchläuft.

```text
IDLE
  ↓
INITIALIZING
  ↓
ACTIVE
  ↓
UPLOADING
```

### 11.6 Quellenübergreifende Prüfung

Prüft zusammengehörige Ereignisse aus mehreren Evidenzquellen. Dabei müssen Zeitbezug, Korrelationsmerkmale und fachliche Zuordnung eindeutig definiert sein.

```text
Serial2: UploadStarted
            ↓
Backend: UploadReceived
            ↓
Backend: ProcessingCompleted
```

## 12. Ergebnisbewertung

### 12.1 Framework-Ergebnis

Das Framework kann folgende Ergebnisempfehlungen liefern:

- `PASS`: Alle automatisierten Validierungsregeln wurden erfüllt.
- `FAIL`: Mindestens eine automatisierte Validierungsregel wurde verletzt.
- `INCONCLUSIVE`: Die verfügbare Evidenz reicht für eine eindeutige Bewertung nicht aus.
- `ERROR`: Die Analyse konnte aufgrund eines technischen Fehlers nicht korrekt durchgeführt werden.

### 12.2 Finales Testergebnis

Das finale Ergebnis wird durch den Tester festgelegt:

- `PASS`: Sollverhalten, technische Evidenz und erforderliche manuelle Beobachtungen stimmen überein.
- `FAIL`: Mindestens ein erwartetes Verhalten wurde nicht erfüllt oder ein unzulässiges Verhalten trat auf.
- `BLOCKED`: Der Test konnte wegen nicht erfüllter Voraussetzungen oder äußerer Einschränkungen nicht ordnungsgemäß durchgeführt werden.
- `INCONCLUSIVE`: Die Durchführung fand statt, die vorhandene Evidenz erlaubt jedoch keine belastbare Bewertung.

Eine PASS-Empfehlung des Frameworks führt nicht automatisch zu einem finalen PASS. Der Tester muss auch die korrekte Durchführung und die manuellen Beobachtungen berücksichtigen.

## 13. Ergebnisformat

```json
{
  "test_id": "TC-UDC-VEH-001",
  "test_run_id": "TR-VEH-2026-001",
  "execution_mode": "manual_vehicle",
  "test_result": "PASS",
  "final_result": "PASS",
  "validated_sources": [
    "serial2"
  ],
  "validation_details": [
    {
      "rule": "CampaignActivated exists",
      "status": "PASSED",
      "evidence": "serial2://session.s2db/entry/4711"
    }
  ],
  "manual_observations": [
    {
      "observation": "No unexpected warning displayed",
      "status": "CONFIRMED_BY_TESTER"
    }
  ],
  "limitations": [],
  "tester_comment": "Test executed according to the defined steps."
}
```

Feldnamen werden einheitlich in snake_case geschrieben. `test_result` ist die Empfehlung des Frameworks (12.1), `final_result` das finale Ergebnis (12.2). Zur Umsetzung siehe `0110_Manual_Vehicle_Validation.md` §2.

## 14. Reporting und Evidence

Der Report soll mindestens enthalten:

- Testfall-ID und Test-Run-ID,
- Fahrzeugreferenz,
- Software- und Konfigurationsstand, soweit verfügbar,
- Zeitpunkt beziehungsweise Analysezeitraum,
- ausgeführte manuelle Testschritte,
- dokumentierte manuelle Beobachtungen,
- verwendete Evidenzquellen,
- angewendete Validierungsregeln,
- gefundene Ereignisse mit Zeitstempeln,
- fehlende oder unerwartete Ereignisse,
- Framework-Ergebnisempfehlung,
- finale Bewertung des Testers,
- Kommentare, Einschränkungen und Abweichungen,
- Referenzen auf Logs und weitere Evidence.

Die Rohdaten sollen nicht unnötig dupliziert werden. Der Report enthält nachvollziehbare Referenzen auf die zugehörige Evidenz.

## 15. Rückmeldung an Codebeamer

Nach Abschluss der Bewertung werden mindestens folgende Informationen dem zugehörigen Test Run zugeordnet:

- Test Case ID,
- Test Run ID,
- finales Testergebnis,
- Testerkommentar,
- Referenz auf den Validierungsreport,
- Referenz auf die Evidence,
- dokumentierte Abweichungen oder Defects.

In einer ersten Ausbaustufe kann die Rückmeldung manuell erfolgen. Eine spätere Integration kann die Übertragung standardisierter Ergebnisse unterstützen. Die finale fachliche Freigabe bleibt beim Tester.

## 16. Ablage und Repository-Struktur

```text
udc-testing-framework/
│
├── testcases/
│   └── vehicle/
│       ├── TC-UDC-VEH-001.json
│       └── TC-UDC-VEH-002.json
│
├── validation/
│   ├── adapters/
│   │   ├── serial2_adapter.py
│   │   └── backend_adapter.py
│   ├── rules/
│   └── validation_engine.py
│
├── executions/
│   └── TR-VEH-2026-001/
│       ├── execution_context.json
│       ├── manual_observations.json
│       └── result.json
│
├── logs/
│   └── vehicle/
│       └── session.s2db
│
├── reports/
│   └── TR-VEH-2026-001/
│       ├── report.html
│       └── report.json
│
└── evidence/
    └── TR-VEH-2026-001/
```

Die endgültige Ablagestruktur muss die im Projekt geltenden Vorgaben für Datenschutz, Zugriffsschutz, Aufbewahrung und Repository-Nutzung berücksichtigen.

## 17. Fehler- und Sonderfälle

### 17.1 Logging nicht aktiv

Der Test wird nicht gestartet oder als `BLOCKED` dokumentiert, wenn die erforderliche Evidenzquelle nicht verfügbar ist.

### 17.2 Unvollständige Logdatei

Das Framework kennzeichnet die Auswertung als `INCONCLUSIVE` oder `ERROR`. Der Tester entscheidet, ob eine Wiederholung erforderlich ist.

### 17.3 Falscher Analysezeitraum

Der Tester korrigiert Start- und Endzeit beziehungsweise die verwendeten Marker und startet die Auswertung erneut.

### 17.4 Mehrere Testfälle in einer Session

Die einzelnen Testausführungen müssen durch Zeitfenster, Marker oder eindeutige Korrelationsinformationen voneinander getrennt werden.

### 17.5 Widerspruch zwischen Log und Beobachtung

Technische Evidenz und manuelle Beobachtung werden getrennt dokumentiert. Das finale Ergebnis darf erst nach Analyse des Widerspruchs festgelegt werden.

### 17.6 Fahrzeug- oder Umgebungsfehler

Beeinflusst ein externer Fehler die Testdurchführung, wird dies als Einschränkung dokumentiert. Abhängig vom Einfluss wird der Test als `BLOCKED`, `INCONCLUSIVE` oder `FAIL` bewertet.

## 18. Traceability

```text
Requirement
     ↓
Test Case
     ↓
Test Run
     ↓
Manuelle Fahrzeugdurchführung
     ↓
Technische und manuelle Evidence
     ↓
Validation Framework
     ↓
Framework-Ergebnisempfehlung
     ↓
Finale Testerbewertung
     ↓
Testmanagement-Ergebnis
```

Damit bleibt nachvollziehbar:

- welche Anforderung geprüft wurde,
- welcher Testfall verwendet wurde,
- welches Fahrzeug und welcher Stand getestet wurden,
- welche Schritte der Tester ausgeführt hat,
- welche Evidenz analysiert wurde,
- welche Regeln zur Bewertung geführt haben,
- wer das finale Ergebnis festgelegt hat.

## 19. Qualitätsanforderungen an die Fahrzeugvalidierung

Die toolgestützte Validierung soll:

- reproduzierbar sein,
- dieselbe Evidenz mit denselben Regeln gleich bewerten,
- gefundene Ereignisse transparent darstellen,
- fehlende Daten klar kennzeichnen,
- technische Fehler von fachlichen Fehlern unterscheiden,
- manuelle und automatisierte Nachweise getrennt ausweisen,
- keine Fahrzeugaktionen selbstständig ausführen,
- Originalevidenz nicht verändern,
- eine eindeutige Zuordnung zu Testfall und Test Run ermöglichen.

## 20. Roadmap

### Phase 1 – Manuelle Durchführung mit Serial2-Unterstützung

- manuelle Ausführung der Fahrzeugtestfälle,
- Einlesen von Serial2-Dateien,
- Filtern relevanter Logs,
- Existenz- und Abwesenheitsprüfung,
- Report mit Evidenzstellen.

**Ergebnis:** Schnellere und nachvollziehbare Serial2-Auswertung für manuelle Fahrzeugtests.

### Phase 2 – Erweiterte Validierung

- Sequenzprüfung,
- Zeitprüfung,
- Zustandsprüfung,
- klarer Umgang mit unvollständiger Evidenz,
- standardisierte PASS-/FAIL-/INCONCLUSIVE-Empfehlung.

**Ergebnis:** Einheitliche Bewertung komplexerer UDC-Abläufe.

### Phase 3 – Testmanagement-Integration

- Übernahme standardisierter Testfalldaten,
- Zuordnung zu Test Runs,
- Bereitstellung von Ergebnis- und Evidence-Referenzen,
- Unterstützung der Rückmeldung an Codebeamer.

**Ergebnis:** Verbesserte Traceability zwischen Testfall, Durchführung, Evidenz und Ergebnis.

### Phase 4 – Erweiterung der Evidenzquellen

- lesender Zugriff auf Backend APIs,
- quellenübergreifende Korrelation,
- Unterstützung weiterer Adapter,
- Ende-zu-Ende-Auswertung von Fahrzeug bis Backend.

**Ergebnis:** Erweiterte UDC/UDE-Validierung bei weiterhin manueller Fahrzeugbedienung.

## 21. Erwarteter Nutzen

Das Fahrzeugtestkonzept ermöglicht:

- schnellere Testauswertung trotz manueller Durchführung,
- Reduzierung wiederkehrender Such- und Filteraufwände,
- einheitliche Anwendung von Validierungsregeln,
- bessere Nachvollziehbarkeit der Testergebnisse,
- klare Trennung zwischen Durchführung und Validierung,
- Kombination technischer Evidenz mit manuellen Beobachtungen,
- verbesserte Wiederholbarkeit von Fahrzeugtests,
- durchgängige Traceability zwischen Requirement, Testfall, Test Run, Evidence und Ergebnis.

## 22. Zusammenfassung

Der UDC-Fahrzeugtest bleibt eine manuelle Testaktivität. Der Tester stellt die Voraussetzungen her, bedient das Fahrzeug, führt die definierten Schritte aus, dokumentiert Beobachtungen und verantwortet die finale Bewertung.

Das UDC Test Validation Framework unterstützt die Durchführung durch eine schnelle, standardisierte und nachvollziehbare Analyse der erzeugten Evidenz. Es automatisiert nicht die Fahrzeugbedienung, sondern beschleunigt die technische Auswertung und stellt dem Tester eine belastbare Ergebnisempfehlung mit den zugehörigen Nachweisen bereit.
