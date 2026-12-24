# CodexExtension

Каталог расширений для Codex. Список хранится в GitHub, карточки открываются в приложении в разделе Plugins, источник `codex-extension`.

## Подключить на Windows

В PowerShell с установленным Codex CLI выполните:

```powershell
codex plugin marketplace add Ba1Kerrr/CodexExtension --ref dev
```

Перезапустите приложение, откройте Plugins и выберите источник `codex-extension`. Сейчас каталог опубликован в [ветке dev](https://github.com/Ba1Kerrr/CodexExtension/tree/dev).

Для Windows Host MCP скачайте [установщик Windows x64](https://github.com/Ba1Kerrr/CodexExtension/releases). Сам плагин содержит инструкции по работе с инструментами, а установщик добавляет локальный сервер для PowerShell, CMD, Docker и баз данных.

## Обновить список

Чтобы получить свежий список из подключённой ветки, выполните:

```powershell
codex plugin marketplace upgrade codex-extension
```

Автосинхронизация пока находится в разработке. Когда `catalog/Connect-Catalog.ps1` появится в подключаемой ветке, выполните из корня её локальной копии:

```powershell
.\catalog\Connect-Catalog.ps1 -EnableAutoSync
```

Скрипт добавляет задачу для текущего пользователя. Она обновляет каталог при входе в Windows и каждый день в 09:00. Чтобы убрать задачу, запустите тот же скрипт с `-DisableAutoSync`.

## Добавить плагин

1. Создайте папку `plugins/<id>/`. В `plugin.json` укажите `name`, `version` и `description`. Имя пакета должно совпадать с именем папки, например `my-plugin`.
2. Добавьте содержимое плагина. Например, для рабочего сценария создайте `skills/<id>/SKILL.md`. Описание и название карточки можно указать в `extensions.com.openai.interface` в манифесте.
3. Пока автосинхронизация не опубликована, добавьте запись в `.agents/plugins/marketplace.json`. Укажите имя пакета и путь `./plugins/<id>` в `source.path`. Формат записи можно посмотреть в [текущем манифесте](https://github.com/Ba1Kerrr/CodexExtension/blob/dev/.agents/plugins/marketplace.json).
4. Из корня репозитория подключите каталог для проверки. Убедитесь, что плагин появился в списке, затем откройте pull request в `dev`.

```powershell
codex plugin marketplace add .
codex plugin list --marketplace codex-extension --available --json
```

С автосинхронизацией список будет собираться командой `python catalog/build.py`. Workflow `.github/workflows/catalog.yml` будет пересобирать и публиковать манифест при изменениях в `dev` и `main`.

## Лицензия

[MIT](LICENSE).
