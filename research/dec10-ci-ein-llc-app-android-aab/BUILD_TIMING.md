# Android release AAB CI timing, 2026-12-10

posted: false

pr_submitted: false

Contact: contact@neomorphic.io

## Result

A read-only checkout of epistemedeus/ein-llc-app branch v2 produced a release Android App Bundle on this Cursor Cloud VM. The Gradle log says `BUILD SUCCESSFUL in 16m 56s`. The 16 KB ELF check passed for 64 native libraries. The bundle is signed by the Android debug certificate, so this run did not produce a Play upload signature. No `.aab` or `.apk` was committed.

This measurement is a local build. It is not outside demand and it is not revenue.

## Source pin

- Repository: epistemedeus/ein-llc-app
- Branch: v2
- Commit: ce45a3e719d5101bcd396e7381a7296d1f711655
- Commit time: 2026-12-10 02:41:41 -0800
- Subject: Merge pull request #37 from epistemedeus/opus/deps-expo58-patch-20261210
- Evidence class: LIVE, from `git log -1` on the checkout. See logs/toolchain-probe.log.

Unauthenticated `git ls-remote --heads https://github.com/epistemedeus/ein-llc-app.git v2 main` exited 128 with `remote: Repository not found.` Evidence class: LIVE.

The build used an authenticated read-only clone of branch v2. Nothing was committed there and nothing was pushed there. `git status --short` and `git diff --stat` produced no tracked changes after prebuild and again after the ELF check. Evidence class: LIVE. See logs/prebuild-inspect.log and logs/ein-llc-app-git-status.txt.

## JDK 21

OpenJDK 21.0.13.0.3 was already installed at `/usr/lib/jvm/java-21-openjdk-amd64`. `JAVA_HOME` was unset before the run and was set to that path for the build. The package is openjdk-21-jdk `21.0.13.0.3+1-1~24.04.1`. Evidence class: LIVE. See logs/toolchain-probe.log.

## Android SDK 36 and 37

At the first probe, `ANDROID_HOME` was unset and `sdkmanager` was absent. Evidence class: LIVE.

The package ids installed were `platform-tools`, `platforms;android-36`, `platforms;android-37.0`, `build-tools;36.0.0`, and `build-tools;37.0.0`.

- Those ids are in the v2 checkout file `.github/workflows/ci.yml`. Evidence class: observed on the v2 checkout. It is not FILE_ON_MAIN. The contents API for ref `main` and path `.github/workflows/ci.yml` returned 404. The workflows directory listing for ref `main` named `android-source-qualification.yml`. Evidence class: LIVE API response.
- Those same commands are in main's `.github/workflows/android-source-qualification.yml`. Evidence class: FILE_ON_MAIN. Blob sha `f232e6c0664fe9cb6c756cee1fce113b7858f1f4`, size 3613. The workflow_dispatch job runs the sdkmanager ids above, then `npm ci`, `npx expo prebuild --platform android --clean --no-install`, `./gradlew :app:bundleRelease --no-daemon`, and `bash scripts/check-android-release.sh android/app/build/outputs/bundle/release/app-release.aab`. Its receipt writer assigns `storeUpload` false. That assignment is file text. This run did not execute that writer.

Install result, evidence class LIVE, in logs/sdk-install.log and logs/sdk-verify.log:

- cmdline-tools revision 24.0.0
- platform-tools 37.0.3
- `platforms/android-36`: AndroidVersion.ApiLevel=36, Platform.Version=16, Pkg.Revision=2
- `platforms/android-37.0`: AndroidVersion.ApiLevel=37.0, Platform.Version=17, Pkg.Revision=2
- build-tools 36.0.0 and 37.0.0
- `sdkmanager_install_exit=0`
- The sdkmanager wrapper printed that it is deprecated and reported Android CLI 1.1.17123800

The first download name, `commandlinetools-linux-latest.zip` (hyphen), returned HTTP 404. Evidence class: LIVE. See logs/sdk-install-attempt1-hyphen-latest.log and logs/cmdline-tools-url-probe.log. The v2 file `scripts/vm-setup-android.sh` uses that hyphen URL. That file was read on the v2 checkout. FILE_ON_MAIN for `scripts/vm-setup-android.sh`: absent. The contents API for ref `main` returned 404.

The successful archive was `commandlinetools-linux-17093898_latest.zip`, cmdline-tools revision 24.0, size 172115615, sha1 `004febf4fc1c08a429c3a8bb9811ce5b48c69652`. The downloaded sha1 matched. Evidence class: LIVE. A HEAD of `commandlinetools-linux_latest.zip` (underscore) returned HTTP 200 with the same content-length 172115615. Evidence class: LIVE.

## expo prebuild

