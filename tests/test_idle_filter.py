"""Exercise the Bookoo integration with simulated Home Assistant listeners."""

import importlib
import sys
from dataclasses import dataclass
from functools import reduce
from operator import xor
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock, Mock, patch

import pytest


class Coordinator:
    """Stand in for HA's DataUpdateCoordinator, without a scheduler."""

    def __class_getitem__(cls, key):
        return cls

    def __init__(self, hass, logger, *, config_entry, **kwargs):
        self.config_entry = config_entry
        self.listeners = []

    def async_update_listeners(self):
        for listener in self.listeners:
            listener()


class Entity:
    """Capture state writes, including duplicate readings."""

    def __class_getitem__(cls, key):
        return cls

    def __init__(self, coordinator):
        self.coordinator = coordinator
        self.writes = []

    available = True

    def _handle_coordinator_update(self):
        self.async_write_ha_state()

    def async_write_ha_state(self):
        self.writes.append(self.native_value if self.available else None)


@dataclass(kw_only=True, frozen=True)
class Description:
    key: str
    native_unit_of_measurement: str | None = None
    device_class: str | None = None
    state_class: str | None = None
    translation_key: str | None = None
    suggested_display_precision: int | None = None
    entity_category: str | None = None
    native_step: float | None = None
    native_min_value: float | None = None
    native_max_value: float | None = None


def load_integration(root, name):
    """Import the production coordinator and sensors from an isolated package."""
    package = ModuleType(name)
    package.__path__ = [str(root / "custom_components" / "bookoo")]
    sys.modules[name] = package
    return (
        importlib.import_module(name + ".coordinator"),
        importlib.import_module(name + ".sensor"),
    )


def install_ha_stubs():
    """Only HA platform plumbing is simulated. The BLE path is real."""
    for module in (
        "",
        ".components",
        ".components.bluetooth",
        ".components.sensor",
        ".components.select",
        ".components.number",
        ".exceptions",
        ".const",
        ".core",
        ".config_entries",
        ".helpers",
        ".helpers.device_registry",
        ".helpers.entity",
        ".helpers.entity_platform",
        ".helpers.update_coordinator",
    ):
        sys.modules["homeassistant" + module] = MagicMock()
    sys.modules["homeassistant.const"].CONF_ADDRESS = "address"
    sys.modules["homeassistant.core"].callback = lambda f: f
    sys.modules[
        "homeassistant.components.bluetooth"
    ].async_register_bleak_retry_connector = None
    helpers = sys.modules["homeassistant.helpers.update_coordinator"]
    helpers.DataUpdateCoordinator = Coordinator
    helpers.CoordinatorEntity = Entity
    sensors = sys.modules["homeassistant.components.sensor"]
    sensors.SensorEntity = sensors.RestoreSensor = object
    sensors.SensorEntityDescription = Description
    selects = sys.modules["homeassistant.components.select"]
    selects.SelectEntity = object
    selects.SelectEntityDescription = Description
    numbers = sys.modules["homeassistant.components.number"]
    numbers.NumberEntity = object
    numbers.NumberEntityDescription = Description
    sys.modules["homeassistant.exceptions"].HomeAssistantError = ValueError


@pytest.fixture
def bookoo():
    with patch.dict(sys.modules):
        install_ha_stubs()
        yield load_integration(Path(__file__).parents[1], "bookoo_test")


def packet(weight, flow, ms=0):
    """Encode signed hundredths and milliseconds with a valid checksum."""
    data = bytearray([3, 11]) + ms.to_bytes(3, "big") + bytes([1])
    for value, size in ((weight, 3), (flow, 2)):
        data.append(45 if value < 0 else 43)
        data.extend(abs(value).to_bytes(size, "big"))
    data.extend([96, 0, 100, 1, 0, 0])
    data.append(reduce(xor, data))
    return data


async def setup_scale(bookoo, options):
    """Register the actual live sensor callbacks in platform order."""
    coordinator, sensor = bookoo
    entry = SimpleNamespace(
        title="Test scale",
        options=options,
        data={"address": "AA:BB:CC:DD:EE:FF", "is_valid_scale": True},
        add_update_listener=Mock(),
        async_on_unload=Mock(),
    )
    instance = entry.runtime_data = coordinator.BookooCoordinator(None, entry)
    instance.scale.connected = True
    entities = []
    await sensor.async_setup_entry(None, entry, entities.extend)
    assert [s.entity_description.key for s in entities[:3]] == [
        "weight",
        "flow_rate",
        "timer",
    ]
    for entity in entities[:3]:
        instance.listeners.append(entity._handle_coordinator_update)
    return instance, entities[:3]


