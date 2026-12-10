# Foundation hardening

Development branch preserves main. Implemented synchronous handlers for blocking work, pinned public-IP fetching with hostname TLS validation, redirect rejection, bounded HTML reads, local parser fallback, preview length enforcement, rollback handling, and class-aware probability lookup.

Both training scripts now use the vectorizer's built-in preprocessing, matching inference for newly trained artifacts. Existing pickles remain unchanged; retraining and evaluating them is required before claiming preprocessing alignment for deployed artifacts. The classifier is experimental and not factual verification.

Regression tests cover validation, unsafe addresses, prediction persistence, history and unavailable models. CI must pass for the latest commit.

Remaining release gates: real network integration tests (including slow headers and DNS behavior), strict end-to-end fetch deadline, parser network isolation, dependency vulnerability and license review, artifact retraining and evaluation. Legacy history is unauthenticated; do not expose publicly. No production readiness claim.

Next phase: PostgreSQL migrations and durable background jobs.

## Validation update
Run 209 passed 14 tests. Added mocked transport regression tests for pinned connections, redirects, MIME rejection and download size. Added automated vulnerability audit and license inventory in CI; inventory is not legal approval. Remaining gates above still apply until verified.
