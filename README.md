# Metal Bass Generator

Mistral App для создания бас-партий к метал-песням. Пользователь загружает MP3 или WAV, получает сгенерированный рифф, может изменить ноты и строй, затем скачать MIDI и табулатуру в MusicXML.

## Структура

- `metal-bass-generator/apps/web` — русскоязычный интерфейс.
- `metal-bass-generator/apps/api` — загрузка аудио, задания, редактор и экспорт файлов.
- `metal-bass-generator/apps/worker` — durable workflow анализа аудио и генерации бас-партии.
- `metal-bass-generator/packages/py/bass` — анализ аудио, музыка и экспорт MIDI/MusicXML.

## Локальный запуск

```bash
cd metal-bass-generator
bun run install-all
mistral dev
```

Для локального worker нужен `MISTRAL_API_KEY` в `.env`. Для развёртывания в Mistral Studio используется подключение GitHub и Mistral GitHub App.
