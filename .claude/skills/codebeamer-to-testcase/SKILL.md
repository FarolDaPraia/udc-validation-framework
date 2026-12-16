---
name: codebeamer-to-testcase
description: Übersetzt eine fachliche CodeBeamer-Testspezifikation (Preconditions, Action, Expected Result) in einen plattformneutralen technischen UDC-Testfall config/test_cases/TC_<id>.json nach 0630, nutzt dafür das bestehende semantische Vokabular (Action Registry, config/platforms/*.json) und validiert das Ergebnis. Verwenden, wenn ein CodeBeamer-Testfall, eine fachliche Spezifikation oder eine CodeBeamer-ID in einen technischen Testfall / Test-Case-JSON überführt werden soll ("CodeBeamer Spec in JSON", "technischen Testfall erstellen", "convert CodeBeamer test case").
---

# CodeBeamer-Spezifikation → technischer Testfall

Du übersetzt **einen** fachlichen CodeBeamer-Testfall in einen plattformneutralen technischen Testfall. Der Testfall beschreibt *was* geprüft wird; die Plattform-Configs (`config/platforms/*.json`) beschreiben *wie*. Das Vokabular dazwischen ist semantisch und wird wiederverwendet, nicht neu erfunden.

## Ergebnis

1. `config/test_cases/TC_<id>.json` – der neue technische Testfall.
2. Falls nötig: Änderungen an `config/platforms/mqb.json`, `meb.json`, `mqb_old.json` (nur `log_events`, siehe Schritt 4).
3. Ein **Mapping-Report** als Antwort an den Benutzer (nicht als Datei), Aufbau siehe unten.

## Grundregeln (fail closed)

- **`spec` wird wörtlich übernommen.** Kein Umformulieren, keine Rechtschreibkorrektur, keine Übersetzung. Die Formulierung zu verbessern ist Aufgabe des Testmanagers in CodeBeamer. Auffälligkeiten (unklar, widersprüchlich, nicht prüfbar) gehören in den Report.
- **Keine Plattformdetails im Testfall:** kein `platform`, `providers`, Bus, CAN-Signal, CAN-ID, Log-String oder Regex.
- **Nur registrierte Actions und Checks.** Die verbindliche Liste liefert `python scripts/validate_test_case_config.py --list-actions`. Fehlt eine Action oder ein Check, wird **kein** Ersatz erfunden und nichts zweckentfremdet: Lücke im Report melden, Testfall nicht als fertig deklarieren. Registry-Code (`src/test_cases/action_registry.py`) und Check-Handler änderst du nicht.
- **Branch-Semantik einhalten:** `abort` nur, wenn eine Precondition nicht hergestellt werden kann; `fail` nur, wenn ein Expected Result nicht erfüllt ist; `pass` nur, wenn alle Expected Results geprüft wurden.
- **Ehrliche Abdeckung:** Ein Expected Result, das kein Check wirklich nachweist, wird als *nicht* oder *teilweise abgedeckt* gemeldet, nie stillschweigend als erledigt.

## Kontext laden

Lies vor dem Erzeugen:

| Datei | Zweck |
| --- | --- |
| `docs/0630_Test_Case_Schema.md` | Zielvertrag, Branching, Fehlersemantik |
| `config/test_case.schema.json` | formale Struktur (`additionalProperties: false` beachten) |
| `python scripts/validate_test_case_config.py --list-actions` | aktuelles Action/Check/Operation-Vokabular |
| `config/platforms/mqb.json`, `meb.json`, `mqb_old.json` | semantische Event-Namen (`log_events`-Keys) und Check-Konfiguration |
| `config/test_cases/TC_80153350.json` | Referenzbeispiel für Aufbau und Stil |
| `config/test_cases/*.json` (übrige) | bereits verwendete Step-Muster, um sie wiederzuverwenden |

Bei Bedarf: `docs/0610_Action Registry.md`, `docs/0620_Test_Case_Execution.md`, fachlich `docs/0100_UDC_TestConcept_Fahrzeug_v01.md`.

**Nicht als Vorlage verwenden:** `docs/0600_TEST_CASE_DEVELOPMENT.md` und `docs/TEST_CASE_DEVELOPMENT.md` beschreiben das alte Format (`step_id`, `expected`, `log_contains`, `fail_conditions`). Dieses Format ist für neue Testfälle nicht zulässig.

## Ablauf

### 1. Input normalisieren

Das Eingabeformat (Copy-Paste, Export, API) ist noch nicht festgelegt. Extrahiere aus der Eingabe:

- `test_id` – CodeBeamer-ID, nur Ziffern als String (z. B. `"80153350"`)
- `name` – Titel
- `spec.preconditions` – Liste, ein Eintrag pro Precondition
- `spec.action` – String
- `spec.expected_result` – Liste, ein Eintrag pro Expected Result

Das Aufteilen in Listeneinträge folgt der Gliederung der Quelle (Zeilen, Aufzählungspunkte, Nummern); Text innerhalb eines Eintrags bleibt unverändert. Fehlt ein Pflichtfeld oder ist die Aufteilung mehrdeutig, **frage nach** statt zu raten. Existiert `config/test_cases/TC_<id>.json` bereits, frage, ob er überschrieben oder als neue `version` angelegt werden soll.

### 2. Klassifizieren

Ordne jede Precondition und jedes Expected Result einer Kategorie zu:

- **A – mit bestehendem Vokabular prüfbar/herstellbar**
- **B – braucht neues Log-Event** (Name + Pattern in den Plattform-Configs, kein Code)
- **C – braucht neue Action/Check** (Codeänderung → nur melden)
- **D – nicht automatisiert prüfbar** (z. B. Backend-Zustand, der nur manuell bestätigt wird; bleibt in `spec.preconditions` für die Bestätigung durch den Tester)

Enthält der Fall Kategorie C für ein Expected Result, erzeuge trotzdem das JSON für den abdeckbaren Teil, kennzeichne es im Report aber klar als **nicht ausführungsreif**.

### 3. Steps entwerfen

- Technische Preconditions werden in den ersten Steps **geprüft und bei Bedarf hergestellt** – Muster aus TC_80153350:
  - Step 1 prüft den Zustand (`bus_sleep`, `log_no_activity`) → erfüllt: weiter zur Stimulation, sonst: Step 2.
  - Step 2 stellt ihn her (`vehicle_sleep`, `wait`) und prüft erneut → erfüllt: weiter, sonst: `abort`.
  Verwende dieses Muster, wenn eine Precondition „Bus Sleep“ verlangt, statt eine eigene Variante zu bauen.
- Die `spec.action` wird zu einem Step mit der passenden Action (z. B. `vehicle_wakeup`).
- Jedes Expected Result braucht mindestens einen Check. Erwartete Log-Abfolgen → `log_events_in_order` mit semantischen Events und `timeout_seconds` (0 < Wert ≤ 3600). Der Timeout ist eine Anforderung des Tests und gehört in den Testfall; ist er in der Spec nicht angegeben, wähle einen begründeten Wert und melde ihn als Annahme.
- `wait.seconds` 0–3600. Steps fortlaufend ab 1 nummerieren, höchstens ~10 Steps.
- Metadaten: `description` (eine Zeile zur fachlichen Absicht), `version` `"1.0"`, `category`, `tags` (immer `"udc"` plus fachliche Tags), `postconditions` wie im Referenzbeispiel, sofern die Spec nichts anderes fordert.

### 4. Semantik wiederverwenden und erweitern

1. Suche zuerst unter den vorhandenen `log_events`-Keys (Vereinigung aller drei Plattform-Configs) nach einem fachlich passenden Event. Ähnliche Namen nicht duplizieren (`order_request` gibt es schon → kein `request_orders`).
2. Gibt es keins (Kategorie B), lege ein neues Event an:
   - Name: `snake_case`, fachlich, plattformneutral (`order_list_received`, nicht `serial2_cotarget_event`).
   - **Gleicher Key in allen drei Plattform-Configs**, damit der Testfall überall auflösbar bleibt.
   - `mqb.json`: das echte Serial2-Pattern **nur**, wenn es aus einer belegten Quelle stammt (vom Benutzer genannt, oder aus echten Serial2-Logs/Doku im Repo). Muster: Komponente + Methode + Meldung wie bei den bestehenden Einträgen; Pattern ist ein Regex, Sonderzeichen ggf. escapen. Ohne Beleg: `"SERIAL2_<EVENT>_PLACEHOLDER"`.
   - `meb.json`: `"DLT_<EVENT>_PLACEHOLDER"`, `mqb_old.json`: `"ESO_<EVENT>_PLACEHOLDER"` (Großbuchstaben).
   - Bestehende Einträge, `actions`, `checks` und `providers` änderst du nicht.
3. Platzhalter sind gewollt: `--require-ready` blockiert den Testfall dann, bis das Mapping verifiziert ist.

### 5. Validieren und korrigieren

Führe alle Stufen aus. Bei Fehlern korrigieren und erneut prüfen – **höchstens 3 Durchläufe**, danach mit dem letzten Fehler an den Benutzer übergeben.

```powershell
# V1 Struktur: Schema, Step-IDs, Branches, Actions/Checks
python scripts/validate_test_case_config.py config/test_cases/TC_<id>.json

# V2 Auflösbarkeit auf allen Plattformen (Platzhalter erlaubt)
python scripts/validate_platform_test_case.py config/test_cases/TC_<id>.json --platform MQB
python scripts/validate_platform_test_case.py config/test_cases/TC_<id>.json --platform MEB
python scripts/validate_platform_test_case.py config/test_cases/TC_<id>.json --platform MQB_old

# V3 Ausführungsreife auf MQB (Fehler hier = Report-Hinweis, kein Abbruch)
python scripts/validate_platform_test_case.py config/test_cases/TC_<id>.json --platform MQB --require-ready

# V7 Dry Run
python scripts/run_platform_test_case.py config/test_cases/TC_<id>.json --platform MQB --mode dry-run

# Regression: bestehende Tests
python -m pytest tests -q
```

V1 und V2 müssen bestehen. V3 darf nur wegen Platzhaltern scheitern, die du selbst bewusst gesetzt hast.

Zusätzlich selbst prüfen (noch kein Skript):

- **V4 Spec-Treue:** Jeder Eintrag in `spec` stimmt zeichengenau mit der Quelle überein (abgesehen von entferntem führendem/abschließendem Leerraum und Aufzählungszeichen).
- **V5 Abdeckung:** Jedes `spec.expected_result` ist mindestens einem Check zugeordnet; jede `spec.precondition` ist geprüft/hergestellt (A/B) oder als manuell (D) ausgewiesen.
- **V6 Graph:** Jeder Step ist von Step 1 aus erreichbar, `pass` ist erreichbar, es gibt keinen Zyklus ohne `wait`, kein Step verweist auf sich selbst.

## Mapping-Report (Antwort an den Benutzer)

```markdown
## TC_<id> – <name>
Status: ausführungsreif | nicht ausführungsreif (Grund)

### Abdeckung
| Spec-Eintrag | Kategorie | Abgedeckt durch | Abdeckung |
| --- | --- | --- | --- |
| Precondition 1: … | A | Step 1/2: bus_sleep | voll |
| Expected 1: … | A | Step 3: log_events_in_order [order_request] | teilweise – <was fehlt> |

### Neue/geänderte Semantik
- `config/platforms/mqb.json`: `order_list_received` = `<Pattern>` (Quelle: …) | Platzhalter
- `meb.json` / `mqb_old.json`: Platzhalter

### Annahmen
- timeout_seconds = 120, weil …

### Lücken / offene Punkte
- Kategorie C: <benötigte Action/Check> → Vorschlag für ein Issue (.github/ISSUE_TEMPLATE/feature.md)
- Auffälligkeiten in der Spec für den Testmanager: …

### Validierung
V1 ✅ · V2 MQB ✅ MEB ✅ MQB_old ✅ · V3 ⚠️ <Grund> · V4 ✅ · V5 ⚠️ · V6 ✅ · Dry Run ✅ · pytest ✅
```

Melde Validierungsergebnisse so, wie sie ausgefallen sind; eine nicht ausgeführte Stufe ist „nicht ausgeführt“, nicht ✅.
