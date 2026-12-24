# CodexExtension

Каталог расширений для Codex. Список хранится в GitHub, карточки открываются в приложении в разделе Plugins, источник `codex-extension`.

## Подключить на Windows

В PowerShell с установленным Codex CLI выполните:

```powershell
codex plugin marketplace add Ba1Kerrr/CodexExtension --ref main
```

Перезапустите приложение, откройте Plugins и выберите источник `codex-extension`. В каталоге доступны Windows Host MCP для работы с локальными инструментами и Plugin Workbench для подготовки своих плагинов. Для версии в разработке замените `main` на `dev`.

Windows Host MCP требует отдельного [установщика Windows x64](https://github.com/Ba1Kerrr/CodexExtension/releases). Он включает Python и зависимости, создаёт ярлыки и регистрирует локальные инструменты для PowerShell, CMD, Docker и баз данных. [Настройка Windows Host MCP](plugins/windows-host-mcp/README.md)

## Обновить список

Чтобы получить свежий список из подключённой ветки, выполните:

```powershell
codex plugin marketplace upgrade codex-extension
```

Для автообновления на Windows клонируйте репозиторий и запустите скрипт из его корня:

```powershell
git clone https://github.com/Ba1Kerrr/CodexExtension.git
Set-Location CodexExtension
.\catalog\Connect-Catalog.ps1 -Branch main -EnableAutoSync
```

Скрипт добавляет источник и задачу для текущего пользователя. Задача обновляет список при входе в Windows и каждый день в 09:00. Чтобы убрать её, выполните `.\catalog\Connect-Catalog.ps1 -DisableAutoSync`.

## Добавить плагин

1. Создайте `plugins/<id>/plugin.json` в ветке от `dev`. Укажите `name`, `version` и `description`. Имя пакета должно совпадать с именем папки, например `my-plugin`.
2. Добавьте содержимое плагина. Например, для рабочего сценария создайте `skills/<id>/SKILL.md`. Описание и название карточки можно указать в `extensions.com.openai.interface`. Готовый пример лежит в [plugins/plugin-workbench](plugins/plugin-workbench).
3. Пересоберите манифест и проверьте, что плагин появился в локальном списке. Затем откройте pull request в `dev`.

```powershell
python catalog/build.py
codex plugin marketplace add .
codex plugin list --marketplace codex-extension --available --json
```

GitHub Actions проверяет структуру пакетов в pull request. После изменений в `dev` или `main` workflow [Codex marketplace](.github/workflows/catalog.yml) пересобирает и при необходимости обновляет `.agents/plugins/marketplace.json`. [Руководство по пакетам](docs/plugins.md)

## Сборка установщика

Для локальной сборки нужны PowerShell 7, Python 3.13 x64 и Inno Setup 6:

```powershell
.\build\Build-Windows.ps1 -Python python
```

Готовый EXE появится в папке `dist`. Workflow [Windows installer](.github/workflows/windows-exe.yml) проверяет установку на Windows и публикует EXE в Releases при сборке версионного тега.

## Лицензия

[MIT](LICENSE).
