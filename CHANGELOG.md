# Changelog

All notable changes to this project are documented in this file.

## 0.1.3

- Add an optional idle filter for tared scales (issue #56). It defaults to off
  for new and existing installations and can be changed without reconnecting.
- Keep all live readings at full resolution outside the idle window. The
  filter never changes the scale's settings or the automatic-mode results.
- Explain the difference between the local filter and Bookoo flow smoothing.

## 0.1.2

- Publish the firmware 4 update under an unused release version after the
  pre-existing `0.1.0` and `0.1.1` tags were found to reference legacy code.
- Add Bookoo Themis Ultra firmware 4.0.0 protocol support.
- Correct unit-byte handling and standby-time scaling for live packets.
- Add powder-weight read/write support.
- Add automatic-mode event and settlement values.
- Add the firmware-4 shutdown button.
- Add German entity translations and extend English translations.
- Add protocol tests plus HACS and hassfest validation workflows.
- Document firmware compatibility and deliberately unsupported controls.
