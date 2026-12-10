# Operational checks

The backend exposes /health for process liveness and /ready for PostgreSQL and Redis dependency readiness. A failed dependency produces HTTP 503 without disclosing connection details. Readiness is internal to the backend; the staging gateway does not proxy /ready. Monitor it from the private service network. CI verifies Redis interruption and recovery independently of liveness.

Automated security checks audit Python and frontend dependencies and scan the repository for secrets. Findings must be investigated before release; do not suppress findings simply to pass CI. These checks are not a complete container or penetration test.

Before public deployment configure an external monitoring service to poll readiness, alert on repeated failures, monitor disk capacity, worker backlog and certificate expiration, and retain protected logs. No external alert destination or production host has been configured.
