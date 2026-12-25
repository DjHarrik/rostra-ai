# Project status

**Last updated:** 23 December 2026
**Phase:** 0 and 1, design written and waiting for your review

| Item | State |
|---|---|
| System design and supporting docs | Written, not approved |
| Cost and capacity model | Implemented and run; inputs are assumptions |
| Provider prices | Checked on official sources 22 December 2026, except items marked in the docs |
| Database SQL | Schema and example queries ran without errors in a temporary PostgreSQL 18; no migrations exist |
| Links and diagrams | All local links resolve; all 12 Mermaid diagrams parse |
| Application code | Not started |
| Prompts, rubric, latency targets | Drafts; nothing tested against a real model |
| Deployment | Planned |

## Waiting for you

The eight decisions at the end of [docs/system-design.md](docs/system-design.md#decisions-i-need-from-you).

## Your tasks before Phase 3

1. Set a monthly spend limit of about $5 in the [Claude Console](https://platform.claude.com/spending/spend-limits).
2. Install Node.js LTS; it was not found on this computer. Python 3.14, Docker and Git are installed.
3. Trademark search for the chosen name.

## Known gaps

- No independent data on speech accuracy for Indian English.
- Response delay is a target; nothing is measured.
- Monitoring, domain and email prices are placeholders. Sarvam, Railway and Fly.io prices were not checked.
- Python 3.14 is recent; confirm our libraries support it in Phase 3, or use an earlier version in Docker.
- Legal points need a lawyer before launch.

## Commands

```powershell
python docs/calculations/cost_model.py
```

## Next milestone

A small Phase 3: an empty app that starts, tests and connects to a database.
