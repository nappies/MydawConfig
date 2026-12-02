# MyDaw — Установка (Online и Offline, бета-тест)

> Поддерживаются **оба варианта** установки REAPER — **обычная (Main)** и **портативная (Portable)**.
> - Если в целевой папке REAPER уже есть пользовательские файлы — MyDaw покажет предупреждение со списком перезаписываемых файлов и попросит подтверждение (и для Main, и для Portable). Чистая Portable-установка проходит молча.
> - Перед применением конфига MyDaw автоматически сохраняет бэкап корневых `.ini`/`.txt` в `Data/MyDaw/backups/<timestamp>/`. Вернуть старый конфиг в любой момент можно через экшен **`MyDaw: Restore Config Backup`** (Action List в REAPER).
> - **Статус:** на **Windows x64** и **macOS Intel (x64)** полный цикл работает уже сейчас. На **macOS Apple Silicon (arm64)** автоприменение и откат заработают сразу после пересборки `arm64.dylib`.

---

## Онлайн-установка (подписанный ReaBoot v1.2.0, хостинг на нашем GitHub)

Все бинарники и исходный код GPLv3 размещены непосредственно в этом репозитории ([`reaboot-v1.2.0/`](https://github.com/nappies/MydawConfig/tree/master/reaboot-test/reaboot-v1.2.0)).

### Вариант A — Через брендированную страницу / виджет
- Готовый виджет для сайта: [`download_reaboot_snippet.html`](./download_reaboot_snippet.html)
- Standalone-страница скачивания: [`download.html`](./download.html) (автоопределение Win64 / macOS Apple Silicon / macOS Intel, автокопирование рецепта в буфер + fallback-кнопка **Copy recipe**, 3 шага и ссылка на Offline ZIP).

### Вариант B — Напрямую из GitHub (3 шага)
1. **Скопируйте рецепт MyDaw** целиком в буфер обмена:
   ```json
   {
     "name": "MyDaw",
     "sub_title": "Ableton-inspired workflow extension & configuration for REAPER",
     "description": "Installs REAPER (Main or Portable), ReaPack, the MyDaw extension, and the MyDaw config payload. After clicking 'Start REAPER', MyDaw will automatically apply themes, keymaps, scripts, user fonts, and settings.",
     "website": "https://sineforge.art/",
     "skip_additional_packages": true,
     "required_packages": [
       "https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/index.xml#p=Extensions/MyDaw_Extension.ext&v=latest"
     ]
   }
   ```
   *(Также лежит в [`mydaw-recipe.json`](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/mydaw-recipe.json).)*
2. **Скачайте и запустите подписанный ReaBoot v1.2.0** для вашей системы:
   - **Windows x64:** [ReaBoot-windows-x64.exe](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/reaboot-v1.2.0/ReaBoot-windows-x64.exe)
   - **macOS Apple Silicon (M1–M4):** [ReaBoot-macos-arm64.zip](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/reaboot-v1.2.0/ReaBoot-macos-arm64.zip)
   - **macOS Intel (x64):** [ReaBoot-macos-x86_64.zip](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/reaboot-v1.2.0/ReaBoot-macos-x86_64.zip)
3. Нажмите **Let's go!** → выберите **Portable REAPER installation** (рекомендуется для чистой изолированной установки) или **Main REAPER installation** → **Continue** → **Install** → в конце нажмите **Start REAPER**.
   - **Чистая Portable REAPER:** MyDaw сам молча применит темы, скрипты, шрифты, настройки, создаст ярлык **ReaperMydaw** на рабочем столе и перезапустит REAPER.
   - **Main REAPER или существующий Portable с конфигами:** появится предупреждение со списком перезаписываемых файлов → после подтверждения MyDaw сделает бэкап `.ini`, применит конфиг и перезапустит REAPER.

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

---

## Полезные экшены в REAPER
- **`MyDaw: Install / Reapply Config from ZIP...`** (`MYDAW_INSTALL_CONFIG_ZIP`) — ручная установка или повторное применение конфига из ZIP.
- **`MyDaw: Restore Config Backup`** (`MYDAW_RESTORE_CONFIG_BACKUP`) — откат к сохранённому бэкапу `.ini`/`.txt` из `Data/MyDaw/backups/` с автоматической паузой автоустановщика и перезапуском REAPER.
