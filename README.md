# HA Lab Notes

Hands-on experiments with Home Assistant, Zigbee and ESPHome. Practical notes from real hardware, including what worked, what did not, and reproducible configuration examples.

## Experiments

| Project | Status |
| --- | --- |
| [WOOX R7049 smoke alarm in Home Assistant (ZHA)](woox-r7049-zha/README.md) | Integration and simulated notifications verified; physical smoke-to-phone test pending |
| [From Silence to Speech: Build a Local Home Assistant Speaker with ESP32-C6 & MAX98357A](esp32-c6-tts-speaker/README.md) | Local Piper Czech speech verified; playback stability under investigation |
| [🔐 Beyond the Keypad: Turn Your ESP32 Touch Display into a Smart Home Alarm Panel](tessera-alarm-panel/README.md) | Custom Alarmo interface on three panels; source tag v0.4.135 deployed; patch-preserving OTA scheduler configured |
| [🤖 Let AI Do the Maintenance: Automated Home Assistant Updates with OpenAI](ai-ha-maintenance/README.md) | Tested local REST updates and repair-based restart; audit and opt-in lab examples |

Each article describes the test setup, firmware/software versions, configuration and limitations. Examples are anonymized and require customization for your installation.