`npm ci` exited 0 in 19 seconds and added 958 packages. `npm ls` reported expo@58.1.2 and react-native@0.88.2. Evidence class: LIVE. logs/npm-ci.log.

Node for the build was `/home/ubuntu/.nvm/versions/node/v22.23.4/bin/node`, npm 10.9.9. The first PATH node was `/exec-daemon/node` v22.23.5. Evidence class: LIVE. Both are Node 22. The v2 workflow and the main workflow request `node-version: 22`.

Command: `npx expo prebuild --platform android --clean --no-install`

Exit 0. Start 2026-12-10T11:09:14Z. End 2026-12-10T11:09:16Z. Elapsed 2 seconds. The log says the native directory was created and prebuild finished. package.json was reported as updated with no changes. Evidence class: LIVE. logs/expo-prebuild.log.

The installed CLI help says `--no-install` skips installing npm packages and CocoaPods. Evidence class: LIVE. logs/expo-prebuild-help.log.

Generated `android/gradle.properties` contained `android.minSdkVersion=26`, `android.compileSdkVersion=37`, `android.targetSdkVersion=36`, and `android.buildToolsVersion=37.0.0`. Evidence class: LIVE. logs/prebuild-inspect.log. The same four values are in `app.json` `expo-build-properties` on the v2 checkout. Evidence class: observed on the v2 checkout. FILE_ON_MAIN for that `app.json` block: insufficient-evidence. This run did not compare `app.json` with main.

`android/local.properties` was absent before Gradle and was still absent after the build. `ANDROID_HOME` was `$HOME/android-sdk`. Evidence class: LIVE.

The generated wrapper `distributionUrl` is `gradle-9.4.1-bin.zip`. Evidence class: LIVE.

The generated release build type sets `signingConfig signingConfigs.debug`. The debug key alias is `androiddebugkey`. Password fields in the committed inspect log are redacted. Evidence class: LIVE, generated `android/app/build.gradle`. `EIN_ANDROID_PRODUCTION` was unset. No `.env` or `.env.local` was in the checkout. `EXPO_NO_DOTENV=1` was set. Evidence class: LIVE.

`keytool -printcert -jarfile` on the bundle reported Owner `CN=Android Debug, OU=Android, O=Unknown, L=Unknown, ST=Unknown, C=US`, valid from Tue Dec 31 22:35:04 UTC 2013 until Tue Apr 30 22:35:04 UTC 2052, SHA256 fingerprint `FA:C6:17:45:DC:09:03:78:6F:B9:ED:E6:2A:96:2B:39:9F:73:48:F0:BB:6F:89:9B:83:32:66:75:91:03:3B:9C`, signature algorithm SHA1withRSA. Evidence class: LIVE. logs/aab-signer-subject.txt. This is a debug signature.

NDK `27.1.12297006` and CMake `3.22.1` were present under the SDK directory after the build. They were not in the sdkmanager package list above. Evidence class: LIVE directory listing after the build.

## bundleRelease

Command, working directory `android`: `./gradlew :app:bundleRelease --no-daemon`

A `timeout 120m` wrapper surrounded that command. The timeout did not fire.

The Gradle log says:

- `To honour the JVM settings for this build a single-use Daemon process will be forked.`
- `Daemon will be stopped at the end of the build`
- `BUILD SUCCESSFUL in 16m 56s`
- `990 actionable tasks: 990 executed`

Stage start: 2026-12-10T11:09:16Z. The success line and the log mtime are 2026-12-10T11:26:12Z. Elapsed 1016 seconds. Evidence class: LIVE. logs/gradle-bundleRelease.log. timing/gradle-bundleRelease.result.txt.

The runner did not record a process exit code. After the success line, the Gradle client stopped on SIGTTIN (tty input). gdb reported `Thread 1 "java" received signal SIGTTIN, Stopped (tty input).` Evidence class: LIVE. The log then has `Exception in thread "Thread-3" java.io.UncheckedIOException: java.io.IOException: Input/output error` from stdin forwarding. `timeout` had placed Gradle in its own process group, and stdin was still the tmux pty. A recovery attempt ended the runner before the stage exit was written. The bundle file was already on disk. Process exit code: insufficient-evidence. Build result string: BUILD SUCCESSFUL.

Artifact, not committed:

- Path: `android/app/build/outputs/bundle/release/app-release.aab`
- Bytes: 102576187
- SHA-256: `83b33f0a06b14baaf47e5d7592eb53ddbe822f91a1e19bb954a4d1ae7b20e931`
- `file(1)`: Zip archive data
- mtime: 2026-12-10 11:26:12Z

Evidence class: LIVE.

## 16 KB ELF check

Command, from the checkout root: `bash scripts/check-android-release.sh android/app/build/outputs/bundle/release/app-release.aab`