@pytest.mark.asyncio
async def test_firmware_options_are_local_and_match_commands(bookoo):
    """Changing compatibility mode must not send commands or affect filtering."""
    select = importlib.import_module("bookoo_test.select")
    number = importlib.import_module("bookoo_test.number")
    powder = next(d for d in number.NUMBERS if d.key == "powder_weight")
    assert (powder.native_min_value, powder.native_max_value) == (0.1, 999.9)
    instance, _ = await setup_scale(bookoo, {"idle_filter": True})
    entry = instance.config_entry
    update = entry.add_update_listener.call_args.args[0]
    beeper = select.BookooSelect(instance, select.SELECTS[0])
    beeper.async_write_ha_state = Mock()
    assert beeper.options == ["0", "1", "2", "3"]
    with pytest.raises(ValueError):
        await beeper.async_select_option("4")
    initial_filter = instance._idle_filter
    entry.options = {"legacy_beeper": True, "idle_filter": True}
    await update(None, entry)
    assert instance._idle_filter is initial_filter and instance.scale._queue.empty()
    assert beeper.options == ["0", "1", "2", "3", "4", "5"]
    await beeper.async_select_option("5")
    assert instance.scale._queue.get_nowait()[1] == bytes.fromhex("030a0200050e")
    entry.options = {"legacy_beeper": False, "idle_filter": True}
    await update(None, entry)
    assert beeper.options == ["0", "1", "2", "3"]
    assert instance.scale._queue.empty()


@pytest.mark.asyncio
@pytest.mark.parametrize("options", [{}, {"idle_filter": False}])
async def test_default_preserves_every_live_sample(bookoo, options):
    """No clock, rounding, throttle or deduplication on the default path."""
    instance, sensors = await setup_scale(bookoo, options)
    bookoo[0].monotonic = Mock(side_effect=AssertionError("filter ran while off"))
    samples = [(0, 0, 0), (-1, -3, 0), (1, 3, 0), (1, 3, 0)] * 100
    samples += [
        (49, 50, 0),
        (50, 51, 0),
        (51, 53, 1),
        (3581, 133, 25678),
        (3602, 1, 25678),
    ]
    for sample in samples:
        await instance.scale.on_bluetooth_data_received(None, packet(*sample))
    assert [s.writes for s in sensors] == [
        [w / 100 for w, _, _ in samples],
        [f / 100 for _, f, _ in samples],
        [t / 1000 for _, _, t in samples],
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "wake",
    [(-19, 1, 0), (-21, -1, 0), (-20, 10, 0), (-20, -10, 0), (-20, 1, 1)],
)
async def test_immediate_wake_and_rearm(bookoo, wake):
    """A single activity packet exits idle, even when the timer is stopped."""
    instance, sensors = await setup_scale(bookoo, {"idle_filter": True})
    clock = bookoo[0].monotonic = Mock()
    for now in [0, 1, 1.99, 2, 2.1, 3]:
        clock.return_value = now
        await instance.scale.on_bluetooth_data_received(None, packet(-20, 3))
    instance.async_update_listeners()  # Periodic HA refresh must not leak noise.
    assert [s.writes for s in sensors] == [[-0.2] * 7, [0.03] * 3 + [0], [0] * 7]
    await instance.scale.on_bluetooth_data_received(None, packet(*wake))
    assert [s.writes[-1] for s in sensors] == [
        wake[0] / 100,
        wake[1] / 100,
        wake[2] / 1000,
    ]
    await instance.scale.on_bluetooth_data_received(None, packet(10, -1))
    assert [s.writes[-1] for s in sensors] == [0.1, -0.01, 0]


@pytest.mark.asyncio
async def test_hot_toggle_and_reconnect(bookoo):
    """Disabling while idle immediately restores the latest raw sample."""
    instance, sensors = await setup_scale(bookoo, {})
    entry = instance.config_entry
    update = entry.add_update_listener.call_args.args[0]
    clock = bookoo[0].monotonic = Mock(return_value=0)
    scale = instance.scale
    await scale.on_bluetooth_data_received(None, packet(10, -2))
    entry.options = {"idle_filter": True}
    await update(None, entry)
    for now in (1, 2, 3):
        clock.return_value = now
        await scale.on_bluetooth_data_received(None, packet(-12, 3))
        assert instance.idle == (now == 3)
    assert [s.native_value for s in sensors] == [-0.12, 0, 0]
    assert (scale.weight, scale.flow_rate) == (-0.12, 0.03)
    entry.options = {"idle_filter": False}
    await update(None, entry)
    assert [s.writes[-1] for s in sensors] == [-0.12, 0.03, 0]
    entry.options = {"idle_filter": True}
    await update(None, entry)
    for now in (4, 5, 6):
        clock.return_value = now
        await scale.on_bluetooth_data_received(None, packet(10, 1))
    assert instance.idle
    instance._async_handle_link_loss()
    instance.async_update_listeners()
    assert [s.writes[-1] for s in sensors] == [None, None, None]
    scale.connected = True
    await scale.on_bluetooth_data_received(None, packet(10, 1))
    assert [s.writes[-1] for s in sensors] == [0.1, 0.01, 0]
    assert scale is instance.scale and scale._queue.empty()


