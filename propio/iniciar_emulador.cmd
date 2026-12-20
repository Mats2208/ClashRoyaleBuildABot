@echo off
rem Arranca el emulador "clash" (Android 14, Google Play, 720x1280) para el bot.
rem SDK y JDK portables en %LOCALAPPDATA%\Android (sin Android Studio).
set "ANDROID_SDK_ROOT=%LOCALAPPDATA%\Android\Sdk"
start "" "%ANDROID_SDK_ROOT%\emulator\emulator.exe" -avd clash -gpu host -no-boot-anim
echo Emulador lanzado. Cuando aparezca Android, en otra terminal:
echo   cd %~dp0.. ^&^& uv run python main.py
