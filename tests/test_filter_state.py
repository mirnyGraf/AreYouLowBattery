import json
import time
from types import SimpleNamespace
import battery_daemon as daemon

def test_invalid_root(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    path.write_text("[]")
    monkeypatch.setattr(daemon, "STATE_FILE", path)
    engine = SimpleNamespace(_smoothed_levels={})
    daemon.load_state(engine)
    assert engine._smoothed_levels == {}

def test_restore_valid_only(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    monkeypatch.setattr(daemon, "STATE_FILE", path)
    valid = dict(level=90, timestamp=time.time(), spike_val=None,
                 spike_ts=None, was_charging=False)
    path.write_text(json.dumps({"good": valid, "bad": [], "expired":
        dict(valid, timestamp=0), "invalid": dict(valid, level=101)}))
    engine = SimpleNamespace(_smoothed_levels={})
    daemon.load_state(engine)
    assert engine._smoothed_levels == {"good": valid}

def test_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(daemon, "STATE_FILE", tmp_path / "state.json")
    state = {"mouse": dict(level=80, timestamp=time.time(), spike_val=None,
                           spike_ts=None, was_charging=False)}
    daemon.save_state(SimpleNamespace(_smoothed_levels=state))
    engine = SimpleNamespace(_smoothed_levels={})
    daemon.load_state(engine)
    assert engine._smoothed_levels == state
