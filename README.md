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
| Beeper level select | 0 (mute) to 3 (high) | levels 4 and 5 optional on older firmware |
| Flow smoothing controls | Configure flow-rate smoothing | all supported versions |
| Powder weight number | Read and set `0.1` to `999.9 g` | 4.0.0+ |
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

- Home Assistant with Bluetooth support. See [version notes](UPSTREAM.md#maintenance).
- Bookoo Themis Ultra scale
- A local Bluetooth adapter or an ESPHome Bluetooth proxy

## Idle filter and flow smoothing

The **idle filter** reduces flow history entries between shots. It works with
the cup on the scale and after removing it, even at a negative weight.
It is **off by default**. Upgrading to **0.1.4** preserves your choice.
**For Brew by Weight, leave it off to receive every raw flow sample.**

1. Install or update **Bookoo Themis Ultra** to **0.1.4** in HACS and restart
   Home Assistant.
2. Open **Settings → Devices & services → Integrations** and select **Bookoo**.
3. Find the entry for your scale and select **Configure** (gear icon).
4. Turn on **Idle filter** and save the form.

The setting takes effect immediately for this scale. To disable it, return to
the same form, turn off **Idle filter** and save. No Bluetooth reconnection
or further restart is required.

Weight and timer always pass through at full resolution. With the filter on,
the integration watches two seconds of fresh readings with a stationary timer,
no automatic extraction and flow strictly between −0.10 and +0.10 ml/s.
The weight may vary by at most 0.30 g from minimum to maximum. Near zero the
previous ±0.20 g tolerance also applies. A stopped timer can retain its value.

At rest, the flow sensor reports zero once. A weight outside the observed
range, a timer change, an automatic start or an absolute flow of at least
0.10 ml/s restores live flow on that same packet. A gap over one second
restarts detection. Small real flows within the idle limits can be hidden.
Weight changes, including individual drips, remain visible.

**Flow smoothing** (command `0x08`) is a separate setting on the scale. It
smooths the flow curve and can delay the response to sudden changes. The
integration leaves this setting unchanged unless you adjust it yourself.

## Firmware 4.x compatibility

The Bookoo protocol dated 8 December 2026 keeps the live weight, flow and
timer fields used by this integration. The scale sends weight in grams.
Version 0.1.4 does not require a firmware update.

On firmware **4.x**, leave **Beeper levels 4 and 5 for legacy firmware**
off. Levels 0–3 are available by default. Only enable the extra levels in
**Configure** if your older scale supports them. Disable them when upgrading
to firmware 4. Changing this option does not send a volume command.

Firmware-specific entities stay unknown until their packets arrive. Bookoo
now documents a firmware query. The integration does not send it or install
firmware. See the [protocol and dependency review](UPSTREAM.md).

Protocol source:
[BooKooCode/OpenSource – Ultra scale protocol](https://github.com/BooKooCode/OpenSource/blob/main/bookoo_ultra_scale/protocols.md)

---

## Deutsche Dokumentation

Diese benutzerdefinierte Home-Assistant-Integration bindet die
**Bookoo Themis Ultra** lokal über Bluetooth ein. Ab Version 0.1.2 wird die
Firmware 4.0.0 einschließlich Pulvergewicht, Automatikereignissen,
Abschlussdaten und Ausschaltbefehl unterstützt.

### Leerlauffilter und Flow-Glättung

Der **Leerlauffilter** reduziert unnötige Flow-Einträge zwischen Bezügen.
Er funktioniert mit aufgestellter Tasse und nach dem Abnehmen, auch bei
negativem Gewicht. Er ist **standardmäßig aus**. Beim Update auf **0.1.4**
bleibt die bisherige Auswahl erhalten. **Für Brew by Weight empfehlen wir,
den Filter auszuschalten, damit jeder Flow-Wert unverändert ankommt.**

1. **Bookoo Themis Ultra** in HACS auf Version **0.1.4** aktualisieren oder
   neu installieren und Home Assistant neu starten.
2. **Einstellungen → Geräte & Dienste → Integrationen** öffnen und **Bookoo**
   auswählen.
3. Beim Eintrag der gewünschten Waage **Konfigurieren** (Zahnrad) auswählen.
4. **Leerlauffilter** einschalten und die Einstellung speichern.

Die Änderung gilt sofort für diese Waage. Zum Ausschalten im selben Menü
**Leerlauffilter** deaktivieren und speichern. Die Bluetooth-Verbindung
bleibt bestehen. Ein weiterer Neustart ist nicht nötig.

Gewicht und Timer kommen immer mit voller Auflösung an. Bei aktiviertem
Filter müssen zwei Sekunden lang frische Messwerte vorliegen. Der Timer
muss stillstehen, der Flow muss zwischen −0,10 und +0,10 ml/s liegen
(Grenzwerte ausgenommen) und es darf kein automatischer Bezug laufen.
Zwischen kleinstem und größtem Gewicht dürfen höchstens 0,30 g liegen.
Um null gilt zusätzlich die bisherige Toleranz von ±0,20 g.

Im Leerlauf meldet der Flow-Sensor einmal null. Verlässt das Gewicht den
beobachteten Bereich, ändert sich der Timer, beginnt ein automatischer Bezug
oder erreicht der Flow in einer Richtung 0,10 ml/s, kommt der aktuelle Flow
sofort mit demselben Paket an. Eine Messpause über einer Sekunde startet
die Erkennung neu. Sehr kleine reale Flüsse innerhalb der Grenzen können
ausgeblendet werden. Auch einzelne Tropfen bleiben am Gewicht erkennbar.

Das [Bookoo-Protokoll und die Abhängigkeiten](UPSTREAM.md) wurden für 0.1.4
geprüft. Ein Firmware-Update ist für den Filter nicht erforderlich. Verwende
mit Firmware 4.x die Pieptonstufen 0 (stumm) bis 3 (laut).

Unter **Konfigurieren** bleibt **Pieptonstufen 4 und 5 für ältere Firmware**
bei Firmware 4.x ausgeschaltet. Aktiviere die zusätzlichen Stufen nur auf
älteren Waagen, die sie unterstützen. Schalte die Option bei einem Wechsel
auf Firmware 4 wieder aus. Die Option selbst sendet keinen Lautstärkebefehl.

Die **Flow-Glättung** (Befehl `0x08`) ist eine separate Einstellung der Waage.
Sie glättet die Durchflusskurve und kann die Reaktion auf schnelle Änderungen
verzögern. Die Integration ändert die Einstellung nur auf deinen Wunsch.

### Neue Entitäten mit Firmware 4.0.0

- **Pulvergewicht:** aktuelles Pulvergewicht lesen und zwischen `0,1` und
  `999,9 g` einstellen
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

This integration builds on [Makerwolf's Bookoo integration](https://github.com/makerwolf/bookoo)
and [aiobookoo](https://github.com/makerwolf/aiobookoo). It uses a bundled
copy of [our Ultra adaptation](https://github.com/Esojma-Silverbullet/aiobookoo-Ultra)
with local changes. See the [integration license](LICENSE), the
[bundled client license](custom_components/bookoo/external/aiobookoo-Ultra/LICENSE)
and [source review](UPSTREAM.md).
