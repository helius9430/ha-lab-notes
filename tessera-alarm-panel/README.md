# 🔐 Beyond the Keypad: Turn Your ESP32 Touch Display into a Smart Home Alarm Panel

**From a standard Tessera dashboard to a more readable, colour-coded Home Assistant alarm console.**

*HA Lab Notes · Tomáš Brudný · December 2026*

![Completed 5-inch alarm dashboard](images/05-inch-full-dashboard-after.jpg)

A wall-mounted touch display can be much more useful than a conventional keypad. In this experiment, I connected my 4-inch and 5-inch ESP32-S3 touch displays to Home Assistant and Alarmo using Tessera. I then customised the alarm interface to make its status easier to recognise at a glance.

The idea was simple: make the alarm state obvious, make the controls larger, and use short, meaningful labels instead of confusing text. No additional keypad hardware was needed.

> **Project status (29 December 2026):** The customised firmware is now running on three physical displays (one 4-inch and two 5-inch), based on upstream source tag `screens-v0.4.135`. The photos below document real intermediate results, not generated mock-ups. The final square layout uses a centred two-line alarm status, while the widescreen layout uses larger, fitted text. A separate local update pipeline preserves the customisations across upstream releases and includes an additional restart for the 4-inch panel. The first unattended update to a future release is still pending.

## ✨ What this project does

- Integrates a touch panel with an existing Home Assistant alarm.
- Presents Home, Away, Night and Disarm controls, depending on enabled Alarmo modes.
- Uses green, blue, red and purple icons for different alarm states.
- Enlarges the main shield and mode icons on both square and widescreen displays.
- Makes labels easier to read and allows local language customisation.
- Keeps Alarmo in charge of arming, disarming, PIN verification and alarms.
- Stores custom firmware changes as a version-specific, source-only patch, with separate private device profiles.
- Checks for new upstream releases daily and builds customised firmware before OTA deployment.
- Adds a targeted post-update restart for the 4-inch panel to mitigate an intermittent touchscreen problem.

## 1. Hardware and software

| Component | Purpose |
|---|---|
| Waveshare ESP32-S3 Touch LCD 4″ (480 × 480) | Square touchscreen |
| Waveshare ESP32-S3 Touch LCD 5″ | Widescreen touchscreen |
| Home Assistant | Central controller |
| Alarmo | Alarm integration and security logic |
| Tessera (formerly ESP Screens) | Dashboard editor and display firmware |
| ESPHome | Firmware compilation and communication |
| Existing contact/motion sensors | Inputs to Alarmo |

The two display sizes have different layouts. The 4-inch panel needs compact controls; the wider 5-inch panel can use larger icons and more space. Select the exact board and revision in Tessera. Do not assume that resolutions, backlight control or pin assignments are interchangeable.

