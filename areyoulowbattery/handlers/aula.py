import os
import sys
import time
from pathlib import Path
from threading import Lock
from typing import Optional

from areyoulowbattery.handlers.base import BaseProtocolHandler
from areyoulowbattery.models import BatteryStatus, DeviceProfile
from areyoulowbattery.transport import HidrawDevice


class AulaHandler(BaseProtocolHandler):

    # Комментарии: общий кеш для всех экземпляров обработчика.
    # Движок создаёт новый экземпляр при каждом опросе.
    _cache = {}
    _lock = Lock()
    POLL_INTERVAL = 300

    def read_battery(
        self,
        dev: HidrawDevice,
        profile: DeviceProfile,
    ) -> Optional[BatteryStatus]:

        with self._lock:
            key = dev.dev_path
            now = time.monotonic()
            cached = self._cache.get(key)

            # Комментарии: возвращаем сохранённый результат,
            # не обращаясь повторно к клавиатуре.
            if cached and now - cached[0] < self.POLL_INTERVAL:
                return cached[1]

            status = self._query_battery(dev)

            # Комментарии: если устройство не отвечает,
            # сохраняем предыдущий заряд как устаревший.
            if (
                status.percentage is None
                and cached
                and cached[1].percentage is not None
            ):
                status = BatteryStatus(
                    percentage=cached[1].percentage,
                    is_connected=False,
                    details="Cached: AULA unavailable",
                )

            self._cache[key] = (now, status)
            return status

    def _query_battery(self, dev: HidrawDevice) -> BatteryStatus:

        driver_path = Path(os.environ.get("AULA_DRIVER_PATH", str(Path.home() / "projects" / "aula-f75-hub"))).expanduser()

        if not driver_path.is_dir():
            return BatteryStatus(
                percentage=None,
                is_connected=False,
                details="AULA driver not installed",
            )

        if str(driver_path) not in sys.path:
            sys.path.insert(0, str(driver_path))

        try:
            from aula.device import Keyboard

            with Keyboard(path=dev.dev_path, timeout=0.5) as keyboard:
                battery = keyboard.get_battery()

            if battery is None or not 0 <= battery <= 100:
                return BatteryStatus(
                    percentage=None,
                    is_connected=False,
                    details="Battery level unavailable",
                )

            return BatteryStatus(
                percentage=battery,
                is_connected=True,
                details="AULA battery (experimental)",
            )

        except Exception as error:
            return BatteryStatus(
                percentage=None,
                is_connected=False,
                details=f"AULA: {error}",
            )