@pytest.mark.asyncio
async def test_automatic_start_and_stopped_timer_keep_full_resolution(bookoo):
    """Include automatic start before the first tick and post-stop drips."""
    instance, sensors = await setup_scale(bookoo, {"idle_filter": True})
    clock = bookoo[0].monotonic = Mock(return_value=0)
    receive = instance.scale.on_bluetooth_data_received
    for now in (0, 1, 2):
        clock.return_value = now
        await receive(None, packet(2, 1))
    assert instance.idle
    for event in (1, 0):
        data = bytearray([3, 13, event] + [0] * 16)
        data.append(reduce(xor, data))
        await receive(None, data)
        assert not instance.idle
        assert [s.writes[-1] for s in sensors] == [0.02, 0.01, 0]
        clock.return_value += 4
        if event == 1:
            await receive(None, packet(2, 1))
            assert not instance.idle
    assert instance.scale.automatic_mode_event_sequence == 2
    for second in range(10):
        clock.return_value += 1
        await receive(None, packet(second, 1, 30000))
        assert not instance.idle
        assert sensors[0].writes[-1] == second / 100


@pytest.mark.asyncio
async def test_quiet_time_needs_fresh_weight_packets(bookoo):
    """A stalled stream is not evidence that the scale is idle."""
    instance, sensors = await setup_scale(bookoo, {"idle_filter": True})
    clock = bookoo[0].monotonic = Mock(return_value=0)
    receive = instance.scale.on_bluetooth_data_received
    await receive(None, packet(15, -3))
    clock.return_value = 5
    instance.async_update_listeners()
    powder = bytearray([3, 15, 43, 0, 7, 208] + [0] * 13)
    powder.append(reduce(xor, powder))
    await receive(None, powder)
    assert instance.scale.powder_weight == 20
    assert not instance.idle
    for now in (6, 7):
        clock.return_value = now
        await receive(None, packet(15, -3))
        assert [s.writes[-1] for s in sensors] == [0.15, -0.03, 0]
    clock.return_value = 8
    await receive(None, packet(15, -3))
    assert instance.idle
    clock.return_value = 13
    instance.async_update_listeners()
    assert [s.writes[-1] for s in sensors] == [0.15, 0, 0]


@pytest.mark.asyncio
async def test_three_minutes_of_noise_are_isolated_per_scale(bookoo):
    """Enabling one scale never filters another scale's live stream."""
    filtered, quiet = await setup_scale(bookoo, {"idle_filter": True})
    raw, live = await setup_scale(bookoo, {})
    clock = bookoo[0].monotonic = Mock()
    for tick in range(1800):
        clock.return_value = tick / 10
        data = packet((-20, 0, 20)[tick % 3], (3, -3)[tick % 2])
        await filtered.scale.on_bluetooth_data_received(None, data)
        await raw.scale.on_bluetooth_data_received(None, data)
    assert [len(s.writes) for s in quiet] == [1800, 21, 1800]
    assert [len(s.writes) for s in live] == [1800, 1800, 1800]
    assert quiet[0].writes == live[0].writes
    assert quiet[2].writes == live[2].writes
    assert [s.native_value for s in quiet] == [0.2, 0, 0]
    assert [s.native_value for s in live] == [0.2, -0.03, 0]
    await filtered.scale.on_bluetooth_data_received(None, packet(51, 53))
    assert [s.writes[-1] for s in quiet] == [0.51, 0.53, 0]


