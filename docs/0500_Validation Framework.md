# 14. Validation Framework

## Ziel

Das Validation Framework ist für die Auswertung von Testevidenzen verantwortlich. Es selbst führt keine Testaktionen aus, sondern analysiert die während der Testausführung erzeugten Datenquellen und bewertet das Testergebnis anhand definierter Validierungsregeln.

Das Framework soll unabhängig von der Herkunft der Daten arbeiten und verschiedene Log- und Informationsquellen über ein einheitliches Konzept verarbeiten können.

---

## Verantwortlichkeiten

Das Validation Framework ist zuständig für:

- Einlesen von Evidenzquellen
- Filtern relevanter Informationen
- Extraktion von Ereignissen
- Anwendung von Validierungsregeln
- Ermittlung des Testergebnisses
- Bereitstellung von Evidenz für Reports

Nicht Bestandteil dieses Frameworks sind:

- Testausführung
- Testschrittsteuerung
- API-Aufrufe zur Stimulation des Systems
- CANoe-Aktionen
- ADB-Kommandos
- Backend-Aktionen

Diese Aufgaben werden durch das Action Framework übernommen.

---

## Unterstützte Datenquellen

### Serial2 Logs

Serial2 stellt die primäre Fahrzeug- und UDC-nahe Evidenzquelle dar.

Typische Inhalte:

- UDC Statusmeldungen
- RTG Ereignisse
- Consent Änderungen
- Trigger Verarbeitungen
- Upload Events
- Fehlermeldungen

Das Validation Framework verwendet Serial2 primär als Read-Only Datenquelle.

```text
Serial2 (*.s2db)
        ↓
Log Extraction
        ↓
Validation Engine
```

---

### Backend APIs

Zusätzlich können Backend-Systeme als Evidenzquelle genutzt werden.

Beispiele:

- Fastlane Status
- Bulk Upload Status
- Campaign Status
- Consent Informationen
- Order Status
- Backend Monitoring Daten

Auch hier erfolgt ausschließlich ein lesender Zugriff.

```text
Backend API
        ↓
Information Retrieval
        ↓
Validation Engine
```

---

## Validation Adapter Konzept

Jede Datenquelle wird über einen dedizierten Adapter angebunden.

Beispiel:

```text
Validation Engine
     │
     ├── Serial2 Adapter
     ├── Backend API Adapter
     ├── Sysmon Adapter
     ├── REST Adapter
     └── Future Adapters
```

Der Adapter ist verantwortlich für:

- Verbindungsaufbau
- Datenzugriff
- Transformation in ein gemeinsames Ereignismodell

---

## Gemeinsames Ereignismodell

Unabhängig von der Quelle werden Informationen in ein einheitliches Format überführt.

Beispiel:

```json
{
  "timestamp": "2026-09-30T08:21:10Z",
  "source": "serial2",
  "severity": "INFO",
  "event": "CampaignActivated"
}
```

Dadurch kann die Validation Engine Quellen unabhängig auswerten.

---

## Validierungsarten

### Log Presence Validation

Prüfung, ob ein erwartetes Ereignis vorhanden ist.

Beispiel:

```json
{
  "type": "exists",
  "event": "CampaignActivated"
}
```

---

### Log Absence Validation

Prüfung, ob ein unerwartetes Ereignis nicht auftritt.

Beispiel:

```json
{
  "type": "not_exists",
  "event": "FatalError"
}
```

---

### Sequence Validation

Prüfung einer definierten Ereignisreihenfolge.

Beispiel:

```text
ConsentOn
     ↓
CampaignActivated
     ↓
UploadStarted
```

---

### Timing Validation

Prüfung zeitlicher Abstände zwischen Ereignissen.

Beispiel:

```text
Consent*n

↓

CampaignActivated

≤ 30 Seku*den
```

---

### State Validation*
Prüfung von Zustandsübergängen.

*eispiel:

```text
IDLE
 ↓
INITIALI*ING
 ↓
ACTIVE
 ↓
UPLOADING
```

--*

## Validation Engine

Die Valida*ion Engine verarbeitet:

1. Testfalldefinition
2. Evidenzquellen
3. V*lidierungsregeln

und erzeug* daraus:

```text
PASS

oder

*AIL
```

*nkl*sive detaillierter Begründung.

*--

## Erweiterbarkeit

Das Framework ist*so ausgelegt, dass neue Datenquellen ohne Änderung bestehender Validierungslogik integriert*werden können.

Mögliche zukünftige Quellen:

- Serial*
- Backend APIs
-*Sysmon
- Kafka
- Cloud*Monitoring
- Databricks
-*REST*Services

Dad*rch*kann*dieselbe Testdefinition sowohl für*Fahrzeugtests*als auch für End-to-End U*C/UDE Validierungen verwendet werd*n.

---

## Ergebnis

Das Validati*n Framework stellt die*zentrale Komponente zur Bewertung*automatisierter*Testfälle dar. Es verarbeitet*Log- und Statusinformationen*aus unterschiedlichen Quellen, wen*et*standardisierte Validierungsregeln*an und liefert eine*nachvollziehbare PASS/FAIL-Bewertu*g inklusive der zugehörigen Eviden*.