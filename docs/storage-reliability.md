# Storage reliability gates

Before public deployment verify PostgreSQL persistent volumes, backup and restore on a clean instance, migration rollback strategy, disk capacity alarms, bounded upload and retained evidence sizes, session expiry cleanup, retention policies, concurrent writes and recovery after database/worker restarts. Do not delete existing volumes or user records automatically. Expired sessions may be removed; evidence retention requires an explicit policy. Local SQLite is development only. Current CI does not establish backup restoration or disk-full resilience.