@pytest.mark.asyncio
@pytest.mark.parametrize("grams", [-244.2, 50.0, 0.0])
async def test_quiet_flow_at_any_weight(bookoo, grams):
    """Replay the reported idle ranges, including negative cup weight."""
    instance, (weight, flow, timer) = await setup_scale(bookoo, {"idle_filter": True})
    clock = bookoo[0].monotonic = Mock()
    receive = instance.scale.on_bluetooth_data_received
    base = round(grams * 100)
    for tick in range(4980):
        clock.return_value = tick / 10
        await receive(None, packet(base, (-8, 9, -5, 6)[tick % 4]))
    assert instance.idle
    assert weight.writes == [grams] * 4980
    assert timer.writes == [0] * 4980
    assert flow.writes == [-0.08, 0.09, -0.05, 0.06] * 5 + [0.0]
    assert instance.scale.flow_rate == 0.06
    # A slow drip wakes immediately. No rounding, even below 0.10 ml/s.
    for step in range(1, 61):
        clock.return_value = (4979 + step) / 10
        await receive(None, packet(base + step, 1))
        assert not instance.idle
        assert weight.writes[-1] == (base + step) / 100
        assert flow.writes[-1] == 0.01


@pytest.mark.asyncio
async def test_stability_span_timer_and_packet_gap(bookoo):
    """A fixed envelope cannot follow a drift. A paused timer keeps its value."""
    instance, (weight, flow, timer) = await setup_scale(bookoo, {"idle_filter": True})
    clock = bookoo[0].monotonic = Mock()
    receive = instance.scale.on_bluetooth_data_received
    for tick in range(31):
        clock.return_value = tick / 10
        await receive(None, packet(5000, 3, tick * 100))
        assert not instance.idle
    for tick in range(31, 51):
        clock.return_value = tick / 10
        await receive(None, packet(5000 + 30 * (tick % 2), 9, 3000))
    assert instance.idle and timer.writes[-1] == 3
    assert flow.writes[-1] == 0 and weight.writes[-1] == 50
    clock.return_value = 5.1
    await receive(None, packet(5031, 2, 3000))
    assert not instance.idle and flow.writes[-1] == 0.02
    for now in (6.1, 7.1, 8.1):
        clock.return_value = now
        await receive(None, packet(5031, 2, 3000))
    assert instance.idle
    clock.return_value = 10
    await receive(None, packet(5031, 4, 3000))
    assert not instance.idle and flow.writes[-1] == 0.04
    for tick in range(1, 31):
        clock.return_value = 10 + tick / 10
        await receive(None, packet(5031 + 31 * (tick % 2), 1, 3000))
        assert not instance.idle
    for now in (14, 15, 16):
        clock.return_value = now
        await receive(None, packet(5031, -2, 3000))
    assert instance.idle
    await receive(None, packet(5031, -1, 0))
    assert not instance.idle and timer.writes[-1] == 0 and flow.writes[-1] == -0.01


@pytest.mark.asyncio
@pytest.mark.parametrize("flow", [255, 256, 300, -300])
async def test_fast_flow_uses_both_bytes_and_wakes_immediately(bookoo, flow):
    """Keep the original aiobookoo high-byte regression out of the Ultra path."""
    instance, sensors = await setup_scale(bookoo, {"idle_filter": True})
    clock = bookoo[0].monotonic = Mock()
    receive = instance.scale.on_bluetooth_data_received
    for now in (0, 1, 2):
        clock.return_value = now
        await receive(None, packet(0, 3))
    assert instance.idle
    clock.return_value = 2.1
    await receive(None, packet(0, flow))
    assert not instance.idle
    assert sensors[1].writes[-1] == flow / 100


@pytest.mark.asyncio
@pytest.mark.parametrize("with_timer", [False, True])
async def test_brew_by_weight_from_idle(bookoo, with_timer):
    """Preserve the first drip, threshold crossings, stop packet and run-on."""
    instance, sensors = await setup_scale(bookoo, {"idle_filter": True})
    clock = bookoo[0].monotonic = Mock()
    receive = instance.scale.on_bluetooth_data_received
    for tick in range(31):
        clock.return_value = tick / 10
        await receive(None, packet(0, 6))
    assert instance.idle
    samples = [(1, 1), (10, 9), (49, 50), (50, 50), (51, 51)]
    samples += [(w, 125) for w in range(60, 3470, 10)]
    samples += [(3472, 132), (3473, 133), (3474, 131), (3500, 30), (3501, 1)]
    for tick, (w, f) in enumerate(samples, 1):
        clock.return_value = 3 + tick / 10
        ms = min(tick, len(samples) - 2) * 100 if with_timer else 0
        before = [len(sensor.writes) for sensor in sensors]
        await receive(None, packet(w, f, ms))
        assert [s.writes[n:] for s, n in zip(sensors, before)] == [
            [w / 100],
            [f / 100],
            [ms / 1000],
        ]
