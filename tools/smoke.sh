#!/usr/bin/env bash
# Emulator smoke: install Notes alongside Gallery, then alongside My Files
# (Gallery and My Files ports both declare secmedia/sectrash, so they
# cannot coexist with each other -- pre-existing clash, not Notes).
# Launch Notes, screenshot, check no FATAL, try create-note + Persian
# typing best-effort, reopen.
set -u
NOTES_APK="${1:-notes-port.apk}"
PKG=com.samsung.android.app.notes
ACT=$PKG/.memolist.MemoListActivity

fail() { echo "SMOKE FAIL: $*"; adb logcat -d | grep -E 'FATAL|AndroidRuntime' | tail -50; exit 1; }

echo "== install Gallery port (fixture, if present)"
if [ -f gallery.apk ]; then
  adb install -r gallery.apk || fail "gallery install"
fi
echo "== install Notes alongside Gallery"
adb install -r "$NOTES_APK" || fail "notes install alongside gallery"
adb shell pm grant $PKG android.permission.POST_NOTIFICATIONS || true
adb shell pm grant $PKG android.permission.READ_MEDIA_IMAGES || true
adb logcat -c
echo "== launch Notes"
adb shell am start -W -n "$ACT" || fail "launch"
sleep 20
adb shell pidof $PKG || fail "notes process not running after launch"
adb exec-out screencap -p > smoke-1.png || true
adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1 || true
adb pull /sdcard/ui.xml ui-1.xml >/dev/null 2>&1 || true
grep -oE 'text="[^"]+"' ui-1.xml 2>/dev/null | head -30 || true

echo "== try create note (best effort)"
python3 - <<'PY'
import re, subprocess, sys
try:
    xml = open('ui-1.xml').read()
except Exception:
    sys.exit(0)
# find a clickable node whose text/desc hints create/new/+ or bottom-right FAB
best = None
for m in re.finditer(r'<node[^>]*>', xml):
    node = m.group(0)
    text = re.search(r'(?:text|content-desc)="([^"]*)"', node)
    bounds = re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', node)
    if not bounds:
        continue
    x1, y1, x2, y2 = map(int, bounds.groups())
    label = text.group(1).lower() if text else ''
    if any(k in label for k in ('create', 'new note', 'compose', 'add')):
        best = ((x1 + x2) // 2, (y1 + y2) // 2)
        break
    if 'clickable="true"' in node and x1 > 700 and y1 > 1500:
        best = ((x1 + x2) // 2, (y1 + y2) // 2)
if best:
    print('tapping create at', best)
    subprocess.run(['adb', 'shell', 'input', 'tap', str(best[0]), str(best[1])])
PY
sleep 5
adb exec-out screencap -p > smoke-2.png || true
# type Persian best-effort (adb input text may drop non-ASCII; not a gate)
adb shell input text "سلام" || true
sleep 3
adb exec-out screencap -p > smoke-3.png || true
adb shell pidof $PKG || fail "notes died during create/type"

echo "== reopen"
adb shell am force-stop $PKG
sleep 2
adb shell am start -W -n "$ACT" || fail "relaunch"
sleep 15
adb shell pidof $PKG || fail "notes not running after reopen"
adb exec-out screencap -p > smoke-4.png || true

if adb logcat -d | grep -A5 'FATAL EXCEPTION' | grep -q "$PKG"; then
  fail "FATAL EXCEPTION in notes"
fi

echo "== swap Gallery for My Files, Notes must still install/update"
if [ -f myfiles.apk ]; then
  adb uninstall com.sec.android.gallery3d || true
  adb install -r myfiles.apk || fail "myfiles install"
  adb install -r "$NOTES_APK" || fail "notes reinstall alongside myfiles"
  adb shell am start -W -n "$ACT" || fail "launch alongside myfiles"
  sleep 15
  adb shell pidof $PKG || fail "notes not running alongside myfiles"
  adb exec-out screencap -p > smoke-5.png || true
  if adb logcat -d | grep -A5 'FATAL EXCEPTION' | grep -q "$PKG"; then
    fail "FATAL EXCEPTION in notes (myfiles phase)"
  fi
fi

echo "== PDF import test"
python3 - <<'PYEOF'
pdf = b"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>endobj
4 0 obj<</Length 44>>stream
BT /F1 24 Tf 72 720 Td (Samsung Notes PDF test) Tj ET
endstream endobj
5 0 obj<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>endobj
trailer<</Root 1 0 R>>
%%EOF"""
open('smoke-test.pdf','wb').write(pdf)
PYEOF
adb push smoke-test.pdf /sdcard/Download/smoke-test.pdf
adb shell am start -W -n "$ACT" || true
sleep 5
# tap PDF+ import icon (top-right, from smoke screenshot ~985,910 on 1080x2400)
adb shell input tap 985 910
sleep 5
adb exec-out screencap -p > smoke-pdf-picker.png || true
adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1 || true
adb pull /sdcard/ui.xml ui-pdf.xml >/dev/null 2>&1 || true
grep -oE 'text="[^"]+"' ui-pdf.xml 2>/dev/null | head -40 || true
python3 - <<'PYEOF2'
import re, subprocess
try: xml=open('ui-pdf.xml').read()
except Exception: xml=''
tapped=False
for m in re.finditer(r'<node[^>]*>', xml):
    node=m.group(0)
    if 'smoke-test' in node or 'Download' in node:
        b=re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',node)
        if b:
            x1,y1,x2,y2=map(int,b.groups()); print('tapping',node[:120]); subprocess.run(['adb','shell','input','tap',str((x1+x2)//2),str((y1+y2)//2)]); tapped=True; break
print('picker tapped:',tapped)
PYEOF2
sleep 8
adb exec-out screencap -p > smoke-pdf-picker2.png || true
adb shell uiautomator dump /sdcard/ui.xml >/dev/null 2>&1 || true
adb pull /sdcard/ui.xml ui-pdf2.xml >/dev/null 2>&1 || true
grep -oE 'text="[^"]+"' ui-pdf2.xml 2>/dev/null | head -40 || true
python3 - <<'PYEOF3'
import re, subprocess
try: xml=open('ui-pdf2.xml').read()
except Exception: xml=''
for m in re.finditer(r'<node[^>]*>', xml):
    node=m.group(0)
    if 'smoke-test' in node:
        b=re.search(r'bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',node)
        if b:
            x1,y1,x2,y2=map(int,b.groups()); print('tapping file'); subprocess.run(['adb','shell','input','tap',str((x1+x2)//2),str((y1+y2)//2)]); break
PYEOF3
sleep 15
adb shell pidof $PKG || fail "notes died during PDF import"
adb exec-out screencap -p > smoke-pdf.png || true
if adb logcat -d | grep -A5 'FATAL EXCEPTION' | grep -q "$PKG"; then
  fail "FATAL EXCEPTION in notes (PDF import)"
fi
echo "PDF IMPORT SMOKE OK (alive, no FATAL; screenshot smoke-pdf.png)"

echo "SMOKE OK"
