<p align="center">
  <img src="frontend/public/app-192.png" width="72" height="72" alt="">
</p>

<h1 align="center">UdyamSetu AI</h1>

<p align="center"><strong>From business idea to a practical launch plan.</strong></p>
<p align="center">GHCI 2027 · Founder’s Edge</p>
<p align="center">
  A local-first workspace for first-time entrepreneurs to test an idea, understand the numbers,
  find government support, and plan their first 30 days in English, Hindi, or Marathi.
</p>
<p align="center">React · FastAPI · PostgreSQL + pgvector · LangGraph · Gemini</p>

<p align="center">
  <a href="#getting-started">Run locally</a> ·
  <a href="#key-features">Explore the workspace</a> ·
  <a href="#system-architecture">Architecture</a> ·
  <a href="#testing-and-quality">Validation</a>
</p>

<p align="center">
  <img src="submission/screenshots/home.png" width="900" alt="UdyamSetu AI dashboard for a synthetic Marathi millet-snack venture, with links to Finance, Market Check, Schemes, Launch Studio, and the roadmap">
</p>

## The problem

A first-time founder needs to turn a promising idea into decisions about customers, pricing, costs, and the next step. Guidance is scattered across planning templates and programme portals. It may be hard to use in the founder’s preferred language, and scheme listings can leave eligibility or application availability unclear. Even a good plan can stall without tasks tied to what happens in the business.

## Our solution

UdyamSetu AI keeps the founder profile, venture assumptions, financial scenarios, evidence, documents, and roadmap in one workspace. A founder can test an idea, log an observation or sale, and use that record to decide what to do next. Gemini helps extract context and draft options. Local business rules calculate the numbers and assess known scheme conditions. The founder reviews the consequential changes.

## Key features

| Module | How it works and why it matters | Status |
| --- | --- | --- |
| **Founder Intelligence** | Complete a profile manually or review a profile extracted from a conversation. Explore tailored ideas and select one to create a venture. The confirmed profile gives later workflows a consistent starting point. | Implemented |
| **Business Digital Twin** | Edit pessimistic, realistic, and optimistic scenarios. Compare operating profit, break-even, and cash forecasts, then save and export a scenario. Decimal arithmetic makes the results traceable to the inputs. | Implemented |
| **Market Reality Check** | Generate hypotheses and measurable experiments, then log observations against them. Keeping the founder’s observations separate from AI hypotheses makes the evidence behind a later decision visible. | Implemented |
| **Government Scheme Navigator** | Search or filter reviewed Indian programmes, open official references, and check known eligibility conditions. Programme status and application availability are shown separately, with unknowns made explicit. | Implemented for the reviewed corpus |
| **Venture Launch Studio** | Generate, edit, and export business plans, funding proposals, compliance checklists, product descriptions, catalogues, and promotions. Business and funding drafts can attach a saved financial scenario. | Implemented |
| **Adaptive Execution** | Track a 30-day roadmap, record sales and expenses, and review a proposed revision based on activity and observations. A confirmed revision preserves prior roadmap history. | Implemented |

- **Languages and voice.** Core screens and AI workflows support English, Hindi, and Marathi. In supported browsers, founder intake and the venture assistant accept microphone input into an editable field. Typed input remains available, and selected replies can be read aloud. Speech availability and accuracy depend on the browser, device, and language.
- **Offline reading.** Save a document or roadmap explicitly, then reopen the copy in the same browser profile while offline. New AI work requires connectivity.

## Application screenshots

These screens show the same synthetic venture used in the local evaluation.

| Founder profile | Finance scenarios |
| --- | --- |
| ![Confirmed founder profile and opportunity controls](submission/screenshots/founder.png) | ![Saved finance results and scenario inputs](submission/screenshots/finance.png) |
| **Market experiments** | **Scheme evidence** |
| ![Market validation hypotheses and experiment workspace](submission/screenshots/market.png) | ![Scheme search results with application status and source evidence](submission/screenshots/schemes.png) |
| **Launch Studio** | **30-day roadmap** |
| ![Saved business plan with attached projections](submission/screenshots/launch.png) | ![Roadmap tasks and recorded business activity](submission/screenshots/roadmap.png) |

## System architecture

The application is a modular monolith. In the Docker build, FastAPI serves the compiled React app and REST API on one loopback origin. PostgreSQL holds venture data, reviewed scheme evidence, and resumable workflow state. Docker Compose runs the app and database as separate local services.

