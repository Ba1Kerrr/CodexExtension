# CodexExtension

Каталог расширений для Codex. Стабильная ветка — `main`, ветка разработки — `dev`.

## Каталог в Codex

```powershell
codex plugin marketplace add Ba1Kerrr/CodexExtension --ref dev
```

Перезапустите приложение и выберите источник `codex-extension` в разделе Plugins. В каталоге доступны Windows Host MCP и Plugin Workbench. Чтобы обновить локальный список вручную, выполните `codex plugin marketplace upgrade codex-extension`.

Для автообновления на Windows один раз выполните из корня репозитория:

```powershell
.\catalog\Connect-Catalog.ps1 -EnableAutoSync
```

Скрипт добавляет источник и задачу планировщика текущего пользователя. Обновление выполняется при входе в Windows и ежедневно в 09:00. Чтобы убрать задачу, используйте `-DisableAutoSync`. Параметр `-Branch main` подключает стабильную ветку после публикации каталога в ней.

GitHub Actions пересобирает список после изменений в `plugins/` и публикует обновлённый манифест в той же ветке. Используются стандартные GitHub-раннеры публичного репозитория. Сайт, отдельный сервер и база данных для каталога не нужны. [Лимиты GitHub Actions](https://docs.github.com/en/actions/concepts/billing-and-usage)

[Как добавить плагин](docs/plugins.md).

## Установщик Windows x64

Готовый EXE доступен в [Releases](https://github.com/Ba1Kerrr/CodexExtension/releases). Сборки веток доступны в [GitHub Actions](https://github.com/Ba1Kerrr/CodexExtension/actions/workflows/windows-exe.yml) как артефакт `CodexExtension-Windows-x64`.

Установщик включает Python и зависимости, создаёт ярлык и регистрирует MCP в локальной конфигурации Codex. Если уже работает монитор из исходников, завершите его перед запуском монитора из новой установки. Для переноса настроек скопируйте свои `connections.json` и `.env` в папку установки. Docker и драйвер ODBC для SQL Server устанавливаются отдельно.

Для локальной сборки установите Inno Setup 6 и Python 3.13 x64, затем запустите в PowerShell 7:

```powershell
.\build\Build-Windows.ps1 -Python python
```

Результат сборки появится в папке `dist`.

## Windows Host MCP

Плагин добавляет инструкцию для работы с PowerShell, CMD, Docker и локальными БД. Для регистрации самого MCP-сервера клонируйте репозиторий в постоянную папку и запустите установщик из PowerShell 7:

```powershell
git clone --branch dev https://github.com/Ba1Kerrr/CodexExtension.git
Set-Location CodexExtension
.\plugins\windows-host-mcp\Install.ps1
```

Подробности и настройка профилей БД описаны в [документации Windows Host MCP](plugins/windows-host-mcp/README.md).
