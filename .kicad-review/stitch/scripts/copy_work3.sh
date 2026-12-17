#!/usr/bin/env bash
# M-stitch-2 (2026-12-17): write the verified iteration-3 result (P-6b, P-7, P-8, P-10, P-12)
# to the real project. Run from the repo root with KiCad CLOSED.
# Aborts without writing anything unless all 6 real files still have the expected (old) hashes.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
H=hardware/EEG_Kicad_Project
B=.kicad-review/stitch/boards
SNAP=.kicad-review/snapshots/pre-iter3-2026-12-17

# real file | source | expected old sha256 | expected new sha256
FILES=(
"EEG_Kicad_Project.kicad_pcb|$B/work3.kicad_pcb|4ff4b8881b059614a4b5092a4fe23802e9da0d990f526c80752282afdcb5d217|1ba26126317fa39207fb8f127fa7e1570ab75e45e06522e4771fc3086145bbee"
"EEG_Kicad_Project.kicad_sch|$B/sch_work3/EEG_Kicad_Project.kicad_sch|a2ece4803d82b174f372043ea1bc27119a492336307a724e684e842195350780|6e40a0ff9addf9ef4f46017bb838f79791aee594df50c6d1655ae5b8af76a716"
"usb.kicad_sch|$B/sch_work3/usb.kicad_sch|825dd296ed0e9578e2b63c3b28057de8934352a03c9f7bd63ec5f54abf245748|1119b74e9d3554083a20a58771a0f0b7290cdd3ae83cc08eb0f64544b4450452"
"power.kicad_sch|$B/sch_work3/power.kicad_sch|b1cf783af4d2a266041fd68146547a0f8381e1601a09c9235a269a2f0ae5a3c5|7145f010b2b0a553c8cea153bfe025b9a8612c2683f4be93928cd1e437beccd8"
"stm32.kicad_sch|$B/sch_work3/stm32.kicad_sch|a3a8549e4989e9f4fd6a94c2a81200b1251fff87596867e94a0842369616292e|4985dee798d5c01636eed79abd1ee325501f847476e00530c5073a909c822863"
"analog_in.kicad_sch|$B/sch_work3/analog_in.kicad_sch|8cc2bebdf72a35a525b0534aec727b037e10a5f09c78b374b0c89cdb1b86733a|8028c338720b60944cfc6ff20bdd098382c6df911d019ebe8c627ce4fe6b838b"
)
sha() { sha256sum "$1" | cut -d' ' -f1; }

# Match process names exactly: a -f match on "kicad" also hits this script (.kicad-review path).
if pgrep -a -x 'kicad|pcbnew|eeschema|_pcbnew|_eeschema' >/dev/null; then
  pgrep -a -x 'kicad|pcbnew|eeschema|_pcbnew|_eeschema'
  echo "KiCad is running: close it first. Nothing written."; exit 1; fi

ok=1
for e in "${FILES[@]}"; do IFS='|' read -r f src old new <<<"$e"
  [ "$(sha "$H/$f")" = "$old" ] || { echo "CHANGED since verification: $H/$f"; ok=0; }
  [ "$(sha "$src")" = "$new" ]  || { echo "staged file wrong: $src"; ok=0; }
done
[ $ok = 1 ] || { echo "Nothing written."; exit 1; }

mkdir -p "$SNAP"
for e in "${FILES[@]}"; do IFS='|' read -r f src old new <<<"$e"; cp -p "$H/$f" "$SNAP/$f"; done
for e in "${FILES[@]}"; do IFS='|' read -r f src old new <<<"$e"
  cp "$src" "$H/$f"
  [ "$(sha "$H/$f")" = "$new" ] && echo "OK  $f" || { echo "FAILED $f"; exit 1; }
done
echo "Done. Backup of the old files: $SNAP"
echo "Next: open the board in KiCad, press B (refill), save, run DRC."
