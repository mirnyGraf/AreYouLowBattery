import json
import logging
import os
import time
from pathlib import Path

from areyoulowbattery.engine import BatteryEngine

POLL_INTERVAL = 300
STATE_TTL = 900

STATE_FILE = (
    Path.home()
    / ".cache"
    / "areyoulowbattery"
    / "filter-state.json"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

logger = logging.getLogger("battery_daemon")


def load_state(engine):
    # Комментарии: восстанавливаем только актуальную историю.
    try:
        data = json.loads(STATE_FILE.read_text())
        now = time.time()

        if not isinstance(data, dict):
            raise ValueError("Invalid filter state")

        restored = {}
        for key, value in data.items():
            if not isinstance(value, dict):
                continue
            timestamp = value.get("timestamp")
            level = value.get("level")
            spike = value.get("spike_val")
            spike_ts = value.get("spike_ts")
            if (
                type(timestamp) not in (int, float)
                or not 0 <= now - timestamp <= STATE_TTL
                or type(level) is not int or not 0 <= level <= 100
                or type(value.get("was_charging")) is not bool
                or (spike is not None and (
                    type(spike) is not int or not 0 <= spike <= 100
                    or type(spike_ts) not in (int, float)
                    or not 0 <= now - spike_ts <= STATE_TTL
                ))
            ):
                continue
            restored[key] = value
        engine._smoothed_levels = restored

        logger.info(
            "Restored filter state: %s devices",
            len(engine._smoothed_levels),
        )

    except FileNotFoundError:
        logger.info("No saved filter state")

    except (OSError, ValueError, KeyError, TypeError):
        logger.warning("Cannot restore filter state")


def save_state(engine):
    # Комментарии: атомарная запись защищает JSON
    # от повреждения при внезапной остановке процесса.
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

    temporary = STATE_FILE.with_suffix(".tmp")

    temporary.write_text(
        json.dumps(engine._smoothed_levels)
    )

    os.replace(temporary, STATE_FILE)


def main():
    engine = BatteryEngine()
    load_state(engine)

    logger.info("Battery daemon started")

    while True:
        started = time.monotonic()

        try:
            devices = engine.poll_all_devices(force=True)
            save_state(engine)

            for profile, status in devices:
                logger.info(
                    "%s: %s%% | connected=%s | charging=%s | details=%s",
                    profile.name,
                    status.percentage,
                    status.is_connected,
                    status.is_charging,
                    status.details,
                )

        except Exception:
            logger.exception("Battery polling failed")

        elapsed = time.monotonic() - started
        time.sleep(max(1, POLL_INTERVAL - elapsed))


if __name__ == "__main__":
    main()
