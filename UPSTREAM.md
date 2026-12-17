# Protocol and dependency review

Reviewed on 17 December 2026 for Themis Ultra 0.1.4.

## What runs on the scale and in Home Assistant

| Source | Reviewed version | What to check when it changes |
| --- | --- | --- |
| [Bookoo Ultra BLE protocol](https://github.com/BooKooCode/OpenSource/blob/e2f7dac1400941897998fa474641d5bacd66c0a1/bookoo_ultra_scale/protocols.md) | 8 December 2026 | Compare commands, packet types, signs, scaling and checksums. The integration does not download the protocol. |
| [aiobookoo-Ultra](https://github.com/Esojma-Silverbullet/aiobookoo-Ultra/tree/0.2.0) | 0.2.0, commit `415d98b2` | Diff the embedded copy under `custom_components/bookoo/external/aiobookoo-Ultra` before updating. |
| [Home Assistant Core](https://github.com/home-assistant/core/tree/2026.12.2/homeassistant/components/bluetooth) | 2026.12.2 | Review Bluetooth discovery, coordinator, sensors, events, options and availability. |
| [Bleak](https://github.com/hbldh/bleak) and [bleak-retry-connector](https://github.com/Bluetooth-Devices/bleak-retry-connector) | 3.0.2 and 4.7.1 in [HA Bluetooth](https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/components/bluetooth/manifest.json) | Test the HA versions first, then current upstream releases. Both 3.0.2 and 3.1.0 of Bleak were checked with connector 4.7.1. |
| [HA validation](https://contributors.home-assistant.io/blog/2026/09/30/probatio-validation-engine/) | Probatio 0.13.0 in HA 2026.12.2 | Home Assistant provides the `voluptuous` import used in config flow. |

The integration uses local BLE. Its manifest has no additional Python package
requirements. HA supplies the Bluetooth stack via `bluetooth_adapters` and
`bluetooth`. The external directory is a bundled copy, not a submodule.
The `aiobookoo` package there is a compatibility wrapper. The active import is
`aiobookoo_ultra`. Of the 18 bundled files, three differ from the 0.2.0 tag.
`bookooscale.py` supports attaching HA's existing client and differs in its
connection fallback. It also implements the updated command limits, described
in the bundled README. The author and maintainer metadata differ in
`pyproject.toml`. Preserve the client attachment path during any sync.

## Bookoo firmware

Firmware 4.0.3 and 4.0.5 use cases were reviewed against the public protocol
and [field feedback on 0.1.3](https://github.com/Esojma-Silverbullet/Themis_Ultra/pull/57#issuecomment-7785742423).
Bookoo has not specified a separate 4.0.5 live packet format in this document.
The 20-byte `03 0B` packet still uses milliseconds, signed hundredths of a
gram and signed hundredths for flow. The tests use simulated packets and HA
listeners. They do not certify hardware timing or firmware compatibility.

Since the [August protocol](https://github.com/BooKooCode/OpenSource/commits/main/bookoo_ultra_scale/protocols.md),
Bookoo has documented the following additional commands or restrictions.

| Command | Implication |
| --- | --- |
| `0x0A` | Firmware query with a `03 0C` reply. Bookoo specifies an unsigned 16-bit value but no conversion to a dotted version. The integration does not query it. |
| `0x0B` | Automatic stop parameters changed for firmware 4. The bundled helper uses the older layout. HA does not expose or call it. Do not send that layout on firmware 4. |
| `0x0C`, `0x18`, `0x25` | Mode switching, Ready control and resetting the shutdown countdown are outside the current HA controls. Observe the firmware-specific restrictions before implementing them. |
| `0x02`, `0x0D` | Firmware 4 specifies beep levels 0–3 and a powder weight range of 0.1–999.9 g. The HA controls and BLE client use those limits. Legacy levels 4 and 5 require explicit opt-in on an older device. |

## Maintenance

- The [Validate workflow](https://github.com/Esojma-Silverbullet/Themis_Ultra/actions/workflows/validate.yml)
  checks [Bookoo's file history](https://github.com/BooKooCode/OpenSource/commits/main/bookoo_ultra_scale/protocols.md)
  and [the client repository](https://github.com/Esojma-Silverbullet/aiobookoo-Ultra/commits/main/)
  on Sundays at 00:00 UTC, on pushes, on pull requests and on manual runs.
  The summary links to changes and emits a warning. A failed lookup fails
  the job. No source is installed or updated by this check.
  After manual review, update `BOOKOO_REVIEWED` and `CLIENT_REVIEWED`
  in the workflow as appropriate. GitHub may [disable scheduled workflows
  after 60 days without activity](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows).
- At each monthly Home Assistant release, check the Bluetooth manifest,
  breaking changes and the existing [validation workflow](.github/workflows/validate.yml).
  HACS and Hassfest are installation and validation tools. GitHub Actions,
  pytest and pytest-asyncio are build or test dependencies only.
- HACS metadata still lists HA 2024.1. Its Python and Bluetooth versions
  predate the bundled client's Python 3.12 and connector 4.0 requirements.
  [HA 2025.8](https://github.com/home-assistant/core/blob/2025.8.0/homeassistant/components/bluetooth/manifest.json)
  includes connector 4.0.0. Verify a clean install before claiming an older
  version works. The static `offline_Doku` snapshot is not loaded by HA.
- Run the protocol and integration tests. Compare raw samples with filtering
  disabled, then check idle flow, first drip, tare, timer, cup removal,
  automatic start, stop weight, run-on and reconnect on a real scale.
  For Brew by Weight keep the filter off when every flow sample matters.
