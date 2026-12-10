# Restricted staging deployment

Use a separate Compose project: `docker compose -f compose.staging.yml up -d --build`.
Supply POSTGRES_PASSWORD, REDIS_PASSWORD and SEARXNG_SECRET as independently generated 32-byte hexadecimal values through a protected environment file (mode 0600), and FACTFORGE_MODEL_DIR as the absolute directory containing the pinned encoder and NLI models. Never commit credentials. The gateway binds only to loopback and routes the browser and API through one origin. Database, Redis, search, worker and application ports are not published. Redis requires authentication.

This is restricted staging, not public production. The existing production startup guard remains enabled. Public TLS termination, secret rotation, network egress controls, operational monitoring and release approval are still required. Environment variables are visible to privileged Docker operators. Use a dedicated host and separate production secrets. Never run down -v against retained data.

## HTTPS staging

Supply FACTFORGE_TLS_DIR pointing to a protected directory containing cert.pem (certificate chain) and key.pem (private key). Start with `docker compose -f compose.staging.yml -f compose.tls.yml up -d --build`. Requires Compose 2.24.4 or newer for port replacement. The gateway listens on loopback port 8443 with TLS 1.2/1.3; plaintext port 8080 is removed. CI uses a disposable localhost certificate and verifies certificate trust without disabling verification. For public deployment use a trusted domain certificate and a separately approved production configuration. Never commit private keys.
