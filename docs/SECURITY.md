# Security and responsible use

- Frontend and API share the local origin. Docker publishes only on 127.0.0.1. Set an HTTPS APP_ORIGIN with APP_ENV=production when a separately authorized host is used.
- Accounts use pseudonymous handles and Argon2id. Opaque sessions are hashed at rest, expire after 12 hours, and can be revoked by logout. The session cookie is HttpOnly and both cookies use SameSite Strict. HTTPS enables Secure cookies.
- Origin and CSRF controls protect state changes. Authentication attempts are limited durably by source and handle. JSON payloads are limited to 64 KiB. Query ownership comes from the session. CSV export escapes user text that could become a spreadsheet formula. Generated content renders as plain text.
- Only synthetic, non-confidential business data is permitted for Gemini. Pattern checks intercept common identifiers and instruction injection. They cannot classify arbitrary sensitive text reliably. The prototype therefore requires a synthetic-only account and synthetic affirmations for AI workflows. Scheme eligibility inputs stay local. Search embeddings are limited to reviewed public aliases.
- Google AI Studio Free tier may use submitted content for service improvement. Browser speech recognition may use a browser-vendor service after explicit microphone activation. The application does not retain microphone recordings. Transcript review precedes submission.
- API credentials stay in ignored .env files. The application records model, timing and outcome metadata. Explicit offline copies remain on the browser profile until deleted and carry shared-device risk.
- Formal application outcomes depend on the responsible organizations. The app provides reviewed information and transparent calculations for planning.

Tests cover Origin and CSRF failures, payload size, OAuth-free local session revocation and expiry, read and write ownership, export ownership, rejected untrusted guidance and invalid evidence IDs. See the current checkpoint for observed results.
