# Local release 0.1.0

**Validated release application source** `0b390945577e135e4e2689d1aa9c3230f2ea4e1d`

**Final hosted CI commit** `e4df1b178e93047213d9d06e5fff94d1f143a46b`

**Local entry point** [http://localhost:8080](http://localhost:8080)

The production-style build serves React assets and /api/v1 from FastAPI. Docker publishes the application on loopback and stores database records in a named PostgreSQL volume. Cloud deployment is **DEFERRED**.

## Reproduction and recovery

Follow [Local setup](LOCAL_SETUP.md) from a clean checkout. It covers secret initialization, image build, migration, checkpoint initialization, corpus publication, optional embeddings, readiness, development and backup recovery. Resume normal local use with `docker compose up -d --wait app`. Check `docker compose exec -T app python -m alembic current` if database readiness fails.

Observed release runtime was Python 3.12.16 in the baseline image, PostgreSQL 17.10 and pgvector 0.8.2. The Windows type-check and frontend build used Node 24.24.0, npm 11.21.3 and Vite 8.4.6. The current local image ID is `sha256:329aae88fcfcbf4b5d36c399720d96d89ee1f52300f3f07ec964a822d40bc584`. Database revision was 0001. The baseline backup restore retained 22 schemes, 22 vectors and 75 checkpoints.

## Observed release checks

- The production container passed readiness. A direct SPA deep link returned HTTP 200. An unknown API path returned HTTP 404.
- PostgreSQL migrations and LangGraph setup ran on a fresh database. Initial corpus publication wrote 22 reviewed records. Re-ingestion skipped all 22. The release preserved 22 Gemini Embedding 2 evidence vectors at dimension 768 through a database restart.
- 30 pytest cases, 2 Vitest checks and 4 desktop/mobile Chrome Playwright checks passed. Axe reported zero serious or critical findings on the two finance viewport checks. The final Docker browser smoke test also verified saved-copy isolation across accounts, return to the owning account, browser PDF output, persisted activity and a live hybrid scheme lookup.
- The English/Hindi/Marathi labelled lexical sample reached 12/12 Recall@5. The production hybrid smoke tests used Udyam and MAARG. This is a narrow retrieval sample.
- A live Marathi founder used all six modules with Gemini 3.1 Flash-Lite. The app stored six launch documents, an approved roadmap adaptation and a recorded synthetic ₹250 sale. A live Hindi extraction paused before storing a profile and resumed after application and database restarts. The founder then confirmed it. See [Evaluation](EVALUATION.md).
- The owner confirmed Gemini Free tier and billing disabled. The prototype used bounded calls and no paid features.
- Final regression passed 31 backend tests, a production frontend build, loopback Docker readiness and desktop/mobile axe checks with zero violations on seven screens at both widths. Structured-output validity improved from 15/16 to 16/16 on a separate replay. Hybrid Recall@5 was 12/12. See [Evaluation](EVALUATION.md) for language, funding, roadmap and source evidence.
- Post-reset English funding verification passed after a scoped correction and four focused tests. The fresh saved draft was retrieved after a new sign-in. The approved scenario matched exactly and the narrative treats shelf life and nutrition as assumptions requiring validation. Funding approval remains at the funder’s discretion.

## Submission files

- `submission/UdyamSetu-AI-Presentation.pptx` contains 9 validated slides and real local screenshots. The targeted edits changed text on slides 2, 3 and 9. The deck reopened and all slides rendered. Size 462,070 bytes. SHA-256 `39d5b150637d2ea69d7c5762fd119d8c9ccebd864afec1807b5814cdbae6d42b`.
- `submission/UdyamSetu-AI-Demo.mp4` is a captioned H.264 real-browser recording, 3:37.24 and 4,181,985 bytes. The file passed full decode and frame review. SHA-256 `72be0cf0a1ba8836d5987d9cface4f4fa1d4a086654ee6770674d864d32c4d67`.
- Media is kept in the local submission directory. The repository includes the source, scripts, screenshots and [submission checklist](../submission/CHECKLIST.md).

## Remaining verification

The owner confirmed physical microphone transcription in English, Hindi and Marathi and audible Read aloud playback in Chrome on Windows 11. The transcript was editable before sending and typed fallback passed in earlier testing. Marathi transcription accuracy remains browser- and device-dependent. The 22-record corpus leaves some document requirements and application channels unresolved and the app labels these gaps. Before submission, verify private organizer rules on AI-assisted development, licensing and reviewer access.

## GitHub Actions

The owner confirmed sufficient included compute and authorized one final run of the existing standard Linux workflow with its 20-minute timeout. It passed on 26 December 2026 at `e4df1b178e93047213d9d06e5fff94d1f143a46b`. The job ran for 1m42s, from 20:01:13 to 20:02:55 UTC. Workflow elapsed time was 1m52s. Existing billing settings and runner configuration were preserved. [Final run 52000960794](https://github.com/Swa-starz20/udyamsetu-ai/actions/runs/52000960794).

The previous authorized run passed on `60ea2476a8ae763c98c0670fe9142ccccb2c618d` in 1m34s of job time. [Earlier run 51911792441](https://github.com/Swa-starz20/udyamsetu-ai/actions/runs/51911792441).

The [private GitHub repository](https://github.com/Swa-starz20/udyamsetu-ai) uses `main` as default. The locally validated funding source, final CI commit and final documentation checkpoint share the same application tree. Both artifact hashes above were rechecked at freeze. Development is frozen. Submission remains subject to the administrative checks above and separate authorization.
