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

        engine._smoothed_levels = {
            key: value
            for key, value in data.items()
            if 0 <= now - value["timestamp"] <= STATE_TTL
        }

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
            devices = engine.poll_all_devices()
            save_state(engine)

            for profile, status in devices:
                logger.info(
                    "%s: %s%% | connected=%s | charging=%s",
                    profile.name,
                    status.percentage,
                    status.is_connected,
                    status.is_charging,
                )

        except Exception:
            logger.exception("Battery polling failed")

        elapsed = time.monotonic() - started
        time.sleep(max(1, POLL_INTERVAL - elapsed))


if __name__ == "__main__":
    main()
