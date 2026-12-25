# 0007: Host on Render, Singapore region

**Status:** Proposed, 22 December 2026. Needed only in Phase 9.

**Decision.** Run web, API, worker and PostgreSQL on [Render](https://render.com/pricing), in Singapore. Everything runs in Docker, so moving is possible.

**Why.** It sets [no maximum WebSocket duration](https://render.com/docs/websocket), which 20 minute interviews need. It manages TLS, deploys and database recovery. Our calculation: about $20 a month for the MVP and $174 at 3,000 interviews, including monitoring.

**Alternatives.** Vercel functions stop before our interviews end, though Vercel could still host the website alone. A DigitalOcean server costs $12 but makes you the operations team. Railway, Fly.io and AWS Mumbai were not compared in this round.

**Downsides.** No India region, so data leaves India and each trip is longer. Deploys drop live connections, which our reconnect design handles.

**Change our mind if** measured delay from India misses the target because of distance, or the law or customers require storage in India.
