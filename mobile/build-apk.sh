#!/bin/sh
# Uruchamiane w kontenerze (make apk): mobile/ zamontowany jako /work,
# frontend/package.json jako /frontend/package.json (tylko do odczytu).
set -eu
cd /work

export HOME=/work/.cache/home
export GRADLE_USER_HOME=/work/.cache/gradle
export ANDROID_USER_HOME=/work/.cache/android
mkdir -p "$HOME" "$GRADLE_USER_HOME" "$ANDROID_USER_HOME" dist signing

# Adres serwera: z mobile/.env albo ze zmiennej środowiskowej.
if [ -f .env ]; then
  set -a
  . ./.env
  set +a
fi
: "${FROG_SERVER_URL:?Ustaw FROG_SERVER_URL w mobile/.env (wzór: mobile/.env.example)}"
FROG_SERVER_URL=${FROG_SERVER_URL%/}
export FROG_SERVER_URL
# Strona offline (www/offline.html) potrzebuje adresu, żeby wrócić do aplikacji.
printf 'window.FROG_SERVER_URL = "%s";\n' "$FROG_SERVER_URL" > www/server.js

# Klucz podpisu: ten sam klucz = kolejne APK instalują się jako aktualizacja.
# Tworzony raz w mobile/signing/ (poza repozytorium) — zrób jego kopię zapasową.
if [ ! -f signing/keystore.properties ]; then
  legacy="$ANDROID_USER_HOME/debug.keystore"
  if [ -f "$legacy" ]; then
    # Wcześniejsze APK były podpisane kluczem debug — przejmujemy go, żeby aktualizacje działały.
    cp "$legacy" signing/release.keystore
    alias=androiddebugkey
    password=android
  else
    alias=frog-home
    password=$(head -c 32 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 24)
    keytool -genkeypair -keystore signing/release.keystore -alias "$alias" \
      -keyalg RSA -keysize 4096 -validity 10000 \
      -storepass "$password" -keypass "$password" -dname "CN=Frog Home" >/dev/null
  fi
  printf 'storeFile=release.keystore\nstorePassword=%s\nkeyAlias=%s\nkeyPassword=%s\n' \
    "$password" "$alias" "$password" > signing/keystore.properties
  echo "Utworzono klucz podpisu w mobile/signing/ — zachowaj kopię (bez niego nie zaktualizujesz aplikacji)."
fi

npm ci --no-audit --no-fund
node check-versions.cjs /frontend/package.json
npx cap sync android
cd android
./gradlew --no-daemon assembleRelease
cp app/build/outputs/apk/release/app-release.apk /work/dist/frog-home.apk
echo "Gotowe: mobile/dist/frog-home.apk (serwer: $FROG_SERVER_URL)"
