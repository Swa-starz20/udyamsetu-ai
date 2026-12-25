# Progress

## Foundation and first integrated build

- PASS: Initial Alembic migration applied to local pgvector PostgreSQL. PostgreSQL LangGraph checkpoint tables initialized. Knowledge dataset validation passed for 22 records. Initial publication wrote 22 and repeated publication skipped all 22.
- PASS: Locked Python environment installed on Windows. Backend import checks and 9 targeted Decimal finance tests passed. Vite production build passed with a large-bundle warning. Icon assets were created after the initial build and need inclusion in the next build.
- PASS: Configured key resolved both Gemini generation and embedding model metadata. Project owner confirmed their shared project is Free tier with billing disabled and authorized synthetic-only live calls. Application caps are 7 shared calls/minute, 75/day, 45/day per subject and 22,000 reserved tokens/minute. One synthetic extraction validated. One less-specific probe returned an invalid response. Stored vector count reached 22 during resumable ingestion.
- PARTIAL: All six module routes and UI are implemented. Full API/browser journeys, genuine hybrid query, multimodal speech, prompt safety, cross-user isolation, restart/offline persistence and reproducible release validation remain.
- NOT STARTED: Verified submission media and publication. External publication and submission require explicit authorization.
- DEFERRED: Cloud deployment.

Git checkpoint: run `git log -1 --oneline` and `git status --short`. The local .env and virtual environment are ignored.

Resume from the repository root. Check `docker compose ps db`. Build with `npm --prefix frontend run build`. Start FastAPI from backend using `..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8080 --no-access-log`. Check `/health/ready`; exercise the synthetic founder journey and capture validation results before declaring a release.
