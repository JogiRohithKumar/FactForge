# Foundation hardening

First increment: synchronous FastAPI handlers for blocking work, one bounded HTTP download path with redirects rejected, baseline validation tests and backend CI.

The existing classifier remains an experimental baseline, not factual verification.

Outstanding: connection-level SSRF enforcement (DNS rebinding), total fetch deadline, safe secondary local parser, consistent training/inference preprocessing with retraining, database transaction tests, API regression tests, dependency/license review and CI verification. Do not expose the URL ingestion endpoint publicly until network isolation and SSRF enforcement are validated.

Future phases: durable jobs and PostgreSQL; document and claim intelligence; evidence retrieval; evidence verification; authenticated dashboard and review; deployment and evaluation.
