# UDC Testing Framework

## 1. Zielsetzung

Das UDC Testing Framework bildet den übergeordneten Rahmen für die Durchführung und Validierung von UDC-Testfällen. Es unterstützt unterschiedliche Testumgebungen und Ausführungsarten, insbesondere:

- automatisierte oder teilautomatisierte Tests am Prüfplatz,
- manuell durchgeführte Tests im Fahrzeug.

Das Framework wird bewusst modular aufgebaut. Dadurch können einzelne Funktionen unabhängig entwickelt, erweitert und in verschiedenen UDC-Testszenarien wiederverwendet werden.

## 2. Modulares Konzept

Das UDC Testing Framework besteht aus voneinander getrennten Modulen mit klar definierten Verantwortlichkeiten:

```text
UDC Testing Framework
│
├── Test Management Integration
│   └── Testfälle, Test Runs und Ergebnisrückmeldung
│
├── Test Case Model
│   └── Einheitliche Beschreibung von Vorbedingungen,
│       Aktionen und Validierungsregeln
│
├── Action Framework
│   └── Automatisierte oder simulierte Testaktionen
│       für Prüfplatztests
│
├── Manual Test Execution
│   └── Geführte manuelle Testdurchführung im Fahrzeug
│
├── Validation Framework
│   └── Auswertung von Serial2 Logs, Backend APIs
│       und weiteren Evidenzquellen
│
├── Reporting
│   └── Ergebnisberichte und Evidence
│
└── Adapters
    └── Anbindung unterschiedlicher Systeme und Datenquellen
```

Die Testdurchführung und die Testvalidierung bleiben dabei bewusst voneinander getrennt. Das Action Framework führt definierte Testaktionen aus, während das Validation Framework ausschließlich die erzeugte Evidenz analysiert und bewertet.

## 3. Wiederverwendbarkeit

Durch den modularen Aufbau können gemeinsame Komponenten sowohl für Prüfplatztests als auch für Fahrzeugtests verwendet werden. Dazu gehören insbesondere:

- das einheitliche Testfallmodell,
- die Serial2-Analyse,
- die Validierungsregeln,
- die Adapter für Evidenzquellen,
- die Ergebnisbewertung,
- das Reporting,
- die Testmanagement-Integration.

Unterschiede zwischen den Testumgebungen werden über austauschbare Ausführungs- und Adaptermodule berücksichtigt. Damit muss die Validierungslogik nicht für jede Testumgebung neu implementiert werden.

## 4. Anwendung in den Testkonzepten

### Prüfplatz

Am Prüfplatz können Testaktionen über das Action Framework automatisiert oder simuliert werden. Die erzeugten Logs und Systeminformationen werden anschließend durch das Validation Framework ausgewertet.

### Fahrzeug

Im Fahrzeug erfolgt die Testdurchführung manuell durch den Tester. Das Validation Framework unterstützt den Tester bei der schnellen und nachvollziehbaren Auswertung der erzeugten Evidenz. Die finale Bewertung bleibt beim Tester.

## 5. Nutzen

Der modulare Ansatz ermöglicht:

- Wiederverwendung gemeinsamer Funktionen,
- klare Trennung der Verantwortlichkeiten,
- schrittweise Erweiterung des Frameworks,
- einheitliche Validierung über unterschiedliche Testumgebungen,
- einfachere Integration neuer Aktions- und Evidenzquellen,
- konsistente Reports und nachvollziehbare Testergebnisse.

Das UDC Testing Framework stellt damit eine gemeinsame technische Basis für aktuelle und zukünftige UDC-Testaktivitäten bereit, ohne die Testdurchführung auf eine bestimmte Umgebung oder Technologie festzulegen.
