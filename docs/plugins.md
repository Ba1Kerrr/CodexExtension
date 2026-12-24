# Каталог CodexExtension

Каталог — сгенерированный список в `.agents/plugins/marketplace.json`. Codex читает его из GitHub, показывает пакеты в разделе Plugins и устанавливает выбранные расширения в локальный кеш. Подключение каталога само по себе не устанавливает Windows Host MCP. [Руководство по плагинам Codex](https://developers.openai.com/plugins/build/plugins)

| Компонент | Где лежит | Что даёт |
| --- | --- | --- |
| Skill | `skills/<id>/SKILL.md` | Инструкции, шаблоны и рабочие сценарии |
| MCP | `mcp.json` | Инструменты для работы с сервисами через поддерживаемый транспорт |
| Hook | Конфигурация и скрипты хуков | Реакция на события локальной сессии Codex |
| Карточка плагина | `extensions.com.openai.interface` в `plugin.json` | Название, описание и категория в интерфейсе Codex |

Пакет может сочетать эти компоненты. Локальный исполняемый компонент, например Windows Host MCP, устанавливается отдельно. Удалённый MCP может требовать отдельную авторизацию.

## Добавление плагина

1. Создайте `plugins/<id>/plugin.json`. Укажите `name`, совпадающее с именем папки в kebab-case, `version` и `description`. Для новой карточки добавьте `extensions.com.openai.interface` c `displayName`, `shortDescription`, `longDescription` и `category`. За основу возьмите `plugins/plugin-workbench`.
2. Добавьте содержимое плагина. Укажите в документации внешние зависимости и разрешения, которые потребуются. Храните пароли и токены в локальной конфигурации.
3. Выполните `python catalog/build.py` для локального предпросмотра. После публикации изменений в `dev` или `main` раннер сам обновит манифест этой ветки, если список изменился. Pull request проверяет структуру пакетов без записи в репозиторий.
4. Из корня репозитория подключите локальное дерево для теста командой `codex plugin marketplace add .`. Проверьте обнаружение пакетов командой `codex plugin list --marketplace codex-extension --available --json` и установите нужный плагин в Plugins либо через `codex plugin add <id>@codex-extension`.

## Синхронизация

GitHub Actions обновляет манифест в репозитории. Команда `codex plugin marketplace upgrade codex-extension` обновляет локальную копию Git-источника. На Windows эту команду может запускать Планировщик задач, см. [подключение каталога](../README.md#каталог-в-codex).

Если ветка защищена правилами GitHub, которые запрещают запись через GitHub Actions, обновляйте манифест в pull request командой `python catalog/build.py`. Правила защиты ветки менять не требуется.
