# 始终使用中文回复
# Repository Guidelines

## Project Structure & Module Organization
- Core: `openai_spec.py`, `intent_batch_test.py`, `comparison_test.py`, `model_config.py`
- Data/DB: `database.py` (MySQL), `db_connect.py` (Postgres), `db_oss.py` (Aliyun OSS)
- Cases: `business_case/` (image/effect generation), `daily_case/`
- Assets: `SourceHanSansSC-*.otf` fonts, images under `business_case/`
- Docs: Chinese prompt/templates and test data JSON in repo root
- Deps: `requirements.txt` (+ see `business_case/requirements.txt` in docs)

## Build, Test, and Development Commands
- Create env: `python -m venv .venv && source .venv/bin/activate`
- Install base deps: `pip install -r requirements.txt`
- Intent tests:
  - Single run: `python openai_spec.py`
  - Batch: `python intent_batch_test.py`
  - Compare prompts: `python comparison_test.py`
- Case generation:
  - Full case: `python business_case/baijin_business_case.py`
  - Effects (single/batch): `python business_case/baijin_business_case_effect.py`, `..._batch.py`
- Tip: Some scripts require extra libs (pandas, openpyxl, Pillow, openai). Install as needed.

## Coding Style & Naming Conventions
- Python 3.10+, 4‑space indent, UTF‑8.
- Names: `snake_case` for functions/vars, `PascalCase` for classes, `UPPER_SNAKE` for constants.
- Config: read from environment (`python-dotenv`), never hardcode secrets.
- Logging: use `logging` (no print for library code); return `None`/False on failures and log errors.
- Files: code in English; Chinese allowed for domain docs/templates.

## Testing Guidelines
- Intent evaluation uses repo JSON data; keep `temperature` low (e.g., 0.2–0.3) for consistency.
- For quick checks, limit samples in scripts (e.g., 10/50) before full runs.
- Prefer `pytest` for new tests; name files `test_*.py` and aim for clear input/output assertions.

## Commit & Pull Request Guidelines
- Commits: Conventional style (`feat:`, `fix:`, `docs:`, `refactor:`). Imperative, concise, scoped to one change.
- PRs: include purpose, key files touched, run steps, required env vars, and sample outputs/screenshots (paths like `business_case/*.png`). Link related docs/issues.
- Avoid committing large binaries unless essential; never commit `.env` or secrets.

## Security & Configuration Tips
- Environment: `CONTENT_DB_HOST/USER/PASSWORD/NAME/PORT` for DB; Aliyun OSS via SDK env; model/API keys per `model_config.py` or env.
- Required fonts: `SourceHanSansSC-Bold/Medium/Normal-2.otf` present in root.
- Validate external calls and handle network failures gracefully.