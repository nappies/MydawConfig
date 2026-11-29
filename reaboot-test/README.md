# MyDaw — Тестовая установка через подписанный ReaBoot (Online и Offline)

> **Статус:** на **Windows x64** работает полный цикл (установка + автоприменение конфига и шрифтов).  
> На **macOS** файлы конфига уже упакованы, но автоприменение заработает после пересборки `.dylib` из новой ветки на Mac/CI.

---

## Способ 1. Онлайн-установка (рекомендуемый, через подписанный ReaBoot)

Не требует отключения SmartScreen / Gatekeeper и прав администратора.

1. **Откройте страницу установки MyDaw в ReaBoot:**  
   👉 [Установить MyDaw через ReaBoot](https://www.reaboot.com/install/https%3A%2F%2Fraw.githubusercontent.com%2Fnappies%2FMydawConfig%2Fmaster%2Freaboot-test%2Fmydaw-recipe.json)
2. На странице нажмите кнопку скачивания для вашей системы (**Windows x64** / **macOS ARM64** / **macOS Intel**).  
   *(Кнопка одновременно скачает подписанный установщик ReaBoot и скопирует рецепт MyDaw в буфер обмена.)*
3. **Запустите скачанный ReaBoot.**  
   Он сам определит рецепт и покажет: *«Today we are going to install MyDaw»*.  
   *(Если не определил — скопируйте ссылку ниже и нажмите в ReaBoot «Paste custom recipe»):*
   ```
   https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/mydaw-recipe.json
   ```
4. Нажмите **Let's go!**
5. Выберите **Portable REAPER installation** → укажите **новую пустую папку** (например, `C:\MyDawReaper` или `~/MyDawReaper`).  
   *(Важно: выбирайте именно Portable, чтобы не затронуть вашу обычную копию REAPER.)*
6. Нажмите **Continue** → проверьте галочку SWS (рекомендуется оставить включённой) → нажмите **Install**.  
   ReaBoot сам скачает и установит официальный REAPER, ReaPack, расширение MyDaw и пакет конфига.
7. По завершении нажмите в ReaBoot кнопку **Start REAPER**.
8. Через 1 секунду после запуска REAPER появится окно **MyDaw Config Setup** → нажмите **Yes**.  
   MyDaw автоматически распакует темы, скрипты, хоткеи, установит пользовательские шрифты, настроит `reaper.ini`, создаст ярлык `ReaperMydaw` на рабочем столе и сам перезапустит REAPER уже в виде MyDaw.

---

## Способ 2. Оффлайн-установка (без интернета на целевом ПК)

Заранее скачайте (на компьютере с интернетом) 3 файла:
1. Официальный установщик REAPER с [reaper.fm](https://www.reaper.fm/download.php).
2. Официальный ReaPack с [reapack.com](https://reapack.com/) (`reaper_reapack-x64.dll` для Win64 или `reaper_reapack-arm64.dylib` / `x64.dylib` для macOS).
3. Оффлайн-архив MyDaw для вашей системы:
   - Windows x64: [`MyDaw_Offline_win64.ReaPack`](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/MyDaw_Offline_win64.ReaPack)
   - macOS Apple Silicon: [`MyDaw_Offline_macos_arm64.ReaPack`](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/MyDaw_Offline_macos_arm64.ReaPack)
   - macOS Intel: [`MyDaw_Offline_macos_x64.ReaPack`](https://raw.githubusercontent.com/nappies/MydawConfig/master/reaboot-test/MyDaw_Offline_macos_x64.ReaPack)

**Установка на оффлайн-компьютере:**
1. Установите **REAPER в портативном режиме** в пустую папку (на Windows в установщике поставьте галочку **Portable install**; на macOS скопируйте `REAPER.app` в пустую папку и создайте рядом пустой файл `reaper.ini`).
2. Скопируйте файл ReaPack в папку `UserPlugins` внутри папки портативного REAPER.
3. Запустите REAPER → в верхнем меню откройте **Extensions → ReaPack → Import/export → Import archive...**
4. Выберите скачанный файл `MyDaw_Offline_<ваша_система>.ReaPack` и подтвердите импорт.
5. **Перезапустите REAPER.**
6. После запуска появится окно **MyDaw Config Setup** → нажмите **Yes**. Конфиг, шрифты и настройки применятся полностью оффлайн, после чего REAPER сам перезапустится.

---

### Ручное повторное применение конфига
В любой момент внутри REAPER можно открыть **Actions → Show action list** и запустить:
- **`MyDaw: Install / Reapply Config from ZIP...`** — переустановить конфиг из локального `Data/MyDaw/mydaw_config_*.zip` или выбрать любой ZIP-пакет вручную.