```mermaid
flowchart LR
    Web["React workspace"] -->|Same-origin REST| API["FastAPI and session checks"]
    Web --> Offline["Service worker and IndexedDB"]
    API --> Rules["Finance, eligibility, and retrieval"]
    API --> Flow["LangGraph workflows"]
    API --> DB["PostgreSQL 17 and pgvector"]
    Rules --> DB
    Flow -->|Checkpoints| DB
    Rules -->|Reviewed public text| Embeddings["Gemini Embedding 2"]
    Flow -->|Authorized synthetic context| Gemini["Gemini 3.1 Flash-Lite"]

    classDef forest fill:#164c3e,stroke:#123c32,color:#ffffff
    classDef mint fill:#e6eee5,stroke:#397763,color:#20342e
    class Web,API,DB forest
    class Rules,Flow,Offline,Embeddings,Gemini mint
```

See the [architecture notes](docs/ARCHITECTURE.md) and [design decisions](docs/DECISIONS.md).

## Technology stack

| Layer | Technologies used |
| --- | --- |
| Frontend | React, TypeScript, Vite, React Router, TanStack Query, Tailwind CSS, Radix Slot, Recharts |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic, SQLAlchemy, psycopg |
| AI and retrieval | Google Gen AI SDK, Gemini 3.1 Flash-Lite, Gemini Embedding 2, LangGraph, PostgreSQL full-text search |
| Database | PostgreSQL 17, pgvector, Alembic, PostgreSQL-backed LangGraph checkpoints |
| Authentication and security | Argon2id, opaque server-side sessions, cookie and CSRF controls |
| Infrastructure | Multi-stage Docker build, Docker Compose, manually dispatched GitHub Actions |
| Testing | pytest, Vitest, Playwright, axe-core |

## Getting started

### Run the local Docker build

Install Git, Python 3.12, and Docker with Compose and Linux container support. The app image builds the frontend with Node.js 24. An initial build needs access to the image and package registries.

```sh
git clone https://github.com/Swa-starz20/udyamsetu-ai.git
cd udyamsetu-ai
python scripts/init_env.py
docker compose up -d --wait db
docker compose build app
docker compose run --rm app python -m alembic upgrade head
docker compose run --rm app python -m app.init_checkpoints
docker compose run --rm app python -m app.knowledge_cli publish
docker compose up -d --wait app
```

