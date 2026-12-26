# 🔊 From Silence to Speech: Build a Local Home Assistant Speaker with ESP32-C6 & MAX98357A

**HA Lab Notes · December 2026 · helius9430**

> 👍 **It speaks Czech!** With an ESP32-C6, a small I²S amplifier, and Home Assistant's local Piper TTS engine, I built a compact Wi-Fi announcement speaker. The most useful discovery was also the simplest: an unconnected shutdown pin made a perfectly working firmware sound completely silent.

![Breadboard prototype with ESP32-C6 and MAX98357A](images/breadboard-prototype.jpg)

*My working breadboard prototype after the SD jumper was added. The white wire connects the amplifier SD pin to the ESP32-C6 3.3 V pin.*

## 🎯 Project goals

- Play local test tones from Home Assistant.
- Control the test-tone volume directly in Home Assistant.
- Receive and play spoken announcements over Wi-Fi.
- Generate speech locally with Piper, without relying on an external speech service.

This is a **speaker endpoint for TTS and notifications**, not a complete voice assistant with a microphone or wake-word detection.

## 🧰 Hardware and test environment

| Component | Used in this experiment |
|---|---|
| Microcontroller | ESP32-C6 SuperMini-style board (generic ESP32-C6 firmware) |
| Amplifier | MAX98357A I²S Class-D breakout |
| Speaker | Passive speaker connected across the amplifier outputs |
| Software | ESPHome 2026.12.2 |
| Framework | ESP-IDF 6.1.1 |
| Home Assistant | Core 2026.12.3 |
| Speech engine | Piper via Wyoming Protocol |
| Voice | `cs_CZ-jirka-medium` |
| Audio | 16 kHz, 16-bit, single-channel WAV |
| Transport | Wi-Fi |

A suitable 4 Ω / 3 W speaker and a regulated 5 V supply with adequate current capacity are good starting points. Check the ratings of your actual hardware.

## 📸 A closer look at the modules

![ESP32-C6 SuperMini detail during breadboard testing](images/esp32-c6-detail.jpg)

*Actual ESP32-C6 board in my corrected test setup, including the white 3.3 V jumper.

![ESP32-C6 connections from another angle](images/esp32-c6-wiring-detail.jpg)

*Another view of the same corrected breadboard wiring.**

![ESP32-C6 SuperMini project pinout with six active header pins highlighted](images/esp32-c6-pinout.png)

*Original project pinout drawing, chip-side view with the USB-C connector at the top. Check the silkscreen on your own SuperMini board; other variants can differ. The right-side power pins and GPIO1–3 are highlighted. [Scalable SVG](images/esp32-c6-pinout.svg).*

![MAX98357A amplifier detail](images/max98357a-detail.jpg)

*Actual MAX98357A amplifier and speaker in the corrected setup. The white jumper connects to SD; GAIN remains unconnected.*

![MAX98357A pinout with GPIO numbers, power, gain and speaker connections](images/max98357a-pinout.png)

*Original pinout drawing matching this breakout's labels: LRC, BCLK, DIN, GAIN, SD, GND, VIN. [Scalable SVG](images/max98357a-pinout.svg).*

## 🔌 Wiring: one extra wire matters

| ESP32-C6 / supply | MAX98357A pin | Purpose |
|---|---|---|
| GPIO1 | DIN | I²S data |
| GPIO2 | BCLK | Bit clock |
| GPIO3 | LRC / LRCLK | Word select |
| 3.3 V | SD / SD_MODE | Enable amplifier (tested fix) |
| 5 V | VIN | Amplifier supply |
| GND | GND | Common ground |
| Not connected | GAIN | Default gain on this module |

The GPIO assignments above are specific to my board and configuration. Verify the pinout if you use another ESP32-C6 variant.

![Corrected connection schematic with each GPIO, power and speaker connection](images/corrected-wiring.png)

*Final corrected wiring: the green SD → 3.3 V link is the key change. [Scalable SVG](images/corrected-wiring.svg).*

```text
ESP32-C6                         MAX98357A
┌──────────────┐                 ┌──────────────┐
│ GPIO1 (DOUT) ├────────────────►│ DIN          │
│ GPIO2 (BCLK) ├────────────────►│ BCLK     OUT+├──┐
│ GPIO3 (LRCLK)├────────────────►│ LRC          │  │
│ 3.3V         ├────────────────►│ SD           │  🔊
│ 5V supply    ├────────────────►│ VIN      OUT-├──┘
│ GND          ├─────────────────┤ GND          │
└──────────────┘                 │ GAIN: open   │
                                 └──────────────┘
```

> [!WARNING]
> The speaker output is differential: connect the speaker between OUT+ and OUT−, **never** between either output and ground. Disconnect power before changing the wiring. Use a breakout and power supply compatible with your board, and begin testing at low volume.

## 🐛 The problem: No sound despite successful playback

At first, the ESPHome logs showed that the command reached the ESP32 and that playback had started and finished. There was still no sound from the speaker.

Some of the useful log messages were:

```text
Playing song test
i2s_audio.speaker: Starting
Created ring buffer with size 16000
Playback finished
```

The solution was to investigate the hardware rather than continually changing the firmware. On my module, **connecting SD to the ESP32-C6's 3.3 V pin, with power disconnected while making the change, immediately restored sound**. 👍

The MAX98357A datasheet explains that SD_MODE controls shutdown as well as channel selection. A low level disables the amplifier; a high level selects the left channel. Verify your breakout's SD circuitry before connecting it, since different modules may have different pull-up arrangements.

Once sound worked, increasing the initial RTTTL gain from 30% to 90% improved the audible level. I then added an independent slider for RTTTL gain. This is different from hardware gain selection and the media player's volume.

