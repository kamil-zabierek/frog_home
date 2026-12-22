# Środowisko do budowania APK: JDK 21 + Android SDK + Node 24 (Capacitor CLI).
# Nic nie trzeba instalować lokalnie: `make apk`.
FROM eclipse-temurin:21-jdk

COPY --from=node:24-bookworm-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:24-bookworm-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

ENV ANDROID_HOME=/opt/android-sdk
ARG CMDLINE_TOOLS=commandlinetools-linux-17093898_latest.zip
RUN apt-get update && apt-get install -y --no-install-recommends unzip curl \
 && rm -rf /var/lib/apt/lists/* \
 && mkdir -p $ANDROID_HOME/cmdline-tools \
 && curl -fsSL https://dl.google.com/android/repository/$CMDLINE_TOOLS -o /tmp/tools.zip \
 && unzip -q /tmp/tools.zip -d $ANDROID_HOME/cmdline-tools \
 && mv $ANDROID_HOME/cmdline-tools/cmdline-tools $ANDROID_HOME/cmdline-tools/latest \
 && rm /tmp/tools.zip
ENV PATH=$PATH:$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools

# compileSdkVersion z android/variables.gradle. Gdyby czegoś brakowało, Gradle doinstaluje
# sam (licencje zaakceptowane, katalog SDK zapisywalny dla użytkownika z `make apk`).
RUN yes | sdkmanager --licenses > /dev/null \
 && sdkmanager --install "platform-tools" "platforms;android-37.0" "build-tools;37.0.0" > /dev/null \
 && chmod -R a+rwX $ANDROID_HOME

COPY build-apk.sh /usr/local/bin/build-apk
WORKDIR /work
CMD ["build-apk"]
