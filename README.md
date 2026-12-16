# Bookoo Themis Ultra – Home Assistant Integration

Home Assistant custom integration for the **Bookoo Themis Ultra** Bluetooth
scale. Communication is local over Bluetooth and uses the bundled
`aiobookoo-ultra` library.

[Enable the idle filter](#idle-filter-and-flow-smoothing) ·
[Deutsche Anleitung](#deutsche-dokumentation) ·
[Leerlauffilter einschalten](#leerlauffilter-und-flow-glättung)

## Features

| Entity | Function | Firmware |
| --- | --- | --- |
| Weight sensor | Live beverage weight in grams | all supported versions |
| Flow rate sensor | Live flow in ml/s | all supported versions |
| Timer sensor | Scale timer in seconds | all supported versions |
| Battery sensor | Remaining battery level | all supported versions |
| Connected binary sensor | Bluetooth connection status | all supported versions |
| Tare / timer buttons | Tare, start, stop, reset, tare and start | all supported versions |
| Auto-off number | Automatic shutdown delay | all supported versions |
| Beeper level select | Beeper level from 0 to 5 | all supported versions |
| Flow smoothing controls | Configure flow-rate smoothing | all supported versions |
| Powder weight number | Read and set `0.1` to `999.0 g` | 4.0.0+ |
| Automatic mode event | Ready, started, stopped, exit ready and exit done | 4.0.0+ |
| Automatic mode sensors | Latest time, weight and result | 4.0.0+ |
| Shut down button | Turn off the scale; unavailable while charging | 4.0.0+ |

The automatic-mode result is the average flow rate in timing mode or the brew
ratio in ratio mode. The scale does not report which of these modes produced
the value, therefore this sensor intentionally has no unit.

Calibration and configuration of the scale's own automatic stop condition are
intentionally not exposed as Home Assistant entities.

## Installation via HACS

1. Open **HACS** and select **Integrations**.
2. Add this repository as a **custom repository**.
3. Install **Bookoo Themis Ultra**.
4. Restart Home Assistant.
5. Add the Bookoo integration from **Settings > Devices & services**.

Requirements:

- Home Assistant 2024.1.0 or newer with Bluetooth support
- Bookoo Themis Ultra scale
- A local Bluetooth adapter or an ESPHome Bluetooth proxy

## Idle filter and flow smoothing

The **idle filter** reduces unnecessary history entries when the tared scale
is at rest. It is **off by default** for new installations and upgrades to
**0.1.3**. Leave it off for brew-by-weight control or to capture every sample.

1. Install or update **Bookoo Themis Ultra** to **0.1.3** in HACS and restart
   Home Assistant.
2. Open **Settings → Devices & services → Integrations** and select **Bookoo**.
3. Find the entry for your scale and select **Configure** (gear icon).
4. Turn on **Idle filter** and save the form.

The setting takes effect immediately for this scale. To disable it, return to
the same form, turn off **Idle filter** and save. No Bluetooth reconnection
or further restart is required.

When enabled, the filter waits for two seconds with the timer at zero, no
active automatic extraction, weight within ±0.20 g and flow within ±0.03 ml/s.
It then reports zero once for weight, flow and timer and skips repeated idle
updates. The first reading outside these limits, a nonzero timer or an automatic
start restores live updates immediately. A stopped timer above zero keeps the
live readings available for measuring drips after pump shutoff. Tiny genuine
changes within the idle range can be hidden while filtering.

**Flow smoothing** (command `0x08`) is a separate setting on the scale. It
smooths the flow curve and can delay the response to sudden changes. The
integration leaves this setting unchanged unless you adjust it yourself.

## Firmware 4.0.0 compatibility

Version 0.1.2 implements the Bookoo Ultra protocol published on
12 August 2026. It corrects the unit-byte mapping and standby-time scaling and
adds powder-weight packets, automatic-mode settlement packets and the shutdown
command. The live numeric weight transmitted by the scale is always interpreted
as grams, as specified by Bookoo.

Firmware-4-only entities remain unknown when the scale does not send the new
packet types. The integration does not invent a firmware version or attempt a
firmware update because neither function is part of the published protocol.

Protocol source:
[BooKooCode/OpenSource – Ultra scale protocol](https://github.com/BooKooCode/OpenSource/blob/main/bookoo_ultra_scale/protocols.md)

---

## Deutsche Dokumentation

Diese benutzerdefinierte Home-Assistant-Integration bindet die
**Bookoo Themis Ultra** lokal über Bluetooth ein. Ab Version 0.1.2 wird die
Firmware 4.0.0 einschließlich Pulvergewicht, Automatikereignissen,
Abschlussdaten und Ausschaltbefehl unterstützt.

### Leerlauffilter und Flow-Glättung

Der **Leerlauffilter** reduziert unnötige Verlaufseinträge, wenn die tarierte
Waage stillsteht. Bei der Neuinstallation und beim Update auf **0.1.3** ist er
**standardmäßig aus**. Für Brew by Weight und lückenlose Messreihen empfehlen
wir, ihn ausgeschaltet zu lassen.

1. **Bookoo Themis Ultra** in HACS auf Version **0.1.3** aktualisieren oder
   neu installieren und Home Assistant neu starten.
2. **Einstellungen → Geräte & Dienste → Integrationen** öffnen und **Bookoo**
   auswählen.
3. Beim Eintrag der gewünschten Waage **Konfigurieren** (Zahnrad) auswählen.
4. **Leerlauffilter** einschalten und die Einstellung speichern.

Die Änderung gilt sofort für diese Waage. Zum Ausschalten im selben Menü
**Leerlauffilter** deaktivieren und speichern. Die Bluetooth-Verbindung
bleibt bestehen. Ein weiterer Neustart ist nicht nötig.

Der aktivierte Filter wartet zwei Sekunden, in denen der Timer auf null steht,
kein automatischer Bezug läuft, das Gewicht innerhalb von ±0,20 g und der Flow
innerhalb von ±0,03 ml/s bleiben. Dann meldet er einmal null für Gewicht, Flow
und Timer und unterdrückt weitere Leerlaufmeldungen dieser drei Sensoren.
Sobald ein Wert den Bereich verlässt, der Timer über null steht oder ein
automatischer Bezug beginnt, kommen die Live-Werte sofort wieder an. Auch
bei gestopptem Timer über null bleibt der Nachlauf messbar. Im Leerlauf
können sehr kleine echte Änderungen innerhalb der Grenzen verborgen bleiben.

Die **Flow-Glättung** (Befehl `0x08`) ist eine separate Einstellung der Waage.
Sie glättet die Durchflusskurve und kann die Reaktion auf schnelle Änderungen
verzögern. Die Integration ändert die Einstellung nur auf deinen Wunsch.

### Neue Entitäten mit Firmware 4.0.0

- **Pulvergewicht:** aktuelles Pulvergewicht lesen und zwischen `0,1` und
  `999,0 g` einstellen
- **Automatikmodus-Ereignis:** bereit, gestartet, gestoppt, Bereitschaft
  verlassen und Ergebnis verlassen
- **Automatikmodus-Zeit:** zuletzt übertragene Zeit
- **Automatikmodus-Gewicht:** zuletzt übertragenes Gewicht
- **Automatikmodus-Ergebnis:** durchschnittlicher Flow im Zeitmodus oder Ratio
  im Ratio-Modus; ohne Einheit, da die Waage den aktiven Modus nicht meldet
- **Ausschalten:** schaltet die Waage aus; während des Ladens laut Hersteller
  nicht verfügbar

Kalibrierung und die automatische Stop-Bedingung der Waage werden bewusst nicht
als Home-Assistant-Entitäten angeboten. Die automatische Stop-Bedingung würde
nur festlegen, ob der interne Automatikmodus der Waage beim Ende des Flows oder
beim Entfernen der Tasse endet; sie stoppt nicht die Espressomaschine.

### Installation über HACS

1. **HACS** öffnen und **Integrationen** auswählen.
2. Dieses Repository als **benutzerdefiniertes Repository** hinzufügen.
3. **Bookoo Themis Ultra** installieren.
4. Home Assistant neu starten.
5. Die Bookoo-Integration unter **Einstellungen > Geräte & Dienste**
   hinzufügen.

## Credits and license

This project is based on earlier work by Esojma-Silverbullet, makerwolf and the
Home Assistant community. It is licensed under the MIT License; see
[LICENSE](LICENSE).
