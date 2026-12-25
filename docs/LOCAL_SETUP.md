# Local setup

Use Python 3.12, Node 24, npm, and Docker Desktop running Linux containers with Compose. Run these commands from the repository root.

## Production-style local build

```powershell
python scripts/init_env.py
docker compose up -d --wait db
docker compose build app
docker compose run --rm app python -m alembic upgrade head
docker compose run --rm app python -m app.init_checkpoints
docker compose run --rm app python -m app.knowledge_cli publish
docker compose up -d --wait app
curl.exe --fail http://localhost:8080/health/ready
```

Open [http://localhost:8080](http://localhost:8080). The initializer preserves an existing .env. Keep it local. Enter its DEMO_ACCESS_CODE when registering an adult synthetic demo account with a pseudonymous username. For normal shutdown, run `docker compose stop`; the named PostgreSQL volume is retained.

In [Google AI Studio](https://aistudio.google.com/rate-limit), verify that billing is disabled, that the project exposes both configured models, and that application limits stay below active RPM, TPM and RPD. Add the key only in .env. Set GEMINI_FREE_TIER_CONFIRMED=true after verification, and use positive AI_REQUEST_DAILY_LIMIT, AI_REQUEST_MINUTE_LIMIT, AI_USER_DAILY_LIMIT and AI_TOKEN_BUDGET values below the shared project caps. Restart or recreate the app after configuration changes. Google may use Free-tier inputs and outputs to improve products. Use synthetic, non-confidential information. [Gemini API terms](https://aistudio.google.com/docs/terms)

Then run `docker compose run --rm app python -m app.knowledge_cli embed`. If limits interrupt ingestion, run the same command after the next quota window. Existing compatible vectors and cached public embeddings are reused. Deterministic finance, transactions and lexical scheme search work without provider access.

## Live development

```powershell
docker compose stop app
docker compose up -d --wait db
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci --no-audit --no-fund
```

In a backend terminal use the host PostgreSQL port mapped by Compose and start FastAPI. The development Vite proxy forwards API requests and preserves the browser Origin. Stop the backend and unset the development override before returning to the Docker release.

```powershell
$env:APP_ORIGIN='http://localhost:5173'
Set-Location backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m app.init_checkpoints
..\.venv\Scripts\python.exe -m app.knowledge_cli publish
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8080 --no-access-log
```

In a separate terminal, run `npm --prefix frontend run dev` and open [http://localhost:5173](http://localhost:5173). For a portable shell check, use the compiled assets and the release origin. Browser speech support varies by browser and device. The typed field is always available.

## Tests

```powershell
docker compose exec -T db createdb -U udyamsetu udyamsetu_test
.venv\Scripts\python.exe scripts/test_backend.py
npm --prefix frontend test
npm --prefix frontend run build
Set-Location frontend
npx playwright install chromium
Set-Location ..
.venv\Scripts\python.exe scripts/test_browser.py
```

Create the separate test database once. On a host with Chrome installed, `scripts/test_browser.py --channel chrome` uses it and can skip the Chromium download. Browser and isolated backend tests disable live provider calls. The explicit live evaluation uses the configured local release and a confirmed Free-tier project. Run `evals/live_journey.py --help` for its opt-in options.

## Backup and recovery

Create a local backup of the application database, including knowledge and graph checkpoint tables. The example assumes the default generated database user and name.

```powershell
docker compose exec -T db pg_dump -U udyamsetu -d udyamsetu -Fc -f /tmp/udyamsetu.dump
docker compose cp db:/tmp/udyamsetu.dump ./udyamsetu.dump
```

Protect the dump as application data. Restore into a new database to check recovery before changing the running app configuration.

```powershell
docker compose cp ./udyamsetu.dump db:/tmp/udyamsetu-restore.dump
docker compose exec -T db createdb -U udyamsetu udyamsetu_restore
docker compose exec -T db pg_restore -U udyamsetu -d udyamsetu_restore /tmp/udyamsetu-restore.dump
```
