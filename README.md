# GenderAnalyzerBot

Telegram kanallari va guruhlari a'zolarini Gemini AI yordamida gender bo'yicha tahlil qiluvchi bot.

## Loyiha Strukturasi

Kod `src/gender_analyzer/` ichida, L3 qatlamlarida (0007.3):

- `runtime/main.py`: tahlilni ishga tushirish (`python -m gender_analyzer.runtime.main`).
- `runtime/dashboard.py`: dashboardni ishga tushirish (`python -m gender_analyzer.runtime.dashboard`).
- `modules/scraping/application/scraper.py`: a'zolar ro'yxatini yig'ish (Pyrogram).
- `modules/analysis/application/analyzer.py`: Gemini API orqali ismlarni tahlil qilish.
- `modules/reporting/application/reporter.py`: statistika va grafiklar (Matplotlib).
- `infrastructure/database.py`: SQLite bilan ishlash (a'zolar ma'lumotlarini saqlash).
- `presentation/dashboard/`: Flask dashboard (`app.py`, `templates/`, `static/`).
- `database/`: SQLite ma'lumotlar bazasi fayli saqlanadigan joy.
- `outputs/`: generatsiya qilingan grafiklar (diagrammalar) saqlanadigan joy.
- `.env`: API kalitlar (maxfiy).
- `pyproject.toml` / `uv.lock`: kutubxonalar ro'yxati va qulflangan versiyalar.

## O'rnatish

> Python 3.13 kerak. `pyrogram` 2.0.106 (oxirgi reliz) Python 3.14 da import bo'lmaydi (`RuntimeError: There is no current event loop`).

1. [uv](https://docs.astral.sh/uv/) o'rnating (Python 3.14 kerak).

2. Kutubxonalarni o'rnating va muhitni faollashtiring:
   ```bash
   UV_PROJECT_ENVIRONMENT=venv uv sync --frozen
   source venv/bin/activate
   ```

3. `.env.example` faylini `.env` deb o'zgartiring va API kalitlarni yozing.



'''

API key details
API Key (never commit the real key: put it in .env as GEMINI_API_KEY)
<YOUR_GEMINI_API_KEY>
Name
GenderAnalyzerBot
Project name
projects/81383346231
Project number
81383346231

curl "https://generativelanguage.googleapis.com/v1beta/models/gemini-flash-latest:generateContent" \
  -H 'Content-Type: application/json' \
  -H 'X-goog-api-key: <YOUR_GEMINI_API_KEY>' \
  -X POST \
  -d '{
    "contents": [
      {
        "parts": [
          {
            "text": "Explain how AI works in a few words"
          }
        ]
      }
    ]
  }'

  <YOUR_GEMINI_API_KEY>
'''