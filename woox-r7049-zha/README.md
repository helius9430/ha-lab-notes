# WOOX R7049 smoke alarm in Home Assistant (ZHA)

**Lab note • December 2026 • helius9430**

![WOOX R7049 retail packaging](images/woox-r7049-box.jpg)

*My WOOX R7049 retail packaging, showing the detector and model number.*

![Front view of the WOOX R7049](https://www.zigbee2mqtt.io/images/devices/R7049.png)

*Front view of the device, from the [Zigbee2MQTT device documentation](https://www.zigbee2mqtt.io/devices/R7049.html).*

## What I wanted to achieve

I installed five WOOX R7049 Zigbee smoke alarms in a Home Assistant setup using Zigbee Home Automation (ZHA). They paired successfully, but the original ZHA device handler did not provide the smoke and battery entities I needed. The device even appeared as a smart plug in the diagnostics.

Rather than replacing the coordinator or moving the whole network to Zigbee2MQTT, I investigated the manufacturer's Tuya datapoints and created a dedicated ZHA quirk.

The result is a local Zigbee integration with smoke, battery and self-test entities, plus a shared Home Assistant automation for iPhone notifications.

> [!IMPORTANT]
> This is an experimental, supplementary monitoring integration, not a certified fire alarm system. Keep the smoke alarms installed and operating independently as required by their manufacturer. The software notification tests passed; the complete physical smoke-to-phone alarm path has not yet been verified. Do not rely on Home Assistant or a phone notification as your only fire warning.

## Tested configuration

| Component | Version / identifying data |
|---|---|
| Smoke alarm | WOOX R7049 |
| Units in setup | 5 |
| Zigbee model | `TS0601` |
| Manufacturer fingerprint | `_TZE200_bxdyeaa9` |
| Device firmware (observed) | `0x00000043` |
| Coordinator | Home Assistant Connect ZBT-2 |
| Home Assistant Core | 2026.12.3 |
| ZHA | 2.5.2 |
| ZHA Quirks | 2.5.1 |
| Manufacturer-specific cluster | `0xEF00`, endpoint 1 |

The quirk deliberately targets this exact manufacturer/model fingerprint. Other smoke alarms sold as TS0601, or even under the same retail name, may use different datapoints.

## 1. What the Zigbee logs revealed

The alarm sends separate Tuya datapoint reports rather than a complete snapshot every time it communicates.

| DP | Meaning | Observation |
|---|---|---|
| 1 | Smoke state | Normal state (1) received; smoke alarm mapping (0) follows the reference implementation and still needs a physical test. |
| 8 | Self-test active | 1 at start and 0 at completion, observed during button tests. |
| 9 | Self-test result | Value 1 observed after successful local self-test. |
| 11 | Fault diagnostics | Value 0 observed; non-zero fault conditions not physically tested. |
| 14 | Battery level | Value 2 observed with fresh batteries; device reports categories, not a measured percentage. |

A typical button-test sequence was DP 8 = 1, DP 9 = 1, then DP 8 = 0. One recorded test took approximately 10 seconds. The button test did **not** activate the smoke entity. This is why self-test and smoke detection must be exposed separately.

### Battery reporting: an important limitation

The device implements three battery levels, also documented by [Zigbee2MQTT](https://www.zigbee2mqtt.io/devices/R7049.html). The chosen mapping is:

| Raw DP 14 | Category | Displayed value | Zigbee battery attribute |
|---:|---|---:|---:|
| 0 | Low | 10% | 20 |
| 1 | Medium | 50% | 100 |
| 2 | High | 100% | 200 |

The Zigbee battery percentage attribute uses half-percent units. These displayed percentages are **labels for three categories**, not measured remaining capacity. A low battery warning means the batteries should be replaced according to the manufacturer's instructions.

When testing the `query_data` command, the detector returned successful acknowledgements but did not send the requested battery or fault values. Battery and diagnostic reports were observed after a power cycle. Later, during a retained log window of 2 h 2 min, none of the five detectors transmitted a fresh DP 14 value. One detector did request the local time, confirming that being reachable does not imply a fresh battery report.

I therefore kept passive reporting and the last valid battery state rather than repeatedly querying the devices. The actual battery reporting interval remains unknown.

## 2. Install the custom ZHA quirk

The complete English-language version of the quirk is provided in [woox_r7049.py](woox_r7049.py). It preserves the logic used in my installation; only the diagnostic display labels have been translated from Czech.

1. Make a backup of your Home Assistant configuration. Check the device's manufacturer and model in its Zigbee information.
2. Create the directory `/config/custom_zha_quirks/` in your Home Assistant configuration directory if it does not exist.
3. Save `woox_r7049.py` in that directory.
4. Add the custom quirk path to `configuration.yaml`, merging it into any existing `zha:` section rather than adding a second section.

```yaml
zha:
  custom_quirks_path: /config/custom_zha_quirks/
```

5. Validate the Home Assistant configuration and restart Home Assistant. Check the ZHA logs for import errors and open the device to inspect the new entities. In this installation, the matching devices were already paired and did not need to be removed or re-paired.
6. Verify each entity and carry out the manufacturer's prescribed local alarm test. If the device fingerprint differs, do not assume the mappings are compatible.

### Lessons from development

- The `translation_key` is needed for these diagnostic entities in the tested version.
- Passing `converter` into `tuya_battery()` raised a TypeError. Using `tuya_dp()` with a custom power configuration cluster solved the mapping problem.
- The power cluster filters invalid values so an unknown report does not overwrite the last valid category. After a restart, previously reported values were restored in our installation.
- Passing `attribute_converter` directly into `tuya_sensor()` also caused an import error. Registering the raw attributes with `tuya_dp_attribute()` and then creating the sensors with `sensor()` allowed the diagnostics to be displayed as readable text. The implementation checks whether the installed builder supports the converter and falls back to numeric display if it does not.

These messages were a useful reminder to verify the API against the installed ZHA Quirks version, not simply assume examples from an older release will work.

## 3. Home Assistant notifications

The example [smoke_notifications.yaml](smoke_notifications.yaml) is a reusable version of the automation used in this experiment. Replace the illustrative sensor entity IDs and the mobile notification action with the names in your installation, and add each of your devices to both smoke trigger lists and the corresponding battery trigger list.

The automation sends:
- A critical iOS alert when a smoke entity changes to `on`.
- A normal maintenance alert when a battery changes from above 10% (or unknown) to 10% or below.
- A normal maintenance alert if a smoke entity remains `unavailable` for one minute.

Enable critical alerts for the Home Assistant Companion app in the iPhone's notification settings. The critical push flag and maximum sound volume are used only for the smoke alert. See the [Companion documentation](https://companion.home-assistant.io/docs/notifications/critical-notifications/).

**Availability caveat:** the one-minute delay starts only after ZHA marks a sensor unavailable. In my setup the battery-powered device availability threshold was six hours, so the warning is not a one-minute loss-of-radio detector. Check your own ZHA settings, and remember that a restart can interrupt a pending automation delay. A cached diagnostic value is not proof that the detector is still communicating.

## 4. Validation results

| Test | Result |
|---|---|
| Five matching detectors paired and visible in ZHA | Passed |
| Custom quirk loaded for matching devices | Passed |
| Physical test button: self-test active and result received | Passed |
| High battery category reported and displayed | Passed |
| Cached diagnostic display restored after restart | Passed |
| Simulated battery state of 10%: phone notification | Passed |
| Simulated smoke entity: critical iPhone alert in silent mode | Passed |
| Simulated unavailable state lasting 60 seconds: notification | Passed |
| Physical low / medium battery reports | Not independently tested |
| Physical detector fault states | Not tested |
| Actual smoke alarm to Zigbee to phone | **Pending** |

The three automation tests used Developer Tools → States to simulate entity changes, without creating smoke. They validate the HA automation and notification path only, not the detector or radio path. If testing your own setup, first check whether changes would trigger other alarms or external actions, keep all independent alarms operational, and restore the actual entity state afterward.

The next step is to verify the physical smoke detection and Zigbee alarm transmission using a manufacturer-approved test method. Never use an open flame to test the alarm. Do not mistake a successful self-test or simulated notification for a verified smoke-detection chain.

## References

- [Home Assistant ZHA documentation](https://www.home-assistant.io/integrations/zha/)
- [ZHA device handlers / Tuya quirks](https://github.com/zigpy/zha-device-handlers)
- [Zigbee2MQTT: WOOX R7049](https://www.zigbee2mqtt.io/devices/R7049.html)
- [Zigbee2MQTT fingerprint support commit](https://github.com/Koenkk/zigbee-herdsman-converters/commit/8fce3e8)
- [WOOX R7049 quick-start manual (manufacturer document hosted by Techly)](https://www.techly.com/amfilerating/file/download/file_id/18139/)
- [Home Assistant Companion: critical notifications](https://companion.home-assistant.io/docs/notifications/critical-notifications/)

*This article documents a specific home lab installation and its observed results. It is not an official WOOX or Home Assistant integration.*
