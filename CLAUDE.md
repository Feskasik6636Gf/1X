# Проект 1X — Blender + видео

## Обязательный набор инструментов (проверять перед каждой задачей)
| Источник | Где | Когда применять |
|---|---|---|
| **blender-skills** (arjun988) | `.claude/skills/*` (94 навыка + `references/`) | Любая 3D-задача. Сложное — начинать с `blender-director`. Имена: `references/naming-conventions.md`. Свет: `lighting`, рендер: `rendering`, проверка: `qa-review`, `references/validation-checklist.md`. Blender MCP здесь нет → исполняем те же шаги bpy-скриптами в `scenes/`. |
| **rea-video** (JuneYaooo) | `.claude/skills/rea-video`, CLI `rea-video` | Разбор референс-видео: как сделано, план повтора; проверка готового рендера (`decompose`, `summary`, `review`). |
| **claude-video / watch** (bradautomates) | `.claude/skills/watch` | Посмотреть видео по ссылке/файлу: кадры + транскрипт (`python3 .claude/skills/watch/scripts/watch.py <url|file>`), движок `local`. |

## Рендер — только через GitHub Actions
- Сцены — bpy-скрипты в `scenes/` (или `.blend`).
- Workflow `.github/workflows/render.yml`: Blender 5.3.1, авто-запуск при push в `scenes/`, ручной запуск с параметрами (scene, engine, frames, samples).
- Результат: артефакт `render-N` (`frames/*.png` + `render.mp4`).
- Локально (в облачной сессии) — только быстрые превью 1–3 кадра: `bash tools/render.sh blender scenes/X.py CYCLES 1 16 <out>`.
