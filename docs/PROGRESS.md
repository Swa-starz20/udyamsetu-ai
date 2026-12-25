# Progress

## Release candidate

- PASS: Fresh PostgreSQL migration, checkpoint setup, 22 reviewed records published and 22 skipped on re-ingestion. Live embedding ingestion stored 22 Gemini Embedding 2 vectors with 768 dimensions. Hybrid search and cached query-vector reuse were observed.
- PASS: Live synthetic Marathi founder journey across the six modules. Six launch artifacts generated. One recorded synthetic sale and completed task survived an approved roadmap replacement. Live Hindi onboarding paused before saving and resumed after application and database restarts.
- PASS: 30 pytest tests on a separate database, 2 Vitest tests, 4 desktop and mobile Chrome Playwright checks. Two finance-page axe runs reported zero serious or critical violations. The production frontend and local multi-stage container built successfully. Saved-copy offline reload and removal passed.
- PASS: Original local presentation rendered across 9 slides. Subtitle and PowerPoint package validation passed. Captioned local MP4 decoded successfully. Duration 3:37.24, size 4,181,985 bytes.
- PARTIAL: Chrome detected the speech API and exercised microphone initiation and typed fallback. The synthetic microphone check did not produce a transcript. Physical microphone and regional speech accuracy need manual verification.
- PARTIAL: Corpus is a 22-record reviewed prototype. Application channels and document requirements have incomplete coverage in some records. One initial English structured-output probe failed validation. See [Evaluation](EVALUATION.md).
- BLOCKED: Detailed private organizer requirements and repository access rules need owner verification before submission.
- PASS: [Private GitHub repository](https://github.com/Swa-starz20/udyamsetu-ai) created and main verified against the local release publication checkpoint. The pre-push history scan found zero credential findings across 3 commits and 100 unique Git blobs.
- PASS: A local backup restored successfully in a disposable database with 22 schemes, 22 vectors and 75 checkpoints.
- PARTIAL: GitHub Actions workflow is active and remotely verified with zero runs. Dispatch awaits verification of included minutes or a zero-spend stop limit.
- DEFERRED: Cloud deployment.

Run `git log -1 --oneline` and `git status --short` for the current checkpoint. The first integrated source checkpoint was 23b8089. Exact release source and media outputs are recorded in [Local release](LOCAL_RELEASE.md).

To resume local use, run `docker compose up -d --wait app` and open `http://localhost:8080`. For the outstanding microphone check, open the founder conversation or venture assistant in Chrome, select a locale, speak a short synthetic sentence and confirm that a transcript appears for review before sending. Use only synthetic inputs. Publication and submission require separate authorization.

To check remote CI, open the repository Actions page and select Verify local prototype. After confirming included minutes, choose Run workflow on main. After it completes, record its run URL and conclusion here.
