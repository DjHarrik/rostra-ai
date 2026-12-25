# 0002: Modular monolith, with PostgreSQL as the job queue

**Status:** Proposed, 22 December 2026

**Context.** Peak load is 20 interviews, 12 AI calls a minute and about 1 report a minute. One developer, who is learning.

**Decision.** One FastAPI codebase with strict modules. The same code can start as an API server or a report worker. Jobs live in a PostgreSQL table. No Redis, message broker or Kubernetes.

**Why.** A finished interview and its report job are saved in one transaction, so a report cannot be lost between two systems. Fewer things to run, pay for and debug.

**Alternatives.** Microservices: network failures and deployment work with no benefit at this size. Redis and Celery: good, but a second system to operate. FastAPI background tasks: lost when the server restarts.

**Downsides.** A bad deploy affects everything. A database queue has a ceiling.

**Change our mind if** jobs exceed 10 a second, live audio slows normal API calls, or servers must share fast-changing state.
