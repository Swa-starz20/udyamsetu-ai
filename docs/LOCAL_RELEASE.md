# Local release 0.1.0

**Validated application source** `70021f1926522310e810688055515bc9e23b9042`

**Local entry point** [http://localhost:8080](http://localhost:8080)

The production-style build serves React assets and /api/v1 from FastAPI. Docker publishes the application on loopback and stores database records in a named PostgreSQL volume. Cloud deployment is **DEFERRED**.

## Reproduction and recovery

Follow [Local setup](LOCAL_SETUP.md) from a clean checkout. It covers secret initialization, image build, migration, checkpoint initialization, corpus publication, optional embeddings, readiness, development and backup recovery. Resume normal local use with `docker compose up -d --wait app`. Check `docker compose exec -T app python -m alembic current` if database readiness fails.

Observed release runtime was Python 3.12.16 in the image, PostgreSQL 17.10 and pgvector 0.8.2. The Windows type-check and frontend build used Node 24.24.0, npm 11.21.3 and Vite 8.4.6. The built and tested app image ID was `sha256:48714b7b4f112bbf68e72b7b131061133e8f44dfefaee153f9baea34b069eafc`. Database revision was 0001. A database backup restored into a disposable database and retained 22 schemes, 22 vectors and 75 checkpoints.

## Observed release checks

- The production container passed readiness. A direct SPA deep link returned HTTP 200. An unknown API path returned HTTP 404.
- PostgreSQL migrations and LangGraph setup ran on a fresh database. Initial corpus publication wrote 22 reviewed records. Re-ingestion skipped all 22. The release preserved 22 Gemini Embedding 2 evidence vectors at dimension 768 through a database restart.
- 30 pytest cases, 2 Vitest checks and 4 desktop/mobile Chrome Playwright checks passed. Axe reported zero serious or critical findings on the two finance viewport checks. The final Docker browser smoke test also verified saved-copy isolation across accounts, return to the owning account, browser PDF output, persisted activity and a live hybrid scheme lookup.
- The English/Hindi/Marathi labelled lexical sample reached 12/12 Recall@5. The production hybrid smoke tests used Udyam and MAARG. This is a narrow retrieval sample.
- A live Marathi founder used all six modules with Gemini 3.1 Flash-Lite. The app stored six launch documents, an approved roadmap adaptation and a recorded synthetic ₹250 sale. A live Hindi extraction paused before storing a profile and resumed after application and database restarts. The founder then confirmed it. See [Evaluation](EVALUATION.md).
- The owner confirmed Gemini Free tier and billing disabled. The prototype used bounded calls and no paid features.

## Submission files

- `submission/UdyamSetu-AI-Presentation.pptx` contains 9 validated slides and real local screenshots. SHA-256 `4047051effc1e52876943e48755c4bd791aae8b90ee5c16ac1b5bc6d425a8467`.
- `submission/UdyamSetu-AI-Demo.mp4` is a captioned H.264 real-browser recording, 3:37.24 and 4,181,985 bytes. The file passed full decode and frame review. SHA-256 `72be0cf0a1ba8836d5987d9cface4f4fa1d4a086654ee6770674d864d32c4d67`.
- Media is kept in the local submission directory. The repository includes the source, scripts, screenshots and [submission checklist](../submission/CHECKLIST.md).

## Remaining verification

Chrome exposed speech recognition and exercised microphone initiation and typed fallback. The synthetic microphone test returned no transcript. Verify live microphone recognition and regional speech accuracy on a supported device. A small reviewed corpus leaves some document requirements and applications unresolved. One early exploratory extraction failed validation. Check private organizer requirements before submission.

## GitHub Actions

The same engineering checks are configured as a manual workflow. The private repository uses hosted runners only when manually dispatched after confirming included compute. See [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage).

The source is published on the [private GitHub repository](https://github.com/Swa-starz20/udyamsetu-ai) with main as default. The initial publication verified commit `0b107a7acc187298ed3186cb6efaecd49d4f592e` against the local branch. The active Actions workflow initially had zero recorded runs.
