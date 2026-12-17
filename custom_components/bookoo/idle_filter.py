"""Detect quiet flow at a stable weight, including after removing a cup."""

from aiobookoo_ultra.bookooscale import BookooDeviceState, BookooScale
from aiobookoo_ultra.const import AutomaticModeEvent

QUIET_SECONDS = 2.0
MAX_SAMPLE_GAP = 1.0
MAX_SPAN_CENTIGRAMS = 30
TARE_NOISE_CENTIGRAMS = 20
LIVE_FLOW_ML_S = 0.10


class IdleFilter:
    """Learn a fixed weight range from fresh packets before filtering flow."""

    def __init__(self, last_packet: BookooDeviceState | None = None) -> None:
        """Start in live mode, including after enabling the option."""
        self._quiet_since: float | None = None
        self._last_sample_at = 0.0
        self._last_packet = last_packet
        self._last_timer: float | None = None
        self._low = self._high = 0
        self._idle = False

    def is_idle(self, scale: BookooScale, now: float) -> bool:
        """Return to live mode on the first sign of activity."""
        weight, flow, timer = scale.weight, scale.flow_rate, scale.timer
        automatic = scale.automatic_mode_state
        if (
            not scale.connected
            or timer is None
            or weight is None
            or flow is None
            or abs(flow) >= LIVE_FLOW_ML_S
            or (automatic is not None and automatic.event == AutomaticModeEvent.STARTED)
        ):
            self._quiet_since = None
            self._idle = False
            self._last_packet = scale.device_state
            return False

        # A periodic HA refresh or a settings packet is not a new measurement.
        if scale.device_state is self._last_packet:
            return self._idle

        # Compare in the protocol's integer units. Never quantize sensor output.
        current = round(weight * 100)
        low, high = min(self._low, current), max(self._high, current)
        # Retain the former ±0.20 g tolerance for a tared, noisy scale.
        near_tare = -TARE_NOISE_CENTIGRAMS <= low and high <= TARE_NOISE_CENTIGRAMS
        restart = (
            now - self._last_sample_at > MAX_SAMPLE_GAP
            or timer != self._last_timer
            or (not near_tare and high - low > MAX_SPAN_CENTIGRAMS)
        )
        self._last_packet = scale.device_state
        self._last_sample_at = now
        self._last_timer = timer

        # Freeze the observed range at the end of the quiet interval. Even a
        # 0.01 g step away from a steady weight must wake flow on that packet.
        if (
            not restart
            and self._quiet_since is not None
            and now - self._quiet_since >= QUIET_SECONDS
        ):
            if self._low <= current <= self._high:
                self._idle = True
                return True
            restart = True

        if restart or self._quiet_since is None:
            self._quiet_since = now
            low = high = current
        self._low, self._high = low, high
        self._idle = False
        return False
