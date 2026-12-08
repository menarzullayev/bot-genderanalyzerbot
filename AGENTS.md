# bot-genderanalyzerbot: rules for people and agents

## Delivery

- `main` changes only through a pull request with green CI. Never push to `main` directly
  (`git config core.hooksPath .githooks` enables the guard; the repository has no server rule).
- Conventional Commits.
- Before a pull request: `uv run ruff format .`, `uv run ruff check .`, `uv run mypy`,
  `uv run pytest`. New or changed lines need 80% test coverage (CI: diff-cover).
- Dependencies are exact pins plus `uv.lock`. Shared libraries follow the central version policy.

## Layout

- `src/gender_analyzer/runtime/`: entry points (`main.py` analysis, `dashboard.py` launcher).
- `src/gender_analyzer/modules/{scraping,analysis,reporting}/application/`: the three features.
- `src/gender_analyzer/infrastructure/`: SQLite member store and the observability wrapper.
- `src/gender_analyzer/presentation/dashboard/`: Flask dashboard (templates, static files).
- `src/gender_analyzer/i18n/locales/{uz,ru,en}/*.ftl`: every key in all three languages.
- Tests: `tests/characterization/` freezes behaviour; `tests/unit/` and `tests/test_smoke.py`
  cover the rest. Use fake Telegram and Gemini clients, never the real services.

## Data and behaviour

- `.env`, `database/` and `outputs/` are read from the working directory.
- Member data is personal: never commit the database, exports or screenshots of members.

## Safety

- Never commit `.env`, session files or plain secrets. sops: `.sops.yaml` uses the shared age
  recipient; encrypt secrets under `secrets/`.
- Never log or report API keys, tokens or member names outside the local report.