**Hardware reference:** [Waveshare 4-inch display](https://www.waveshare.com/esp32-s3-touch-lcd-4.htm) · [Waveshare 5-inch display](https://www.waveshare.com/esp32-s3-touch-lcd-5.htm). These manufacturer pages include board illustrations and documentation.

### 🔧 Board photographs and pinout references

The modules contain the ESP32-S3, display and touch controller together. Both have 16 MB flash, 8 MB PSRAM, a USB-C connection for power/programming, and terminals for external peripherals. The 4-inch version in this project is the square 480 × 480 model (SKU 28154, Rev4.0). The 5-inch 800 × 480 touchscreen reference is SKU 28117; the separate 5B model (SKU 28151) has 1024 × 600 resolution. Check the revision printed on your PCB, particularly before choosing firmware.

#### 4-inch (480 × 480), Rev4.0

![Waveshare ESP32-S3 Touch LCD 4 Rev4.0 board and connector pinout](images/waveshare-4-inch-rev4-pinout.jpg)

*Manufacturer photograph and terminal diagram: Waveshare, [official 4-inch documentation](https://docs.waveshare.com/ESP32-S3-Touch-LCD-4).*

The 10-position terminal, as shown on the Rev4.0 diagram, is grouped from left to right as **VIN, GND | RS485 A, B | CAN L, H | I2C VCC, GND, SDA, SCL**. For this Wi-Fi dashboard project, only power and the USB connection for initial flashing are necessary.

- [Complete 4-inch Rev4.0 schematic and PCB layout (PDF)](https://files.waveshare.com/wiki/ESP32-S3-Touch-LCD-4/ESP32-S3-Touch-LCD-4%20V4.0.pdf)
- [Complete 4-inch GPIO table and revision differences](https://docs.waveshare.com/ESP32-S3-Touch-LCD-4)

#### 5-inch (800 × 480)

![Waveshare ESP32-S3 Touch LCD 5 board and components](images/waveshare-5-inch-board.jpg)

*Manufacturer reference photo: Waveshare, [official 5-inch documentation](https://docs.waveshare.com/ESP32-S3-Touch-LCD-5). The photo illustrates the manufacturer’s board revision; check the revision of your own module.*

![Waveshare 5-inch external terminal pinout](images/waveshare-5-inch-terminal-pinout.jpg)

*Manufacturer terminal diagram: Waveshare, [official 5-inch documentation](https://docs.waveshare.com/ESP32-S3-Touch-LCD-5).*

The 16-position terminal groups are **VIN, GND | VOUT, GND, SDA, SCL | CAN L, H | RS485 B, A | DO0, DO1 | DI COM, GND | DI0, DI1**, in the order marked in the illustrated orientation. The additional digital I/O connections are optional and are not used in this experiment.

- [Complete 5-inch schematic (PDF)](https://files.waveshare.com/wiki/ESP32-S3-Touch-LCD-5/ESP32-S3-Touch-LCD-5-Sch.pdf)
- [Complete 5-inch GPIO and interface table](https://docs.waveshare.com/ESP32-S3-Touch-LCD-5?variant=ESP32-S3-LCD-5-touch)

### Key pin assignments at a glance

| Function | 4-inch Rev4.0 | 5-inch SKU 28117 |
|---|---|---|
| I2C SDA / SCL | GPIO15 / GPIO7 | GPIO8 / GPIO9 |
| Touch interrupt | GPIO16 | GPIO4 |
| USB D− / D+ | GPIO19 / GPIO20 | GPIO19 / GPIO20 |
| RS485 RX / TX | GPIO43 / GPIO44 | GPIO43 / GPIO44 |
| CAN TX / RX | GPIO6 / GPIO0 | GPIO15 / GPIO16 |
| Power | USB-C 5 V or VIN 7–36 V DC | USB-C 5 V or VIN 7–36 V DC |

**Important:** this is a selected pin reference, not a substitute for the revision-specific schematic. The LCD, touch and onboard peripherals already occupy many GPIOs; do not treat them as free expansion pins. The 4-inch V1 board has a different I2C arrangement from V2–V4. The 5-inch panel uses the CH422G I/O expander, including backlight enable. Use the supported board profile, and verify any voltage, signal or terminal before wiring. Never connect mains voltage to the board.

### 🛒 Where to buy and approximate cost

Indicative board-only prices observed on **27 December 2026**. Prices and stock can change; shipping, import charges and checkout taxes may vary. Select the **capacitive touch** version, not the similarly named non-touch LCD.

| Model | Seller / link | Listed price |
|---|---|---:|
| 4-inch 480 × 480 (28154) | [Elty](https://elty.pl/cs_CZ/p/LCD-displej-4-480480-dotykovy-panel-ESP32-S3-WiFi-a-BT-CAN-RS485/3919) | CZK 901 (out of stock) |
| 4-inch 480 × 480 (28154) | [Allegro.cz](https://allegro.cz/produkt/dotykovy-displej-waveshare-4-s-wifi-a-bluetooth-ba299eea-e4e0-4562-91cd-001d596eed6e?offerId=17225718006) | CZK 1,269 |
| 5-inch 800 × 480 (28117) | [Elty](https://elty.pl/cs_CZ/p/LCD-displej-5-800480-dotykovy-panel-ESP32-S3-WiFi-a-BT-CAN-RS485/3951) | CZK 992 (out of stock) |
| 5-inch 800 × 480 (28117) | [Waveshare direct](https://www.waveshare.com/esp32-s3-touch-lcd-5.htm?sku=28117) | US$36.99 (indexed manufacturer price) |
| 5-inch 800 × 480 (28117) | [Kamami](https://kamami.pl/en/esp32/1197412-esp32-s3-5inch-display-development-board-32-bit-lx7-dual-core-processor-up-to-240mhz-frequency-su-5902186308480.html) | PLN 200.77 (awaiting delivery) |

For a global audience, the [official 4-inch product page](https://www.waveshare.com/esp32-s3-touch-lcd-4.htm) and [official 5-inch product page](https://www.waveshare.com/esp32-s3-touch-lcd-5.htm) are useful starting points. Prices are illustrative rather than purchase recommendations.

### Real hardware: 4-inch and 5-inch panels

| 4-inch square display | 5-inch widescreen display |
|---|---|
| ![4-inch real display](images/04-inch-before-icon-resize.jpg) | ![5-inch real display](images/05-inch-before-icon-resize.jpg) |

*Both photos were taken after the initial colour customisation but before the later icon enlargement.*

### System architecture

![System architecture](images/system-architecture.svg)

The display is a user interface, not a second alarm controller. Sensors report to Home Assistant; Alarmo evaluates the configured rules. The display requests actions and receives the actual alarm state back through ESPHome over the local network.

## 2. Install Alarmo in Home Assistant

If Alarmo is already installed and working, skip to step 3.

1. Install [HACS](https://www.hacs.xyz/docs/use/download/download/) using its official instructions, if you do not have it yet.
2. Open **HACS**, search for **Alarmo**, open the integration and download it.
3. Restart Home Assistant when prompted.
4. Go to **Settings → Devices & services → Add integration** and search for **Alarmo**.
5. Open Alarmo's configuration and add your door/window and motion sensors. Select the sensors and behaviour for each mode.
6. Enable the modes you actually need: Away, Home and/or Night. Set the entry and exit delays.
7. Configure authorised users and PIN requirements in Alarmo. Never put actual alarm PINs into a public YAML file.
8. Test arming and disarming in Home Assistant first. Confirm that the state updates correctly and that an incorrect code is refused.

You should now have an alarm control panel entity. For example, an illustrative entity ID is `alarm_control_panel.example_alarm`. Use the real entity ID in your own private configuration.

📖 [Alarmo project and documentation](https://github.com/nielsfaber/alarmo)

## 3. Install Tessera Screen Manager

1. In Home Assistant OS, open **Settings → Apps** (called **Add-ons** in older releases).
2. Open the app store and its repository settings. Add the official Tessera repository:

   `https://github.com/MaxGramser/homeassistant_espscreen`

3. Find **Tessera Screen Manager**, install it and start it. Enable **Show in sidebar** if desired.
4. Open Tessera from the Home Assistant sidebar.
5. Create a screen using the correct Waveshare board profile for your 4-inch or 5-inch display.
6. Follow Tessera's initial installation instructions for connecting the board by USB and installing the firmware. Use the supported browser/USB workflow or the USB connection to the HA host.
7. Configure your Wi-Fi and the ESPHome connection privately. Confirm that the screen is online.

You only need one Screen Manager installation for multiple displays. Keep a separate profile for each panel.

📖 [Tessera setup guide](https://github.com/MaxGramser/homeassistant_espscreen/blob/main/docs/EASY_SETUP.md)

## 4. Add the alarm to the screen

1. Open the individual display in Tessera.
2. Create or edit a dashboard page and add the Alarmo alarm control panel entity using the visual editor.
3. Keep the automatic entity icon so the alarm glyph follows its current state.
4. Save the screen configuration and apply the changes using Tessera's normal workflow.
5. Tap the alarm tile. Check that the detail view shows the supported arming modes and the disarm control.
6. Confirm that the panel reflects state changes made in Home Assistant, and that your configured PIN requirements are respected.

At this point, the standard alarm panel is functional. The following steps are optional source modifications, not a requirement for using Alarmo.

## 5. 🎨 Make the alarm state easier to recognise

The standard visual editor lets you customise icons and tile appearance. In the version used for this project, the state-dependent colours and the size of the alarm detail icons required firmware source changes.

I used this colour scheme:

| State | Colour | Meaning |
|---|---|---|
| Disarmed | 🟢 Green | Alarm is off |
| Armed Home | 🔵 Blue | Home mode |
| Armed Away | 🔴 Red | Away mode |
| Armed Night | 🟣 Purple | Night mode |
| Arming / Pending | 🟠 Amber | A delay is running |
| Triggered | 🔴 Red + explicit warning | Alarm event |
| Unavailable | ⚪ Unavailable / neutral | No reliable state |

Colour is not the only signal. A label and a distinct icon should always tell the user what the current state means. Never display an unavailable or stale state as if it were disarmed.

### Source changes

The lab build was based on Tessera source tag **screens-v0.4.133**, firmware **0.82.0** and ESPHome **2026.11.1**. The private configuration remains separate from the public source changes.

The relevant files under `components/smart_display/` are:

| File | Change |
|---|---|
| `alarm_panel.h` | Alarm state colour mapping and sizing |
| `tile_paint_lvgl.h` | Green icon for the available disarmed state |
| `alarm_panel_lvgl.h` | Detail screen, mode colours and resized icons |
| `tile_layout_lvgl.h` | Optional inline alarm status layout |

For example, extend the existing alarm colour function in `alarm_panel.h` ahead of its triggered branch, retaining all other existing state handling:

```cpp
if (state == "armed_home")  return 0x2196F3;
if (state == "armed_away")  return 0xF44336;
if (state == "armed_night") return 0x926BC7;
if (state == "triggered")   return RED;
```

The existing green colour for `disarmed` is reused. In the tile painter, allow the colour to be painted for the disarmed state only while the data is available:

```cpp
if (t.domain() == Domain::ALARM_CONTROL_PANEL &&
    t.state == "disarmed")
  tone.on = tone.available;
```

The alarm detail view also needs to use the state colour for disarmed mode instead of treating it as inactive grey. Individual mode keys use the colour associated with their respective mode. These changes apply to the UI only; they do not modify any Alarmo rules.

## 6. 🔍 Enlarge the icons on both display sizes

A small icon is hard to recognise from across a room. Enlarging the complete interface indiscriminately, however, can make labels overlap or buttons disappear.

The modified layout detects the aspect ratio and calculates icon sizes independently for square and wide screens. These were the target multipliers used in the lab:

| Element | 4-inch square layout | 5-inch wide layout |
|---|---:|---:|
| Main shield icon | 185% | 200% |
| Mode key icons | 135% | 160% |
| Button height | 115% | 120% |
| Wide detail card | Original width | Up to 130% |

Actual sizes are constrained by available space. The layout selects a suitable font, scales the icon within its container and reserves space for the text. Long labels can wrap rather than overlap the icon. The enlarged layout is not applied blindly to urgent cards.

Here is the screen-shape check used in the lab:

```cpp
s.alarm_wide = page.width * 5 > page.height * 6;
```

### 📸 Real before and after results

![Before: smaller icons on the widescreen display](images/05-inch-before-icon-resize.jpg)

*Before icon enlargement: the alarm detail screen already has coloured icons, but the main symbol and controls are relatively small.*

![After: enlarged main and mode icons](images/after-larger-icons-and-label.jpg)

*After enlargement: closer view of the larger green shield and the Home/Away controls. The Away label has also been changed to “Odchod z domu” (Leave home).*

![After: armed-away state with the red lock symbol](images/after-armed-away-icon.jpg)

*Armed-away state: a larger red lock provides a clear visual indication of the active Away mode. These are actual photographs from the lab.*

## 7. 💬 Customise labels and the alarm status text

The project uses Czech labels on the physical displays. The article and example instructions are in English. You can adapt the translations to your own language.

In the tested source tree, the label dictionaries are located in `screen_manager/translations/en.json`. The English fallback dictionary was locally customised in the lab; this is not an official new-language contribution to Tessera. Locate the corresponding `screen.ha.alarm_mode` and `screen.ha.alarm_action` entries in your version, and edit only the labels you need.

| Interface text | Lab label | English equivalent |
|---|---|---|
| Away | Odchod z domu | Leave home |
| Disarm | Vypnout Alarm | Disarm alarm |
| Disarmed status | Alarm VYPNUTÝ | Alarm OFF |
| Armed status | Alarm ZAPNUTÝ | Alarm ON |

![Before: status tile with two separate lines](images/before-inline-status-tile.jpg)

*Earlier tile layout: the alarm title and disarmed status are displayed on two separate lines.*

### Single-line status: first hardware result

The revised status tile combines the title and state on a single, vertically centred line. The words are separate text labels so the spacing can be controlled precisely: 12 pixels on the 480-pixel-wide display and 16 pixels on a wider display. The fit check falls back to the original layout if neither the title font nor the value font fits. It applies only to fresh, available, ordinary disarmed/armed-away states; other messages retain their usual presentation.

![Real 5-inch panel after the single-line layout change](images/05-inch-inline-status-before-text-enlargement.jpg)

*Actual 5-inch display showing “Alarm VYPNUTÝ” (Alarm OFF) after the inline layout change. This photo was taken before the next font-size refinement.*

### Earlier refinement: bigger text on the 5-inch displays

The first hardware result showed that the wide panel had room for considerably larger text. The next local change targets approximately **45% larger line height** for both the title and status on the 5-inch displays, while leaving the 4-inch display unchanged.

| Setting | 4-inch display | 5-inch displays |
|---|---:|---:|
| Gap between words | 12 px | 16 px |
| Font-size target | Original | 145% of initial line height |
| Icon, colours and alarm functions | Unchanged | Unchanged |

The source change does not merely magnify the text. It selects the nearest suitable installed LVGL font, checks that the font contains the Czech characters, and measures **both** OFF and ON labels. The chosen font must fit the available height and width. If no suitable larger font exists, the original font is retained.

```cpp
const int base_h = lv_font_get_line_height(font);
const int target_h = base_h * 145 / 100;
// Select a larger installed font only if both labels fit.
```

The version-specific [source-only patch script](patches/inline_alarm_text.py) contains the inline layout and the subsequent larger-text selection logic. Run it on a backup of the matching local Tessera checkout from your private build directory:

```bash
python3 patches/inline_alarm_text.py .tessera-custom-src
```

It creates a backup of the affected header, refuses unexpected source anchors and does not compile or upload firmware. The intermediate photo above confirms the initial inline layout. The following full-dashboard photographs show the earlier two-line status and the latest result on the actual 5-inch display. The source targets a 45% increase in line height rather than guaranteeing an exact physical size. This public script documents the earlier v0.4.133 experiment; it does not contain the complete later iHome customisation or automatic updater.

### 📷 Complete dashboard: before and after

| Before: two-line alarm tile | After: inline status with larger text |
|---|---|
| ![Entire 5-inch dashboard before the inline alarm change](images/05-inch-full-dashboard-before.jpg) | ![Entire 5-inch dashboard after the latest alarm tile change](images/05-inch-full-dashboard-after.jpg) |

The old status was “Alarm / Odbezpečeno” on separate lines. The updated panel shows “Alarm VYPNUTÝ” with spacing between the labels while retaining the green state icon. Both are real images of the same installed dashboard. Unrelated household details in the top bar have been masked for privacy.

### 29 December refinement: separate square and widescreen layouts

After further testing, the square and wide layouts were deliberately separated instead of forcing the same single-line design onto both.

| Feature | 4-inch square panel | 5-inch widescreen panels |
|---|---|---|
| Ordinary alarm status | `Alarm` above `OFF`, `ON`, `Doma` or `Noc` | Title and state on one line, where they fit |
| Text layout | Centred text block beside the state icon, with extra space between rows | Larger, fitted type with Czech state labels |
| Row spacing | Revised source targets a 12 px gap | Single-line spacing controlled separately |
| Colour and icons | State-dependent colours and enlarged icons | State-dependent colours and enlarged icons |

The font is selected from the installed fonts according to the available space rather than assuming a fixed pixel size will fit every state. The Czech localisation also covers ordinary dashboard text, including dates and weather. The earlier images in this article remain useful as a record of the design process; they are not photographs of every subsequent refinement.

## 8. Build the customised firmware

This is an advanced, optional step. First get the stock implementation working. Back up the working profile and firmware before modifying source. A custom build may need to be reapplied after a Tessera update.

### Prepare a private build directory

On a machine with Git, Python and the ESPHome toolchain, clone the version of Tessera that matches your exported screen configuration. For the version used here:

```bash
git clone --depth 1 --branch screens-v0.4.133 \
  https://github.com/MaxGramser/homeassistant_espscreen.git \
  .tessera-custom-src
python3 -m venv .tessera-venv
source .tessera-venv/bin/activate
pip install 'esphome==2026.11.1'
```

Do not replace your working ESPHome installation globally. On HA OS, the appropriate terminal app or another development machine must provide the necessary tools.

Export the configuration for your screen using Tessera and keep the exported configuration, local/plugin files and `secrets.yaml` **private**. Create a copy to build against the modified component source. Preserve existing components and board-specific settings. A minimal illustration of a wrapper for a private profile is:

```yaml
<<: !include private-profile/panel.yaml
external_components:
  - source:
      type: local
      path: .tessera-custom-src/components
    components: [smart_display]
```

If your existing configuration already defines `external_components`, merge the local source with its other required components instead of overwriting them.

Apply the source changes to the local checkout. The paths, function signatures and exact layout code are specific to the source version. The snippets and layout rules in this article are a guide to the changes, not a universal drop-in firmware.

Generate the project first and inspect that the intended local headers are used:

```bash
esphome compile panel-custom.yaml --only-generate
esphome compile panel-custom.yaml
```

Only after a successful compile, and with an alternate way to operate the alarm available, upload to **one** intended display:

```bash
esphome upload panel-custom.yaml --device <DISPLAY_IP_OR_MDNS>
```

Replace the placeholder privately. Do not share your address, Wi-Fi credentials, API encryption key, OTA password, alarm PIN or generated firmware. Check the first display before applying the same source changes with the separate profiles of the other panels.

## 9. ✅ Test checklist

The following is a reproducible checklist, not a claim that every possible failure has already been tested.

- [ ] Disarmed is green and displays the actual alarm status.
- [ ] Each enabled arming mode shows the correct icon and colour.
- [ ] A wrong PIN is rejected; the correct PIN works as configured.
- [ ] Entry delay, exit delay and triggered state retain distinct warnings.
- [ ] The Home Assistant tile and both display sizes remain in sync.
- [ ] Labels fit and controls are usable without overlap or clipping.
- [ ] If the network or HA becomes unavailable, the panel does not misleadingly show a safe/disarmed state.
- [ ] Restarting the device restores the correct status.
- [ ] The original firmware and profile can be recovered if necessary.

**Safety:** This is a home automation interface experiment. It does not replace a certified security alarm, independent alarm signalling, or a reliable backup method of operating the alarm. The display relies on Home Assistant and its network connection.

## 10. Firmware updates without losing the custom interface

*Lab update — 29 December 2026*

### Why a separate updater became necessary

An overnight Tessera firmware update replaced the customised firmware on all three screens. The Czech interface, alarm colours and resized icons reverted to their original appearance. Fortunately, the local modified source, device profiles and previous firmware builds were still available. This made it possible to recover the work without redesigning the interface.

I disabled Tessera's **Settings → Updates → Update automatically every day** option for physical screen firmware. The ordinary Tessera application and Home Assistant maintenance remain separate; this does not disable updates to Home Assistant itself. Do not use Tessera's stock firmware update button for these customised panels unless you intend to return to stock firmware. Recheck that setting after application upgrades.

### Preserve source changes, not just compiled binaries

The working modifications were compared with a clean upstream checkout of `screens-v0.4.133` and captured in a Git binary-capable source patch. The private YAML profiles, plugin settings, secrets and firmware binaries were backed up separately. A clean checkout was used to verify that applying the patch reproduced the modified source files.

The complete local patch covered 13 files:

| Source area | Purpose |
|---|---|
| `alarm_panel.h`, `alarm_panel_lvgl.h` | Alarm state presentation and detail layout |
| `tile_layout_lvgl.h`, `tile_line_lvgl.h`, `tile_paint_lvgl.h`, `tile_words_lvgl.h` | Tile geometry, fonts, status text and colours |
| `alert_life.h`, `screen_standby.h` | Interaction between alarm alerts, backlight and standby |
| `detail_lvgl.h`, `lock_panel_lvgl.h`, `render_tile_lvgl.h`, `runtime_tiles.h` | Related rendering and runtime integration |
| `screen_manager/translations/en.json` | Local Czech translations in the fallback dictionary |

All header files listed above are under `components/smart_display/`. The private full patch and updater are not distributed by this article; the existing public patch script is an example of the earlier text-layout experiment.

### Moving from source tag 0.4.133 to 0.4.135

| Upstream source tag | Lab result |
|---|---|
| `screens-v0.4.133` | Original customisations and verified patch backup |
| `screens-v0.4.134` | Patch applied cleanly; all three builds and OTA uploads succeeded |
| `screens-v0.4.135` | Two patch conflicts resolved manually; all three builds and OTA uploads succeeded |

Version 0.4.135 introduced changes to ambient-light handling. The original patch no longer applied to `alert_life.h` and `screen_standby.h`. Rather than overwriting either file with an older copy or forcing the patch, I used a three-way merge of the original source, the customised source and the new upstream source. The resolution retained the custom alarm backlight logic while integrating the new `room_light::awake()` brightness path.

A fresh patch against the new upstream version was created and checked before compilation. This is the important difference between a maintainable custom firmware workflow and copying old modified headers over every new release.

### The iHome update pipeline

The local shell updater has three distinct phases. Each candidate release gets its own working directory and build data so the previous working build is retained.

1. **Prepare:** download the selected upstream source tag; check patch compatibility before applying it; copy the private configurations and update their pinned source references.
2. **Build:** compile all three ESPHome device profiles independently, verify the expected custom source marker and record SHA-256 checksums of the resulting firmware files.
3. **Upload:** verify all recorded checksums and install the matching firmware on each physical display sequentially. Stop on errors instead of blindly continuing.

The Python scheduler checks for new stable upstream releases daily at **03:00 local time** (once during the 03:00–03:09 window). It compares numeric source tag versions, checks release metadata and disk space (at least 8 GiB available before starting), and uses locks to prevent overlapping runs of the scheduler. A persistent pending-update marker blocks further automatic attempts after an interrupted or failed update, so partial deployment can be investigated. The installed-version record is advanced only after the entire upload stage succeeds. Installation and error notifications are sent through Home Assistant to the configured mobile app. The scheduler is started by the SSH & Web Terminal application's startup configuration and does not require the terminal window to remain open.

```mermaid
flowchart TD
    A[Daily check at 03:00] --> B{New stable release?}
    B -- No --> C[Keep current firmware]
    B -- Yes --> D[Prepare sources and check custom patch]
    D --> E[Compile all three device profiles]
    E --> F[Verify firmware checksums]
    F --> G[Sequential OTA uploads]
    G --> H[After EXIT upload only: extra restart and availability check]
    H --> K[Finish remaining uploads if any]
    K --> I[Record installed version and notify]
    D -- Error --> J[Stop and notify; review pending update]
    E -- Error --> J
    F -- Error --> J
    G -- Error --> J
    H -- Error --> J
    K -- Error --> J
```

A typical manual run in this lab uses the following three commands. The filename is local to this installation; these are usage examples, not a downloadable universal updater.

```bash
./ihome-update.sh prepare 0.4.135
./ihome-update.sh build 0.4.135
./ihome-update.sh upload 0.4.135
```

The numeric argument here selects a Tessera **source tag**, not necessarily the firmware version displayed by Screen Manager. Keep board-specific settings and credentials private, and never distribute binaries built with embedded credentials. For another installation, first adapt the profiles, device addresses, restart entity and notification target.

### 4-inch touchscreen: an additional restart after OTA

The square 4-inch display occasionally stopped responding to touch immediately after a firmware upload, even though its ESPHome connection still worked. A normal software restart restored touch operation in the observed cases. The root cause has not been established.

The workaround is intentionally scoped to the 4-inch panel only:

1. Finish its OTA upload successfully.
2. Wait **20 seconds**, then poll Home Assistant until the panel's restart switch is available and off.
3. Send one restart command through the Home Assistant API to that panel's restart switch.
4. Wait another **20 seconds**, check availability again, then continue the update sequence.

Neither 5-inch display receives this extra restart. This is a one-time action after OTA, not a boot-time loop. The additional restart and return to API availability were confirmed in the v0.4.135 upload log. API availability alone does not prove that the physical touchscreen responds, so touch should still be checked after deployment.

### What has actually been verified?

- Custom firmware based on source tags v0.4.134 and v0.4.135 was successfully compiled and uploaded to all three panels using ESPHome 2026.11.1.
- The 5-inch kitchen panel was checked after installing the merged v0.4.135 build before the other two were updated.
- The 4-inch panel completed its extra restart and returned to Home Assistant availability.
- The daily scheduler started automatically after restarting the SSH & Web Terminal application; its HA API token was present and a test notification API call succeeded.
- A fully unattended update to a *future* upstream release has not yet been observed. New source conflicts still require manual review, and all alarm modes should be retested after updates.

This workflow does not promise that a patch will apply to every future release, nor does it provide automatic rollback of an already updated device. Its purpose is to preserve the local changes, prevent known incompatible builds from being deployed and make recovery easier. Keep an independent way to operate the alarm throughout updates. Back up the private profiles, patch, scripts and known-good firmware securely; ensure the SSH application is enabled at system startup if scheduled checks should survive a full host restart.

## 11. 👍 What I learned

Tessera is a useful starting point for creating a touchscreen interface without designing an entire dashboard application from scratch. By combining it with Alarmo and carefully adjusting the LVGL interface, a small ESP32-S3 display becomes a much more readable alarm control panel.

The best part is that the same concept works on two very different screen formats. The key is to adapt the layout to the available space rather than assuming one size fits all.

If you try this project, I would be interested in hearing which board you use and what improvements you make. If you find these notes useful, a GitHub ⭐ is appreciated!

## References and credits

- [Home Assistant](https://www.home-assistant.io/)
- [Alarmo by Niels Faber](https://github.com/nielsfaber/alarmo)
- [HACS documentation](https://www.hacs.xyz/)
- [Tessera / ESP Screens by Max Gramser and contributors](https://github.com/MaxGramser/homeassistant_espscreen)
- [Tessera initial source version used in this experiment](https://github.com/MaxGramser/homeassistant_espscreen/tree/screens-v0.4.133)
- [Tessera source tag v0.4.134](https://github.com/MaxGramser/homeassistant_espscreen/tree/screens-v0.4.134)
- [Tessera source tag v0.4.135](https://github.com/MaxGramser/homeassistant_espscreen/tree/screens-v0.4.135)
- [Upstream AGPL-3.0 licence](https://github.com/MaxGramser/homeassistant_espscreen/blob/screens-v0.4.133/LICENSE)
- [ESPHome documentation](https://esphome.io/)
- [Waveshare displays](https://www.waveshare.com/)

Lab photographs: Tomáš Brudný's real installation; cropped to focus on the display and remove identifying interface details. Manufacturer board photographs and connector diagrams: © Waveshare, sourced from the linked official documentation and identified separately from the lab photos. No AI-generated before/after images. The upstream firmware remains subject to its licence; this documentation does not redistribute the upstream firmware or any private configuration.
