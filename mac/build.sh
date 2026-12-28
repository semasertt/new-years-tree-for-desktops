#!/bin/bash
# Builds NewYearsTree.app and a .dmg. Usage: mac/build.sh <version> <arch label>
set -euo pipefail
VER=$1 LABEL=$2
APP="dist/New Year's Tree.app"
rm -rf dist build

pyinstaller --noconfirm --windowed --name NewYearsTree \
  --osx-bundle-identifier com.semasert.newyearstree \
  --icon assets/icon.icns --add-data "assets/Marcellus.ttf:assets" run.py
mv dist/NewYearsTree.app "$APP"

# Qt parts the app does not use
rm -rf "$APP"/Contents/{Frameworks,Resources}/PySide6/Qt/translations
for part in Pdf Svg SvgWidgets Qml QmlMeta QmlModels QmlWorkerScript Quick VirtualKeyboard Network OpenGL; do
  find "$APP" \( -name "Qt$part.framework" -o -name "Qt$part" \) -prune -exec rm -rf {} +
done
find "$APP" -path "*plugins/*" -name "*.dylib" \
  ! -name libqcocoa.dylib ! -name libqmacstyle.dylib ! -name libqico.dylib -delete
find "$APP" -type l ! -exec test -e {} \; -delete

cp -R mac/en.lproj mac/tr.lproj "$APP/Contents/Resources/"
cp LICENSE THIRD_PARTY.md "$APP/Contents/Resources/"
PL="$APP/Contents/Info.plist"
put() { plutil -replace "$1" "$2" "$3" "$PL"; }
put CFBundleName -string "New Year's Tree"
put CFBundleDisplayName -string "New Year's Tree"
put CFBundleShortVersionString -string "$VER"
put CFBundleVersion -string "$VER"
put CFBundleDevelopmentRegion -string en
put CFBundleLocalizations -json '["en","tr"]'
put LSUIElement -bool YES                # the Dock icon is turned on by the app itself
put LSMinimumSystemVersion -string 12.0
put NSHighResolutionCapable -bool YES
put NSAppleEventsUsageDescription -string "To let snow settle on your desktop icons, the app asks Finder only for their name, type and position."
put NSDesktopFolderUsageDescription -string "To fit the snow to your picture icons, the app reads only the width and height of the images on your desktop."
put LSApplicationCategoryType -string public.app-category.entertainment

# Not notarized: an ad-hoc signature is the least that Apple silicon accepts
codesign --force --deep --sign - "$APP"
codesign --verify --deep --strict "$APP"
du -sh "$APP"

STAGE=$(mktemp -d)
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
for i in 1 2 3; do                       # hdiutil is sometimes "busy" on CI
  hdiutil create -volname "New Year's Tree" -srcfolder "$STAGE" -ov -format UDZO \
    "NewYearsTree-Mac-$LABEL.dmg" && break
  sleep 5
done
test -f "NewYearsTree-Mac-$LABEL.dmg"
