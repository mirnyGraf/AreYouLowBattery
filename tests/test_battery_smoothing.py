from unittest.mock import patch

from areyoulowbattery.engine import BatteryEngine
from areyoulowbattery.models import BatteryStatus


def make_engine():
    engine = BatteryEngine.__new__(BatteryEngine)
    engine._smoothed_levels = {}
    return engine


def sample(engine, percentage, timestamp, charging=False,
           connected=True):

    # Комментарии: подменяем системное время,
    # чтобы не ждать реальные пять минут между тестами.
    with patch(
        "areyoulowbattery.engine.time.time",
        return_value=timestamp,
    ):
        status = BatteryStatus(
            percentage=percentage,
            is_charging=charging,
            is_connected=connected,
        )
        return engine._filter_battery_jitter("AJAZZ", status)


def test_discharge():
    engine = make_engine()
    assert sample(engine, 93, 1000).percentage == 93
    assert sample(engine, 90, 1300).percentage == 90


def test_upward_spike():
    engine = make_engine()
    sample(engine, 90, 1000)
    assert sample(engine, 93, 1300).percentage == 90


def test_sustained_increase():
    engine = make_engine()
    sample(engine, 90, 1000)
    assert sample(engine, 93, 1300).percentage == 90
    assert sample(engine, 92, 1600).percentage == 92


def test_charging():
    engine = make_engine()
    sample(engine, 90, 1000)
    assert sample(
        engine, 95, 1300, charging=True
    ).percentage == 95


def test_reconnection():
    engine = make_engine()
    sample(engine, 50, 1000)
    sample(engine, None, 1300, connected=False)
    assert sample(engine, 100, 1600).percentage == 100


def test_stale_history():
    engine = make_engine()
    sample(engine, 50, 1000)
    assert sample(engine, 95, 2000).percentage == 95
