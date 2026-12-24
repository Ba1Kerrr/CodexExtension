# CodexExtension

Каталог расширений для Codex. Стабильная ветка — `main`, ветка разработки — `dev`.

## Подключить каталог

```powershell
codex plugin marketplace add Ba1Kerrr/CodexExtension --ref dev
```

Перезапустите приложение и выберите источник `codex-extension` в разделе Plugins. Манифест каталога находится в `.agents/plugins/marketplace.json`.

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
