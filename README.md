# CodexExtension

Каталог расширений для Codex. Стабильная ветка — `main`, ветка разработки — `dev`.

## Подключить каталог

```powershell
codex plugin marketplace add Ba1Kerrr/CodexExtension --ref dev
```

Перезапустите приложение и выберите источник `codex-extension` в разделе Plugins. Манифест каталога находится в `.agents/plugins/marketplace.json`.

## Windows Host MCP

Плагин добавляет инструкцию для работы с PowerShell, CMD, Docker и локальными БД. Для регистрации самого MCP-сервера клонируйте репозиторий в постоянную папку и запустите установщик из PowerShell 7:

```powershell
git clone --branch dev https://github.com/Ba1Kerrr/CodexExtension.git
Set-Location CodexExtension
.\plugins\windows-host-mcp\Install.ps1
```

Подробности и настройка профилей БД описаны в [документации Windows Host MCP](plugins/windows-host-mcp/README.md).
