"""WOOX R7049 Zigbee smoke detector."""

import zigpy.types as t

from zigpy.zcl import foundation
from zhaquirks.tuya import TuyaPowerConfigurationCluster2AAA
from zhaquirks.tuya.builder import TuyaQuirkBuilder
from zigpy.quirks.v2 import EntityType

class WooxBatteryCluster(TuyaPowerConfigurationCluster2AAA):
    """Preserve the last valid battery value."""

    BATTERY_PERCENTAGE_REMAINING = 0x0021

    def _update_attribute(self, attrid, value):

        if attrid == self.BATTERY_PERCENTAGE_REMAINING:

            if value is None or value not in (20, 100, 200):
                return

        super()._update_attribute(attrid, value)

def self_test_text(value):

    if value is None:
        return None

    return {
        0: "Checking",
        1: "Passed",
        2: "Failed",
        3: "Other result",
    }.get(int(value), f"Unknown state ({value})")

def fault_status_text(value):

    if value is None:
        return None

    value = int(value)

    if value == 0:
        return "No fault reported"

    return f"Fault reported (0x{value:02X})"

builder = (
    TuyaQuirkBuilder("_TZE200_bxdyeaa9", "TS0601")

    .tuya_smoke(dp_id=1)

    .tuya_binary_sensor(
        dp_id=8,
        attribute_name="self_test",
        entity_type=EntityType.DIAGNOSTIC,
        translation_key="self_test",
        fallback_name="Detector self-test",
    )

    .tuya_dp_attribute(
        dp_id=9,
        attribute_name="self_test_result",
        type=t.uint8_t,
        access=foundation.ZCLAttributeAccess.Read
        | foundation.ZCLAttributeAccess.Report,
    )

    .tuya_dp_attribute(
        dp_id=11,
        attribute_name="fault_status",
        type=t.bitmap8,
        access=foundation.ZCLAttributeAccess.Read
        | foundation.ZCLAttributeAccess.Report,
    )

    .tuya_dp(
        dp_id=14,
        ep_attribute=WooxBatteryCluster.ep_attribute,
        attribute_name="battery_percentage_remaining",
        converter=lambda x: {
            0: 20,
            1: 100,
            2: 200
        }.get(int(x), 255),
    )

    .adds(WooxBatteryCluster)

    .skip_configuration()
)

import inspect

supports_converter = (
    "attribute_converter"
    in inspect.signature(builder.sensor).parameters
)

for attribute, translation, name, converter in (
    (
        "self_test_result",
        "self_test_result",
        "Self-test result",
        self_test_text,
    ),
    (
        "fault_status",
        "fault_status",
        "Fault diagnostics",
        fault_status_text,
    ),
):

    options = {
        "attribute_name": attribute,
        "cluster_id": 0xEF00,
        "endpoint_id": 1,
        "entity_type": EntityType.DIAGNOSTIC,
        "translation_key": translation,
        "fallback_name": name,
    }

    if supports_converter:
        options["attribute_converter"] = converter

    builder.sensor(**options)

builder.add_to_registry()
