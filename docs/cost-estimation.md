# Cost estimation

Prices were checked on official pages on **22 December 2026** unless marked *not verified*. Exchange rate: **₹92.31 per US dollar**, 18 December 2026, [derived from ECB euro reference rates](https://trillionipay.com/en/currency-converter/usd-to-inr/history). Taxes (such as GST on imported services) and card fees are not included.

Every result comes from [calculations/cost_model.py](calculations/cost_model.py):

```powershell
python docs/calculations/cost_model.py
```

## Assumptions about one interview

| Item | Value |
|---|---|
| Length and turns | 20 minutes, 12 turns |
| User's answer | 130 words, so 12 minutes of speaking in total |
| AI's question | 45 words, plus 150 words of introduction and closing |
| AI speech | 690 words × 6 = 4,140 characters, 4.6 minutes |
| Tokens per word | 1.8, from Anthropic's "1M tokens is roughly 555k words" |
| Fixed prompt and plan | 3,500 tokens |
| Live output per turn | 350 tokens, including a little thinking |
| Plan | 3,000 in, 2,500 out |
| Report | 9,280 in, 9,000 out, including thinking |

Real token use will differ. Phase 4 measures it, then we correct these values.

## Claude

```text
cost = input tokens × input price + cache writes × write price
     + cache reads × read price + output tokens × output price
```

| Model | Input | Cache write (5 min) | Cache read | Output |
|---|---|---|---|---|
| Haiku 5.5, prompts up to 100K tokens | $0.10 | $0.125 | $0.01 | $0.50 |
| Sonnet 5.6 | $2 | $2.50 | $0.10 | $10 |
| Opus 5.6 | $4 | $5 | $0.20 | $20 |

Dollars per million tokens. [Source](https://platform.claude.com/docs/en/about-claude/pricing).

| Mix | Per interview |
|---|---|
| E. Haiku everywhere | $0.011 / ₹1.0 |
| **A. Haiku live, Sonnet plan and report** (recommended) | **$0.143 / ₹13.2** |
| B. Haiku live, Opus plan and report | $0.283 / ₹26.1 |
| C. Sonnet live, Opus plan and report | $0.345 / ₹31.8 |
| D. Opus everywhere | $0.411 / ₹37.9 |

In mix A, 98% of the Claude cost is the plan and report. The live conversation is almost free. So report quality against cost is *the* model decision, and the benchmark in [evaluation-rubric.md](evaluation-rubric.md) should settle it.

The model charges a planning call for every interview. Interviews without a resume use the question bank and skip it, saving about ₹3 in mix A.

## Speech

| Speech-to-text | Price | 20 minutes |
|---|---|---|
| ElevenLabs realtime | $0.22/hour | $0.073 / ₹6.8 |
| Deepgram Nova-3, promotional | $0.0048/min | $0.096 / ₹8.9 |
| Deepgram Flux English, promotional | $0.0065/min | $0.130 / ₹12.0 |
| Deepgram Nova-3 or Flux, list | $0.0077/min | $0.154 / ₹14.2 |
| Azure real-time, Central India | $1/hour | $0.333 / ₹30.8 |

| Text-to-speech | Per 1M characters | 4,140 characters |
|---|---|---|
| Google WaveNet | $4 | $0.017 / ₹1.5 |
| Azure Neural, Central India | $15 | $0.062 / ₹5.7 |
| Google Neural2 | $16 | $0.066 / ₹6.1 |
| Google Chirp 3 HD, Deepgram Aura-2 | $30 | $0.124 / ₹11.5 |
| ElevenLabs Flash | $40 | $0.166 / ₹15.3 |

Sources: [Deepgram](https://deepgram.com/pricing), [ElevenLabs](https://elevenlabs.io/pricing/api), [Google](https://cloud.google.com/text-to-speech/pricing), and Azure's [public price API](https://prices.azure.com/api/retail/prices). Deepgram shows no end date for its promotional price, so plan with the list price.

## Three plans

| Monthly | 1. Local | 2. MVP | 3. Production |
|---|---|---|---|
| Interviews | 30 | 300 | 3,000 |
| Claude mix | E | A | A |
| Speech | Browser, free | Flux promotional + Neural2 | Flux list + Neural2 |
| Claude input | $0.08 | $8 | $78 |
| Claude output | $0.24 | $35 | $351 |
| Speech-to-text | $0 | $39 | $462 |
| Text-to-speech | $0 | $3.87 | $183 |
| Servers and workspace | $0 | $14 | $89 |
| Database | $0 | $6 | $40 |
| Network | $0 | $0 | $14 |
| Storage, domain, email *(not verified)* | $0 | $1 | $5 |
| Monitoring *(not verified)* | $0 | $0 | $26 |
| Sign-in | $0 | $0 | $0 |
| **Total** | **$0.32 / ₹29** | **$107 / ₹9,860** | **$1,248 / ₹115,217** |
| **Per interview** | **$0.011 / ₹1** | **$0.356 / ₹33** | **$0.416 / ₹38** |

Plan 3 ranges from $1,176 (promotional speech price) to $1,827 (Opus reports and an HD voice).

Infrastructure uses [Render prices](https://render.com/pricing). Plan 2: web $7, API $7, Postgres $6. Plan 3: Pro workspace $25, two 2 GB API servers $50, web $7, worker $7, Postgres $40, and about 90 GB of extra bandwidth at $0.15/GB.

**Watch out:** Claude's Start tier caps spending at $500 a month. Plan 3 uses $429, so request the Build tier before reaching it.

## What kind of money is each item?

| Kind | Items |
|---|---|
| **One-time credit** | Deepgram $200 |
| **Free every month** | Google 1M Neural2 characters; Azure 5 hours and 0.5M characters; Neon database 1 GB for development |
| **Fixed monthly** | Render servers, database, workspace |
| **Pay per use** | Claude, speech, extra bandwidth |

Plan 2 subtracts Google's free characters but not Deepgram's credit, since the credit runs out.

## Controls that protect your money

| Control | Setting |
|---|---|
| Console spend limit | $5 during development |
| Global daily budget in our app | New interviews stop when reached |
| Per-user quota | 1 free full interview in the MVP |
| Duration limit | Server ends at chosen time + 60 s |
| Turn limit | 20 per interview, 5 minutes per answer |
| Output token limit | Set on every Claude call |
| Concurrency | 1 active interview per user |
| Duplicate protection | Idempotency keys, so a double click costs once |
| Alerts | 50%, 80% and 100% of the monthly budget |
| Emergency switch | One setting stops all paid calls; running interviews end politely |
| Attribution | Each paid call writes a `usage_events` row |
| Tests | Use fakes; real calls need an explicit flag |

**Nothing paid is created or bought without your approval.**
