#!/usr/bin/env bash
# Re-dress an existing Marble Studio course (course.blend from make_course.py) with
# kit v2, hit FX, background and the photoreal pass. Cheap (~1 min); run it after
# any kit/look change, then check stills with closeup_stills.py BEFORE a full render.
#   marble/rebuild_course.sh marble/snowman-inst3 [xmas]
set -euo pipefail
D="$1"; GLOCK="${2:-jewels}"      # 2nd arg "xmas" = red/green/gold glockenspiel
HERE="$(cd "$(dirname "$0")" && pwd)"
B="/mnt/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"
w(){ wslpath -w "$1"; }
"$B" -b "$(w "$D/course.blend")" --python "$(w "$HERE/add_instruments.py")" -- "$(w "$D/instruments.json")" "$(w "$D/course_inst.blend")" v2 "$GLOCK" 2>&1 | grep -E "check|Traceback|Error" || true
"$B" -b "$(w "$D/course_inst.blend")" --python "$(w "$HERE/add_strike_fx.py")" -- "$(w "$D/course_fx.blend")" 2>&1 | grep -E "strike fx|Traceback" || true
"$B" -b "$(w "$D/course_fx.blend")" --python "$(w "$HERE/apply_background.py")" -- winter_night "$(w "$D/course_final.blend")" 2>&1 | grep -E "^background|Traceback" || true
"$B" -b "$(w "$D/course_final.blend")" --python "$(w "$HERE/photoreal.py")" -- "$(w "$D/course_photo.blend")" 2>&1 | grep -E "backdrop|photoreal ->|Traceback|Error" || true
