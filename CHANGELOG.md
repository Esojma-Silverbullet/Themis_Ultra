# Changelog

All notable changes to this project are documented in this file.

## 0.1.4

- Filter low flow at stable positive, negative and zero weights, including
  after removing a tared cup. Keep weight and timer readings live at all times.
- Resume flow on the first packet outside the observed range, on timer
  changes, automatic starts or absolute flow of 0.10 ml/s or more.
- Keep the filter off by default and preserve existing preferences. Add
  regression tests for slow drips and brew-by-weight thresholds.
- Review the Bookoo protocol dated 8 December 2026 and the bundled client.
- Set the default beeper range to 0–3. Older scales can opt in to levels 4
  and 5. Allow powder weights up to 999.9 g in HA and in BLE commands.
- Add a read-only weekly comparison of the Ultra protocol, aiobookoo-Ultra
  and both original Makerwolf projects. Test current and HA 2026.12.2 BLE
  versions and check multi-byte flow values during fast shots.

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
