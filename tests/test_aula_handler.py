from types import SimpleNamespace
from unittest.mock import patch
from areyoulowbattery.handlers.aula import AulaHandler
from areyoulowbattery.models import BatteryStatus

def test_cache_shared_between_handlers(monkeypatch):
    monkeypatch.setattr(AulaHandler, "_cache", {})
    dev = SimpleNamespace(dev_path="/dev/test-aula")
    status = BatteryStatus(80)
    with patch.object(AulaHandler, "_query_battery", return_value=status) as query:
        with patch("areyoulowbattery.handlers.aula.time.monotonic", return_value=100):
            assert AulaHandler().read_battery(dev, None).percentage == 80
            assert AulaHandler().read_battery(dev, None).percentage == 80
        assert query.call_count == 1
        with patch("areyoulowbattery.handlers.aula.time.monotonic", return_value=400):
            AulaHandler().read_battery(dev, None)
        assert query.call_count == 2

def test_unavailable_is_not_zero(monkeypatch):
    monkeypatch.setattr(AulaHandler, "_cache", {})
    dev = SimpleNamespace(dev_path="/dev/test-aula")
    with patch.object(AulaHandler, "_query_battery", return_value=BatteryStatus(None, is_connected=False)):
        status = AulaHandler().read_battery(dev, None)
    assert status.percentage is None
    assert not status.is_connected
