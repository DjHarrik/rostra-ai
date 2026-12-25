# Roadmap

A phase ends when its checks pass, not when its code is written.

| Phase | Build | Finished when |
|---|---|---|
| **0 Discovery** | Name, users, competitors, scope | You approve the decisions |
| **1 System design** | Everything in `docs/` | You can explain the voice pipeline and state machine without notes |
| **2 UI/UX** | Wireframes for setup, device test, room, report; colours, type, spacing | 3 people finish a clickable walkthrough without help |
| **3 Foundation** | Web and API skeletons, PostgreSQL in Docker, tests, CI, `.env.example` | One command starts everything; CI is green |
| **4 First voice interview** | Browser speech, Claude, state machine, 15 to 20 reviewed questions, basic cost guard | A full 10 minute interview works in Chrome; 5 people try it; delay and tokens measured |
| **5 MVP** | Sign-in, saved interviews, reports, history, retry, quotas, data deletion | Two-user security test passes; scoring benchmark passes |
| **6 Production voice** | WebSocket, streaming speech, interruption, reconnection, provider test | Refresh mid-interview loses nothing; delay measured against targets |
| **7 Advanced** | Resume, job description, PDF, trends; then coding editor and drawing board | Upload security tests pass |
| **8 Hardening** | Threat review, load test, monitoring, restore practice | 20 simultaneous interviews for 30 minutes within targets, using fake providers |
| **9 Deployment** | Staging, production, domain, rollback | Launch checklist complete; rollback practised |
| **10 Growth** | Feedback, payments, new categories | People return and revenue covers cost |

## Suggested change to your order

Do a *small* Phase 3, then a *thin* Phase 4, then Phase 2 properly. The riskiest question is "does talking to it feel useful?" Answer it with a plain page before designing 15 screens.

## What you learn, and the proof

| Phase | Main skills | Prove it by |
|---|---|---|
| 0, 1 | Requirements, estimation, trade-offs | Redesigning this system for 1,000 concurrent users on paper |
| 2 | User flows, accessibility | Completing your prototype with the keyboard only |
| 3 | Project structure, Docker, migrations, CI | Adding a new table and endpoint alone |
| 4 | Async Python, streaming, prompts, state machines | Adding a new move called `summarise` |
| 5 | Sign-in, permissions, transactions, queues | Finding a permission bug I plant |
| 6 | WebSockets, audio, races, cancellation | Explaining what happens when the Wi-Fi drops mid-word |
| 7 | File safety, prompt injection | Breaking your own prompt, then fixing it |
| 8 | Load testing, tracing, threat modelling | Finding the slowest step from a trace |
| 9 | Networking, TLS, releases | Rolling back a bad release in under 5 minutes |
| 10 | Unit economics, experiments | Defending your price with numbers |
