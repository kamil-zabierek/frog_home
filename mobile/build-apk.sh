#!/bin/sh
# Uruchamiane w kontenerze (make apk), katalog mobile/ zamontowany jako /work.
set -eu
export HOME=/work/.cache/home
export GRADLE_USER_HOME=/work/.cache/gradle
# Tu leży debug.keystore: ten sam klucz = kolejne APK instalują się jako aktualizacja.
export ANDROID_USER_HOME=/work/.cache/android
mkdir -p "$HOME" "$GRADLE_USER_HOME" "$ANDROID_USER_HOME" /work/dist

cd /work
npm ci --no-audit --no-fund
npx cap sync android
cd android
./gradlew --no-daemon assembleDebug
cp app/build/outputs/apk/debug/app-debug.apk /work/dist/frog-home.apk
echo "Gotowe: mobile/dist/frog-home.apk"
