"""Detect an idle, tared scale without modifying any Bluetooth readings."""

from aiobookoo_ultra.bookooscale import BookooDeviceState, BookooScale
from aiobookoo_ultra.const import AutomaticModeEvent

QUIET_SECONDS = 2.0
MAX_SAMPLE_GAP = 1.0
MAX_WEIGHT_G = 0.20
MAX_FLOW_ML_S = 0.03


class IdleFilter:
    """Require a quiet interval before suppressing noise around zero."""

    def __init__(self) -> None:
        """Start in live mode, including after enabling the option."""
        self._quiet_since: float | None = None
        self._last_sample_at = 0.0
        self._last_packet: BookooDeviceState | None = None

    def is_idle(self, scale: BookooScale, now: float) -> bool:
        """Return to live mode on the first sign of activity."""
        weight, flow = scale.weight, scale.flow_rate
        automatic = scale.automatic_mode_state
        if (
            not scale.connected
            or scale.timer != 0
            or weight is None
            or flow is None
            or abs(weight) > MAX_WEIGHT_G
            or abs(flow) > MAX_FLOW_ML_S
            or (automatic is not None and automatic.event == AutomaticModeEvent.STARTED)
        ):
            self._quiet_since = None
            return False

        # The bundled decoder replaces device_state only for a live weight packet.
        # Periodic HA refreshes and unrelated packets cannot confirm quiet time.
        if scale.device_state is not self._last_packet:
            self._last_packet = scale.device_state
            if self._quiet_since is None or now - self._last_sample_at > MAX_SAMPLE_GAP:
                self._quiet_since = now
            self._last_sample_at = now
        return (
            self._quiet_since is not None
            and self._last_sample_at - self._quiet_since >= QUIET_SECONDS
        )
