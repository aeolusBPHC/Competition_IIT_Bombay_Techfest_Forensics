import pytest

from platform_parsers.betaflight.blackbox_parser import BetaflightBlackboxParser
from platform_parsers.common.registry import ParserRegistry


def write_header(tmp_path, firmware_type, revision):
    path = tmp_path / "physical_f405.bbl"
    path.write_text(
        "H Product:Blackbox flight data recorder by Nicholas Sherlock\n"
        "H Data version:2\n"
        f"H Firmware type:{firmware_type}\n"
        f"H Firmware revision:{revision}\n"
        "H Board information:DAKE DAKEFPVF405\n"
    )
    return path


@pytest.mark.parametrize("firmware_type,revision,supported", [
    ("Cleanflight", "Betaflight 4.5.1 (norevision) STM32F405", True),
    ("Cleanflight", "4.5.1", False),
    ("Cleanflight", "Cleanflight 2.5.0", False),
    ("Cleanflight", "EmuFlight 0.4.0", False),
    ("Cleanflight", "not Betaflight 4.5.1", False),
    ("INAV", "Betaflight 4.5.1", False),
    ("EmuFlight", "Betaflight 4.5.1", False),
])
def test_legacy_attribution_requires_explicit_revision(tmp_path, firmware_type, revision, supported):
    path = write_header(tmp_path, firmware_type, revision)
    assert BetaflightBlackboxParser.identify(path)["supported"] is supported


def test_legacy_header_preserves_raw_identity_and_routes_to_betaflight(tmp_path):
    revision = "Betaflight 4.5.1 (norevision) STM32F405"
    path = write_header(tmp_path, "Cleanflight", revision)
    identification = BetaflightBlackboxParser.identify(path)
    assert identification["indicators"]["firmware_type"] == "Cleanflight"
    assert identification["indicators"]["attribution"] == "firmware_revision"
    assert ParserRegistry().detect(path)["platform"] == "Betaflight"
    metadata = BetaflightBlackboxParser(path).get_metadata()
    assert metadata.firmware == "Betaflight"
    assert metadata.firmware_version == revision
    assert metadata.metadata["firmware_type"] == "Cleanflight"
    assert metadata.metadata["headers"]["Board information"] == "DAKE DAKEFPVF405"


def modern_battery_log(vbatref):
    header = (
        "H Product:Blackbox flight data recorder by Nicholas Sherlock\n"
        "H Data version:2\n"
        "H Firmware type:Cleanflight\n"
        "H Firmware revision:Betaflight 4.5.1 (norevision) STM32F405\n"
        "H Field I name:time,vbatLatest,amperageLatest\n"
        "H Field I signed:0,0,1\n"
        "H Field I predictor:0,9,0\n"
        "H Field I encoding:1,3,0\n"
        f"H vbatref:{vbatref}\n"
        "H vbat_scale:160\n"
        "H currentSensor:0,120\n"
    ).encode()
    # Known wire values: 1,000,000 us; voltage delta -9; current 216 cA.
    return header + b"I\xc0\x84\x3d\x09\xb0\x03E\xffEnd of log\x00"


def test_modern_meter_values_are_not_converted_as_adc_samples(tmp_path):
    path = tmp_path / "modern.bbl"
    path.write_bytes(modern_battery_log(2284))
    battery = BetaflightBlackboxParser(path).extract_battery()
    assert len(battery) == 1
    assert battery[0].timestamp == 1.0
    assert battery[0].voltage_v == 22.75
    assert battery[0].current_a == 2.16
    assert battery[0].raw["vbatLatest"] == 2275
    assert battery[0].raw["amperageLatest"] == 216


def test_battery_calibration_headers_do_not_leak_between_sessions(tmp_path):
    path = tmp_path / "multi.bbl"
    path.write_bytes(modern_battery_log(2284) + modern_battery_log(1200))
    battery = BetaflightBlackboxParser(path).extract_battery()
    assert [record.voltage_v for record in battery] == [22.75, 11.91]
    assert [record.raw["log_index"] for record in battery] == [0, 1]
    assert [record.raw["blackbox_headers"]["vbatref"] for record in battery] == ["2284", "1200"]


def test_unavailable_modern_meter_values_stay_unavailable():
    headers = {"Firmware revision": "Betaflight 4.5.1 (norevision) STM32F405"}
    assert BetaflightBlackboxParser._convert_voltage(None, headers) is None
    assert BetaflightBlackboxParser._convert_current(None, headers) is None
