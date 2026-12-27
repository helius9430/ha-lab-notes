# SPDX-License-Identifier: AGPL-3.0-only
# Source-only lab patch for Tessera screens-v0.4.133; see LICENSE.
from pathlib import Path
import argparse
import shutil
from datetime import datetime

parser = argparse.ArgumentParser(description="Apply the alarm inline and larger-text layout refinements to a matching Tessera source checkout. No compilation or upload.")
parser.add_argument("source", type=Path, help="Local Tessera source checkout")
args = parser.parse_args()
p = args.source / "components/smart_display/tile_layout_lvgl.h"
original = p.read_text(encoding="utf-8")
s = original

def insert_once(text, marker, anchor, patch):
    if marker in text:
        print(f"Already present: {marker}")
        return text
    if text.count(anchor) != 1:
        raise SystemExit(f"Unexpected source version: {marker}; no changes written.")
    return text.replace(anchor, patch + anchor, 1)

s = insert_once(s, "TESSERA_ALARM_INLINE", "  if (chevron_w) {", "  // TESSERA_ALARM_INLINE\n  if (t.domain() == Domain::ALARM_CONTROL_PANEL &&\n      fresh() && t.available() && !t.refused_at &&\n      !says_wait(t) &&\n      !form.graph && !form.slider && !form.panel &&\n      line.text == alarm_status(t, false) &&\n      (t.state == \"disarmed\" || t.state == \"armed_away\")) {\n\n    const char *status = t.state == \"disarmed\"\n        ? \"VYPNUTÝ\" : \"ZAPNUTÝ\";\n\n    const int gap =\n        lv_display_get_horizontal_resolution(\n            lv_obj_get_display(w.tile)) > 480 ? 16 : 12;\n\n    const lv_font_t *font = title_face;\n    int a = text_width(\"Alarm\", font) + 2;\n    int b = text_width(status, font) + 2;\n\n    if (a + gap + b > text_w) {\n      font = w.value_font;\n      a = text_width(\"Alarm\", font) + 2;\n      b = text_width(status, font) + 2;\n    }\n\n    if (a + gap + b <= text_w) {\n      const int h = lv_font_get_line_height(font);\n      const int y = std::max(0, (head_h - h) / 2);\n\n      set_font(w.title, font);\n      set_font(w.value, font);\n      set_text_align(w.title, LV_TEXT_ALIGN_LEFT);\n      set_text_align(w.value, LV_TEXT_ALIGN_LEFT);\n      label(w.title, \"Alarm\");\n      label(w.value, status);\n      lv_obj_set_pos(w.title, text_x, y);\n      lv_obj_set_size(w.title, a, h);\n      lv_obj_set_pos(w.value, text_x + a + gap, y);\n      lv_obj_set_size(w.value, b, h);\n    }\n  }\n\n")
s = insert_once(s, "TESSERA_ALARM_LARGE_TEXT", "    if (a + gap + b <= text_w) {", "    // TESSERA_ALARM_LARGE_TEXT\n    if (gap == 16) {\n      const int base_h = lv_font_get_line_height(font);\n      const int target_h = base_h * 145 / 100;\n      int best = target_h - base_h;\n\n      for (const lv_font_t *f : {\n          large_title_font, watch_value_font,\n          watch_font, control_font, w.title_font}) {\n\n        if (!f || !face_covers(f, \"Alarm\") ||\n            !face_covers(f, \"VYPNUTÝ\") ||\n            !face_covers(f, \"ZAPNUTÝ\")) continue;\n\n        int h = lv_font_get_line_height(f);\n        int d = h > target_h ? h - target_h : target_h - h;\n        int x = text_width(\"Alarm\", f) + 2;\n        int z = std::max(\n            text_width(\"VYPNUTÝ\", f),\n            text_width(\"ZAPNUTÝ\", f)) + 2;\n\n        if (h > base_h && h <= head_h &&\n            d < best && x + gap + z <= text_w) {\n          font = f;\n          a = x;\n          b = text_width(status, f) + 2;\n          best = d;\n        }\n      }\n    }\n\n")

if s != original:
    backup = p.with_name(p.name + ".backup-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    shutil.copy2(p, backup)
    p.write_text(s, encoding="utf-8")
    print("Source updated; backup:", backup)
else:
    print("No changes needed.")

# Adapted from the lab's local Tessera modifications, AGPL-3.0-compatible.
# Upstream: https://github.com/MaxGramser/homeassistant_espscreen/tree/screens-v0.4.133
# Verify matching source and actual display behavior before deploying.

