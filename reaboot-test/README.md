# MyDaw — Простая установка (Online и Offline)

> **Важно:** MyDaw работает **только с портативной копией REAPER** (чтобы не сломать вашу обычную установку REAPER).
>
> **Статус:** на **Windows x64** полный цикл работает уже сейчас. На **macOS** автоприменение заработает сразу после пересборки `.dylib` на Mac/CI.

---

## Онлайн-установка (подписанный ReaBoot, без предупреждений Windows/macOS)

1. Откройте ссылку:  
   👉 [Установить MyDaw через ReaBoot](https://www.reaboot.com/install/https%3A%2F%2Fraw.githubusercontent.com%2Fnappies%2FMydawConfig%2Fmaster%2Freaboot-test%2Fmydaw-recipe.json)
2. Нажмите кнопку скачивания для вашей системы (**Windows x64** / **macOS ARM64** / **macOS Intel**) и запустите скачанный **ReaBoot**.
3. Нажмите **Let's go!** → выберите **Portable REAPER installation** → укажите **новую пустую папку** (например `C:\MyDaw`).  
   *(Если случайно выбрать Main REAPER, MyDaw предупредит и ничего не перезапишет.)*
4. Нажмите **Continue** → **Install** → в конце нажмите **Start REAPER**.
5. **Всё!** REAPER откроется, MyDaw сам (без лишних вопросов) установит темы, скрипты, шрифты, настройки, создаст ярлык **ReaperMydaw** на рабочем столе и сам перезапустит REAPER уже в виде MyDaw.

---

## Оффлайн-установка (3 простых шага, без ReaPack и без интернета)

Заранее скачайте 2 файла:
1. Официальный REAPER: https://www.reaper.fm/download.php
2. Оффлайн-архив MyDaw для вашей системы:
   - **Windows x64:** [MyDaw_Offline_win64.zip](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/MyDaw_Offline_win64.zip)
   - **macOS Apple Silicon (M1–M4):** [MyDaw_Offline_macos_arm64.zip](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/MyDaw_Offline_macos_arm64.zip)
   - **macOS Intel:** [MyDaw_Offline_macos_x64.zip](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/MyDaw_Offline_macos_x64.zip)

**На Windows:**
1. Запустите установщик REAPER → поставьте галочку **Portable install** → установите в новую пустую папку (например `C:\MyDaw`).
2. Распакуйте **`MyDaw_Offline_win64.zip`** прямо в эту папку (`C:\MyDaw`).
3. Запустите `reaper.exe` — MyDaw сам всё установит и перезапустит REAPER.

**На macOS:**
1. Распакуйте **`MyDaw_Offline_macos_*.zip`** в новую пустую папку (например `MyDaw`). *(Пустой файл `reaper.ini` для портативного режима уже внутри.)*
2. Откройте скачанный образ REAPER и перетащите **`REAPER.app`** в эту же папку `MyDaw`.
3. Запустите `REAPER.app` — MyDaw сам всё установит и перезапустит REAPER.
