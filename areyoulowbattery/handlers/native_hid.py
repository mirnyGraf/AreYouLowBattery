"""Linux battery-only HID queries for the two verified receivers.

Protocol references: werquess/ajazz-aj139-macos PROTOCOL.md (MIT);
ferloom/Wireless-Device-Battery-Monitor src/drivers/aula.rs.
No configuration writes, no cached readings, no input reports logged.
"""
import logging
import time
from pathlib import Path

from areyoulowbattery.handlers.base import BaseProtocolHandler
from areyoulowbattery.models import BatteryStatus
from areyoulowbattery.transport import HidrawTransport

log = logging.getLogger("battery_daemon.native")


def aula_request(sequence):
    packet = bytearray(20)
    packet[:3] = bytes((0x13, 0x4A, sequence & 1))
    packet[19] = sum(packet[:19]) & 255
    return bytes(packet)


def decode_aula(data):
    if (len(data) == 20 and data[0] == 0x13
            and data[1] & 0x7F == 0x4A
            and data[19] == sum(data[:19]) & 255
            and 1 <= data[5] <= 100):
        return data[5], data[6] >> 4 == 1
    return None


def ajazz_request():
    return bytes.fromhex("00 55 30 a5 2e 2e") + bytes(59)


def decode_ajazz(data):
    if len(data) == 64 and data[:3] == b"\xaa\x30\xa5" and 1 <= data[8] <= 100:
        return data[8], data[9] != 0
    return None


def cable_present():
    for path in Path("/sys/bus/usb/devices").glob("*"):
        try:
            if ((path / "idVendor").read_text().strip().lower() == "a8a4"
                    and (path / "idProduct").read_text().strip().lower() == "2255"):
                return True
        except OSError:
            continue
    return False


def unavailable(reason, powered=False):
    return BatteryStatus(None, is_connected=False, is_charging=powered, details=reason)


def query(dev, descriptor, request, decode, attempts, wait, relevant):
    # Reject unexpected collections even if the VID/PID matches.
    desc = Path("/sys/class/hidraw") / Path(dev.dev_path).name / "device/report_descriptor"
    if not desc.read_bytes().startswith(descriptor):
        return unavailable("Unexpected HID descriptor")
    with HidrawTransport(dev.dev_path) as transport:
        for attempt in range(attempts):
            packet = request(attempt)
            log.info("%s TX %s", dev.dev_path, packet.hex(" "))
            transport.write_output_report(packet)
            end = time.monotonic() + wait
            while time.monotonic() < end:
                data = transport.read_input_report(128, min(0.2, max(0, end-time.monotonic())))
                if transport.had_read_error:
                    return unavailable("HID read error")
                if not data or not relevant(data):
                    continue
                log.info("%s RX %s", dev.dev_path, data.hex(" "))
                result = decode(data)
                if result is not None:
                    return BatteryStatus(result[0], is_charging=result[1], details="Raw receiver reading")
    return unavailable("No valid battery response")


class NativeAulaHandler(BaseProtocolHandler):
    def read_battery(self, dev, profile):
        try:
            return query(dev, bytes.fromhex("06 02 ff 09 02"), aula_request,
                         decode_aula, 4, 1.3,
                         lambda r: len(r) == 20 and r[0] == 0x13 and r[1] & 0x7F == 0x4A)
        except OSError as exc:
            log.warning("AULA query failed: %s", exc)
            return unavailable(str(exc))


class NativeAjazzHandler(BaseProtocolHandler):
    def read_battery(self, dev, profile):
        try:
            status = query(dev, bytes.fromhex("06 01 ff 09 10"), lambda _: ajazz_request(),
                           decode_ajazz, 1, 4.0,
                           lambda r: len(r) == 64 and r[:2] == b"\xaa\x30")
        except OSError as exc:
            log.warning("AJAZZ query failed: %s", exc)
            status = unavailable(str(exc))
        # Cable enumeration is a power indication, not proof of charging current.
        status.is_charging = status.is_charging or cable_present()
        return status
