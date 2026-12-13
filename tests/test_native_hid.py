from areyoulowbattery.handlers.native_hid import (
    aula_request, ajazz_request, decode_aula, decode_ajazz,
)

AULA_BATTERY = bytes.fromhex("13 4a 01 00 02 64 01 00 00 00 00 00 00 00 00 00 00 00 00 c5")
AULA_POWER = bytes.fromhex("13 4a 01 00 02 64 10 00 00 00 00 00 00 00 00 00 00 00 00 d4")
AJAZZ_62 = bytes.fromhex("aa 30 a5 2e 0a 00 00 00 3e 00") + bytes(54)
AJAZZ_61 = bytes.fromhex("aa 30 a5 47 0a 00 00 00 3d 00") + bytes(54)

def test_requests():
    assert aula_request(0) == bytes.fromhex("13 4a") + bytes(17) + b"\x5d"
    assert aula_request(1) == bytes.fromhex("13 4a 01") + bytes(16) + b"\x5e"
    assert ajazz_request() == bytes.fromhex("00 55 30 a5 2e 2e") + bytes(59)

def test_real_aula_reports():
    assert decode_aula(AULA_BATTERY) == (100, False)
    assert decode_aula(AULA_POWER) == (100, True)

def test_real_ajazz_reports():
    assert decode_ajazz(AJAZZ_62) == (62, False)
    assert decode_ajazz(AJAZZ_61) == (61, False)

def test_aula_rejects_echo_bad_checksum_and_short_report():
    assert decode_aula(aula_request(1)) is None
    assert decode_aula(AULA_BATTERY[:-1]) is None
    assert decode_aula(AULA_BATTERY[:-1] + b"\x00") is None

def test_ajazz_rejects_unrelated_or_invalid_reports():
    assert decode_ajazz(b"\xaa\xfa" + AJAZZ_62[2:]) is None
    assert decode_ajazz(AJAZZ_62[:-1]) is None
    assert decode_ajazz(AJAZZ_62[:8] + b"\xff" + AJAZZ_62[9:]) is None
    assert decode_ajazz(AJAZZ_62[:8] + b"\x00" + AJAZZ_62[9:]) is None
