# Restricted staging deployment

Use a separate Compose project: `docker compose -f compose.staging.yml up -d --build`.
Supply POSTGRES_PASSWORD, REDIS_PASSWORD and SEARXNG_SECRET as independently generated 32-byte hexadecimal values through a protected environment file (mode 0600), and FACTFORGE_MODEL_DIR as the absolute directory containing the pinned encoder and NLI models. Never commit credentials. The gateway binds only to loopback and routes the browser and API through one origin. Database, Redis, search, worker and application ports are not published. Redis requires authentication.

This is restricted staging, not public production. The existing production startup guard remains enabled. Public TLS termination, secret rotation, network egress controls, operational monitoring and release approval are still required. Environment variables are visible to privileged Docker operators. Use a dedicated host and separate production secrets. Never run down -v against retained data.