Exit 0. Start 2026-12-10T11:31:10Z. End 2026-12-10T11:31:11Z. Elapsed 1 second.

```
Checking 16 KB ELF LOAD segment alignment in: android/app/build/outputs/bundle/release/app-release.aab
PASS: Verified 16 KB ELF alignment across 64 native libraries in android/app/build/outputs/bundle/release/app-release.aab.
```

Evidence class: LIVE. receipts/elf-16kb-alignment.txt and logs/elf-check.log.

An earlier run with an absolute artifact path also exited 0 and reported the same 64-library PASS. Start 2026-12-10T11:30:56Z. End 2026-12-10T11:30:57Z. Evidence class: LIVE. logs/elf-check-absolute-path.log. The relative-path run is the receipt.

`readelf` was GNU Binutils for Ubuntu 2.42. `unzip` was UnZip 6.00. Evidence class: LIVE, toolchain probe.

A prior attempt at 2026-12-10T11:30:20Z exited 127 because `/usr/bin/time` was absent. The alignment script did not run in that attempt. Evidence class: LIVE. timing/stages.tsv row `elf-check-time-binary-missing`. logs/elf-check-time-binary-missing.log.

## Timing

Elapsed seconds come from `date` before and after each command. `/usr/bin/time` was absent, so the stage time files contain `time_binary_absent`. Evidence class: LIVE.

| stage | exit | start UTC | end UTC | seconds |
| --- | --- | --- | --- | --- |
| toolchain-probe attempt 1 | 0 | 2026-12-10T11:07:33Z | 2026-12-10T11:07:33Z | 0 |
| sdk-install hyphen URL | 1 | 2026-12-10T11:07:33Z | 2026-12-10T11:07:33Z | 0 |
| sdk-list-on-failure | 0 | 2026-12-10T11:07:33Z | 2026-12-10T11:07:33Z | 0 |
| toolchain-probe | 0 | 2026-12-10T11:08:39Z | 2026-12-10T11:08:39Z | 0 |
| sdk-install | 0 | 2026-12-10T11:08:39Z | 2026-12-10T11:08:53Z | 14 |
| sdk-verify | 0 | 2026-12-10T11:08:53Z | 2026-12-10T11:08:54Z | 1 |
| npm-ci | 0 | 2026-12-10T11:08:54Z | 2026-12-10T11:09:13Z | 19 |
| expo-prebuild-help | 0 | 2026-12-10T11:09:13Z | 2026-12-10T11:09:14Z | 1 |
| expo-prebuild | 0 | 2026-12-10T11:09:14Z | 2026-12-10T11:09:16Z | 2 |
| prebuild-inspect | 0 | 2026-12-10T11:09:16Z | 2026-12-10T11:09:16Z | 0 |
| gradle bundleRelease | BUILD SUCCESSFUL in the log; process exit unrecorded | 2026-12-10T11:09:16Z | 2026-12-10T11:26:12Z | 1016 |
| elf-check absolute path | 0 | 2026-12-10T11:30:56Z | 2026-12-10T11:30:57Z | 1 |
| elf-check relative path | 0 | 2026-12-10T11:31:10Z | 2026-12-10T11:31:11Z | 1 |

timing/stages.tsv has no gradle row. The runner stopped before it appended one.

## Environment

- Host: Linux 6.18.67+ x86_64, 4 CPUs. Evidence class: LIVE.
- `CI=true`, `EXPO_NO_TELEMETRY=1`, and `EXPO_NO_DOTENV=1` were set. Evidence class: LIVE. The v2 workflow text and the main workflow text do not set the two Expo variables.
- No Playwright test was run. `npm ci` installed the lockfile, which includes the playwright package, and did not launch a browser.
- Memory before Gradle: MemAvailable 4777796 kB, balloon_inflate 2621440, balloon_deflate 0. Evidence class: LIVE. timing/memory-before-gradle.txt. There was no memory retry. A kernel OOM record was not established in this shell. Evidence class: insufficient-evidence.
- A find for `*.aab` and `*.apk` under the skills repo printed no paths. Evidence class: LIVE. logs/binary-search.txt.

## Evidence classes in this file

- LIVE: commands, timings, and files observed on this VM during this run.
- FILE_ON_MAIN: content read from ein-llc-app ref main.
- Observed on the v2 checkout: read from branch v2, and not labeled FILE_ON_MAIN.
- insufficient-evidence: the unrecorded Gradle process exit, the unchecked main copy of `app.json`, and a kernel OOM record.
- DEMAND: none. This run did not measure outside demand or revenue.
- ADMIT-ONLY: none.
- PR-FILE: none.
- source_claim: none used in place of the live build.