## ⚙️ ESPHome configuration

Download the complete, anonymized [ESPHome YAML](esp32-c6-tts.yaml) and [example secrets file](secrets.example.yaml).

The configuration combines:

- I²S output on GPIO1, GPIO2 and GPIO3;
- a short test tone, repeating warning tone and stop-tone button using RTTTL;
- an adjustable RTTTL gain from 0% to 100%;
- a separate speaker media player for network announcements.

**Setup:** Create a generic ESP32-C6 device in ESPHome Device Builder. Retain your generated Wi-Fi, native API encryption and OTA settings, or populate your own `secrets.yaml` using the example. Do not copy real credentials into a public repository. Validate and install the firmware, then add the discovered ESPHome device in Home Assistant.

The network announcement part of the tested configuration was:

```yaml
media_player:
  - platform: speaker
    name: "Voice speaker"
    id: voice_speaker
    announcement_pipeline:
      speaker: audio_speaker
      format: WAV
      sample_rate: 16000
      num_channels: 1
    buffer_size: 32000
    volume_initial: 90%
    task_stack_in_psram: false
```

This uses an announcement-only pipeline and a small buffer for a memory-constrained ESP32-C6 without PSRAM. Names and IDs in the downloadable example have been translated; the functional settings reproduce the configuration used during testing.

> [!TIP]
> The tone slider changes RTTTL generator gain. Use the media player's own volume control for Piper announcements. The stop-tone button stops RTTTL, not necessarily a network announcement. Avoid initiating both paths simultaneously while testing.

## 🗣️ Local speech using Piper

The text-to-speech processing runs on Home Assistant, not the ESP32. Piper generates speech locally, Home Assistant sends an audio stream to the ESPHome media player over the local network, and the MAX98357A drives the passive speaker.

```mermaid
flowchart LR
  A[Home Assistant] --> B[Piper TTS]
  B --> C[Local audio stream]
  C -->|Wi-Fi| D[ESP32-C6]
  D -->|I2S| E[MAX98357A]
  E --> F[Speaker]
```

1. Install the Piper app in Home Assistant and start it.
2. Select your preferred voice. I used the Czech voice `cs_CZ-jirka-medium`.
3. Add the discovered Piper service through **Settings → Devices & services → Wyoming Protocol**.
4. Go to **Developer tools → Actions** and select `tts.speak`.
5. Select Piper as the TTS target and the ESPHome speaker as the media player.
6. Enter a test sentence and run the action.

Example action (replace entity IDs with the ones from your installation):

```yaml
action: tts.speak
target:
  entity_id: tts.piper
data:
  media_player_entity_id: media_player.esp32_c6_tts_voice_speaker
  message: "Ahoj! Hlasové hlášení funguje správně."
  cache: true
```

🎉 **Result:** The ESP32-C6 played the Czech test phrase successfully. The audio path uses local services, although I did not perform a full Internet-disconnected test.

## 📶 Intermittent stuttering: next experiment

Occasionally the spoken audio stuttered or paused. I have not yet isolated the cause. Buffer underruns, available heap memory, Wi-Fi variability and concurrent audio playback are possibilities.

For 16-bit mono PCM sampled at 16 kHz, the raw payload is about 32,000 bytes per second. These are theoretical PCM-equivalent durations, not measured playback guarantees:

| Configured buffer | Approximate PCM-equivalent duration |
|---:|---:|
| 32,000 B | 1 s |
| 64,000 B | 2 s |
| 96,000 B | 3 s |
| 128,000 B | 4 s |

Start with the tested `buffer_size: 32000`. If playback is unreliable, try increasing it to `64000` and monitor the logs and free memory. Larger buffers such as `128000` may help against brief network delays, but the memory cost is significant on this chip and this setting **has not been verified** in my setup.

## ✅ What worked and what remains

| Test | Result |
|---|---|
| ESPHome firmware and Home Assistant API | ✅ Working |
| Test tone after SD was tied high | ✅ Working |
| Higher RTTTL gain and HA slider | ✅ Working |
| ESPHome speaker media player visible in HA | ✅ Working |
| Czech speech via local Piper | ✅ Working |
| Long-term stutter-free playback | 🧪 Further testing needed |
| Bigger 128 kB buffer | 🧪 Not yet verified |
| Text input and dedicated Play button on a dashboard | 📝 Planned |
| Microphone and wake-word detection | ❌ Not part of this project |

The main lesson: a simple I²S amplifier can make even a small ESP32-C6 useful for spoken Home Assistant announcements, but electrical enable pins and memory limits matter.

> [!IMPORTANT]
> Use this project for supplementary notifications and experiments only. It is not a certified alarm appliance and cannot replace independent smoke or other safety alarms.

If this lab note saves you some debugging time, a ⭐ on the repository is appreciated. Feel free to share improvements in an issue!

## 📚 References

- [ESP32-C6 SuperMini board pinout reference (NZN Electronics quick start)](https://www.nznelectronics.co.nz/apps/nzn/doc/esp32-c6-supermini-dev-board/28660109770848)
- [Analog Devices MAX98357A/MAX98357B datasheet](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf)
- [ESPHome I²S Audio Speaker](https://esphome.io/components/speaker/i2s_audio/)
- [ESPHome Speaker Media Player](https://esphome.io/components/media_player/speaker/)
- [ESPHome RTTTL component](https://esphome.io/components/rtttl/)
- [Home Assistant Piper](https://www.home-assistant.io/integrations/piper/)
- [Home Assistant Wyoming Protocol](https://www.home-assistant.io/integrations/wyoming/)
- [Home Assistant Text-to-Speech](https://www.home-assistant.io/integrations/tts/)

*This is a personal lab experiment documented from real hardware and observed software results.*
