# MyDaw — Простая установка (Online и Offline)

> Поддерживаются **оба варианта** установки REAPER — **обычная (Main)** и **портативная (Portable)**.  
> *(Для обычной установки MyDaw предварительно сохраняет бэкап существующих `.ini` в `Data/MyDaw/backups/`.)*
>
> **Статус:** на **Windows x64** полный цикл работает уже сейчас. На **macOS** автоприменение заработает сразу после пересборки `.dylib` на Mac/CI.

---

## Онлайн-установка (подписанный ReaBoot, без предупреждений Windows/macOS)

1. Откройте ссылку:  
   👉 [Установить MyDaw через ReaBoot](https://www.reaboot.com/install/https%3A%2F%2Fraw.githubusercontent.com%2Fnappies%2FMydawConfig%2Fmaster%2Freaboot-test%2Fmydaw-recipe.json)
2. Нажмите кнопку скачивания для вашей системы (**Windows x64** / **macOS ARM64** / **macOS Intel**) и запустите скачанный **ReaBoot**.
3. Нажмите **Let's go!** → выберите **Main REAPER installation** (обычная) или **Portable REAPER installation** (портативная в пустую папку, рекомендуется чтобы не трогать основной REAPER).
4. Нажмите **Continue** → **Install** (устанавливаются только REAPER, ReaPack и MyDaw, без SWS и лишних шагов) → в конце нажмите **Start REAPER**.
5. **Готово!**
   - В **Portable REAPER** MyDaw сам молча применит темы, скрипты, шрифты, настройки, создаст ярлык **ReaperMydaw** на рабочем столе и перезапустит REAPER.
   - В **Main REAPER** появится разовое подтверждение (с автоматическим бэкапом старых `.ini`) → после подтверждения MyDaw применит конфиг и перезапустит REAPER.

---

## Оффлайн-установка (3 простых шага, без интернета)

Заранее скачайте 2 файла:
1. Официальный REAPER: https://www.reaper.fm/download.php
2. Оффлайн-архив MyDaw для вашей системы:
   - **Windows x64:** [MyDaw_Offline_win64.zip](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/MyDaw_Offline_win64.zip)
   - **macOS Apple Silicon (M1–M4):** [MyDaw_Offline_macos_arm64.zip](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/MyDaw_Offline_macos_arm64.zip)
   - **macOS Intel:** [MyDaw_Offline_macos_x64.zip](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/MyDaw_Offline_macos_x64.zip)

**На Windows:**
1. Установите REAPER (обычно или с галочкой **Portable install** в пустую папку).
2. Распакуйте **`MyDaw_Offline_win64.zip`** в папку ресурсов REAPER (для Portable — прямо в папку с `reaper.exe`; для Main — в `%APPDATA%\REAPER`).
3. Запустите REAPER — MyDaw сам применит конфиг, шрифты и перезапустит REAPER.

**На macOS:**
1. Для **Portable**: распакуйте **`MyDaw_Offline_macos_*.zip`** в новую папку `MyDaw` (пустой `reaper.ini` уже внутри) и перетащите туда `REAPER.app`.  
   Для **Main**: распакуйте содержимое (`UserPlugins/` и `Data/`) в `~/Library/Application Support/REAPER/`.
2. Запустите `REAPER.app` — MyDaw сам применит конфиг, шрифты и перезапустит REAPER.