Open [http://localhost:8080](http://localhost:8080). The [readiness endpoint](http://localhost:8080/health/ready) checks the database and initialized tables. Register with a pseudonymous handle and the demo access code generated in your local `.env`. The initializer preserves an existing file. Use synthetic business data. Run `docker compose stop` to stop the services and keep the database volume.

Finance, transaction recording, manual profile entry, and keyword scheme search work with AI disabled. To enable live generation and hybrid search, configure a Gemini key in your local `.env`, verify Free-tier access with billing disabled, and set positive application limits below your project’s allowances. Then recreate the app and populate scheme embeddings.

```sh
docker compose up -d --wait app
docker compose run --rm app python -m app.knowledge_cli embed
```

### Run the frontend and backend separately

Install Node.js 24 and npm for live frontend development. After initializing the local environment, stop the Compose app and leave the database running. From the project root, run:

```sh
docker compose stop app
docker compose up -d --wait db
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on POSIX shells or `.\.venv\Scripts\Activate.ps1` in PowerShell. Install the dependencies from the repository root.

```sh
python -m pip install -r backend/requirements-dev.txt
npm --prefix frontend ci --no-audit --no-fund
```

In the backend terminal, set `APP_ORIGIN` to `http://localhost:5173` using `export APP_ORIGIN=http://localhost:5173` or PowerShell’s `$env:APP_ORIGIN = 'http://localhost:5173'`. Then run:

```sh
cd backend
python -m alembic upgrade head
python -m app.init_checkpoints
python -m app.knowledge_cli publish
python -m uvicorn app.main:app --host 127.0.0.1 --port 8080 --no-access-log
```

From the repository root in a second terminal, run `npm --prefix frontend run dev` and open [http://localhost:5173](http://localhost:5173). Vite proxies API and health requests to FastAPI at port 8080. The host database port is **5434**. Use the [local setup guide](docs/LOCAL_SETUP.md) for Windows commands, database backups, and production-style offline checks.

## Environment variables

The [environment template](.env.example) lists the local configuration without secret values.

| Variable | Purpose | Required |
| --- | --- | --- |
| `APP_ENV`, `APP_ORIGIN` | Runtime mode and exact browser origin. Local defaults are `local` and `http://localhost:8080`. | Defaults supplied. Set the Vite origin for split development. |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Database name, role, and password for Compose. | Password required and generated by the initializer. Name and role have defaults. |
| `DATABASE_URL` | SQLAlchemy PostgreSQL connection with psycopg. | Required. Generated locally and set by Compose for container networking. |
| `CHECKPOINT_DATABASE_URL` | PostgreSQL connection for LangGraph checkpoints. | Required. Generated locally and set by Compose for container networking. |
| `SESSION_SECRET`, `DEMO_ACCESS_CODE` | Server-side session hashing secret and registration access code. | Required. Both are generated locally. |
| `APP_STATIC` | Directory containing the compiled frontend. | Optional. The Docker image supplies its own path. |
| `GEMINI_API_KEY`, `GEMINI_FREE_TIER_CONFIRMED` | Server-only Gemini key and explicit Free-tier confirmation. | Required for live AI. |
| `GEMINI_MODEL`, `GEMINI_EMBEDDING_MODEL` | Generation and embedding model names. | Optional. Model defaults are in the template. |
| `AI_REQUEST_DAILY_LIMIT`, `AI_REQUEST_MINUTE_LIMIT`, `AI_USER_DAILY_LIMIT`, `AI_TOKEN_BUDGET` | Local request and token budgets. Zero keeps live AI disabled. | Positive values required for live AI. |
| `AI_REQUEST_TIMEOUT` | Provider request timeout in seconds. | Optional. Defaults to 15 seconds. |

## API documentation

Product routes use the `/api/v1` prefix. The table uses paths relative to that prefix, except for the health routes. Venture operations require a valid session and ownership. Session-protected writes also require a CSRF value.

| Area | Representative routes |
| --- | --- |
| Session | `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `POST /auth/logout` |
| Founder and venture | `GET /founder`, `PUT /founder`, `GET /ventures`, `POST /ventures`, `GET /ventures/{venture_id}/workspace` |
| Finance and market | `POST /ventures/{venture_id}/finance` with optional `save=true`, `POST /ventures/{venture_id}/observations` |
| Scheme discovery | `GET /schemes`, `POST /ventures/{venture_id}/schemes/{scheme_id}/assess` |
| Documents | `PUT /ventures/{venture_id}/artifacts/{artifact_id}`, `GET /ventures/{venture_id}/artifacts/{artifact_id}/export` |
| Execution | `PATCH /ventures/{venture_id}/roadmaps/{roadmap_id}/tasks/{task_id}`, `POST /ventures/{venture_id}/transactions` |
| Workflows | `GET /workflows`, `POST /workflows`, `POST /workflows/{thread}/confirmation` |
| Service status | `GET /api/v1/capabilities`, `GET /health/live`, `GET /health/ready` |

Interactive Swagger and OpenAPI endpoints are disabled. Request definitions are in the [API implementation](backend/app/api.py), [authentication routes](backend/app/auth.py), and [schemas](backend/app/schemas.py).

## Database design

- **Accounts and ventures.** A user owns sessions, a founder profile, and ventures. Each venture groups financial models, experiments and observations, assessments, artifacts, transactions, and roadmaps. Roadmaps own their tasks. Conversations record workflow history and messages.
- **Scheme evidence.** Versioned records link schemes to official sources, eligibility rules, and searchable evidence chunks. PostgreSQL full-text ranking and cosine similarity over 768-dimensional pgvector embeddings combine through reciprocal rank fusion when vectors are available.
- **Persistence.** Alembic creates the application schema and enables pgvector. A separate initializer creates LangGraph checkpoint tables in PostgreSQL. Compose keeps the database in a named volume. Explicit offline copies live in browser IndexedDB.

See [database models](backend/app/db.py), [migrations](backend/migrations/versions), and the [knowledge-base guide](docs/KNOWLEDGE_BASE.md).

## AI implementation

1. **Build the context.** The API checks the session and venture ownership, screens inputs, and assembles the relevant synthetic context or reviewed evidence.
2. **Generate and validate.** LangGraph selects the workflow. Gemini produces structured output, which is validated against Pydantic schemas. Scheme explanations can cite only IDs retrieved for the current request. Citation ID checks establish provenance, and factual claims still need review.
3. **Apply business rules and confirmation.** Local code calculates financial projections, assesses eligibility, and attaches saved numbers to applicable drafts. Profile extraction and consequential roadmap proposals can pause for founder approval, then resume from PostgreSQL checkpoints.
4. **Handle unavailable AI.** Calls use local request budgets and bounded retries. Provider and validation failures return controlled errors. Search falls back to lexical results when embeddings are unavailable. Live search only sends curated public aliases for embedding.

The current corpus has **22 reviewed records**. Availability is evaluated separately from eligibility, and unverified document requirements and application channels are identified in the UI. Confirm current requirements with the issuing agency. See the [evaluation record](docs/EVALUATION.md) for the observed scope.

## Testing and quality

- **pytest** covers Decimal finance, scheme rules, citation validation, session and ownership boundaries, PostgreSQL retrieval, and workflow checkpoint recovery.
- **Vitest** checks frontend API handling. **Playwright** exercises the browser workspace and offline snapshots, with **axe-core** checks in the browser suite.
- **GitHub Actions** runs the backend suite, frontend tests and build, and Chromium checks on standard Linux when manually dispatched. See the [workflow](.github/workflows/verify.yml) and [release evidence](docs/LOCAL_RELEASE.md).

With the development dependencies installed and the local database running, create the separate test database once. These commands use the default database role.

```sh
docker compose exec -T db createdb -U udyamsetu udyamsetu_test
python scripts/test_backend.py
npm --prefix frontend test
npm --prefix frontend run build
cd frontend
npx playwright install chromium
cd ..
python scripts/test_browser.py
```

The backend and browser runners target the test database and disable Gemini. The recorded live evaluation separately measured **16/16 valid structured responses** on the corrected replay, compared with **15/16** on the original run, and **12/12 Recall@5** on the labeled multilingual hybrid search sample. These small synthetic benchmarks describe the tested cases. See the [methods, results, and limitations](docs/EVALUATION.md).

## Security and privacy

- Passwords use Argon2id. The server stores hashes of opaque session tokens, supports expiry and logout revocation, and scopes venture access to the signed-in user.
- The application checks trusted hosts and request origins, validates CSRF tokens for session-protected writes, and bounds JSON payload size. Session cookies are HttpOnly, and HTTPS enables Secure cookies.
- Credentials stay server-side in ignored local environment files. The Gemini feature is for synthetic, non-confidential input. Selected saved venture context may be sent to Gemini. Scheme eligibility answers stay local.
- Browser speech recognition may use a browser vendor’s service after activation. Offline copies persist in the browser profile until removed. Use a dedicated profile for demonstrations on shared devices.

See [security and responsible use](docs/SECURITY.md).

## Project structure

```text
udyamsetu-ai/
├── backend/
│   ├── app/                  API, authentication, domain services, and AI workflows
│   ├── migrations/           Alembic revisions
│   └── tests/                Backend unit and integration tests
├── frontend/
│   ├── src/                  React workspace, translations, and offline storage
│   ├── public/               PWA shell and app icons
│   └── e2e/                  Browser tests and screenshot capture
├── knowledge/                Reviewed scheme corpus
├── evals/                    Synthetic personas and evaluation runners
├── scripts/                  Local setup and isolated test runners
├── docs/                     Architecture, setup, security, and release evidence
├── submission/               Checklist and tracked application screenshots
├── .github/workflows/        Manual Linux verification
├── Dockerfile
└── docker-compose.yml
```

## Roadmap

| State | Scope |
| --- | --- |
| **Implemented** | All six founder modules, three-language core UI, local persistence, confirmed workflow changes, and explicitly saved offline copies. |
| **Partial coverage** | Scheme evidence is curated and finite. Some document requirements and application channels remain unverified. Live AI and hybrid search depend on provider access and local budgets. Browser speech accuracy varies by device and language. |
| **Future work** | Broaden scheme verification and multilingual evaluation, and assess deployment separately. Cloud hosting is deferred. |

## Contributing

Open an issue with the workflow, language, and steps to reproduce using synthetic inputs. Keep proposed changes focused, run the relevant tests, and describe the observed results in the pull request. For scheme changes, include the official source, verification date, and evidence for each updated rule. Read the [local setup](docs/LOCAL_SETUP.md) and [corpus review guide](docs/KNOWLEDGE_BASE.md) before changing those areas.

## License

This repository does not include a license file. Contact the repository owner for permission to reuse or redistribute the project code.

## Acknowledgements and project information

UdyamSetu AI was built for **GHCI 2027 · Founder’s Edge**. Scheme records credit the official programme sources individually. The screenshots and evaluation use synthetic ventures. See the [demonstration walkthrough](docs/DEMO_SCRIPT.md) and [local release record](docs/LOCAL_RELEASE.md).
