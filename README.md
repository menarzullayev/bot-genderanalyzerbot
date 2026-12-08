# GenderAnalyzerBot

Telegram kanal yoki guruh a'zolarining jinsini Gemini AI yordamida taxminiy aniqlaydigan vosita:
a'zolar ro'yxatini yig'adi, ismlarni tahlil qiladi, natijani matn va diagramma sifatida beradi.
Python 3.14, Kurigram (MTProto), uv.

## O'rnatish

```powershell
uv sync --frozen --all-groups
Copy-Item .env.example .env   # so'ng API_ID, API_HASH, GEMINI_API_KEY ni yozing
```

Kalitlar: Telegram — <https://my.telegram.org/apps>; Gemini — Google AI Studio. Kalitlarni faqat
`.env` da saqlang; `.env`, session fayli va `database/` git ga tushmasin.

## Ishga tushirish

| Buyruq | Vazifa |
|---|---|
| `python -m gender_analyzer.runtime.main` | kanal/guruh username yoki linkini so'rab, tahlilni bajaradi |
| `python -m gender_analyzer.runtime.dashboard` | dashboard: http://127.0.0.1:5000 |

Ma'lumotlar `database/` da (SQLite), diagrammalar `outputs/` da saqlanadi.

## Loyiha tuzilmasi

Kod `src/gender_analyzer/` ichida, L3 qatlamlarida:

- `runtime/`: ishga tushirish nuqtalari (`main.py`, `dashboard.py`).
- `modules/scraping/application/scraper.py`: a'zolar ro'yxatini yig'ish (Pyrogram).
- `modules/analysis/application/analyzer.py`: Gemini orqali jins tahlili.
- `modules/reporting/application/reporter.py`: statistika va diagramma (Matplotlib).
- `infrastructure/database.py`: SQLite a'zolar bazasi; `infrastructure/observability/`: monitoring.
- `presentation/dashboard/`: Flask dashboard.
- `i18n/locales/{uz,ru,en}/`: Fluent matnlari.

## Monitoring (ixtiyoriy)

- `HC_PING_KEY`: Healthchecks.io ping kaliti; har ishga tushirishda `bot-genderanalyzerbot-bot` check'iga ping.
- `SENTRY_DSN`: faqat xatolar, token va a'zo ma'lumotisiz.
- `GENDER_LANG`: monitoring xabari tili (uz, ru, en; standart uz).

Ikkalasi ham bo'sh bo'lsa, o'chiq.

## Tekshiruvlar

```powershell
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest -q
```

## Litsenziya

Proprietary. Qarang: `LICENSE`. Xavfsizlik masalalari: `SECURITY.md`.
