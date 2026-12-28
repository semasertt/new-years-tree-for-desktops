#!/bin/bash
# CI only: runs the built app on the runner's desktop and takes screenshots.
LABEL=$1
APP="$PWD/dist/New Year's Tree.app/Contents/MacOS/NewYearsTree"
OUT="$PWD/shots"; mkdir -p "$OUT"
DATA="$HOME/Library/Application Support/NewYearsTree"; mkdir -p "$DATA"

mkdir -p ~/Desktop/Folder
echo hi > ~/Desktop/note.txt
sips -s format png -z 300 800 assets/icon.icns --out ~/Desktop/wide.png >/dev/null 2>&1
osascript <<'A' 2>&1 | tee "$OUT/finder-$LABEL.txt"
tell application "Finder"
  activate
  set desktop position of folder "Folder" of desktop to {200, 200}
  set desktop position of file "note.txt" of desktop to {400, 200}
  set desktop position of file "wide.png" of desktop to {600, 200}
  delay 1
  get {name, desktop position, class} of every item of desktop
end tell
A
defaults read com.apple.finder DesktopViewSettings >> "$OUT/finder-$LABEL.txt" 2>&1
screencapture -x "$OUT/$LABEL-0-before.png"

echo '{"isik":1,"don":1,"sag":1,"renk":{},"tema":"renkli","rehber":true,"mac_ikon":true,"kar":"yogun"}' > "$DATA/ayarlar.json"
"$APP" & PID=$!
sleep 45
screencapture -x "$OUT/$LABEL-1-desktop.png"
sleep 45
screencapture -x "$OUT/$LABEL-2-later.png"
{ top -l 3 -s 2 -pid $PID -stats pid,cpu,mem,threads | tail -1
  footprint $PID 2>/dev/null | head -5; } | tee "$OUT/usage-$LABEL.txt"
open -a TextEdit README.md; sleep 6
screencapture -x "$OUT/$LABEL-3-textedit.png"
osascript -e 'quit app "TextEdit"' || true
kill -0 $PID && echo "still running" | tee -a "$OUT/usage-$LABEL.txt"
kill $PID 2>/dev/null
cp "$DATA/hata.log" "$OUT/log-$LABEL.txt" 2>/dev/null
# First run: the welcome card and the question
rm -f "$DATA/ayarlar.json"
"$APP" & PID=$!
sleep 12
screencapture -x "$OUT/$LABEL-4-first-run.png"
kill $PID 2>/dev/null
exit 0
